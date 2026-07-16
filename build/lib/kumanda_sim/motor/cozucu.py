"""Iletkenlik cozucusu.

Kapali kontaklar uzerinden dugumleri birlesik kume (union-find) ile
gruplar. Faz (L) grubuyla notr (N) grubu arasinda kalan her yuk
enerjilenmis sayilir. L ile N ayni gruba duserse kisa devre vardir.
"""

from ..model.devre import FAZ, NOTR


class BirlesikKume:
    def __init__(self):
        self._ebeveyn = {}

    def _kok(self, x):
        p = self._ebeveyn.setdefault(x, x)
        while p != x:
            self._ebeveyn[x] = p = self._ebeveyn.setdefault(p, p)
            x, p = p, self._ebeveyn.setdefault(p, p)
        return x

    def birlestir(self, a, b):
        ka, kb = self._kok(a), self._kok(b)
        if ka != kb:
            self._ebeveyn[kb] = ka

    def ayni(self, a, b):
        return self._kok(a) == self._kok(b)

    def kok(self, x):
        return self._kok(x)


class Cozum:
    """Bir iletkenlik cozumunun sonucu."""

    def __init__(self, enerjili, kisa_devre, canli, notrde):
        self.enerjili = enerjili      # enerjilenen yuk adlari (set)
        self.kisa_devre = kisa_devre  # bool
        self.canli = canli            # faza bagli dugumler (set)
        self.notrde = notrde          # notre bagli dugumler (set)

    def dugum_rengi(self, dugum):
        """Cizim icin: 'canli' / 'notr' / 'olu'."""
        if dugum in self.canli:
            return "canli"
        if dugum in self.notrde:
            return "notr"
        return "olu"


def coz(devre, faz_var=True):
    """Devrenin su anki kontak konumlarina gore iletkenlik cozumu yapar."""
    uf = BirlesikKume()
    for d in devre.dugumler():
        uf.kok(d)

    for e in devre.graf_elemanlari():
        if not e.yuk_mu() and e.iletken():
            d1, d2 = e.dugumler
            uf.birlestir(d1, d2)

    kisa_devre = faz_var and uf.ayni(FAZ, NOTR)

    enerjili = set()
    if faz_var and not kisa_devre:
        kl, kn = uf.kok(FAZ), uf.kok(NOTR)
        for yuk in devre.yukler():
            d1, d2 = yuk.dugumler
            if {uf.kok(d1), uf.kok(d2)} == {kl, kn}:
                enerjili.add(yuk.ad)

    canli, notrde = set(), set()
    if faz_var:
        kl, kn = uf.kok(FAZ), uf.kok(NOTR)
        for d in devre.dugumler():
            k = uf.kok(d)
            if k == kl:
                canli.add(d)
            elif k == kn:
                notrde.add(d)

    return Cozum(enerjili, kisa_devre, canli, notrde)
