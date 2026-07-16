"""Devre kurma/duzenleme penceresi.

Kullanim:
  * Soldaki paletten eleman tipi secin, tuvale tiklayarak yerlestirin.
  * "Seç/Bağla" modunda bir ucun yuvarlagina, sonra baglanacagi ucun
    yuvarlagina (ya da ustteki L / alttaki N rayina) tiklayin.
  * Eleman govdesini surukleyerek tasiyin; sag tikla silin.
  * Kaydet/Aç .kdev.json dosyalariyla calisir; "Simüle Et" devreyi ana
    pencereye yukler.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

from ..model.devre import Devre, FAZ, NOTR
from ..dosya import devre_kaydet, dogrula
from ..motor import denetle
import json

RAY_UST, RAY_ALT = 40, 560
KUTU_G, KUTU_Y = 46, 56

PALET = [
    ("buton", "Buton"),
    ("kontak", "Kontak"),
    ("bobin", "Bobin"),
    ("zaman", "Zaman rölesi"),
    ("lamba", "Lamba"),
    ("sigorta", "Sigorta"),
    ("sinir", "Sınır anahtarı"),
]


class EditorPenceresi(tk.Toplevel):
    def __init__(self, uygulama):
        super().__init__(uygulama)
        self.title("Devre Editörü")
        self.geometry("1000x680")
        self.uygulama = uygulama

        self.elemanlar = []   # eleman dict'leri (JSON bicimi)
        self.cihazlar = []
        self.konumlar = {}    # ad -> (x, y)
        self._dugum_no = 0
        self._sayaclar = {}
        self.mod = tk.StringVar(value="sec")
        self._bekleyen_uc = None   # (ad, uc_adi)
        self._surukleme = None

        self._kur()
        self._ciz()

    # ---------- kurulum ----------
    def _kur(self):
        arac = ttk.Frame(self)
        arac.pack(side="left", fill="y", padx=4, pady=4)
        ttk.Label(arac, text="Palet", font=("TkDefaultFont", 10, "bold")).pack()
        ttk.Radiobutton(arac, text="Seç / Bağla", variable=self.mod,
                        value="sec").pack(anchor="w")
        for tip, etiket in PALET:
            ttk.Radiobutton(arac, text=etiket, variable=self.mod,
                            value=tip).pack(anchor="w")
        ttk.Separator(arac).pack(fill="x", pady=6)
        ttk.Button(arac, text="Motor Ekle", command=self._motor_ekle).pack(fill="x")
        ttk.Button(arac, text="Termik Ekle", command=self._termik_ekle).pack(fill="x")
        ttk.Separator(arac).pack(fill="x", pady=6)
        ttk.Button(arac, text="Denetle", command=self._denetle).pack(fill="x")
        ttk.Button(arac, text="Simüle Et", command=self._simule_et).pack(fill="x")
        ttk.Button(arac, text="Kaydet…", command=self._kaydet).pack(fill="x")
        ttk.Button(arac, text="Aç…", command=self._ac).pack(fill="x")
        ttk.Button(arac, text="Temizle", command=self._temizle).pack(fill="x")

        self.canvas = tk.Canvas(self, background="white")
        self.canvas.pack(side="right", fill="both", expand=True)
        self.canvas.bind("<Button-1>", self._tik)
        self.canvas.bind("<B1-Motion>", self._surukle)
        self.canvas.bind("<ButtonRelease-1>", self._birak)
        self.canvas.bind("<Button-3>", self._sag_tik)

    # ---------- veri yardimcilari ----------
    def _yeni_dugum(self):
        self._dugum_no += 1
        return f"n{self._dugum_no}"

    def _yeni_ad(self, tip):
        onek = {"buton": "S", "kontak": "X", "bobin": "K", "zaman": "ZR",
                "lamba": "H", "sigorta": "F", "sinir": "LS"}.get(tip, "E")
        self._sayaclar[tip] = self._sayaclar.get(tip, 0) + 1
        return f"{onek}{self._sayaclar[tip]}"

    def _bul(self, ad):
        for e in self.elemanlar:
            if e["ad"] == ad:
                return e
        return None

    # ---------- eleman yerlestirme ----------
    def _tik(self, olay):
        tip = self.mod.get()
        if tip != "sec":
            self._yerlestir(tip, olay.x, olay.y)
            return
        # sec modunda: uc mu, ray mi, govde mi? (uc > ray > govde onceligi)
        uc_vurusu = ray_vurusu = govde_vurusu = None
        for oge in self.canvas.find_overlapping(olay.x - 4, olay.y - 4,
                                                olay.x + 4, olay.y + 4):
            for et in self.canvas.gettags(oge):
                if et.startswith("uc:") and uc_vurusu is None:
                    uc_vurusu = et
                elif et.startswith("ray:") and ray_vurusu is None:
                    ray_vurusu = et
                elif et.startswith("govde:") and govde_vurusu is None:
                    govde_vurusu = et
        if uc_vurusu:
            _, ad, uc = uc_vurusu.split(":")
            self._uc_secildi(ad, uc)
        elif ray_vurusu:
            self._ray_secildi(ray_vurusu.split(":")[1])
        elif govde_vurusu:
            self._surukleme = (govde_vurusu.split(":")[1], olay.x, olay.y)

    def _yerlestir(self, tip, x, y):
        ad = simpledialog.askstring("Eleman adı", "Ad:",
                                    initialvalue=self._yeni_ad(tip), parent=self)
        if not ad:
            return
        if self._bul(ad):
            messagebox.showerror("Hata", f"'{ad}' adı kullanımda", parent=self)
            return
        e = {"tip": tip, "ad": ad,
             "uclar": {"1": self._yeni_dugum(), "2": self._yeni_dugum()}}
        try:
            if tip == "buton":
                p = simpledialog.askstring(
                    "Buton", "Kontak (NA/NK[,kalici]):", initialvalue="NA", parent=self) or "NA"
                e["kontak"] = "NK" if "NK" in p.upper() else "NA"
                e["kalici"] = "kalici" in p.lower() or "kalıcı" in p.lower()
            elif tip == "kontak":
                p = simpledialog.askstring(
                    "Kontak", "Sahip,NA/NK (örn: K1,NK):", parent=self) or ""
                parcalar = [s.strip() for s in p.split(",")]
                if not parcalar or not parcalar[0]:
                    messagebox.showerror("Hata", "Kontağın sahibi gerekli", parent=self)
                    return
                e["sahip"] = parcalar[0]
                e["kontak"] = "NK" if len(parcalar) > 1 and "NK" in parcalar[1].upper() else "NA"
            elif tip == "zaman":
                p = simpledialog.askstring(
                    "Zaman rölesi", "süre,duz|ters (örn: 5,duz):",
                    initialvalue="5,duz", parent=self) or "5,duz"
                parcalar = p.split(",")
                e["sure"] = float(parcalar[0])
                e["calisma"] = "ters" if len(parcalar) > 1 and "ters" in parcalar[1] else "duz"
            elif tip == "lamba":
                e["renk"] = simpledialog.askstring(
                    "Lamba", "Renk (yesil/kirmizi/sari/mavi):",
                    initialvalue="yesil", parent=self) or "yesil"
            elif tip == "sinir":
                p = simpledialog.askstring(
                    "Sınır anahtarı", "NA/NK[,grup]:", initialvalue="NA", parent=self) or "NA"
                parcalar = [s.strip() for s in p.split(",")]
                e["kontak"] = "NK" if "NK" in parcalar[0].upper() else "NA"
                if len(parcalar) > 1:
                    e["grup"] = parcalar[1]
        except (ValueError, IndexError) as h:
            messagebox.showerror("Hata", f"Geçersiz parametre: {h}", parent=self)
            return
        self.elemanlar.append(e)
        self.konumlar[ad] = (x, y)
        self.mod.set("sec")
        self._ciz()

    def _motor_ekle(self):
        p = simpledialog.askstring(
            "Motor", "ad[,hat=K1][,ileri=K1][,geri=K2][,yildiz=K2][,ucgen=K3]"
                     "[,fren=K4][,termik=F2]:", initialvalue="M1,hat=K1", parent=self)
        if not p:
            return
        parcalar = [s.strip() for s in p.split(",")]
        c = {"tip": "motor", "ad": parcalar[0]}
        for parca in parcalar[1:]:
            if "=" in parca:
                anahtar, deger = parca.split("=", 1)
                c[anahtar.strip()] = deger.strip()
        self.cihazlar.append(c)
        self._ciz()

    def _termik_ekle(self):
        ad = simpledialog.askstring("Termik", "Ad:", initialvalue="F2", parent=self)
        if ad:
            self.cihazlar.append({"tip": "termik", "ad": ad})
            self._ciz()

    # ---------- baglanti ----------
    def _uc_secildi(self, ad, uc):
        if self._bekleyen_uc is None:
            self._bekleyen_uc = (ad, uc)
        else:
            ad1, uc1 = self._bekleyen_uc
            if (ad1, uc1) != (ad, uc):
                d1 = self._bul(ad1)["uclar"][uc1]
                d2 = self._bul(ad)["uclar"][uc]
                self._dugum_birlestir(d1, d2)
            self._bekleyen_uc = None
        self._ciz()

    def _ray_secildi(self, ray):
        if self._bekleyen_uc is None:
            return
        ad, uc = self._bekleyen_uc
        d = self._bul(ad)["uclar"][uc]
        self._dugum_birlestir(ray, d)
        self._bekleyen_uc = None
        self._ciz()

    def _dugum_birlestir(self, kalan, giden):
        if giden in (FAZ, NOTR):
            kalan, giden = giden, kalan
        if kalan == giden:
            return
        for e in self.elemanlar:
            for uc, dugum in e["uclar"].items():
                if dugum == giden:
                    e["uclar"][uc] = kalan

    # ---------- tasima / silme ----------
    def _surukle(self, olay):
        if self._surukleme:
            ad, sx, sy = self._surukleme
            x, y = self.konumlar[ad]
            self.konumlar[ad] = (x + olay.x - sx, y + olay.y - sy)
            self._surukleme = (ad, olay.x, olay.y)
            self._ciz()

    def _birak(self, _olay):
        self._surukleme = None

    def _sag_tik(self, olay):
        for oge in self.canvas.find_overlapping(olay.x - 3, olay.y - 3,
                                                olay.x + 3, olay.y + 3):
            for et in self.canvas.gettags(oge):
                if et.startswith("govde:"):
                    ad = et.split(":")[1]
                    if messagebox.askyesno("Sil", f"{ad} silinsin mi?", parent=self):
                        self.elemanlar = [e for e in self.elemanlar if e["ad"] != ad]
                        self.konumlar.pop(ad, None)
                        self._ciz()
                    return

    # ---------- cizim ----------
    def _ciz(self):
        c = self.canvas
        c.delete("all")
        genislik = max(c.winfo_width(), 700)
        c.create_line(20, RAY_UST, genislik - 20, RAY_UST, width=3,
                      fill="#d62222", tags="ray:L")
        c.create_text(10, RAY_UST, text="L", font=("TkDefaultFont", 11, "bold"))
        c.create_line(20, RAY_ALT, genislik - 20, RAY_ALT, width=3,
                      fill="#1a63c8", tags="ray:N")
        c.create_text(10, RAY_ALT, text="N", font=("TkDefaultFont", 11, "bold"))

        # teller: ayni dugumu paylasan uclari zincirle
        noktalar = {}  # dugum -> [(x, y)]
        for e in self.elemanlar:
            x, y = self.konumlar[e["ad"]]
            noktalar.setdefault(e["uclar"]["1"], []).append((x, y - KUTU_Y // 2))
            noktalar.setdefault(e["uclar"]["2"], []).append((x, y + KUTU_Y // 2))
        for dugum, pl in noktalar.items():
            if dugum == FAZ:
                pl = pl + [(pl[0][0], RAY_UST)]
            elif dugum == NOTR:
                pl = pl + [(pl[0][0], RAY_ALT)]
            pl = sorted(pl)
            for (x1, y1), (x2, y2) in zip(pl, pl[1:]):
                c.create_line(x1, y1, x2, y2, fill="#777")

        for e in self.elemanlar:
            ad = e["ad"]
            x, y = self.konumlar[ad]
            secili = self._bekleyen_uc and self._bekleyen_uc[0] == ad
            c.create_rectangle(x - KUTU_G // 2, y - KUTU_Y // 2 + 8,
                               x + KUTU_G // 2, y + KUTU_Y // 2 - 8,
                               fill="#f2f6fa", outline="#456",
                               width=2 if secili else 1, tags=f"govde:{ad}")
            ek = e.get("kontak", e.get("renk", e.get("calisma", "")))
            c.create_text(x, y - 4, text=ad, font=("TkDefaultFont", 9, "bold"),
                          tags=f"govde:{ad}")
            c.create_text(x, y + 9, text=f"{e['tip']} {ek}".strip(),
                          font=("TkDefaultFont", 7), fill="#567",
                          tags=f"govde:{ad}")
            for uc, dy in (("1", -KUTU_Y // 2), ("2", KUTU_Y // 2)):
                secili_uc = self._bekleyen_uc == (ad, uc)
                c.create_oval(x - 5, y + dy - 5, x + 5, y + dy + 5,
                              fill="#e33" if secili_uc else "#fff",
                              outline="#333", tags=f"uc:{ad}:{uc}")

        cihaz_metni = "  ".join(f"[{c_['tip']}:{c_['ad']}]" for c_ in self.cihazlar)
        c.create_text(genislik // 2, RAY_ALT + 30,
                      text=cihaz_metni or "(motor/termik eklenmedi)",
                      fill="#666", font=("TkDefaultFont", 9))

    # ---------- devre kurma / kaydetme ----------
    def _veri(self):
        paneller = []
        for e in self.elemanlar:
            if e["tip"] == "buton":
                paneller.append(e["ad"])
        return {
            "ad": "Editör Devresi",
            "aciklama": "Devre editöründe kurulan devre.",
            "elemanlar": [dict(e) for e in self.elemanlar],
            "cihazlar": [dict(c) for c in self.cihazlar],
            "panel": paneller,
            "yerlesim": {"konumlar": {a: list(k) for a, k in self.konumlar.items()}},
        }

    def _devre_yap(self):
        veri = self._veri()
        dogrula(veri)
        return Devre.from_dict(veri)

    def _denetle(self):
        try:
            devre = self._devre_yap()
        except Exception as h:
            messagebox.showerror("Devre kurulamadı", str(h), parent=self)
            return
        bulgular = denetle(devre)
        messagebox.showinfo("Denetim", "\n".join(str(b) for b in bulgular),
                            parent=self)

    def _simule_et(self):
        try:
            devre = self._devre_yap()
        except Exception as h:
            messagebox.showerror("Devre kurulamadı", str(h), parent=self)
            return
        self.uygulama.devre_kur(devre)

    def _kaydet(self):
        yol = filedialog.asksaveasfilename(
            title="Devreyi kaydet", defaultextension=".kdev.json",
            filetypes=[("Kumanda devresi", "*.kdev.json")], parent=self)
        if not yol:
            return
        try:
            devre = self._devre_yap()
            devre.yerlesim = self._veri()["yerlesim"]
            devre_kaydet(devre, yol)
        except Exception as h:
            messagebox.showerror("Kaydedilemedi", str(h), parent=self)

    def _ac(self):
        yol = filedialog.askopenfilename(
            title="Devre aç", filetypes=[("Kumanda devresi", "*.kdev.json"),
                                         ("JSON", "*.json")], parent=self)
        if not yol:
            return
        try:
            with open(yol, encoding="utf-8") as f:
                veri = json.load(f)
            dogrula(veri)
            Devre.from_dict(veri)  # kurulabildigini dogrula
        except Exception as h:
            messagebox.showerror("Açılamadı", str(h), parent=self)
            return
        self.elemanlar = [dict(e) for e in veri.get("elemanlar", [])]
        self.cihazlar = [dict(c) for c in veri.get("cihazlar", [])]
        konumlar = veri.get("yerlesim", {}).get("konumlar", {})
        # konumu olmayan elemanlari izgaraya diz
        self.konumlar = {}
        for i, e in enumerate(self.elemanlar):
            k = konumlar.get(e["ad"])
            self.konumlar[e["ad"]] = tuple(k) if k else \
                (120 + (i % 8) * 100, 120 + (i // 8) * 110)
        # dugum sayacini mevcutlarin ustune tasi
        for e in self.elemanlar:
            for d in e["uclar"].values():
                if d.startswith("n") and d[1:].isdigit():
                    self._dugum_no = max(self._dugum_no, int(d[1:]))
        self._ciz()

    def _temizle(self):
        if messagebox.askyesno("Temizle", "Tüm devre silinsin mi?", parent=self):
            self.elemanlar.clear()
            self.cihazlar.clear()
            self.konumlar.clear()
            self._bekleyen_uc = None
            self._ciz()
