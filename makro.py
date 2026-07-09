#!/usr/bin/env python3
"""
Klavye & Fare Makro Kaydedici
=============================

Basılan klavye ve fare tuşlarını ekranda sembolik olarak gösterir
(mini klavye ve fare çizimi üzerinde anlık yanar), tuş basımlarını
kaydeder ve istediğin sayıda ya da SINIRSIZ olarak tekrar oynatır.

Kullanım:
  1. Betiği çalıştır:  python makro.py
  2. F6  -> kaydı başlat / durdur
  3. F7  -> kaydı oynat / durdur (sınırsız tekrar için ♾ kutusu işaretli olsun)
  4. F8  -> programdan tamamen çık

Kısayollar (F6/F7/F8) bütün sistemde geçerlidir; başka bir pencerede
(örneğin oyunda) çalışırken de kayıt alıp oynatabilirsin.

Gereksinim: pynput (yoksa ilk çalıştırmada kendisi kurar) + tkinter
"""

import json
import queue
import sys
import threading
import time

try:
    from pynput import keyboard, mouse
except ImportError:
    print("Gerekli 'pynput' kütüphanesi bulunamadı, kuruluyor...")
    import importlib
    import subprocess
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pynput"])
        importlib.invalidate_caches()
        from pynput import keyboard, mouse
    except Exception:
        print()
        print("Otomatik kurulum başarısız oldu.")
        print("Elle kurmak için komut satırında şunu çalıştır:")
        print("    pip install pynput")
        input("Kapatmak için Enter'a bas...")
        sys.exit(1)
    print("Kurulum tamamlandı.\n")

try:
    import tkinter as tk
    from tkinter import filedialog
except ImportError:
    print("Tkinter bulunamadı!")
    print("  Windows/macOS: Python'u python.org kurulumuyla yükle (tcl/tk seçili olmalı).")
    print("  Debian/Ubuntu: sudo apt install python3-tk")
    input("Kapatmak için Enter'a bas...")
    sys.exit(1)

# ---------------------------------------------------------------- kısayollar
KAYIT_TUSU = keyboard.Key.f6   # kaydı başlat / durdur
OYNAT_TUSU = keyboard.Key.f7   # oynat / durdur
CIKIS_TUSU = keyboard.Key.f8   # programdan çık
KISAYOL_KOMUT = {KAYIT_TUSU: "kayit", OYNAT_TUSU: "oynat", CIKIS_TUSU: "cikis"}
KISAYOLLAR = set(KISAYOL_KOMUT)

# ------------------------------------------------------------------- renkler
ARKA = "#1e1e2e"
PANEL = "#181825"
TUS_RENK = "#313244"
TUS_KENAR = "#45475a"
YAZI = "#cdd6f4"
SOLUK = "#9399b2"
VURGU = "#89b4fa"
VURGU_YAZI = "#11111b"
KIRMIZI = "#f38ba8"
YESIL = "#a6e3a1"
SARI = "#f9e2af"

# ----------------------------------------------------------------- semboller
OZEL_TUS_SEMBOL = {
    "space": "␣ Boşluk", "enter": "⏎ Enter", "backspace": "⌫ Geri Sil",
    "tab": "⇥ Tab", "esc": "⎋ Esc", "caps_lock": "⇪ Büyük Harf",
    "shift": "⇧ Shift", "shift_l": "⇧ Shift", "shift_r": "⇧ Shift (sağ)",
    "ctrl": "⌃ Ctrl", "ctrl_l": "⌃ Ctrl", "ctrl_r": "⌃ Ctrl (sağ)",
    "alt": "⎇ Alt", "alt_l": "⎇ Alt", "alt_r": "⎇ AltGr", "alt_gr": "⎇ AltGr",
    "cmd": "⊞ Win", "cmd_l": "⊞ Win", "cmd_r": "⊞ Win (sağ)",
    "up": "↑ Yukarı", "down": "↓ Aşağı", "left": "← Sol", "right": "→ Sağ",
    "delete": "⌦ Sil", "insert": "Insert", "home": "⇱ Home", "end": "⇲ End",
    "page_up": "⇞ PgUp", "page_down": "⇟ PgDn",
    "print_screen": "PrtSc", "scroll_lock": "ScrLk", "pause": "Pause",
    "num_lock": "NumLk", "menu": "☰ Menü",
}
for _i in range(1, 21):
    OZEL_TUS_SEMBOL.setdefault(f"f{_i}", f"F{_i}")

FARE_SEMBOL = {"left": "🖱 Sol Tık", "right": "🖱 Sağ Tık", "middle": "🖱 Orta Tık"}

# Shift ile çıkan karakteri klavye çizimindeki asıl tuşuna eşle
SHIFTLI_KARSILIK = {
    "!": "1", "@": "2", "#": "3", "$": "4", "%": "5", "^": "6", "&": "7",
    "*": "8", "(": "9", ")": "0", "_": "-", "+": "=", "{": "[", "}": "]",
    "|": "\\", ":": ";", '"': "'", "<": ",", ">": ".", "?": "/", "~": "`",
}

# pynput özel tuş adı -> çizimdeki tuş kimliği
PYNPUT_KIMLIK = {
    "esc": "esc", "space": "space", "enter": "enter", "backspace": "backspace",
    "tab": "tab", "caps_lock": "caps", "menu": "menu",
    "shift": "lshift", "shift_l": "lshift", "shift_r": "rshift",
    "ctrl": "lctrl", "ctrl_l": "lctrl", "ctrl_r": "rctrl",
    "alt": "lalt", "alt_l": "lalt", "alt_r": "ralt", "alt_gr": "ralt",
    "cmd": "win", "cmd_l": "win", "cmd_r": "win",
    "up": "up", "down": "down", "left": "left", "right": "right",
}
for _i in range(1, 13):
    PYNPUT_KIMLIK[f"f{_i}"] = f"f{_i}"

# ------------------------------------------------------- klavye çizim düzeni
# (etiket, kimlik, genişlik) — kimlik None ise sadece boşluk bırakılır
SATIRLAR = [
    [("Esc", "esc", 1), ("", None, 1),
     ("F1", "f1", 1), ("F2", "f2", 1), ("F3", "f3", 1), ("F4", "f4", 1), ("", None, 0.5),
     ("F5", "f5", 1), ("F6", "f6", 1), ("F7", "f7", 1), ("F8", "f8", 1), ("", None, 0.5),
     ("F9", "f9", 1), ("F10", "f10", 1), ("F11", "f11", 1), ("F12", "f12", 1)],
    [("`", "`", 1), ("1", "1", 1), ("2", "2", 1), ("3", "3", 1), ("4", "4", 1),
     ("5", "5", 1), ("6", "6", 1), ("7", "7", 1), ("8", "8", 1), ("9", "9", 1),
     ("0", "0", 1), ("-", "-", 1), ("=", "=", 1), ("⌫", "backspace", 2)],
    [("⇥", "tab", 1.5), ("Q", "q", 1), ("W", "w", 1), ("E", "e", 1), ("R", "r", 1),
     ("T", "t", 1), ("Y", "y", 1), ("U", "u", 1), ("I", "i", 1), ("O", "o", 1),
     ("P", "p", 1), ("[", "[", 1), ("]", "]", 1), ("\\", "\\", 1.5)],
    [("⇪", "caps", 1.75), ("A", "a", 1), ("S", "s", 1), ("D", "d", 1), ("F", "f", 1),
     ("G", "g", 1), ("H", "h", 1), ("J", "j", 1), ("K", "k", 1), ("L", "l", 1),
     (";", ";", 1), ("'", "'", 1), ("⏎", "enter", 2.25)],
    [("⇧", "lshift", 2.25), ("Z", "z", 1), ("X", "x", 1), ("C", "c", 1), ("V", "v", 1),
     ("B", "b", 1), ("N", "n", 1), ("M", "m", 1), (",", ",", 1), (".", ".", 1),
     ("/", "/", 1), ("⇧", "rshift", 2.75)],
    [("Ctrl", "lctrl", 1.25), ("⊞", "win", 1.25), ("Alt", "lalt", 1.25),
     ("Boşluk", "space", 7.5), ("Alt", "ralt", 1.25), ("☰", "menu", 1.25),
     ("Ctrl", "rctrl", 1.25)],
]

GECERLI_KIMLIKLER = {k for satir in SATIRLAR for _, k, _ in satir if k}
GECERLI_KIMLIKLER |= {"up", "down", "left", "right"}

BIRIM = 44     # tuş aralığı (piksel)
TUS_BOY = 38   # tuş yüksekliği
KENAR = 12     # tuval kenar boşluğu


# --------------------------------------------------------- yardımcı işlevler
def tus_yaz(tus):
    """pynput tuşunu kaydedilebilir metne çevir (JSON'a yazılabilir)."""
    if isinstance(tus, keyboard.Key):
        return "ozel:" + tus.name
    char = getattr(tus, "char", None)
    if char is not None:
        return "harf:" + char
    vk = getattr(tus, "vk", None)
    if vk is not None:
        return "vk:" + str(vk)
    return None


def tus_oku(metin):
    """tus_yaz() çıktısını pynput'un basabileceği tuşa geri çevir."""
    tur, _, deger = metin.partition(":")
    if tur == "ozel":
        return keyboard.Key[deger]
    if tur == "harf":
        return deger
    if tur == "vk":
        return keyboard.KeyCode.from_vk(int(deger))
    raise ValueError(metin)


def _ctrl_duzelt(char):
    """Ctrl basılıyken gelen kontrol karakterini (\\x01...) harfe çevir."""
    kod = ord(char)
    if 1 <= kod <= 26:
        return chr(kod + 96)
    return char


def tus_sembolu(tus):
    """Tuşun ekranda gösterilecek sembolik adı (⇧ Shift, ⏎ Enter, A ...)."""
    if isinstance(tus, keyboard.Key):
        return OZEL_TUS_SEMBOL.get(tus.name, tus.name.replace("_", " ").title())
    char = getattr(tus, "char", None)
    if char:
        return _ctrl_duzelt(char).upper()
    vk = getattr(tus, "vk", None)
    return f"Tuş #{vk}" if vk is not None else "?"


def tus_kimligi(tus):
    """Tuşun mini klavye çizimindeki karşılığı (yoksa None)."""
    if isinstance(tus, keyboard.Key):
        return PYNPUT_KIMLIK.get(tus.name)
    char = getattr(tus, "char", None)
    if not char:
        return None
    char = _ctrl_duzelt(char).lower()
    char = SHIFTLI_KARSILIK.get(char, char)
    return char if char in GECERLI_KIMLIKLER else None


# ------------------------------------------------------------- ana uygulama
class MakroUygulamasi:
    def __init__(self, root):
        self.root = root
        root.title("Makro Kaydedici — Klavye & Fare")
        root.configure(bg=ARKA)
        root.protocol("WM_DELETE_WINDOW", self.kapat)

        self.kuyruk = queue.Queue()   # dinleyici iş parçacıklarından arayüze
        self.kilit = threading.Lock()

        self.olaylar = []             # [süre, tür, ...] kayıtlı makro olayları
        self.kayit_suresi = 0.0
        self.kayitta = False
        self.oynatiliyor = False
        self.durdur_istegi = threading.Event()
        self._t0 = 0.0
        self._son_hareket = 0.0       # fare hareketi kayıt kısıtlaması
        self._son_konum_ui = 0.0      # fare konumu ekran güncelleme kısıtlaması

        self.basili_semboller = {}    # o an basılı tuşlar (seri -> sembol)
        self._teker_sonra = None
        self._kisayol_zamani = {}     # kısayol tuşu -> son tetiklenme zamanı

        self.klavye_ctrl = keyboard.Controller()
        self.fare_ctrl = mouse.Controller()

        self._arayuz_kur()

        # tk değişkenini dinleyici iş parçacığının okuyabileceği bayrağa yansıt
        self._fare_kaydi = True
        self.fare_kaydi_var.trace_add(
            "write", lambda *a: setattr(self, "_fare_kaydi", self.fare_kaydi_var.get()))

        self.klavye_dinleyici = keyboard.Listener(
            on_press=self._tus_basildi, on_release=self._tus_birakildi)
        self.fare_dinleyici = mouse.Listener(
            on_click=self._fare_tik, on_move=self._fare_hareket,
            on_scroll=self._fare_tekerlek)
        self.klavye_dinleyici.start()
        self.fare_dinleyici.start()

        self.root.after(25, self._kuyrugu_isle)

    # ------------------------------------------------------------- arayüz
    def _arayuz_kur(self):
        ust = tk.Frame(self.root, bg=ARKA)
        ust.pack(fill="x", padx=12, pady=(10, 0))
        self.durum_etiketi = tk.Label(ust, text="Hazır — kayıt için F6",
                                      bg=ARKA, fg=SOLUK, font=("Segoe UI", 11))
        self.durum_etiketi.pack(side="left")
        self.tekrar_etiketi = tk.Label(ust, text="", bg=ARKA, fg=SOLUK,
                                       font=("Segoe UI", 11))
        self.tekrar_etiketi.pack(side="right")
        self.konum_etiketi = tk.Label(ust, text="", bg=ARKA, fg=SOLUK,
                                      font=("Segoe UI", 11))
        self.konum_etiketi.pack(side="right", padx=(0, 16))

        self.son_olay_etiketi = tk.Label(self.root, text="—", bg=ARKA, fg=VURGU,
                                         font=("Segoe UI", 22, "bold"))
        self.son_olay_etiketi.pack(pady=(2, 0))
        self.basili_etiketi = tk.Label(self.root, text="Basılı tuş yok",
                                       bg=ARKA, fg=SOLUK, font=("Segoe UI", 10))
        self.basili_etiketi.pack()

        genislik = KENAR * 2 + int(15 * BIRIM) + 20 + 3 * BIRIM
        yukseklik = KENAR * 2 + 6 * BIRIM + 8
        self.tuval = tk.Canvas(self.root, width=genislik, height=yukseklik,
                               bg=PANEL, highlightthickness=0)
        self.tuval.pack(padx=12, pady=6)
        self.tus_ogeleri = {}
        self.fare_ogeleri = {}
        self._klavye_ciz()
        self._fare_ciz()

        alt = tk.Frame(self.root, bg=ARKA)
        alt.pack(fill="x", padx=12, pady=(0, 4))

        def dugme(metin, komut):
            return tk.Button(alt, text=metin, command=komut, bg=TUS_RENK, fg=YAZI,
                             activebackground=TUS_KENAR, activeforeground=YAZI,
                             relief="flat", padx=10, pady=3)

        self.kayit_dugmesi = dugme("⏺ Kayıt (F6)", self.kayit_toggle)
        self.kayit_dugmesi.pack(side="left", padx=(0, 6))
        self.oynat_dugmesi = dugme("▶ Oynat (F7)", self.oynat_toggle)
        self.oynat_dugmesi.pack(side="left")

        tk.Label(alt, text="Tekrar:", bg=ARKA, fg=YAZI,
                 font=("Segoe UI", 10)).pack(side="left", padx=(16, 4))
        self.tekrar_sayisi = tk.Spinbox(alt, from_=1, to=999999, width=6,
                                        bg=TUS_RENK, fg=YAZI, relief="flat",
                                        buttonbackground=TUS_KENAR,
                                        disabledbackground=PANEL,
                                        insertbackground=YAZI)
        self.tekrar_sayisi.pack(side="left")

        def kutu(metin, degisken, komut=None):
            return tk.Checkbutton(alt, text=metin, variable=degisken, command=komut,
                                  bg=ARKA, fg=YAZI, selectcolor=PANEL,
                                  activebackground=ARKA, activeforeground=YAZI)

        self.sinirsiz_var = tk.BooleanVar(value=True)
        kutu("♾ Sınırsız", self.sinirsiz_var, self._sinirsiz_degisti).pack(
            side="left", padx=(6, 0))
        self.fare_kaydi_var = tk.BooleanVar(value=True)
        kutu("Fare hareketini kaydet", self.fare_kaydi_var).pack(
            side="left", padx=(10, 0))
        self._sinirsiz_degisti()

        dugme("💾 Kaydet", self.dosyaya_kaydet).pack(side="right")
        dugme("📂 Aç", self.dosyadan_yukle).pack(side="right", padx=(0, 6))

        tk.Label(self.root,
                 text="F6 kayıt • F7 oynat • F8 çıkış — kısayollar her pencerede çalışır",
                 bg=ARKA, fg=SOLUK, font=("Segoe UI", 9)).pack()

        self.gunluk = tk.Listbox(self.root, bg=PANEL, fg=YAZI, height=7,
                                 relief="flat", selectbackground=TUS_KENAR,
                                 font=("Consolas", 9), highlightthickness=0)
        self.gunluk.pack(fill="both", expand=True, padx=12, pady=(2, 10))

    def _tus_karesi(self, x, y, gen_birim, etiket, kimlik):
        x2 = x + gen_birim * BIRIM - 6
        kenar = SARI if kimlik in ("f6", "f7", "f8") else TUS_KENAR
        kare = self.tuval.create_rectangle(x, y, x2, y + TUS_BOY,
                                           fill=TUS_RENK, outline=kenar)
        boyut = 10 if len(etiket) <= 2 else 8
        metin = self.tuval.create_text((x + x2) / 2, y + TUS_BOY / 2, text=etiket,
                                       fill=YAZI, font=("Segoe UI", boyut))
        if kimlik:
            self.tus_ogeleri[kimlik] = (kare, metin)

    def _klavye_ciz(self):
        y = KENAR
        for i, satir in enumerate(SATIRLAR):
            x = KENAR
            for etiket, kimlik, gen in satir:
                if kimlik is not None:
                    self._tus_karesi(x, y, gen, etiket, kimlik)
                x += gen * BIRIM
            y += BIRIM + (8 if i == 0 else 0)

        # ok tuşları kümesi (sağ alt)
        ok_x = KENAR + 15 * BIRIM + 20
        y4 = KENAR + BIRIM + 8 + 3 * BIRIM
        y5 = y4 + BIRIM
        for etiket, kimlik, x, y in [("↑", "up", ok_x + BIRIM, y4),
                                     ("←", "left", ok_x, y5),
                                     ("↓", "down", ok_x + BIRIM, y5),
                                     ("→", "right", ok_x + 2 * BIRIM, y5)]:
            self._tus_karesi(x, y, 1, etiket, kimlik)

    def _fare_ciz(self):
        mx = KENAR + 15 * BIRIM + 20 + (3 * BIRIM - 88) // 2
        my = KENAR
        t = self.tuval
        t.create_oval(mx, my, mx + 88, my + 150, fill=TUS_RENK, outline=TUS_KENAR)
        sol = t.create_arc(mx, my, mx + 88, my + 150, start=90, extent=90,
                           style=tk.PIESLICE, fill=TUS_RENK, outline=TUS_KENAR)
        sag = t.create_arc(mx, my, mx + 88, my + 150, start=0, extent=90,
                           style=tk.PIESLICE, fill=TUS_RENK, outline=TUS_KENAR)
        teker = t.create_rectangle(mx + 39, my + 22, mx + 49, my + 52,
                                   fill=TUS_KENAR, outline=TUS_KENAR)
        t.create_text(mx + 44, my + 108, text="FARE", fill=SOLUK,
                      font=("Segoe UI", 8))
        self.fare_ogeleri = {"left": sol, "right": sag, "middle": teker}

    # ------------------------------------------ dinleyiciler (ayrı iş parçacığı)
    def _tus_basildi(self, tus):
        if tus in KISAYOLLAR:
            # tuş basılı tutulunca gelen otomatik tekrarlar art arda
            # aç/kapa yapmasın diye kısa bir bekleme uygulanır
            simdi = time.time()
            if simdi - self._kisayol_zamani.get(tus, 0.0) >= 0.3:
                self._kisayol_zamani[tus] = simdi
                self.kuyruk.put(("komut", KISAYOL_KOMUT[tus]))
            return
        self._klavye_kaydet(tus, True)
        self.kuyruk.put(("klavye", tus_yaz(tus) or "?",
                         tus_sembolu(tus), tus_kimligi(tus), True))

    def _tus_birakildi(self, tus):
        if tus in KISAYOLLAR:
            return
        self._klavye_kaydet(tus, False)
        self.kuyruk.put(("klavye", tus_yaz(tus) or "?",
                         tus_sembolu(tus), tus_kimligi(tus), False))

    def _klavye_kaydet(self, tus, basildi):
        if not self.kayitta:
            return
        metin = tus_yaz(tus)
        if metin is None:
            return
        with self.kilit:
            self.olaylar.append(
                [time.time() - self._t0, "kp" if basildi else "kr", metin])

    def _fare_tik(self, x, y, dugme, basildi):
        if self.kayitta:
            with self.kilit:
                self.olaylar.append([time.time() - self._t0,
                                     "mp" if basildi else "mr",
                                     dugme.name, int(x), int(y)])
        self.kuyruk.put(("fare", dugme.name, int(x), int(y), basildi))

    def _fare_hareket(self, x, y):
        simdi = time.time()
        if self.kayitta and self._fare_kaydi and simdi - self._son_hareket >= 0.01:
            self._son_hareket = simdi
            with self.kilit:
                self.olaylar.append([simdi - self._t0, "mm", int(x), int(y)])
        if simdi - self._son_konum_ui >= 0.05:
            self._son_konum_ui = simdi
            self.kuyruk.put(("konum", int(x), int(y)))

    def _fare_tekerlek(self, x, y, dx, dy):
        if self.kayitta:
            with self.kilit:
                self.olaylar.append([time.time() - self._t0, "ms", dx, dy])
        self.kuyruk.put(("tekerlek", dy))

    # -------------------------------------------- kuyruk -> arayüz güncelleme
    def _kuyrugu_isle(self):
        try:
            while True:
                self._mesaj_isle(self.kuyruk.get_nowait())
        except queue.Empty:
            pass
        self.root.after(25, self._kuyrugu_isle)

    def _mesaj_isle(self, m):
        tur = m[0]
        if tur == "komut":
            {"kayit": self.kayit_toggle, "oynat": self.oynat_toggle,
             "cikis": self.kapat}[m[1]]()
        elif tur == "klavye":
            _, seri, sembol, kimlik, basildi = m
            if basildi and seri in self.basili_semboller:
                return  # tuş basılı tutulunca gelen otomatik tekrarları gösterme
            if basildi:
                self.basili_semboller[seri] = sembol
            else:
                self.basili_semboller.pop(seri, None)
            self._vurgula(kimlik, basildi)
            self._son_goster(f"{sembol} {'▼' if basildi else '▲'}")
            self._gunluk_ekle(f"⌨  {sembol:<16} {'▼ basıldı' if basildi else '▲ bırakıldı'}")
            self._basili_guncelle()
        elif tur == "fare":
            _, ad, x, y, basildi = m
            sembol = FARE_SEMBOL.get(ad, f"🖱 {ad}")
            self._fare_vurgula(ad, basildi)
            self._son_goster(f"{sembol} {'▼' if basildi else '▲'}")
            self._gunluk_ekle(f"{sembol:<18} {'▼ basıldı' if basildi else '▲ bırakıldı'}  ({x}, {y})")
        elif tur == "tekerlek":
            yon = "↑" if m[1] > 0 else "↓"
            self._teker_flas()
            self._son_goster(f"🖱 Tekerlek {yon}")
            self._gunluk_ekle(f"🖱 Tekerlek {yon}")
        elif tur == "konum":
            self.konum_etiketi.config(text=f"Fare: ({m[1]}, {m[2]})")
        elif tur == "tekrar":
            hedef = "∞" if m[2] is None else m[2]
            self.tekrar_etiketi.config(text=f"Tekrar: {m[1]} / {hedef}")
        elif tur == "oynatma_bitti":
            self.oynatiliyor = False
            self.oynat_dugmesi.config(text="▶ Oynat (F7)")
            self._durum(f"Oynatma bitti ({m[1]} tekrar). Tekrar için F7.", YESIL)

    def _vurgula(self, kimlik, aktif):
        oge = self.tus_ogeleri.get(kimlik)
        if not oge:
            return
        kare, metin = oge
        self.tuval.itemconfig(kare, fill=VURGU if aktif else TUS_RENK)
        self.tuval.itemconfig(metin, fill=VURGU_YAZI if aktif else YAZI)

    def _fare_vurgula(self, ad, aktif):
        oge = self.fare_ogeleri.get(ad)
        if oge:
            self.tuval.itemconfig(
                oge, fill=VURGU if aktif else
                (TUS_KENAR if ad == "middle" else TUS_RENK))

    def _teker_flas(self):
        teker = self.fare_ogeleri.get("middle")
        if not teker:
            return
        self.tuval.itemconfig(teker, fill=VURGU)
        if self._teker_sonra:
            self.root.after_cancel(self._teker_sonra)
        self._teker_sonra = self.root.after(
            150, lambda: self.tuval.itemconfig(teker, fill=TUS_KENAR))

    def _son_goster(self, metin):
        self.son_olay_etiketi.config(text=metin)

    def _basili_guncelle(self):
        if self.basili_semboller:
            self.basili_etiketi.config(
                text="Basılı: " + "  +  ".join(self.basili_semboller.values()))
        else:
            self.basili_etiketi.config(text="Basılı tuş yok")

    def _gunluk_ekle(self, satir):
        self.gunluk.insert("end", f" {time.strftime('%H:%M:%S')}  {satir}")
        if self.gunluk.size() > 300:
            self.gunluk.delete(0)
        self.gunluk.see("end")

    def _durum(self, metin, renk=SOLUK):
        self.durum_etiketi.config(text=metin, fg=renk)

    def _sinirsiz_degisti(self):
        self.tekrar_sayisi.config(
            state="disabled" if self.sinirsiz_var.get() else "normal")

    # ------------------------------------------------------- kayıt / oynatma
    def kayit_toggle(self):
        if self.oynatiliyor:
            self._durum("Önce oynatmayı durdur (F7).", SARI)
            return
        if not self.kayitta:
            with self.kilit:
                self.olaylar = []
            self._t0 = time.time()
            self._son_hareket = 0.0
            self.kayitta = True
            self.kayit_dugmesi.config(text="⏹ Kaydı Durdur (F6)")
            self._durum("⏺ KAYDEDİYOR… tüm tuş ve fare hareketleri kaydediliyor "
                        "(durdurmak için F6)", KIRMIZI)
        else:
            self.kayitta = False
            bitis = time.time() - self._t0
            with self.kilit:
                olaylar = self.olaylar
                if olaylar:
                    ilk = olaylar[0][0]  # baştaki ölü bekleme süresini kırp
                    for olay in olaylar:
                        olay[0] -= ilk
                    self.kayit_suresi = max(bitis - ilk, olaylar[-1][0])
                else:
                    self.kayit_suresi = 0.0
            self.kayit_dugmesi.config(text="⏺ Kayıt (F6)")
            self._durum(f"Kayıt tamam: {len(olaylar)} olay, "
                        f"{self.kayit_suresi:.1f} sn — oynatmak için F7", YESIL)

    def oynat_toggle(self):
        if self.kayitta:
            self._durum("Önce kaydı durdur (F6).", SARI)
            return
        if self.oynatiliyor:
            self.durdur_istegi.set()
            return
        with self.kilit:
            olaylar = [list(olay) for olay in self.olaylar]
        if not olaylar:
            self._durum("Kayıt yok — önce F6 ile bir şeyler kaydet.", SARI)
            return
        if self.sinirsiz_var.get():
            hedef = None
        else:
            try:
                hedef = max(1, int(self.tekrar_sayisi.get()))
            except ValueError:
                hedef = 1
        self.oynatiliyor = True
        self.durdur_istegi.clear()
        self.oynat_dugmesi.config(text="⏹ Durdur (F7)")
        self._durum("▶ OYNATIYOR… (durdurmak için F7)", YESIL)
        threading.Thread(target=self._oynat,
                         args=(olaylar, self.kayit_suresi, hedef),
                         daemon=True).start()

    def _oynat(self, olaylar, sure, hedef):
        basili_tus, basili_dugme = set(), set()
        sayac = 0
        try:
            while not self.durdur_istegi.is_set() and (hedef is None or sayac < hedef):
                sayac += 1
                self.kuyruk.put(("tekrar", sayac, hedef))
                onceki = 0.0
                for olay in olaylar:
                    if self.durdur_istegi.wait(max(0.0, olay[0] - onceki)):
                        return
                    onceki = olay[0]
                    self._olay_uygula(olay, basili_tus, basili_dugme)
                # kayıt bitmeden önceki son bekleme (döngü temposunu korur)
                kalan = sure - onceki
                if kalan > 0 and self.durdur_istegi.wait(kalan):
                    return
        finally:
            for dugme in basili_dugme:   # yarıda kesilirse basılı hiçbir şey kalmasın
                try:
                    self.fare_ctrl.release(dugme)
                except Exception:
                    pass
            for tus in basili_tus:
                try:
                    self.klavye_ctrl.release(tus)
                except Exception:
                    pass
            self.kuyruk.put(("oynatma_bitti", sayac))

    def _olay_uygula(self, olay, basili_tus, basili_dugme):
        tur = olay[1]
        try:
            if tur == "kp":
                tus = tus_oku(olay[2])
                self.klavye_ctrl.press(tus)
                basili_tus.add(tus)
            elif tur == "kr":
                tus = tus_oku(olay[2])
                self.klavye_ctrl.release(tus)
                basili_tus.discard(tus)
            elif tur == "mp":
                self.fare_ctrl.position = (olay[3], olay[4])
                dugme = mouse.Button[olay[2]]
                self.fare_ctrl.press(dugme)
                basili_dugme.add(dugme)
            elif tur == "mr":
                self.fare_ctrl.position = (olay[3], olay[4])
                dugme = mouse.Button[olay[2]]
                self.fare_ctrl.release(dugme)
                basili_dugme.discard(dugme)
            elif tur == "mm":
                self.fare_ctrl.position = (olay[2], olay[3])
            elif tur == "ms":
                self.fare_ctrl.scroll(olay[2], olay[3])
        except Exception:
            pass  # tek bir bozuk olay bütün oynatmayı durdurmasın

    # ------------------------------------------------------- dosya işlemleri
    def dosyaya_kaydet(self):
        with self.kilit:
            olaylar = [list(olay) for olay in self.olaylar]
        if not olaylar:
            self._durum("Kaydedilecek makro yok — önce F6 ile kayıt yap.", SARI)
            return
        yol = filedialog.asksaveasfilename(
            defaultextension=".json", initialfile="makro.json",
            filetypes=[("Makro dosyası", "*.json"), ("Tüm dosyalar", "*.*")])
        if not yol:
            return
        veri = {"surum": 1, "sure": self.kayit_suresi, "olaylar": olaylar}
        with open(yol, "w", encoding="utf-8") as dosya:
            json.dump(veri, dosya, ensure_ascii=False)
        self._durum(f"Makro kaydedildi: {yol}", YESIL)

    def dosyadan_yukle(self):
        if self.kayitta or self.oynatiliyor:
            self._durum("Önce kaydı/oynatmayı durdur.", SARI)
            return
        yol = filedialog.askopenfilename(
            filetypes=[("Makro dosyası", "*.json"), ("Tüm dosyalar", "*.*")])
        if not yol:
            return
        try:
            with open(yol, "r", encoding="utf-8") as dosya:
                veri = json.load(dosya)
            olaylar = veri["olaylar"]
            if not isinstance(olaylar, list):
                raise ValueError("olaylar listesi bozuk")
        except Exception as hata:
            self._durum(f"Dosya okunamadı: {hata}", KIRMIZI)
            return
        with self.kilit:
            self.olaylar = olaylar
            self.kayit_suresi = float(veri.get("sure") or
                                      (olaylar[-1][0] if olaylar else 0.0))
        self._durum(f"Makro yüklendi: {len(olaylar)} olay, "
                    f"{self.kayit_suresi:.1f} sn — oynatmak için F7", YESIL)

    # --------------------------------------------------------------- çıkış
    def kapat(self):
        self.durdur_istegi.set()
        self.kayitta = False
        for dinleyici in (self.klavye_dinleyici, self.fare_dinleyici):
            try:
                dinleyici.stop()
            except Exception:
                pass
        self.root.destroy()


def main():
    print("=" * 56)
    print(" Makro Kaydedici — Klavye & Fare")
    print("=" * 56)
    print(" F6 -> kaydı başlat / durdur")
    print(" F7 -> oynat / durdur (♾ işaretliyse sınırsız tekrar)")
    print(" F8 -> programdan çık")
    print("=" * 56)
    root = tk.Tk()
    root.resizable(False, False)
    MakroUygulamasi(root)
    root.mainloop()


if __name__ == "__main__":
    main()
