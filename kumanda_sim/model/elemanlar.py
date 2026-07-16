"""Somut devre elemanlari: buton, kontak, sigorta, sinir anahtari, bobin, lamba."""

from .eleman import Eleman, NA, NK


class Buton(Eleman):
    """Start/stop butonu.

    kontak: NA (normalde acik, start) veya NK (normalde kapali, stop).
    kalici: True ise mandal anahtar gibi davranir (basinca konum degistirir).
    grup:   ayni mekanik gruptaki butonlar birlikte basilir/birakilir
            (cift yollu buton: bir NA + bir NK kontagi ayni kafada).
    """

    TIP = "buton"

    def __init__(self, ad, uclar, kontak=NA, kalici=False, grup=None):
        super().__init__(ad, uclar)
        if kontak not in (NA, NK):
            raise ValueError(f"{ad}: kontak NA veya NK olmali")
        self.kontak = kontak
        self.kalici = bool(kalici)
        self.grup = grup or ad
        self.basili = False

    def iletken(self):
        return self.basili if self.kontak == NA else not self.basili

    def aktif(self):
        return self.basili

    def sifirla(self):
        self.basili = False

    def parametreler(self):
        return {"kontak": self.kontak, "kalici": self.kalici, "grup": self.grup}


class Kontak(Eleman):
    """Bir kontaktore, zaman rolesine, termige... ait yardimci kontak.

    sahip: kontagi suren elemanin/cihazin adi. Devre.bagla() gercek
    nesneyi cozer; kontagin konumu sahibin `etkin` ozelliginden okunur.
    yapisik: ariza enjeksiyonu - kontak kaynamis, hep iletken.
    """

    TIP = "kontak"

    def __init__(self, ad, uclar, sahip, kontak=NA):
        super().__init__(ad, uclar)
        if kontak not in (NA, NK):
            raise ValueError(f"{ad}: kontak NA veya NK olmali")
        self.sahip = sahip
        self.kontak = kontak
        self.sahip_eleman = None  # Devre.bagla() doldurur
        self.yapisik = False

    def iletken(self):
        if self.yapisik:
            return True
        if self.sahip_eleman is None:
            raise RuntimeError(f"{self.ad}: sahibi ({self.sahip}) baglanmamis")
        e = self.sahip_eleman.etkin
        return e if self.kontak == NA else not e

    def aktif(self):
        return self.iletken()

    def sifirla(self):
        self.yapisik = False

    def parametreler(self):
        return {"sahip": self.sahip, "kontak": self.kontak}


class Sigorta(Eleman):
    """Kumanda devresi sigortasi; kisa devrede acar."""

    TIP = "sigorta"

    def __init__(self, ad, uclar):
        super().__init__(ad, uclar)
        self.saglam = True

    def iletken(self):
        return self.saglam

    def at(self):
        self.saglam = False

    def aktif(self):
        return not self.saglam

    def sifirla(self):
        self.saglam = True


class SinirAnahtari(Eleman):
    """Sinir (limit) anahtari.

    motor + esik + mod verilirse motor konumundan otomatik tetiklenir
    (mod ">=" : konum >= esik iken tetik). Verilmezse panelden elle
    tetiklenir. grup: ayni fiziksel anahtarin NA ve NK kontaklari.
    """

    TIP = "sinir"

    def __init__(self, ad, uclar, kontak=NA, grup=None, motor=None, esik=None, mod=">="):
        super().__init__(ad, uclar)
        if kontak not in (NA, NK):
            raise ValueError(f"{ad}: kontak NA veya NK olmali")
        if mod not in (">=", "<="):
            raise ValueError(f"{ad}: mod '>=' veya '<=' olmali")
        self.kontak = kontak
        self.grup = grup or ad
        self.motor = motor          # motor adi (otomatik mod)
        self.motor_nesnesi = None   # Devre.bagla() doldurur
        self.esik = esik
        self.mod = mod
        self.tetik = False

    def guncelle(self, dt):
        if self.motor_nesnesi is not None and self.esik is not None:
            konum = self.motor_nesnesi.konum
            yeni = konum >= self.esik if self.mod == ">=" else konum <= self.esik
            if yeni != self.tetik:
                self.tetik = yeni
                durum = "tetiklendi" if yeni else "birakti"
                return [f"{self.ad} sinir anahtari {durum} (konum {konum:.0f})"]
        return []

    def iletken(self):
        return self.tetik if self.kontak == NA else not self.tetik

    def aktif(self):
        return self.tetik

    def sifirla(self):
        self.tetik = False

    def parametreler(self):
        return {"kontak": self.kontak, "grup": self.grup,
                "motor": self.motor, "esik": self.esik, "mod": self.mod}


class Yuk(Eleman):
    """Enerji tuketen eleman tabani (bobin, lamba, zaman rolesi bobini).

    `enerjili` alanini her adimda cozucu gunceller.
    """

    def __init__(self, ad, uclar):
        super().__init__(ad, uclar)
        self.enerjili = False

    def yuk_mu(self):
        return True

    def sifirla(self):
        self.enerjili = False


class Bobin(Yuk):
    """Kontaktor bobini. Enerjilenince (kucuk bir gecikmeyle) ceker."""

    TIP = "bobin"

    def __init__(self, ad, uclar, cekme_gecikmesi=0.02, birakma_gecikmesi=0.02):
        super().__init__(ad, uclar)
        self.cekme_gecikmesi = float(cekme_gecikmesi)
        self.birakma_gecikmesi = float(birakma_gecikmesi)
        self.cekili = False
        self._sayac = 0.0

    @property
    def etkin(self):
        return self.cekili

    def aktif(self):
        return self.cekili

    def guncelle(self, dt):
        olaylar = []
        if self.enerjili and not self.cekili:
            self._sayac += dt
            if self._sayac + 1e-9 >= self.cekme_gecikmesi:
                self.cekili = True
                self._sayac = 0.0
                olaylar.append(f"{self.ad} kontaktörü çekti")
        elif not self.enerjili and self.cekili:
            self._sayac += dt
            if self._sayac + 1e-9 >= self.birakma_gecikmesi:
                self.cekili = False
                self._sayac = 0.0
                olaylar.append(f"{self.ad} kontaktörü bıraktı")
        else:
            self._sayac = 0.0
        return olaylar

    def sifirla(self):
        super().sifirla()
        self.cekili = False
        self._sayac = 0.0

    def parametreler(self):
        return {"cekme_gecikmesi": self.cekme_gecikmesi,
                "birakma_gecikmesi": self.birakma_gecikmesi}


class Lamba(Yuk):
    """Sinyal lambasi."""

    TIP = "lamba"

    def __init__(self, ad, uclar, renk="yesil"):
        super().__init__(ad, uclar)
        self.renk = renk
        self._yaniyordu = False

    @property
    def yaniyor(self):
        return self.enerjili

    def aktif(self):
        return self.enerjili

    def guncelle(self, dt):
        olaylar = []
        if self.enerjili != self._yaniyordu:
            self._yaniyordu = self.enerjili
            olaylar.append(f"{self.ad} lambası {'yandı' if self.enerjili else 'söndü'} ({self.renk})")
        return olaylar

    def sifirla(self):
        super().sifirla()
        self._yaniyordu = False

    def parametreler(self):
        return {"renk": self.renk}
