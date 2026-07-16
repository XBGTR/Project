"""Sinyal-zaman diyagrami (timing diagram) cizimi."""

import tkinter as tk

from ..model.elemanlar import Buton, SinirAnahtari, Bobin, Lamba
from ..model.zaman_rolesi import ZamanRolesi
from ..model.motor import Motor

SATIR = 30
SOL = 120


def _sirali_adlar(devre):
    """Cizelgede gosterilecek elemanlar, mantikli sirayla."""
    gruplar = ([], [], [], [], [], [])
    for e in devre.graf_elemanlari():
        if isinstance(e, Buton):
            gruplar[0].append(e.ad)
        elif isinstance(e, SinirAnahtari):
            gruplar[1].append(e.ad)
        elif isinstance(e, ZamanRolesi):
            gruplar[3].append(e.ad)
        elif isinstance(e, Bobin):
            gruplar[2].append(e.ad)
        elif isinstance(e, Lamba):
            gruplar[4].append(e.ad)
    for c in devre.cihazlar.values():
        if isinstance(c, Motor):
            gruplar[5].append(c.ad)
    return [ad for grup in gruplar for ad in grup]


class ZamanCizelgesi:
    def __init__(self, canvas: tk.Canvas, pencere=30.0):
        self.canvas = canvas
        self.pencere = pencere

    def ciz(self, sim):
        c = self.canvas
        c.update_idletasks()
        c.delete("all")
        adlar = _sirali_adlar(sim.devre)
        if not adlar:
            return
        genislik = max(c.winfo_width(), 400)
        x1 = genislik - 20

        t2 = max(sim.t, 1.0)
        t1 = max(0.0, t2 - self.pencere)

        def tx(t):
            return SOL + (x1 - SOL) * (t - t1) / (t2 - t1)

        # zaman eksenleri
        alt = 16 + len(adlar) * SATIR + 8
        adim = 5 if (t2 - t1) > 12 else 1
        t = (int(t1 // adim)) * adim
        while t <= t2:
            if t >= t1:
                c.create_line(tx(t), 12, tx(t), alt, fill="#e4e4e4")
                c.create_text(tx(t), alt + 8, text=f"{t:g}s",
                              font=("TkDefaultFont", 7), fill="#777")
            t += adim

        for i, ad in enumerate(adlar):
            taban = 16 + i * SATIR
            y_dusuk, y_yuksek = taban + 20, taban + 6
            c.create_text(SOL - 8, (y_dusuk + y_yuksek) / 2, text=ad, anchor="e",
                          font=("TkDefaultFont", 9))
            c.create_line(SOL, y_dusuk, x1, y_dusuk, fill="#eee")

            seri = sim.gecmis.get(ad, [])
            # pencereden onceki son deger
            deger = 0
            noktalar = []
            for zt, zd in seri:
                if zt <= t1:
                    deger = zd
                else:
                    noktalar.append((zt, zd))
            ciz_y = y_dusuk if deger == 0 else y_yuksek
            son_x = SOL
            renk = "#1a63c8"
            for zt, zd in noktalar:
                x = tx(zt)
                c.create_line(son_x, ciz_y, x, ciz_y, fill=renk, width=2)
                yeni_y = y_dusuk if zd == 0 else y_yuksek
                if yeni_y != ciz_y:
                    c.create_line(x, ciz_y, x, yeni_y, fill=renk, width=2)
                ciz_y = yeni_y
                son_x = x
            c.create_line(son_x, ciz_y, tx(t2), ciz_y, fill=renk, width=2)

        c.configure(scrollregion=(0, 0, genislik, alt + 24))
