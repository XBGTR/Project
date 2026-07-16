"""tkinter Canvas uzerinde kumanda semasi ve guc devresi cizimi.

Semada enerjili (faza bagli) hatlar kirmizi/kalin, notre bagli hatlar
mavi, olu hatlar gri cizilir. Kontaklarin bicagi acik/kapali konuma
gore cizildigi icin devrenin isleyisi animasyonlu izlenir.
"""

import tkinter as tk

from ..model.elemanlar import Buton, Kontak, Sigorta, SinirAnahtari, Bobin, Lamba
from ..model.zaman_rolesi import ZamanRolesi
from ..model.devre import FAZ, NOTR

RENK = {"canli": "#d62222", "notr": "#1a63c8", "olu": "#9a9a9a"}
KALINLIK = {"canli": 3, "notr": 2, "olu": 1}
LAMBA_RENK = {"yesil": "#2eb82e", "kirmizi": "#e03030", "sari": "#f2c218",
              "mavi": "#3070e0", "beyaz": "#f5f5f5"}
SEMBOL_YARI = 16   # sembolun dusey yari yuksekligi


class SemaCizici:
    def __init__(self, canvas: tk.Canvas):
        self.canvas = canvas

    # -- yardimcilar --------------------------------------------------
    def _dugum_stili(self, cozum, dugum, faz_var):
        durum = cozum.dugum_rengi(dugum) if (cozum and faz_var) else "olu"
        return RENK[durum], KALINLIK[durum]

    def _tel(self, x1, y1, x2, y2, cozum, dugum, faz_var):
        renk, w = self._dugum_stili(cozum, dugum, faz_var)
        self.canvas.create_line(x1, y1, x2, y2, fill=renk, width=w)

    # -- ana cizim ----------------------------------------------------
    def ciz(self, devre, yerlesim, cozum=None, faz_var=True):
        c = self.canvas
        c.delete("all")
        c.configure(scrollregion=(0, 0, yerlesim.genislik, yerlesim.yukseklik))

        # raylar
        x1, x2, yl = yerlesim.ray_l
        renk, w = self._dugum_stili(cozum, FAZ, faz_var)
        c.create_line(x1, yl, x2, yl, fill=renk, width=max(w, 2))
        c.create_text(x1 - 14, yl, text="L", font=("TkDefaultFont", 11, "bold"))
        x1, x2, yn = yerlesim.ray_n
        renk, w = self._dugum_stili(cozum, NOTR, faz_var)
        c.create_line(x1, yn, x2, yn, fill=renk, width=max(w, 2))
        c.create_text(x1 - 14, yn, text="N", font=("TkDefaultFont", 11, "bold"))

        # baralar / paralel stub telleri
        for tx1, ty1, tx2, ty2, dugum in yerlesim.teller:
            self._tel(tx1, ty1, tx2, ty2, cozum, dugum, faz_var)

        # elemanlar
        for ad, b in yerlesim.elemanlar.items():
            e = devre.elemanlar.get(ad)
            if e is None:
                continue
            self._eleman_ciz(e, b, cozum, faz_var)

        self._lejant(yerlesim)

    def _eleman_ciz(self, e, b, cozum, faz_var):
        c = self.canvas
        x, y1, y2 = b["x"], b["y1"], b["y2"]
        orta = (y1 + y2) / 2
        su, sa = orta - SEMBOL_YARI, orta + SEMBOL_YARI  # sembol ust/alt

        # baglanti stublari
        self._tel(x, y1, x, su, cozum, b["dugum1"], faz_var)
        self._tel(x, sa, x, y2, cozum, b["dugum2"], faz_var)

        if isinstance(e, (Buton, Kontak, SinirAnahtari)):
            self._kontak_ciz(e, x, su, sa)
        elif isinstance(e, Sigorta):
            self._sigorta_ciz(e, x, su, sa)
        elif isinstance(e, Lamba):
            self._lamba_ciz(e, x, orta)
        elif isinstance(e, ZamanRolesi):
            self._zaman_ciz(e, x, su, sa)
        elif isinstance(e, Bobin):
            self._bobin_ciz(e, x, su, sa)

        # etiket
        etiket = e.ad
        if isinstance(e, (Buton, Kontak, SinirAnahtari)):
            etiket += f"\n{e.kontak}"
        kalin = ("bold",) if e.aktif() else ()
        c.create_text(x - 34, orta, text=etiket, anchor="e", justify="right",
                      font=("TkDefaultFont", 9, *kalin),
                      fill="#333" if not e.aktif() else "#0a6")

    def _kontak_ciz(self, e, x, su, sa):
        c = self.canvas
        kapali = e.iletken()
        c.create_oval(x - 2, su - 2, x + 2, su + 2, fill="black")
        c.create_oval(x - 2, sa - 2, x + 2, sa + 2, fill="black")
        if kapali:  # bicak dik: kapali
            c.create_line(x, sa, x, su, width=2, fill="#0a6")
        else:       # bicak yana acilmis
            c.create_line(x, sa, x - 11, su + 3, width=2)
        if getattr(e, "kontak", "NA") == "NK":  # NK dayama cubugu
            c.create_line(x, su, x - 12, su, width=2)
        if isinstance(e, Buton):  # kurmali kafa
            bx = x - 6 if kapali else x - 11
            c.create_line(bx, (su + sa) / 2, x - 24, (su + sa) / 2,
                          dash=(2, 2) if e.kalici else None)
            c.create_line(x - 24, (su + sa) / 2 - 6, x - 24, (su + sa) / 2 + 6, width=3,
                          fill="#c22" if e.kontak == "NK" else "#282")
        if isinstance(e, SinirAnahtari):  # makarali kol
            c.create_oval(x - 16, sa - 6, x - 8, sa + 2, outline="#555")
        if isinstance(e, Kontak) and e.yapisik:
            c.create_text(x + 12, (su + sa) / 2, text="⚡", fill="#c22")

    def _sigorta_ciz(self, e, x, su, sa):
        c = self.canvas
        c.create_rectangle(x - 7, su, x + 7, sa, outline="black", fill="white")
        if e.saglam:
            c.create_line(x, su, x, sa, width=2)
        else:
            c.create_line(x - 6, su + 4, x + 6, sa - 4, fill="#c22", width=2)
            c.create_line(x + 6, su + 4, x - 6, sa - 4, fill="#c22", width=2)

    def _lamba_ciz(self, e, x, orta):
        c = self.canvas
        r = 13
        dolgu = LAMBA_RENK.get(e.renk, "#ccc") if e.yaniyor else "white"
        c.create_oval(x - r, orta - r, x + r, orta + r, fill=dolgu, width=2,
                      outline=LAMBA_RENK.get(e.renk, "#888"))
        k = r * 0.7
        c.create_line(x - k, orta - k, x + k, orta + k)
        c.create_line(x - k, orta + k, x + k, orta - k)

    def _bobin_ciz(self, e, x, su, sa):
        c = self.canvas
        dolgu = "#bfe3ff" if e.cekili else "white"
        kenar = "#e08000" if e.enerjili else "black"
        c.create_rectangle(x - 15, su + 2, x + 15, sa - 2, fill=dolgu,
                           outline=kenar, width=2)
        c.create_text(x, (su + sa) / 2, text=e.ad, font=("TkDefaultFont", 9, "bold"))

    def _zaman_ciz(self, e, x, su, sa):
        c = self.canvas
        dolgu = "#ffe9b3" if e.kontak_etkin else "white"
        kenar = "#e08000" if e.enerjili else "black"
        c.create_rectangle(x - 15, su + 2, x + 15, sa - 2, fill=dolgu,
                           outline=kenar, width=2)
        c.create_text(x, (su + sa) / 2, text=e.ad, font=("TkDefaultFont", 8, "bold"))
        c.create_arc(x + 18, su + 2, x + 34, su + 18, start=90, extent=250,
                     style="arc")
        c.create_line(x + 26, su + 10, x + 26, su + 4)
        kalan = e.kalan
        if kalan is not None:
            c.create_text(x + 26, sa, text=f"{kalan:.1f}s", font=("TkDefaultFont", 8),
                          fill="#b06000")

    def _lejant(self, yerlesim):
        c = self.canvas
        y = yerlesim.yukseklik - 18
        x = 20
        for anahtar, yazi in (("canli", "faz"), ("notr", "nötr"), ("olu", "enerjisiz")):
            c.create_line(x, y, x + 26, y, fill=RENK[anahtar],
                          width=KALINLIK[anahtar])
            c.create_text(x + 32, y, text=yazi, anchor="w",
                          font=("TkDefaultFont", 8), fill="#555")
            x += 100


class GucCizici:
    """Guc devresinin sadelestirilmis tek hat gosterimi."""

    def __init__(self, canvas: tk.Canvas):
        self.canvas = canvas

    def ciz(self, devre, faz_var=True):
        c = self.canvas
        c.delete("all")
        motorlar = devre.motorlar()
        for i, m in enumerate(motorlar):
            self._motor_ciz(m, 40 + i * 270, faz_var)
        c.configure(scrollregion=(0, 0, 40 + len(motorlar) * 270 + 40, 420))

    def _kutu(self, x, y, ad, cekili, genislik=56):
        c = self.canvas
        dolgu = "#8fd14f" if cekili else "white"
        c.create_rectangle(x - genislik / 2, y, x + genislik / 2, y + 26,
                           fill=dolgu, outline="black", width=2)
        c.create_text(x, y + 13, text=ad, font=("TkDefaultFont", 9, "bold"))

    def _motor_ciz(self, m, ox, faz_var):
        c = self.canvas
        merkez = ox + 100
        c.create_text(merkez, 16, text=f"{m.ad} güç devresi",
                      font=("TkDefaultFont", 10, "bold"))
        # sebeke
        for j, etiket in enumerate(("L1", "L2", "L3")):
            x = merkez - 20 + j * 20
            renk = "#d62222" if faz_var else "#9a9a9a"
            c.create_line(x, 40, x, 56, fill=renk, width=2)
            c.create_text(x, 32, text=etiket, font=("TkDefaultFont", 7))
        c.create_line(merkez, 56, merkez, 66, width=2)

        y = 66
        if m.k_hat is not None:
            self._kutu(merkez, y, m.hat, m.k_hat.cekili)
            y += 34
        if m.k_ileri is not None or m.k_geri is not None:
            if m.k_ileri is not None:
                self._kutu(merkez - 36, y, f"{m.ileri} İL", m.k_ileri.cekili)
            if m.k_geri is not None:
                self._kutu(merkez + 36, y, f"{m.geri} GE", m.k_geri.cekili)
            y += 34
        if m.k_yildiz is not None or m.k_ucgen is not None:
            if m.k_yildiz is not None:
                self._kutu(merkez - 36, y, f"{m.yildiz} ⭐", m.k_yildiz.cekili)
            if m.k_ucgen is not None:
                self._kutu(merkez + 36, y, f"{m.ucgen} Δ", m.k_ucgen.cekili)
            y += 34
        for j, k in enumerate(m.k_kademeler):
            self._kutu(merkez - 36 + j * 72, y, f"{m.kademeler[j]} R{j+1}", k.cekili)
        if m.k_kademeler:
            y += 34
        if m.k_fren is not None:
            self._kutu(merkez + 90, y - 34 if y > 66 else y, f"{m.fren} DC",
                       m.k_fren.cekili)
        if m.termik_nesnesi is not None:
            atik = m.termik_nesnesi.atik
            c.create_rectangle(merkez - 22, y, merkez + 22, y + 20,
                               fill="#f7b0b0" if atik else "white", outline="black")
            c.create_text(merkez, y + 10, text=m.termik or "F",
                          font=("TkDefaultFont", 8))
            y += 28

        # motor dairesi
        my = max(y + 46, 220)
        c.create_line(merkez, y, merkez, my - 32, width=2)
        durum = m.durum
        if durum.startswith("ARIZA"):
            dolgu = "#f28b82"
        elif durum == "FRENLEME":
            dolgu = "#ffd54f"
        elif durum != "DURUYOR":
            dolgu = "#8fd14f"
        else:
            dolgu = "white"
        c.create_oval(merkez - 32, my - 32, merkez + 32, my + 32,
                      fill=dolgu, width=2)
        c.create_text(merkez, my, text="M\n3~", justify="center",
                      font=("TkDefaultFont", 11, "bold"))
        c.create_text(merkez, my + 48, text=durum,
                      font=("TkDefaultFont", 9, "bold"),
                      fill="#b00000" if durum.startswith("ARIZA") else "#222")

        # konum cubugu (enversor / sinir anahtarli devreler)
        if m.k_ileri is not None or m.k_geri is not None:
            by = my + 64
            c.create_rectangle(merkez - 80, by, merkez + 80, by + 10,
                               outline="#888", fill="#eee")
            px = merkez - 80 + 160 * (m.konum / 100.0)
            c.create_rectangle(px - 4, by - 2, px + 4, by + 12, fill="#555")
            c.create_text(merkez - 80, by + 20, text="0", font=("TkDefaultFont", 7))
            c.create_text(merkez + 80, by + 20, text="100", font=("TkDefaultFont", 7))
            c.create_text(merkez, by + 20, text=f"konum {m.konum:.0f}",
                          font=("TkDefaultFont", 7), fill="#555")
