#!/usr/bin/env python3
"""
Minecraft Otomatik Koşucu
=========================

Tek tuşla (F6) açılıp kapanır. Açıkken:
  - W tuşunu basılı tutar        -> karakter sürekli ileri gider
  - Sol Ctrl tuşunu basılı tutar -> koşar (sprint)
  - Boşluk tuşunu basılı tutar   -> yere her değdiğinde tekrar zıplar
  - Sağ fare tuşunu basılı tutar -> eldeki yemeği acıktığı AN yer

Yemek nasıl çalışıyor?
  Minecraft'ta açlık barı doluyken sağ tık yemek yemez, hiçbir şey yapmaz.
  Bu yüzden elinde yemek varken sağ tıkı sürekli basılı tutmak, karakterin
  tam acıktığı anda otomatik olarak yemek yemesini sağlar. Yemek bitince
  Ctrl hâlâ basılı olduğu için koşmaya kendiliğinden devam eder.

Kullanım:
  1. Bu betiği çalıştır:  python auto_runner.py
  2. Minecraft'a gir, eline YEMEK al (hotbar'da yemek seçili olsun!)
  3. F6  -> koşmayı başlat / durdur (aç-kapa)
  4. F8  -> programdan tamamen çık

Gereksinim: pynput (yoksa ilk çalıştırmada kendisi kurar)
"""

import sys
import threading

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

TOGGLE_KEY = keyboard.Key.f6  # koş / dur (aç-kapa)
EXIT_KEY = keyboard.Key.f8    # programdan çık

SPRINT_KEY = keyboard.Key.ctrl_l  # Minecraft'ta varsayılan koşma tuşu

klavye = keyboard.Controller()
fare = mouse.Controller()

kosuyor = False
kilit = threading.Lock()


def kosmayi_baslat():
    """W + Ctrl + Boşluk + sağ tıkı basılı tut: koş, zıpla, acıkınca ye."""
    klavye.press('w')
    klavye.press(SPRINT_KEY)
    klavye.press(keyboard.Key.space)
    fare.press(mouse.Button.right)


def kosmayi_durdur():
    """Basılı tutulan tuşları bırak."""
    fare.release(mouse.Button.right)
    klavye.release(keyboard.Key.space)
    klavye.release(SPRINT_KEY)
    klavye.release('w')


def tus_basildi(tus):
    global kosuyor

    if tus == TOGGLE_KEY:
        with kilit:
            kosuyor = not kosuyor
            if kosuyor:
                print(">> KOŞUYOR  (durdurmak için tekrar F6)")
                kosmayi_baslat()
            else:
                print(">> DURDU    (başlatmak için F6)")
                kosmayi_durdur()

    elif tus == EXIT_KEY:
        with kilit:
            if kosuyor:
                kosmayi_durdur()
        print("Çıkılıyor... İyi oyunlar!")
        return False  # dinleyiciyi durdurur, program biter


def main():
    print("=" * 50)
    print(" Minecraft Otomatik Koşucu")
    print("=" * 50)
    print(" F6 -> koşmayı başlat / durdur")
    print(" F8 -> programdan çık")
    print()
    print(" ÖNEMLİ: Eline yemek al, sonra F6'ya bas.")
    print(" (Sağ tık basılı tutulur; acıkınca otomatik yer.)")
    print("=" * 50)

    with keyboard.Listener(on_press=tus_basildi) as dinleyici:
        try:
            dinleyici.join()
        except KeyboardInterrupt:
            with kilit:
                if kosuyor:
                    kosmayi_durdur()
            print("\nÇıkılıyor...")


if __name__ == "__main__":
    main()
