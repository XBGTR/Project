"""Otomatik merdiven (ladder) yerlesimi.

Kumanda semasi klasik cizim duzenine oturtulur: faz rayi (L) ustte,
notr rayi (N) altta, her yuk (bobin/lamba/zaman rolesi) bir dusey kol.
Kollar arasinda paylasilan elemanlar (sigorta, stop butonu, termik
kontagi) yalnizca ilk kolda cizilir; diger kollar ilgili dugumden
yatay baralarla beslenir. Hicbir kola oturmayan elemanlar (muhur
kontaklari gibi) paralel dal olarak yanina cizilir.

Bu modul tkinter'a bagimli degildir; ciktisi salt geometridir.
"""

from ..model.devre import FAZ, NOTR

X0 = 150          # ilk kolun x'i
DX = 150          # kollar arasi mesafe
Y_L = 60          # faz rayi
DY = 78           # satir yuksekligi
PARALEL_OFSET = 54


class Yerlesim:
    """Hesaplanan geometri.

    elemanlar : ad -> dict(x, y1, y2, dugum1, dugum2)  (dusey cizim)
    teller    : [(x1, y1, x2, y2, dugum), ...]         (baralar/stublar)
    dugum_y   : dugum -> y
    """

    def __init__(self):
        self.elemanlar = {}
        self.teller = []
        self.dugum_y = {}
        self.dugum_noktalari = {}   # dugum -> [(x, y), ...]
        self.genislik = 400
        self.yukseklik = 300
        self.ray_l = None           # (x1, x2, y)
        self.ray_n = None

    def nokta_ekle(self, dugum, x, y):
        self.dugum_noktalari.setdefault(dugum, []).append((x, y))


def _yol_bul(devre, kaynak, hedef, yasakli_elemanlar):
    """BFS: kaynak dugumden hedef dugume eleman-yolu.

    Donus: [(eleman, giris_dugumu, cikis_dugumu), ...] ya da None.
    """
    if kaynak == hedef:
        return []
    kenarlar = {}  # dugum -> [(eleman, komsu), ...]
    for e in devre.graf_elemanlari():
        if e.ad in yasakli_elemanlar:
            continue
        d1, d2 = e.dugumler
        kenarlar.setdefault(d1, []).append((e, d2))
        kenarlar.setdefault(d2, []).append((e, d1))
    kuyruk = [kaynak]
    geldi = {kaynak: None}  # dugum -> (onceki_dugum, eleman)
    while kuyruk:
        d = kuyruk.pop(0)
        for e, komsu in kenarlar.get(d, []):
            if komsu in geldi:
                continue
            geldi[komsu] = (d, e)
            if komsu == hedef:
                yol = []
                dm = hedef
                while geldi[dm] is not None:
                    onceki, eleman = geldi[dm]
                    yol.append((eleman, onceki, dm))
                    dm = onceki
                return list(reversed(yol))
            kuyruk.append(komsu)
    return None


def _zincir(devre, yuk):
    """Yuku iceren L -> N eleman zinciri (yoksa None)."""
    d1, d2 = yuk.dugumler
    for ta, tb in ((d1, d2), (d2, d1)):
        ust = _yol_bul(devre, FAZ, ta, {yuk.ad})
        if ust is None:
            continue
        kullanilan = {e.ad for e, _, _ in ust} | {yuk.ad}
        alt = _yol_bul(devre, tb, NOTR, kullanilan)
        if alt is not None:
            return ust + [(yuk, ta, tb)] + alt
    return None


def _dagit(y_ust, y_alt, n):
    """[y_ust, y_alt] araligini n esit parcaya bolen n+1 nokta."""
    adim = (y_alt - y_ust) / n
    return [y_ust + i * adim for i in range(n + 1)]


def yerlesim_hesapla(devre):
    y = Yerlesim()
    zincirler = []
    for yuk in devre.yukler():
        z = _zincir(devre, yuk)
        if z:
            zincirler.append(z)

    satir = max((len(z) for z in zincirler), default=3)
    y_n = Y_L + satir * DY
    y.dugum_y[FAZ] = Y_L
    y.dugum_y[NOTR] = y_n

    yerlesenler = set()
    kol_x = []          # kullanilan kolon x'leri
    l_kollari = []      # dogrudan L rayina baglanan kolon x'leri
    n_kollari = []

    for z in zincirler:
        # yerlesmis on eki atla
        bas = 0
        while bas < len(z) and z[bas][0].ad in yerlesenler:
            bas += 1
        son = len(z)
        while son > bas and z[son - 1][0].ad in yerlesenler:
            son -= 1
        orta = z[bas:son]
        if not orta:
            continue
        ust_dugum = orta[0][1]
        alt_dugum = orta[-1][2]
        x = X0 + len(kol_x) * DX
        kol_x.append(x)

        y_ust = y.dugum_y.get(ust_dugum, Y_L)
        y_alt = y.dugum_y.get(alt_dugum, y_n)
        if y_alt < y_ust + 36 * len(orta):  # daralmis/ters aralik korumasi
            y_alt = y_ust + 36 * len(orta)
        noktalar = _dagit(y_ust, y_alt, len(orta))
        if ust_dugum == FAZ:
            l_kollari.append(x)
        if alt_dugum == NOTR:
            n_kollari.append(x)
        for i, (e, dg, dc) in enumerate(orta):
            y1, y2 = noktalar[i], noktalar[i + 1]
            y.elemanlar[e.ad] = {"x": x, "y1": y1, "y2": y2,
                                 "dugum1": dg, "dugum2": dc}
            yerlesenler.add(e.ad)
            y.dugum_y.setdefault(dg, y1)
            y.dugum_y.setdefault(dc, y2)
            y.nokta_ekle(dg, x, y1)
            y.nokta_ekle(dc, x, y2)

    # kollara oturmayanlar: paralel dallar (muhur kontagi vb.)
    paralel_sayaci = {}
    for e in devre.graf_elemanlari():
        if e.ad in yerlesenler:
            continue
        d1, d2 = e.dugumler
        if d1 not in y.dugum_y or d2 not in y.dugum_y:
            continue  # kopuk eleman; denetleyici raporlar
        y1, y2 = y.dugum_y[d1], y.dugum_y[d2]
        if y1 > y2:
            d1, d2, y1, y2 = d2, d1, y2, y1
        n1 = y.dugum_noktalari.get(d1, [])
        n2 = y.dugum_noktalari.get(d2, [])
        ortak = sorted({p[0] for p in n1} & {p[0] for p in n2})
        x_taban = ortak[0] if ortak else (n1[0][0] if n1 else X0)
        k = paralel_sayaci.get((x_taban, d1, d2), 0)
        paralel_sayaci[(x_taban, d1, d2)] = k + 1
        px = x_taban + PARALEL_OFSET * (k + 1)
        y.elemanlar[e.ad] = {"x": px, "y1": y1, "y2": y2,
                             "dugum1": d1, "dugum2": d2}
        yerlesenler.add(e.ad)
        y.teller.append((x_taban, y1, px, y1, d1))
        y.teller.append((px, y2, x_taban, y2, d2))
        y.nokta_ekle(d1, px, y1)
        y.nokta_ekle(d2, px, y2)

    # dugum baralari: ayni dugumun farkli x'lerdeki noktalarini birlestir
    for dugum, noktalar in y.dugum_noktalari.items():
        xler = sorted({p[0] for p in noktalar})
        if len(xler) > 1:
            yy = y.dugum_y[dugum]
            y.teller.append((xler[0], yy, xler[-1], yy, dugum))

    # raylar
    x_son = (max(kol_x) if kol_x else X0) + PARALEL_OFSET + 40
    x_l = max(l_kollari, default=X0)
    x_n = max(n_kollari, default=X0)
    y.ray_l = (X0 - 70, max(x_l, X0) + 20, Y_L)
    y.ray_n = (X0 - 70, max(x_n, X0) + 20, y_n)
    y.genislik = x_son + 40
    y.yukseklik = y_n + 60
    return y
