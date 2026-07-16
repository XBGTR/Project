"""Zaman roleleri.

duz  (on-delay) : bobin enerjilenince sure saymaya baslar; sure dolunca
                  kontaklar konum degistirir. Enerji kesilince kontaklar
                  aninda normale doner.
ters (off-delay): bobin enerjilenince kontaklar aninda konum degistirir;
                  enerji kesilince sure kadar konumda kalir, sonra doner.
"""

from .elemanlar import Yuk


class ZamanRolesi(Yuk):
    TIP = "zaman"

    def __init__(self, ad, uclar, sure=5.0, calisma="duz"):
        super().__init__(ad, uclar)
        if calisma not in ("duz", "ters"):
            raise ValueError(f"{ad}: calisma 'duz' veya 'ters' olmali")
        self.sure = float(sure)
        self.calisma = calisma
        self.kontak_etkin = False
        self.sayac = 0.0

    @property
    def etkin(self):
        return self.kontak_etkin

    def aktif(self):
        return self.kontak_etkin

    @property
    def kalan(self):
        """Sayan roleler icin kalan sure (gosterim amacli)."""
        if self.calisma == "duz" and self.enerjili and not self.kontak_etkin:
            return max(0.0, self.sure - self.sayac)
        if self.calisma == "ters" and not self.enerjili and self.kontak_etkin:
            return max(0.0, self.sure - self.sayac)
        return None

    def guncelle(self, dt):
        olaylar = []
        if self.calisma == "duz":
            if self.enerjili:
                if not self.kontak_etkin:
                    self.sayac += dt
                    if self.sayac + 1e-9 >= self.sure:
                        self.kontak_etkin = True
                        olaylar.append(
                            f"{self.ad} zaman rölesi süresi doldu ({self.sure:g} s), kontaklar konum değiştirdi")
            else:
                self.sayac = 0.0
                if self.kontak_etkin:
                    self.kontak_etkin = False
                    olaylar.append(f"{self.ad} zaman rölesi kontakları normale döndü")
        else:  # ters
            if self.enerjili:
                self.sayac = 0.0
                if not self.kontak_etkin:
                    self.kontak_etkin = True
                    olaylar.append(f"{self.ad} zaman rölesi (ters) kontakları konum değiştirdi")
            else:
                if self.kontak_etkin:
                    self.sayac += dt
                    if self.sayac + 1e-9 >= self.sure:
                        self.kontak_etkin = False
                        olaylar.append(
                            f"{self.ad} zaman rölesi (ters) süresi doldu ({self.sure:g} s), kontaklar normale döndü")
        return olaylar

    def sifirla(self):
        super().sifirla()
        self.kontak_etkin = False
        self.sayac = 0.0

    def parametreler(self):
        return {"sure": self.sure, "calisma": self.calisma}
