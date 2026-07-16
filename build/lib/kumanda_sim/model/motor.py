"""Guc devresi tarafi: motor ve termik (asiri akim) rolesi.

Guc devresi mantiksal duzeyde modellenir: motorun durumu, guc
kontaklarini tasiyan kontaktorlerin (Bobin) cekili olup olmamasindan
turetilir. Iki yonun ya da yildiz+ucgenin ayni anda beslenmesi faz
cakismasi arizasi uretir.
"""

from .eleman import Cihaz

DURUYOR = "DURUYOR"


class TermikRole(Cihaz):
    """Asiri akim rolesi. `atik` iken NK kontaklari acilir, NA kontaklari kapanir."""

    TIP = "termik"

    def __init__(self, ad):
        super().__init__(ad)
        self.atik = False

    @property
    def etkin(self):
        return self.atik

    def attir(self):
        self.atik = True

    def kur(self):
        self.atik = False

    def sifirla(self):
        self.atik = False


class Motor(Cihaz):
    """Uc fazli asenkron motor (mantiksal model).

    Alanlar kontaktor (Bobin) adlaridir; Devre.bagla() nesneleri cozer:
      hat       : ana/hat kontaktoru (K1 gibi)
      ileri/geri: yon kontaktorleri (enversor)
      yildiz/ucgen: yildiz-ucgen yol verme kontaktorleri
      fren      : dinamik frenleme kontaktoru
      kademeler : rotor direncini kademe kademe kisa devre eden kontaktorler
      termik    : motoru koruyan termik rolenin adi (asiri yukte attirilir)
    konum: 0-100 arasi dogrusal konum (sinir anahtarlari icin), hiz: birim/s.
    """

    TIP = "motor"

    def __init__(self, ad, hat=None, ileri=None, geri=None, yildiz=None,
                 ucgen=None, fren=None, kademeler=(), termik=None,
                 konum=0.0, hiz=25.0):
        super().__init__(ad)
        self.hat = hat
        self.ileri = ileri
        self.geri = geri
        self.yildiz = yildiz
        self.ucgen = ucgen
        self.fren = fren
        self.kademeler = list(kademeler)
        self.termik = termik
        self.baslangic_konumu = float(konum)
        self.konum = float(konum)
        self.hiz = float(hiz)

        # Devre.bagla() doldurur (Bobin / TermikRole nesneleri)
        self.k_hat = self.k_ileri = self.k_geri = None
        self.k_yildiz = self.k_ucgen = self.k_fren = None
        self.k_kademeler = []
        self.termik_nesnesi = None

        self.durum = DURUYOR
        self.ariza = None       # faz cakismasi vb. kritik ariza metni
        self.asiri_yuk = False  # ariza enjeksiyonu bayragi

    # -- yardimcilar -------------------------------------------------
    @staticmethod
    def _cekili(bobin):
        return bobin is not None and bobin.cekili

    def calisiyor(self):
        return self.durum not in (DURUYOR, "FRENLEME") and not self.durum.startswith("ARIZA")

    def aktif(self):
        return self.durum != DURUYOR

    # -- durum turetme ------------------------------------------------
    def _durum_hesapla(self):
        ileri = self._cekili(self.k_ileri)
        geri = self._cekili(self.k_geri)
        yildiz = self._cekili(self.k_yildiz)
        ucgen = self._cekili(self.k_ucgen)
        hat = self._cekili(self.k_hat)
        fren = self._cekili(self.k_fren)

        if ileri and geri:
            return "ARIZA: FAZ ÇAKIŞMASI (İLERİ+GERİ)"
        if yildiz and ucgen:
            return "ARIZA: YILDIZ-ÜÇGEN ÇAKIŞMASI"
        if fren:
            return "FRENLEME"
        if self.k_ileri is not None or self.k_geri is not None:
            if ileri:
                return "İLERİ"
            if geri:
                return "GERİ"
            return DURUYOR
        if self.k_yildiz is not None or self.k_ucgen is not None:
            if not hat and self.k_hat is not None:
                return DURUYOR
            if yildiz:
                return "YILDIZ"
            if ucgen:
                return "ÜÇGEN"
            return "GEÇİŞTE (gerilimsiz)" if hat else DURUYOR
        if self.k_kademeler:
            if not hat:
                return DURUYOR
            n = sum(1 for k in self.k_kademeler if self._cekili(k))
            if n == len(self.k_kademeler):
                return "TAM YOLDA"
            return f"DİRENÇLİ YOL ALIYOR (KADEME {n})"
        if self.k_hat is not None:
            return "ÇALIŞIYOR" if hat else DURUYOR
        return DURUYOR

    def guncelle(self, dt):
        olaylar = []
        yeni = self._durum_hesapla()
        if yeni != self.durum:
            self.durum = yeni
            if yeni.startswith("ARIZA"):
                self.ariza = yeni
                olaylar.append(f"{self.ad} motoru {yeni}!")
            else:
                olaylar.append(f"{self.ad} motoru: {yeni}")

        # sinir anahtarlari icin dogrusal konum
        if self.durum == "İLERİ":
            self.konum = min(100.0, self.konum + self.hiz * dt)
        elif self.durum == "GERİ":
            self.konum = max(0.0, self.konum - self.hiz * dt)
        return olaylar

    def sifirla(self):
        self.durum = DURUYOR
        self.ariza = None
        self.asiri_yuk = False
        self.konum = self.baslangic_konumu

    def parametreler(self):
        return {"hat": self.hat, "ileri": self.ileri, "geri": self.geri,
                "yildiz": self.yildiz, "ucgen": self.ucgen, "fren": self.fren,
                "kademeler": list(self.kademeler), "termik": self.termik,
                "konum": self.baslangic_konumu, "hiz": self.hiz}
