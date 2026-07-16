"""Devre grafi: elemanlar, cihazlar ve baglantilar."""

from .eleman import Eleman, Cihaz
from .elemanlar import Buton, Kontak, Sigorta, SinirAnahtari, Bobin, Lamba
from .zaman_rolesi import ZamanRolesi
from .motor import Motor, TermikRole

FAZ = "L"
NOTR = "N"

ELEMAN_SINIFLARI = {s.TIP: s for s in
                    (Buton, Kontak, Sigorta, SinirAnahtari, Bobin, Lamba, ZamanRolesi)}
CIHAZ_SINIFLARI = {s.TIP: s for s in (Motor, TermikRole)}


class Devre:
    """Bir kumanda devresi: graf elemanlari + cihazlar + panel bilgisi."""

    def __init__(self, ad="", aciklama=""):
        self.ad = ad
        self.aciklama = aciklama
        self.elemanlar = {}   # ad -> Eleman (graf elemanlari)
        self.cihazlar = {}    # ad -> Cihaz (motor, termik)
        self.panel = []       # kullanicinin etkilesecegi eleman/grup adlari
        self.yerlesim = {}    # cizim bilgisi (mantigi etkilemez)

    # -- kurulum ------------------------------------------------------
    def ekle(self, eleman):
        if not isinstance(eleman, Eleman):
            raise TypeError(f"{eleman!r} bir Eleman degil")
        if eleman.ad in self.elemanlar or eleman.ad in self.cihazlar:
            raise ValueError(f"'{eleman.ad}' adi zaten kullanimda")
        self.elemanlar[eleman.ad] = eleman
        return eleman

    def cihaz_ekle(self, cihaz):
        if not isinstance(cihaz, Cihaz):
            raise TypeError(f"{cihaz!r} bir Cihaz degil")
        if cihaz.ad in self.elemanlar or cihaz.ad in self.cihazlar:
            raise ValueError(f"'{cihaz.ad}' adi zaten kullanimda")
        self.cihazlar[cihaz.ad] = cihaz
        return cihaz

    def bagla(self):
        """Ad ile verilen referanslari nesnelere cozer. Kurulumdan sonra cagrilir."""
        for e in self.elemanlar.values():
            if isinstance(e, Kontak):
                sahip = self.elemanlar.get(e.sahip) or self.cihazlar.get(e.sahip)
                if sahip is None:
                    raise ValueError(f"{e.ad}: sahibi '{e.sahip}' devrede yok")
                if not hasattr(sahip, "etkin"):
                    raise ValueError(f"{e.ad}: '{e.sahip}' kontak suremez")
                e.sahip_eleman = sahip
            elif isinstance(e, SinirAnahtari) and e.motor:
                m = self.cihazlar.get(e.motor)
                if not isinstance(m, Motor):
                    raise ValueError(f"{e.ad}: motor '{e.motor}' devrede yok")
                e.motor_nesnesi = m

        for c in self.cihazlar.values():
            if isinstance(c, Motor):
                def bobin(ad, alan):
                    if ad is None:
                        return None
                    b = self.elemanlar.get(ad)
                    if not isinstance(b, Bobin):
                        raise ValueError(f"{c.ad}.{alan}: '{ad}' bir kontaktor bobini degil")
                    return b
                c.k_hat = bobin(c.hat, "hat")
                c.k_ileri = bobin(c.ileri, "ileri")
                c.k_geri = bobin(c.geri, "geri")
                c.k_yildiz = bobin(c.yildiz, "yildiz")
                c.k_ucgen = bobin(c.ucgen, "ucgen")
                c.k_fren = bobin(c.fren, "fren")
                c.k_kademeler = [bobin(a, "kademeler") for a in c.kademeler]
                if c.termik:
                    t = self.cihazlar.get(c.termik)
                    if not isinstance(t, TermikRole):
                        raise ValueError(f"{c.ad}: termik '{c.termik}' devrede yok")
                    c.termik_nesnesi = t
        return self

    # -- sorgular -----------------------------------------------------
    def graf_elemanlari(self):
        return list(self.elemanlar.values())

    def yukler(self):
        return [e for e in self.elemanlar.values() if e.yuk_mu()]

    def motorlar(self):
        return [c for c in self.cihazlar.values() if isinstance(c, Motor)]

    def termikler(self):
        return [c for c in self.cihazlar.values() if isinstance(c, TermikRole)]

    def dugumler(self):
        d = {FAZ, NOTR}
        for e in self.elemanlar.values():
            d.update(e.dugumler)
        return d

    def grup_elemanlari(self, grup):
        """Ayni mekanik gruptaki buton/sinir anahtarlarini dondurur."""
        return [e for e in self.elemanlar.values()
                if isinstance(e, (Buton, SinirAnahtari)) and e.grup == grup]

    def sifirla(self):
        for e in self.elemanlar.values():
            e.sifirla()
        for c in self.cihazlar.values():
            c.sifirla()

    # -- seri hale getirme ---------------------------------------------
    def to_dict(self):
        return {
            "ad": self.ad,
            "aciklama": self.aciklama,
            "elemanlar": [e.to_dict() for e in self.elemanlar.values()],
            "cihazlar": [c.to_dict() for c in self.cihazlar.values()],
            "panel": list(self.panel),
            "yerlesim": dict(self.yerlesim),
        }

    @classmethod
    def from_dict(cls, veri):
        devre = cls(ad=veri.get("ad", ""), aciklama=veri.get("aciklama", ""))
        for ev in veri.get("elemanlar", []):
            ev = dict(ev)
            tip = ev.pop("tip", None)
            sinif = ELEMAN_SINIFLARI.get(tip)
            if sinif is None:
                raise ValueError(f"Bilinmeyen eleman tipi: {tip!r} ({ev.get('ad')})")
            devre.ekle(sinif(**ev))
        for cv in veri.get("cihazlar", []):
            cv = dict(cv)
            tip = cv.pop("tip", None)
            sinif = CIHAZ_SINIFLARI.get(tip)
            if sinif is None:
                raise ValueError(f"Bilinmeyen cihaz tipi: {tip!r} ({cv.get('ad')})")
            devre.cihaz_ekle(sinif(**cv))
        devre.panel = list(veri.get("panel", []))
        devre.yerlesim = dict(veri.get("yerlesim", {}))
        devre.bagla()
        return devre
