"""Ana uygulama penceresi: senaryo listesi, sema/guc/cizelge sekmeleri,
kumanda paneli, ariza enjeksiyonu, olay gunlugu ve simulasyon kontrolleri."""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..dosya import (devre_yukle, senaryolari_listele, rapor_metni,
                     gecmisi_csv_yaz)
from ..model.elemanlar import Buton, Kontak, SinirAnahtari
from ..motor import Simulator, denetle
from .yerlesim import yerlesim_hesapla
from .canvas_cizim import SemaCizici, GucCizici
from .zaman_cizelgesi import ZamanCizelgesi

DT = 0.05


class Uygulama(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Kumanda Devresi Simülatörü")
        self.geometry("1280x800")

        self.sim = None
        self.yerlesim = None
        self.kosuyor = False
        self.hiz = tk.DoubleVar(value=1.0)
        self._log_sayisi = 0
        self._tik = 0
        self._senaryolar = []
        self._kalici_butonlar = {}

        self._kur()
        self._senaryolari_doldur()
        if self._senaryolar:
            self.liste.selection_set(0)
            self._senaryo_yukle(0)

        # klavye kisayollari (odak metin kutusundayken karismasin)
        self.bind("<space>", self._kisayol(self._baslat_durdur))
        self.bind("<F2>", self._kisayol(self._tek_adim))
        self.bind("<F5>", self._kisayol(self._sifirla))

    def _kisayol(self, islev):
        def sarici(olay):
            if isinstance(self.focus_get(), tk.Text):
                return
            islev()
        return sarici

    # ================= kurulum =================
    def _kur(self):
        ana = ttk.PanedWindow(self, orient="horizontal")
        ana.pack(fill="both", expand=True)

        # --- sol: senaryolar ---
        sol = ttk.Frame(ana, width=260)
        sol.pack_propagate(False)
        ana.add(sol, weight=0)
        ttk.Label(sol, text="Hazır Devreler", font=("TkDefaultFont", 10, "bold")
                  ).pack(anchor="w", padx=6, pady=(6, 2))
        self.liste = tk.Listbox(sol, exportselection=False)
        self.liste.pack(fill="both", expand=True, padx=6)
        self.liste.bind("<<ListboxSelect>>", self._liste_secildi)
        ttk.Button(sol, text="Devre Dosyası Aç…", command=self._dosya_ac
                   ).pack(fill="x", padx=6, pady=2)
        ttk.Button(sol, text="Devre Editörü…", command=self._editor_ac
                   ).pack(fill="x", padx=6, pady=2)
        ttk.Label(sol, text="Açıklama", font=("TkDefaultFont", 10, "bold")
                  ).pack(anchor="w", padx=6, pady=(8, 2))
        self.aciklama = tk.Text(sol, height=11, wrap="word",
                                font=("TkDefaultFont", 9), state="disabled")
        self.aciklama.pack(fill="x", padx=6, pady=(0, 6))

        # --- orta: sekmeler + alt kontrol/gunluk ---
        orta = ttk.Frame(ana)
        ana.add(orta, weight=1)

        self.sekmeler = ttk.Notebook(orta)
        self.sekmeler.pack(fill="both", expand=True)

        def kaydirmali_canvas(ebeveyn):
            cerceve = ttk.Frame(ebeveyn)
            canvas = tk.Canvas(cerceve, background="white")
            vs = ttk.Scrollbar(cerceve, orient="vertical", command=canvas.yview)
            hs = ttk.Scrollbar(cerceve, orient="horizontal", command=canvas.xview)
            canvas.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
            canvas.grid(row=0, column=0, sticky="nsew")
            vs.grid(row=0, column=1, sticky="ns")
            hs.grid(row=1, column=0, sticky="ew")
            cerceve.rowconfigure(0, weight=1)
            cerceve.columnconfigure(0, weight=1)

            def tekerlek(olay, c=canvas):
                if olay.num == 4 or olay.delta > 0:
                    c.yview_scroll(-2, "units")
                else:
                    c.yview_scroll(2, "units")
            canvas.bind("<MouseWheel>", tekerlek)   # Windows/macOS
            canvas.bind("<Button-4>", tekerlek)     # X11
            canvas.bind("<Button-5>", tekerlek)
            return cerceve, canvas

        c1, self.sema_canvas = kaydirmali_canvas(self.sekmeler)
        self.sekmeler.add(c1, text="Kumanda Şeması")
        c2, self.guc_canvas = kaydirmali_canvas(self.sekmeler)
        self.sekmeler.add(c2, text="Güç Devresi")
        c3, self.cizelge_canvas = kaydirmali_canvas(self.sekmeler)
        self.sekmeler.add(c3, text="Zaman Çizelgesi")

        self.sema = SemaCizici(self.sema_canvas)
        self.guc = GucCizici(self.guc_canvas)
        self.cizelge = ZamanCizelgesi(self.cizelge_canvas)

        # kontrol cubugu
        kontrol = ttk.Frame(orta)
        kontrol.pack(fill="x", padx=4, pady=2)
        self.baslat_dugmesi = ttk.Button(kontrol, text="▶ Başlat",
                                         command=self._baslat_durdur)
        self.baslat_dugmesi.pack(side="left", padx=2)
        ttk.Button(kontrol, text="⏭ Tek Adım", command=self._tek_adim
                   ).pack(side="left", padx=2)
        ttk.Button(kontrol, text="⟲ Sıfırla", command=self._sifirla
                   ).pack(side="left", padx=2)
        ttk.Label(kontrol, text="Hız:").pack(side="left", padx=(12, 2))
        ttk.Scale(kontrol, from_=0.25, to=10.0, variable=self.hiz,
                  length=140).pack(side="left")
        self.hiz_etiketi = ttk.Label(kontrol, text="1.0×", width=5)
        self.hiz_etiketi.pack(side="left")
        self.saat = ttk.Label(kontrol, text="t = 0.00 s",
                              font=("TkFixedFont", 10))
        self.saat.pack(side="left", padx=14)
        ttk.Button(kontrol, text="🔍 Denetle", command=self._denetle
                   ).pack(side="right", padx=2)
        ttk.Button(kontrol, text="💾 Rapor Kaydet", command=self._rapor_kaydet
                   ).pack(side="right", padx=2)

        # olay gunlugu
        gunluk_cercevesi = ttk.LabelFrame(orta, text="Olay Günlüğü")
        gunluk_cercevesi.pack(fill="x", padx=4, pady=(0, 4))
        self.gunluk = tk.Text(gunluk_cercevesi, height=8, state="disabled",
                              font=("TkFixedFont", 9))
        gs = ttk.Scrollbar(gunluk_cercevesi, command=self.gunluk.yview)
        self.gunluk.configure(yscrollcommand=gs.set)
        self.gunluk.pack(side="left", fill="both", expand=True)
        gs.pack(side="right", fill="y")
        self.gunluk.tag_configure("bilgi", foreground="#222")
        self.gunluk.tag_configure("uyari", foreground="#b06000")
        self.gunluk.tag_configure("kritik", foreground="#c00000",
                                  font=("TkFixedFont", 9, "bold"))

        # --- sag: kumanda paneli ---
        sag = ttk.Frame(ana, width=250)
        sag.pack_propagate(False)
        ana.add(sag, weight=0)
        self.panel_cercevesi = ttk.LabelFrame(sag, text="Kumanda Paneli")
        self.panel_cercevesi.pack(fill="x", padx=6, pady=6)
        self.durum_cercevesi = ttk.LabelFrame(sag, text="Durum")
        self.durum_cercevesi.pack(fill="x", padx=6, pady=6)
        self.durum_etiketi = ttk.Label(self.durum_cercevesi, text="",
                                       font=("TkFixedFont", 9), justify="left")
        self.durum_etiketi.pack(anchor="w", padx=6, pady=4)
        self.ariza_cercevesi = ttk.LabelFrame(sag, text="Arıza Enjeksiyonu")
        self.ariza_cercevesi.pack(fill="x", padx=6, pady=6)

    # ================= senaryo yukleme =================
    def _senaryolari_doldur(self):
        self._senaryolar = senaryolari_listele()
        self.liste.delete(0, "end")
        for _, ad in self._senaryolar:
            self.liste.insert("end", ad)

    def _liste_secildi(self, olay):
        secim = self.liste.curselection()
        if secim:
            self._senaryo_yukle(secim[0])

    def _senaryo_yukle(self, indis):
        yol, _ = self._senaryolar[indis]
        try:
            devre = devre_yukle(yol)
        except Exception as h:  # bozuk dosya kullaniciya bildirilir
            messagebox.showerror("Devre yüklenemedi", str(h))
            return
        self.devre_kur(devre)

    def devre_kur(self, devre):
        """Verilen devreyi simulasyona al (editor de cagirir)."""
        self.kosuyor = False
        self.title(f"Kumanda Devresi Simülatörü — {devre.ad}" if devre.ad
                   else "Kumanda Devresi Simülatörü")
        self.baslat_dugmesi.configure(text="▶ Başlat")
        self.sim = Simulator(devre, dt=DT)
        self.yerlesim = yerlesim_hesapla(devre)
        self._log_sayisi = 0
        self.gunluk.configure(state="normal")
        self.gunluk.delete("1.0", "end")
        self.gunluk.configure(state="disabled")
        self._aciklama_goster(devre.aciklama)
        self._panel_olustur(devre)
        self._ariza_olustur(devre)
        self._yenile(tam=True)

    def _aciklama_goster(self, metin):
        self.aciklama.configure(state="normal")
        self.aciklama.delete("1.0", "end")
        self.aciklama.insert("1.0", metin or "(açıklama yok)")
        self.aciklama.configure(state="disabled")

    # ================= paneller =================
    def _panel_olustur(self, devre):
        for w in self.panel_cercevesi.winfo_children():
            w.destroy()
        self._kalici_butonlar.clear()

        gruplar = []
        for ad in devre.panel:
            e = devre.elemanlar.get(ad)
            if e is None:
                continue
            grup = getattr(e, "grup", ad)
            if grup not in gruplar:
                gruplar.append(grup)
        # panelde belirtilmemis, elle kumandali sinir anahtarlarini da ekle
        for e in devre.elemanlar.values():
            if isinstance(e, SinirAnahtari) and e.motor is None \
                    and e.grup not in gruplar:
                gruplar.append(e.grup)

        for grup in gruplar:
            uyeler = devre.grup_elemanlari(grup)
            if not uyeler:
                continue
            e = uyeler[0]
            if isinstance(e, SinirAnahtari):
                dugme = tk.Button(self.panel_cercevesi, text=f"{grup} (sınır)",
                                  command=lambda g=grup: self._sinir(g))
                dugme.pack(fill="x", padx=6, pady=3)
                continue
            nk = any(isinstance(u, Buton) and u.kontak == "NK" and u.grup == grup
                     and u.ad in devre.panel for u in uyeler)
            renk = "#e05050" if nk else "#3fae49"
            dugme = tk.Button(self.panel_cercevesi, text=grup,
                              background=renk, activebackground=renk,
                              foreground="white",
                              font=("TkDefaultFont", 10, "bold"))
            if e.kalici:
                dugme.configure(text=f"{grup} (kalıcı)",
                                command=lambda g=grup: self._kalici_bas(g))
                self._kalici_butonlar[grup] = dugme
            else:
                dugme.bind("<ButtonPress-1>", lambda _o, g=grup: self._bas(g))
                dugme.bind("<ButtonRelease-1>", lambda _o, g=grup: self._birak(g))
            dugme.pack(fill="x", padx=6, pady=3)

    def _ariza_olustur(self, devre):
        for w in self.ariza_cercevesi.winfo_children():
            w.destroy()
        for t in devre.termikler():
            satir = ttk.Frame(self.ariza_cercevesi)
            satir.pack(fill="x", padx=4, pady=2)
            ttk.Label(satir, text=t.ad, width=5).pack(side="left")
            ttk.Button(satir, text="Attır", width=6,
                       command=lambda a=t.ad: self._sim_islem(
                           lambda: self.sim.termik_attir(a))).pack(side="left")
            ttk.Button(satir, text="Kur", width=6,
                       command=lambda a=t.ad: self._sim_islem(
                           lambda: self.sim.termik_kur(a))).pack(side="left")
        for m in devre.motorlar():
            satir = ttk.Frame(self.ariza_cercevesi)
            satir.pack(fill="x", padx=4, pady=2)
            ttk.Label(satir, text=m.ad, width=5).pack(side="left")
            ttk.Button(satir, text="Aşırı yük", width=9,
                       command=lambda a=m.ad: self._sim_islem(
                           lambda: self.sim.asiri_yuk(a))).pack(side="left")
            ttk.Button(satir, text="Normal", width=7,
                       command=lambda a=m.ad: self._sim_islem(
                           lambda: self.sim.asiri_yuk(a, False))).pack(side="left")
        satir = ttk.Frame(self.ariza_cercevesi)
        satir.pack(fill="x", padx=4, pady=2)
        ttk.Button(satir, text="Faz kes", width=8,
                   command=lambda: self._sim_islem(self.sim.faz_kes)
                   ).pack(side="left")
        ttk.Button(satir, text="Faz ver", width=8,
                   command=lambda: self._sim_islem(self.sim.faz_ver)
                   ).pack(side="left")
        kontaklar = [e.ad for e in devre.elemanlar.values() if isinstance(e, Kontak)]
        if kontaklar:
            satir = ttk.Frame(self.ariza_cercevesi)
            satir.pack(fill="x", padx=4, pady=2)
            self.kontak_secimi = tk.StringVar(value=kontaklar[0])
            ttk.Combobox(satir, values=kontaklar, textvariable=self.kontak_secimi,
                         width=8, state="readonly").pack(side="left")
            ttk.Button(satir, text="Yapıştır", width=8,
                       command=lambda: self._sim_islem(
                           lambda: self.sim.kontak_yapistir(self.kontak_secimi.get()))
                       ).pack(side="left")
            ttk.Button(satir, text="Düzelt", width=7,
                       command=lambda: self._sim_islem(
                           lambda: self.sim.kontak_yapistir(self.kontak_secimi.get(), False))
                       ).pack(side="left")

    # ================= kullanici eylemleri =================
    def _sim_islem(self, islev):
        if self.sim is None:
            return
        islev()
        self._yenile(tam=True)

    def _bas(self, grup):
        self._sim_islem(lambda: self.sim.bas(grup_ilk_buton(self.sim.devre, grup)))

    def _birak(self, grup):
        self._sim_islem(lambda: self.sim.birak(grup_ilk_buton(self.sim.devre, grup)))

    def _kalici_bas(self, grup):
        self._bas(grup)

    def _sinir(self, grup):
        self._sim_islem(lambda: self.sim.sinir_degistir(grup))

    def _baslat_durdur(self):
        if self.sim is None:
            return
        self.kosuyor = not self.kosuyor
        self.baslat_dugmesi.configure(
            text="⏸ Duraklat" if self.kosuyor else "▶ Başlat")
        if self.kosuyor:
            self._dongu()

    def _tek_adim(self):
        if self.sim is not None:
            self.sim.adim()
            self._yenile()

    def _sifirla(self):
        if self.sim is not None:
            self.kosuyor = False
            self.baslat_dugmesi.configure(text="▶ Başlat")
            self.sim.sifirla()
            self._log_sayisi = 0
            self.gunluk.configure(state="normal")
            self.gunluk.delete("1.0", "end")
            self.gunluk.configure(state="disabled")
            self._yenile(tam=True)

    def _dongu(self):
        if not self.kosuyor or self.sim is None:
            return
        onceki_kritik = self.sim.kritik
        self.sim.adim()
        self._yenile()
        if self.sim.kritik and self.sim.kritik != onceki_kritik:
            self.kosuyor = False  # kritik arizada duraklat
            self.baslat_dugmesi.configure(text="▶ Başlat")
            messagebox.showwarning("Kritik arıza", self.sim.kritik)
            return
        gecikme = max(10, int(self.sim.dt * 1000 / max(self.hiz.get(), 0.01)))
        self.after(gecikme, self._dongu)

    # ================= gorunum guncelleme =================
    def _yenile(self, tam=False):
        if self.sim is None:
            return
        self._tik += 1
        self.hiz_etiketi.configure(text=f"{self.hiz.get():.2g}×")
        self.saat.configure(text=f"t = {self.sim.t:6.2f} s")

        aktif = self.sekmeler.index(self.sekmeler.select()) \
            if self.sekmeler.select() else 0
        if tam or aktif == 0:
            self.sema.ciz(self.sim.devre, self.yerlesim,
                          self.sim.son_cozum, self.sim.faz_var)
        if tam or aktif == 1:
            self.guc.ciz(self.sim.devre, self.sim.faz_var)
        if tam or (aktif == 2 and self._tik % 3 == 0):
            self.cizelge.ciz(self.sim)

        self.durum_etiketi.configure(text=self.sim.durum_ozeti())

        # kalici butonlarin gorunumu
        for grup, dugme in self._kalici_butonlar.items():
            uyeler = self.sim.devre.grup_elemanlari(grup)
            basili = any(getattr(u, "basili", False) for u in uyeler)
            dugme.configure(relief="sunken" if basili else "raised")

        # gunluk
        yeniler = self.sim.olaylar[self._log_sayisi:]
        if yeniler:
            self.gunluk.configure(state="normal")
            for olay in yeniler:
                self.gunluk.insert("end", str(olay) + "\n", olay.seviye)
            self.gunluk.see("end")
            self.gunluk.configure(state="disabled")
            self._log_sayisi = len(self.sim.olaylar)

    # ================= arac islevleri =================
    def _denetle(self):
        if self.sim is None:
            return
        bulgular = denetle(self.sim.devre)
        metin = "\n".join(str(b) for b in bulgular)
        messagebox.showinfo("Devre Denetimi", metin)

    def _rapor_kaydet(self):
        if self.sim is None:
            return
        yol = filedialog.asksaveasfilename(
            title="Rapor kaydet", defaultextension=".txt",
            filetypes=[("Metin", "*.txt")])
        if not yol:
            return
        with open(yol, "w", encoding="utf-8") as f:
            f.write(rapor_metni(self.sim))
        gecmisi_csv_yaz(self.sim, yol.rsplit(".", 1)[0] + ".csv")
        messagebox.showinfo("Rapor", f"Rapor ve CSV kaydedildi:\n{yol}")

    def _dosya_ac(self):
        yol = filedialog.askopenfilename(
            title="Devre dosyası aç",
            filetypes=[("Kumanda devresi", "*.kdev.json"), ("JSON", "*.json")])
        if not yol:
            return
        try:
            self.devre_kur(devre_yukle(yol))
        except Exception as h:
            messagebox.showerror("Devre yüklenemedi", str(h))

    def _editor_ac(self):
        from .editor import EditorPenceresi
        EditorPenceresi(self)


def grup_ilk_buton(devre, grup):
    """Gruptaki ilk butonun adini dondurur (sim.bas/birak icin)."""
    for e in devre.grup_elemanlari(grup):
        if isinstance(e, Buton):
            return e.ad
    raise ValueError(f"'{grup}' grubunda buton yok")


def calistir():
    Uygulama().mainloop()
