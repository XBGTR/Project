#!/usr/bin/env python3
"""
Minecraft Otomatik Kazıcı
=========================

Tek tuşla (F6) açılıp kapanır. Açıkken:
  - W tuşunu basılı tutar  -> karakter sürekli ileri yürür
  - Sol fare tuşunu basılı tutar -> önündeki blok sürekli kırılır

Kullanım:
  1. Bu betiği çalıştır:  python auto_miner.py
  2. Minecraft penceresine geç, kırmak istediğin yöne bak
  3. F6  -> kazmayı başlat / durdur (aç-kapa)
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

TOGGLE_KEY = keyboard.Key.f6  # kaz / dur (aç-kapa)
EXIT_KEY = keyboard.Key.f8    # programdan çık

klavye = keyboard.Controller()
fare = mouse.Controller()

kaziyor = False
kilit = threading.Lock()


def kazmayi_baslat():
    """W ve sol tıkı basılı tutmaya başla: ileri yürü + önündeki bloğu kır."""
    klavye.press('w')
    fare.press(mouse.Button.left)


def kazmayi_durdur():
    """Basılı tutulan tuşları bırak."""
    fare.release(mouse.Button.left)
    klavye.release('w')


def tus_basildi(tus):
    global kaziyor

    if tus == TOGGLE_KEY:
        with kilit:
            kaziyor = not kaziyor
            if kaziyor:
                print(">> KAZIYOR  (durdurmak için tekrar F6)")
                kazmayi_baslat()
            else:
                print(">> DURDU    (başlatmak için F6)")
                kazmayi_durdur()

    elif tus == EXIT_KEY:
        with kilit:
            if kaziyor:
                kazmayi_durdur()
        print("Çıkılıyor... İyi oyunlar!")
        return False  # dinleyiciyi durdurur, program biter


def main():
    print("=" * 50)
    print(" Minecraft Otomatik Kazıcı")
    print("=" * 50)
    print(" F6 -> kazmayı başlat / durdur")
    print(" F8 -> programdan çık")
    print()
    print(" Minecraft penceresine geçip F6'ya bas.")
    print("=" * 50)

    with keyboard.Listener(on_press=tus_basildi) as dinleyici:
        try:
            dinleyici.join()
        except KeyboardInterrupt:
            with kilit:
                if kaziyor:
                    kazmayi_durdur()
            print("\nÇıkılıyor...")


if __name__ == "__main__":
    main()
