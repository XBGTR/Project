"""Zaman adimli simulasyon dongusu.

Her adimda: iletkenlik cozulur, yuklerin enerji durumu guncellenir,
elemanlar/cihazlar zaman adimini isler, olaylar kaydedilir. Kontak
gecikmeleri (varsayilan 20 ms) sayesinde durum degisimleri adimlar
uzerinden dogal olarak yayilir; sonsuz salinimlar osilasyon uyarisiyla
yakalanir.
"""

from collections import deque

from ..model.devre import Devre
from ..model.elemanlar import Buton, Kontak, Sigorta, SinirAnahtari
from ..model.motor import Motor
from .cozucu import coz

BILGI, UYARI, KRITIK = "bilgi", "uyari", "kritik"

# osilasyon tespiti: bu pencere icinde bu kadar degisim -> uyari
_OSILASYON_PENCERE = 2.0
_OSILASYON_ESIK = 8
# asiri yuk enjeksiyonundan termigin atmasina kadar gecen sure
_ASIRI_YUK_SURESI = 2.0


class Olay:
    def __init__(self, t, mesaj, seviye=BILGI):
        self.t = t
        self.mesaj = mesaj
        self.seviye = seviye

    def __str__(self):
        return f"t={self.t:7.2f} s  {self.mesaj}"


class Simulator:
    def __init__(self, devre: Devre, dt=0.05):
        self.devre = devre
        self.dt = float(dt)
        self.t = 0.0
        self.faz_var = True          # ariza enjeksiyonu: faz kesme
        self.olaylar = []            # Olay listesi
        self.kritik = None           # kritik ariza metni (cakisma, kisa devre)
        self.son_cozum = coz(devre, faz_var=True)
        self._cozumu_uygula(self.son_cozum)

        # zaman cizelgesi: ad -> [(t, 0/1), ...] (yalnizca degisimler)
        self.gecmis = {}
        # osilasyon tespiti: ad -> son degisim zamanlari
        self._degisimler = {}
        self._osilasyon_bildirildi = set()
        self._asiri_yuk_sayaci = {}

        self._durum_kaydet(ilk=True)

    # -- olay kaydi ---------------------------------------------------
    def olay(self, mesaj, seviye=BILGI):
        self.olaylar.append(Olay(self.t, mesaj, seviye))

    # -- kullanici etkilesimi ------------------------------------------
    def bas(self, ad):
        """Butona bas (ayni mekanik gruptakiler birlikte basilir)."""
        eleman = self.devre.elemanlar.get(ad)
        if not isinstance(eleman, Buton):
            raise ValueError(f"'{ad}' bir buton degil")
        for b in self.devre.grup_elemanlari(eleman.grup):
            if isinstance(b, Buton):
                b.basili = (not b.basili) if b.kalici else True
        self.olay(f"{eleman.grup} butonuna basıldı")

    def birak(self, ad):
        eleman = self.devre.elemanlar.get(ad)
        if not isinstance(eleman, Buton):
            raise ValueError(f"'{ad}' bir buton degil")
        if eleman.kalici:
            return
        for b in self.devre.grup_elemanlari(eleman.grup):
            if isinstance(b, Buton) and not b.kalici:
                b.basili = False
        self.olay(f"{eleman.grup} butonu bırakıldı")

    def sinir_degistir(self, grup):
        """Sinir anahtarini elle tetikle/birak (otomatik olmayanlar icin)."""
        hedefler = [e for e in self.devre.grup_elemanlari(grup)
                    if isinstance(e, SinirAnahtari)]
        if not hedefler:
            raise ValueError(f"'{grup}' diye bir sinir anahtari grubu yok")
        yeni = not hedefler[0].tetik
        for e in hedefler:
            e.tetik = yeni
        self.olay(f"{grup} sınır anahtarı elle {'tetiklendi' if yeni else 'bırakıldı'}")

    # -- ariza enjeksiyonu ---------------------------------------------
    def termik_attir(self, ad):
        t = self.devre.cihazlar.get(ad)
        t.attir()
        self.olay(f"{ad} TERMİK ATTI (elle tetiklendi)", UYARI)

    def termik_kur(self, ad):
        t = self.devre.cihazlar.get(ad)
        t.kur()
        self.olay(f"{ad} termiği kuruldu")

    def faz_kes(self):
        self.faz_var = False
        self.olay("FAZ KESİLDİ (arıza enjeksiyonu)", UYARI)

    def faz_ver(self):
        self.faz_var = True
        self.olay("Faz geri verildi")

    def kontak_yapistir(self, ad, durum=True):
        k = self.devre.elemanlar.get(ad)
        if not isinstance(k, Kontak):
            raise ValueError(f"'{ad}' bir kontak degil")
        k.yapisik = durum
        if durum:
            self.olay(f"{ad} kontağı YAPIŞTI (arıza enjeksiyonu)", UYARI)
        else:
            self.olay(f"{ad} kontağı normale döndü")

    def asiri_yuk(self, motor_ad, durum=True):
        m = self.devre.cihazlar.get(motor_ad)
        m.asiri_yuk = durum
        if durum:
            self.olay(f"{motor_ad} motoruna AŞIRI YÜK bindirildi", UYARI)
        else:
            self.olay(f"{motor_ad} motorunun yükü normale döndü")

    # -- simulasyon dongusu --------------------------------------------
    def adim(self):
        """Bir zaman adimi ilerlet; cozumu dondurur."""
        sonuc = coz(self.devre, faz_var=self.faz_var)

        # kisa devre -> sigorta mantigi
        if sonuc.kisa_devre:
            sonuc = self._kisa_devre_isle(sonuc)

        self._cozumu_uygula(sonuc)

        for e in self.devre.graf_elemanlari():
            for mesaj in e.guncelle(self.dt):
                self.olay(mesaj)

        for c in self.devre.cihazlar.values():
            for mesaj in c.guncelle(self.dt):
                seviye = KRITIK if "ARIZA" in mesaj else BILGI
                self.olay(mesaj, seviye)
                if seviye == KRITIK:
                    self.kritik = mesaj

        self._asiri_yuk_isle()

        self.t += self.dt
        self.son_cozum = sonuc
        self._durum_kaydet()
        return sonuc

    def calistir(self, sure):
        """`sure` saniye boyunca adim adim kostur."""
        adim_sayisi = int(round(sure / self.dt))
        sonuc = self.son_cozum
        for _ in range(adim_sayisi):
            sonuc = self.adim()
        return sonuc

    def sifirla(self):
        self.devre.sifirla()
        self.t = 0.0
        self.faz_var = True
        self.olaylar.clear()
        self.kritik = None
        self.gecmis.clear()
        self._degisimler.clear()
        self._osilasyon_bildirildi.clear()
        self._asiri_yuk_sayaci.clear()
        self.son_cozum = coz(self.devre, faz_var=True)
        self._cozumu_uygula(self.son_cozum)
        self._durum_kaydet(ilk=True)

    # -- ic isler -------------------------------------------------------
    def _cozumu_uygula(self, sonuc):
        for yuk in self.devre.yukler():
            yuk.enerjili = yuk.ad in sonuc.enerjili

    def _kisa_devre_isle(self, sonuc):
        self.olay("KISA DEVRE tespit edildi!", KRITIK)
        # acilmasi kisa devreyi gideren ilk sigortayi attir
        for sigorta in self.devre.graf_elemanlari():
            if isinstance(sigorta, Sigorta) and sigorta.saglam:
                sigorta.at()
                yeni = coz(self.devre, faz_var=self.faz_var)
                if not yeni.kisa_devre:
                    self.olay(f"{sigorta.ad} sigortası attı", UYARI)
                    return yeni
                self.olay(f"{sigorta.ad} sigortası attı (kısa devre sürüyor)", UYARI)
        self.kritik = "KISA DEVRE: koruma yok, devre beslemesi kesildi"
        self.olay(self.kritik, KRITIK)
        self.faz_var = False
        return coz(self.devre, faz_var=False)

    def _asiri_yuk_isle(self):
        for m in self.devre.motorlar():
            if m.asiri_yuk and m.calisiyor() and m.termik_nesnesi and not m.termik_nesnesi.atik:
                sayac = self._asiri_yuk_sayaci.get(m.ad, 0.0) + self.dt
                self._asiri_yuk_sayaci[m.ad] = sayac
                if sayac >= _ASIRI_YUK_SURESI:
                    m.termik_nesnesi.attir()
                    self.olay(f"{m.termik_nesnesi.ad} TERMİK ATTI ({m.ad} aşırı yük)", UYARI)
            else:
                self._asiri_yuk_sayaci[m.ad] = 0.0

    def _izlenenler(self):
        for e in self.devre.graf_elemanlari():
            if not isinstance(e, Kontak):  # kontaklar sahiplerini yansitir
                yield e
        yield from self.devre.cihazlar.values()

    def _durum_kaydet(self, ilk=False):
        for e in self._izlenenler():
            deger = 1 if e.aktif() else 0
            kayit = self.gecmis.setdefault(e.ad, [])
            if ilk or not kayit:
                kayit.append((self.t, deger))
            elif kayit[-1][1] != deger:
                kayit.append((self.t, deger))
                self._osilasyon_kontrol(e.ad)

    def _osilasyon_kontrol(self, ad):
        if ad in self._osilasyon_bildirildi:
            return
        zamanlar = self._degisimler.setdefault(ad, deque())
        zamanlar.append(self.t)
        while zamanlar and zamanlar[0] < self.t - _OSILASYON_PENCERE:
            zamanlar.popleft()
        if len(zamanlar) >= _OSILASYON_ESIK:
            self._osilasyon_bildirildi.add(ad)
            self.olay(
                f"OSİLASYON: {ad} son {_OSILASYON_PENCERE:g} saniyede "
                f"{len(zamanlar)} kez durum değiştirdi — devre bağlantısını kontrol edin",
                UYARI)

    # -- ozet ------------------------------------------------------------
    def durum_ozeti(self):
        satirlar = [f"t = {self.t:.2f} s"]
        for m in self.devre.motorlar():
            satirlar.append(f"{m.ad}: {m.durum} (konum {m.konum:.0f})")
        for t in self.devre.termikler():
            satirlar.append(f"{t.ad}: {'ATIK' if t.atik else 'normal'}")
        return "\n".join(satirlar)
