"""Devre denetleyicisi: kurulmus devredeki tasarim kusurlarini bulur.

Calisma zamani hatalari (kisa devre, cakisma, osilasyon) simulatorde
yakalanir; buradaki denetimler devre yapisi uzerinde statik calisir.
"""

from ..model.devre import Devre, FAZ, NOTR
from ..model.elemanlar import Kontak, Bobin, Buton
from ..model.eleman import NA, NK
from .cozucu import BirlesikKume

BILGI, UYARI, KRITIK = "bilgi", "uyari", "kritik"


class Bulgu:
    def __init__(self, seviye, mesaj):
        self.seviye = seviye
        self.mesaj = mesaj

    def __str__(self):
        return f"[{self.seviye.upper()}] {self.mesaj}"


def _maks_iletken_kume(devre, cekili_varsayilan=None):
    """Her elemani iletebilecegi en genis durumda varsayarak dugumleri gruplar.

    cekili_varsayilan: bu addaki kontaktor cekili varsayilir; onun
    kontaklari gercek konumlarini alir (NA kapali, NK acik). Diger tum
    iletken elemanlar kapali kabul edilir.
    """
    uf = BirlesikKume()
    for d in devre.dugumler():
        uf.kok(d)
    for e in devre.graf_elemanlari():
        if e.yuk_mu():
            continue
        if cekili_varsayilan and isinstance(e, Kontak) and e.sahip == cekili_varsayilan:
            iletir = e.kontak == NA  # sahip cekili: NA kapali, NK acik
        else:
            iletir = True
        if iletir:
            uf.birlestir(*e.dugumler)
    return uf


def _enerjilenebilir(devre, yuk_ad, uf):
    yuk = devre.elemanlar[yuk_ad]
    d1, d2 = yuk.dugumler
    kl, kn = uf.kok(FAZ), uf.kok(NOTR)
    return {uf.kok(d1), uf.kok(d2)} == {kl, kn}


def kilitli(devre, a, b):
    """b cekiliyken a bobini hicbir kontak konumunda enerjilenemiyorsa True.

    'Donanimsal kilitleme var mi' testi: b'nin kontaklari disindaki her
    seyi en iletken halinde varsayar; a yine de beslenemiyorsa a-b
    kilitlemesi devrede saglanmis demektir.
    """
    uf = _maks_iletken_kume(devre, cekili_varsayilan=b)
    return not _enerjilenebilir(devre, a, uf)


def denetle(devre: Devre):
    bulgular = []

    # 1) Her yuk, tum kontaklar kapaliyken faz-notr arasinda kalabiliyor mu?
    uf = _maks_iletken_kume(devre)
    for yuk in devre.yukler():
        if not _enerjilenebilir(devre, yuk.ad, uf):
            bulgular.append(Bulgu(
                KRITIK, f"{yuk.ad} hiçbir kontak konumunda beslenemiyor — bağlantı eksik/kopuk"))

    # 2) Motor kilitleme ciftleri (enversor: ileri-geri, yildiz-ucgen)
    for m in devre.motorlar():
        ciftler = []
        if m.ileri and m.geri:
            ciftler.append((m.ileri, m.geri, "ileri-geri"))
        if m.yildiz and m.ucgen:
            ciftler.append((m.yildiz, m.ucgen, "yıldız-üçgen"))
        for a, b, etiket in ciftler:
            for x, y in ((a, b), (b, a)):
                if not kilitli(devre, x, y):
                    bulgular.append(Bulgu(
                        KRITIK,
                        f"{m.ad}: {etiket} kilitlemesi eksik — {y} çekiliyken {x} "
                        f"enerjilenebiliyor (faz çakışması riski)"))

    # 3) Muhurleme: start butonuyla surulen bobinlerin muhur kontagi var mi?
    na_butonlu = set()
    for e in devre.graf_elemanlari():
        if isinstance(e, Buton) and e.kontak == NA and not e.kalici:
            na_butonlu.update(e.dugumler)
    for bobin in devre.yukler():
        if not isinstance(bobin, Bobin):
            continue
        muhur = any(isinstance(e, Kontak) and e.sahip == bobin.ad and e.kontak == NA
                    for e in devre.graf_elemanlari())
        if not muhur:
            bulgular.append(Bulgu(
                BILGI,
                f"{bobin.ad} için mühür kontağı yok — buton bırakılınca düşer "
                f"(kesik çalıştırma amaçlanmadıysa NA kontak paralelleyin)"))

    # 4) Termik korumasi tanimli mi?
    for m in devre.motorlar():
        if not m.termik:
            bulgular.append(Bulgu(UYARI, f"{m.ad} motorunun termik koruması tanımlı değil"))

    # 5) Kullanilmayan / tek basina dugumler
    sayim = {}
    for e in devre.graf_elemanlari():
        for d in e.dugumler:
            sayim[d] = sayim.get(d, 0) + 1
    for d, n in sorted(sayim.items()):
        if n == 1 and d not in (FAZ, NOTR):
            bulgular.append(Bulgu(UYARI, f"'{d}' düğümüne tek uç bağlı — kopuk bağlantı olabilir"))

    if not bulgular:
        bulgular.append(Bulgu(BILGI, "Denetim temiz: yapısal kusur bulunamadı"))
    return bulgular
