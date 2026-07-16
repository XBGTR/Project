"""Temel eleman siniflari.

Kumanda devresi bir dugum (node) grafidir: her graf elemani iki ucuyla
iki dugume baglanir. Elemanlar ya iletken tipindedir (kontak, buton,
sigorta...) ya da yuk tipindedir (bobin, lamba, zaman rolesi bobini).
Motor ve termik role gibi grafta yer almayan ogeler Cihaz'dir.
"""

NA = "NA"  # normalde acik
NK = "NK"  # normalde kapali


class Eleman:
    """Devre grafinda yer alan iki uclu temel eleman."""

    TIP = "eleman"

    def __init__(self, ad, uclar):
        if not ad:
            raise ValueError("Eleman adi bos olamaz")
        if len(uclar) != 2:
            raise ValueError(f"{ad}: eleman tam iki uclu olmali, {len(uclar)} uc verildi")
        self.ad = ad
        self.uclar = dict(uclar)  # uc adi -> dugum adi

    @property
    def dugumler(self):
        return list(self.uclar.values())

    def iletken(self):
        """Iletken tip elemanlar icin: su an akim geciriyor mu?"""
        return False

    def yuk_mu(self):
        return False

    def aktif(self):
        """Zaman cizelgesinde gosterilecek 0/1 durumu."""
        return False

    def guncelle(self, dt):
        """Bir zaman adimi ilerle; olusan olay metinlerinin listesini dondur."""
        return []

    def sifirla(self):
        pass

    def parametreler(self):
        """JSON'a yazilacak, kurucuya ozel alanlar (alt siniflar genisletir)."""
        return {}

    def to_dict(self):
        d = {"tip": self.TIP, "ad": self.ad, "uclar": dict(self.uclar)}
        d.update(self.parametreler())
        return d

    def __repr__(self):
        return f"<{type(self).__name__} {self.ad}>"


class Cihaz:
    """Grafta yer almayan ama durumu olan oge (motor, termik role)."""

    TIP = "cihaz"

    def __init__(self, ad):
        if not ad:
            raise ValueError("Cihaz adi bos olamaz")
        self.ad = ad

    @property
    def etkin(self):
        """Bu cihaza bagli kontaklarin konum degistirmis sayilacagi durum."""
        return False

    def aktif(self):
        return self.etkin

    def guncelle(self, dt):
        return []

    def sifirla(self):
        pass

    def parametreler(self):
        return {}

    def to_dict(self):
        d = {"tip": self.TIP, "ad": self.ad}
        d.update(self.parametreler())
        return d

    def __repr__(self):
        return f"<{type(self).__name__} {self.ad}>"
