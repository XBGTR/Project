#!/usr/bin/env python3
"""
PvP Antrenman Programı
======================
Minecraft PvP için REFLEKS ve TIK HIZI geliştiren, tamamen legal bir
antrenman aracı. Oyuna HİÇBİR şekilde müdahale etmez - sadece senin
kendi becerini ölçer ve geliştirir.

Modlar:
  1) CPS Testi        -> Tık hızını (click/saniye) ölçer.
  2) Reaksiyon Testi  -> Görsel reaksiyon süreni (ms) ölçer.
  3) Aim Trainer      -> Hedefe hızlı ve isabetli tıklama (flick aim) çalıştırır.
  4) İstatistikler    -> Rekorlarını kaydeder ve gösterir.

Çalıştırma:  python3 pvp_trainer.py
Gereksinim:  Sadece Python 3 (tkinter standart kütüphanede gelir).
"""

import json
import os
import random
import time
import tkinter as tk
from tkinter import font as tkfont

STATS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pvp_stats.json")

# ---------- Renk paleti ----------
BG = "#1e1f2b"
PANEL = "#2a2c3d"
ACCENT = "#4f7cff"
GOOD = "#3ddc84"
BAD = "#ff5252"
TEXT = "#e8e8f0"
MUTED = "#9aa0b4"


# ---------------------------------------------------------------------------
# İstatistik yönetimi
# ---------------------------------------------------------------------------
def load_stats():
    if os.path.exists(STATS_FILE):
        try:
            with open(STATS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            pass
    return {"best_cps": 0.0, "best_reaction_ms": None, "best_aim_score": 0}


def save_stats(stats):
    try:
        with open(STATS_FILE, "w", encoding="utf-8") as f:
            json.dump(stats, f, indent=2)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Ana uygulama
# ---------------------------------------------------------------------------
class Trainer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PvP Antrenman Programı")
        self.geometry("640x480")
        self.configure(bg=BG)
        self.resizable(False, False)

        self.stats = load_stats()
        self.big = tkfont.Font(family="Segoe UI", size=26, weight="bold")
        self.mid = tkfont.Font(family="Segoe UI", size=14)
        self.small = tkfont.Font(family="Segoe UI", size=11)

        self.container = tk.Frame(self, bg=BG)
        self.container.pack(fill="both", expand=True)
        self.show_menu()

    # -- yardımcılar --
    def clear(self):
        for w in self.container.winfo_children():
            w.destroy()

    def styled_button(self, parent, text, command, color=ACCENT):
        return tk.Button(
            parent, text=text, command=command,
            font=self.mid, bg=color, fg="white",
            activebackground=color, activeforeground="white",
            relief="flat", bd=0, padx=20, pady=12, cursor="hand2",
        )

    # -----------------------------------------------------------------
    # ANA MENÜ
    # -----------------------------------------------------------------
    def show_menu(self):
        self.clear()
        tk.Label(self.container, text="⚔  PvP Antrenman", font=self.big,
                 bg=BG, fg=TEXT).pack(pady=(40, 6))
        tk.Label(self.container, text="Refleksini ve tık hızını geliştir - tamamen legal.",
                 font=self.small, bg=BG, fg=MUTED).pack(pady=(0, 30))

        self.styled_button(self.container, "🖱  CPS Testi (Tık Hızı)",
                           self.mode_cps).pack(pady=6, ipadx=30)
        self.styled_button(self.container, "⚡  Reaksiyon Testi",
                           self.mode_reaction).pack(pady=6, ipadx=30)
        self.styled_button(self.container, "🎯  Aim Trainer",
                           self.mode_aim).pack(pady=6, ipadx=30)
        self.styled_button(self.container, "📊  İstatistikler",
                           self.show_stats, color=PANEL).pack(pady=6, ipadx=30)

    def back_bar(self):
        bar = tk.Frame(self.container, bg=BG)
        bar.pack(fill="x", pady=(10, 0))
        tk.Button(bar, text="← Menü", command=self.show_menu, font=self.small,
                  bg=PANEL, fg=TEXT, relief="flat", bd=0, padx=12, pady=6,
                  cursor="hand2").pack(side="left", padx=14)

    # -----------------------------------------------------------------
    # 1) CPS TESTİ
    # -----------------------------------------------------------------
    def mode_cps(self, duration=10):
        self.clear()
        self.back_bar()
        self.cps_duration = duration
        self.cps_clicks = 0
        self.cps_start = None

        tk.Label(self.container, text=f"CPS Testi — {duration} saniye",
                 font=self.mid, bg=BG, fg=TEXT).pack(pady=(20, 4))
        self.cps_info = tk.Label(self.container, text="Başlamak için butona tıkla!",
                                 font=self.small, bg=BG, fg=MUTED)
        self.cps_info.pack(pady=(0, 20))

        self.cps_btn = tk.Button(
            self.container, text="TIKLA", font=self.big, bg=ACCENT, fg="white",
            activebackground=ACCENT, relief="flat", bd=0, width=16, height=4,
            cursor="hand2", command=self.cps_click,
        )
        self.cps_btn.pack(pady=10)

        row = tk.Frame(self.container, bg=BG)
        row.pack(pady=8)
        for d in (5, 10, 15):
            tk.Button(row, text=f"{d}s", command=lambda x=d: self.mode_cps(x),
                      font=self.small, bg=PANEL, fg=TEXT, relief="flat", bd=0,
                      padx=14, pady=6, cursor="hand2").pack(side="left", padx=5)

    def cps_click(self):
        now = time.time()
        if self.cps_start is None:
            self.cps_start = now
            self.cps_clicks = 0
            self.after(int(self.cps_duration * 1000), self.cps_finish)
            self.cps_info.config(text="Devam et! Süre işliyor...")
        self.cps_clicks += 1
        elapsed = now - self.cps_start
        remaining = max(0, self.cps_duration - elapsed)
        self.cps_btn.config(text=str(self.cps_clicks))
        self.cps_info.config(text=f"Kalan süre: {remaining:0.1f}s")

    def cps_finish(self):
        self.cps_btn.config(state="disabled", text="BİTTİ")
        cps = self.cps_clicks / self.cps_duration
        best = ""
        if cps > self.stats["best_cps"]:
            self.stats["best_cps"] = round(cps, 2)
            save_stats(self.stats)
            best = "  🏆 YENİ REKOR!"
        self.cps_info.config(
            text=f"{self.cps_clicks} tık / {self.cps_duration}s  =  {cps:0.2f} CPS{best}",
            fg=GOOD, font=self.mid,
        )

    # -----------------------------------------------------------------
    # 2) REAKSİYON TESTİ
    # -----------------------------------------------------------------
    def mode_reaction(self):
        self.clear()
        self.back_bar()
        self.react_rounds = []
        self.react_total = 5
        self.react_state = "idle"

        tk.Label(self.container, text="Reaksiyon Testi",
                 font=self.mid, bg=BG, fg=TEXT).pack(pady=(16, 2))
        self.react_info = tk.Label(
            self.container,
            text="5 tur. Ekran YEŞİL olunca hemen tıkla.\nErken tıklarsan tur geçersiz olur.",
            font=self.small, bg=BG, fg=MUTED, justify="center")
        self.react_info.pack(pady=(0, 12))

        self.react_area = tk.Label(self.container, text="Başlamak için tıkla",
                                    font=self.big, bg=BAD, fg="white")
        self.react_area.pack(fill="both", expand=True, padx=20, pady=(0, 16))
        self.react_area.bind("<Button-1>", self.react_click)

    def react_next(self):
        self.react_state = "waiting"
        self.react_area.config(bg=BAD, text="Bekle...")
        delay = random.randint(1200, 4000)
        self._react_job = self.after(delay, self.react_go)

    def react_go(self):
        self.react_state = "go"
        self.react_go_time = time.time()
        self.react_area.config(bg=GOOD, text="TIKLA!")

    def react_click(self, _event):
        if self.react_state == "idle":
            self.react_next()
        elif self.react_state == "waiting":
            self.after_cancel(self._react_job)
            self.react_state = "idle"
            self.react_area.config(bg="#c48a00", text="Çok erken! Tekrar tıkla.")
        elif self.react_state == "go":
            ms = int((time.time() - self.react_go_time) * 1000)
            self.react_rounds.append(ms)
            if len(self.react_rounds) >= self.react_total:
                self.react_finish()
            else:
                self.react_state = "idle"
                self.react_area.config(
                    bg="#33364a",
                    text=f"{ms} ms\n({len(self.react_rounds)}/{self.react_total}) devam için tıkla")

    def react_finish(self):
        avg = sum(self.react_rounds) / len(self.react_rounds)
        best = min(self.react_rounds)
        rec = ""
        if self.stats["best_reaction_ms"] is None or best < self.stats["best_reaction_ms"]:
            self.stats["best_reaction_ms"] = best
            save_stats(self.stats)
            rec = "  🏆 YENİ REKOR!"
        self.react_state = "done"
        self.react_area.config(
            bg="#33364a",
            text=f"Ortalama: {avg:0.0f} ms\nEn iyi tur: {best} ms{rec}")

    # -----------------------------------------------------------------
    # 3) AIM TRAINER
    # -----------------------------------------------------------------
    def mode_aim(self, duration=30):
        self.clear()
        self.back_bar()
        self.aim_duration = duration
        self.aim_hits = 0
        self.aim_misses = 0
        self.aim_running = False

        top = tk.Frame(self.container, bg=BG)
        top.pack(fill="x", pady=(10, 6))
        self.aim_info = tk.Label(top, text=f"Hedeflere tıkla! {duration}s",
                                 font=self.mid, bg=BG, fg=TEXT)
        self.aim_info.pack()

        self.aim_canvas = tk.Canvas(self.container, bg="#15161f",
                                    highlightthickness=0)
        self.aim_canvas.pack(fill="both", expand=True, padx=16, pady=(4, 16))
        self.aim_canvas.bind("<Button-1>", self.aim_click)

        self.aim_canvas.create_text(
            300, 180, text="Başlamak için buraya tıkla",
            fill=MUTED, font=self.mid, tags="start")

    def aim_click(self, event):
        if not self.aim_running:
            self.aim_start()
            return
        items = self.aim_canvas.find_overlapping(
            event.x, event.y, event.x, event.y)
        target = self.aim_canvas.find_withtag("target")
        if target and target[0] in items:
            self.aim_hits += 1
            self.aim_spawn()
        else:
            self.aim_misses += 1
        self.aim_update_info()

    def aim_start(self):
        self.aim_running = True
        self.aim_hits = 0
        self.aim_misses = 0
        self.aim_end_time = time.time() + self.aim_duration
        self.aim_canvas.delete("start")
        self.aim_spawn()
        self.aim_tick()

    def aim_spawn(self):
        self.aim_canvas.delete("target")
        w = self.aim_canvas.winfo_width() or 600
        h = self.aim_canvas.winfo_height() or 360
        r = random.randint(18, 30)
        x = random.randint(r + 4, w - r - 4)
        y = random.randint(r + 4, h - r - 4)
        self.aim_canvas.create_oval(x - r, y - r, x + r, y + r,
                                    fill=ACCENT, outline="white", width=2,
                                    tags="target")

    def aim_update_info(self):
        total = self.aim_hits + self.aim_misses
        acc = (self.aim_hits / total * 100) if total else 0
        remaining = max(0, self.aim_end_time - time.time())
        self.aim_info.config(
            text=f"Vuruş: {self.aim_hits}   İsabet: {acc:0.0f}%   Süre: {remaining:0.0f}s")

    def aim_tick(self):
        if not self.aim_running:
            return
        if time.time() >= self.aim_end_time:
            self.aim_finish()
            return
        self.aim_update_info()
        self.after(100, self.aim_tick)

    def aim_finish(self):
        self.aim_running = False
        self.aim_canvas.delete("target")
        total = self.aim_hits + self.aim_misses
        acc = (self.aim_hits / total * 100) if total else 0
        score = self.aim_hits
        rec = ""
        if score > self.stats["best_aim_score"]:
            self.stats["best_aim_score"] = score
            save_stats(self.stats)
            rec = "  🏆 YENİ REKOR!"
        w = self.aim_canvas.winfo_width() or 600
        h = self.aim_canvas.winfo_height() or 360
        self.aim_canvas.create_text(
            w // 2, h // 2,
            text=f"Bitti!\n{score} vuruş   İsabet: {acc:0.0f}%{rec}\n\nTekrar için tıkla",
            fill=TEXT, font=self.mid, justify="center", tags="start")
        self.aim_info.config(text="Süre doldu!")

    # -----------------------------------------------------------------
    # 4) İSTATİSTİKLER
    # -----------------------------------------------------------------
    def show_stats(self):
        self.clear()
        self.back_bar()
        tk.Label(self.container, text="📊 Rekorların", font=self.big,
                 bg=BG, fg=TEXT).pack(pady=(24, 20))

        panel = tk.Frame(self.container, bg=PANEL)
        panel.pack(padx=40, fill="x")

        react = self.stats["best_reaction_ms"]
        rows = [
            ("En iyi CPS", f"{self.stats['best_cps']:0.2f} tık/sn"),
            ("En hızlı reaksiyon", f"{react} ms" if react else "— henüz yok"),
            ("En iyi aim skoru", f"{self.stats['best_aim_score']} vuruş"),
        ]
        for name, val in rows:
            r = tk.Frame(panel, bg=PANEL)
            r.pack(fill="x", padx=20, pady=12)
            tk.Label(r, text=name, font=self.mid, bg=PANEL, fg=MUTED).pack(side="left")
            tk.Label(r, text=val, font=self.mid, bg=PANEL, fg=GOOD).pack(side="right")

        tk.Label(self.container,
                 text="İpucu: Her gün 10 dk her modu çalış. İlerlemen buraya kaydolur.",
                 font=self.small, bg=BG, fg=MUTED, wraplength=500).pack(pady=24)


if __name__ == "__main__":
    Trainer().mainloop()
