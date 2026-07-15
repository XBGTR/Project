#!/usr/bin/env python3
"""
Minecraft Enderman Farmı - Tam Güçte Vuruş
==========================================

Minecraft 1.9 ve sonrasında kılıcın bir "saldırı gücü" (attack cooldown)
göstergesi vardır: her vuruştan sonra güç dolana kadar beklemezsen vuruş
çok az hasar verir. Kılıç için güç tam olarak 0.625 saniyede dolar
(saldırı hızı 1.6 vuruş/sn).

Bu program açıkken sol tıkı tam da güç %100 dolduğu anda basar; böylece
enderman farmında her vuruş tam hasar verir ve elin yorulmaz.

Ayrıca F6 ile başlattığın andan itibaren SAĞ TIK BASILI TUTULUR ve
program kapanana (F8) kadar bırakılmaz. F6 ile duraklatmak yalnızca
vuruşları durdurur; sağ tık basılı kalmaya devam eder.

Kullanım:
  1. Bu betiği çalıştır:  python enderman_farm.py
  2. Minecraft'a geç, farmın öldürme noktasında durup endermanlara bak
  3. F6  -> vuruşu başlat / durdur (sağ tık basılı tutulmaya başlar)
  4. F8  -> programdan tamamen çık (sağ tık bırakılır)

Gereksinim: pynput (yoksa ilk çalıştırmada kendisi kurar)
"""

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

TOGGLE_KEY = keyboard.Key.f6  # vur / dur (aç-kapa)
EXIT_KEY = keyboard.Key.f8    # programdan çık

# Minecraft 1.9+ saldırı hızları (vuruş/saniye).
# Güç dolma süresi = 1 / saldırı hızı.
SILAH_HIZLARI = {
    "kilic": 1.6,           # tüm kılıçlar (tahta ... netherite)
    "trident": 1.1,
    "balta_elmas": 1.0,     # elmas / netherite / altın balta
    "balta_demir": 0.9,
    "balta_tas": 0.8,       # taş / tahta balta
}

SILAH = "kilic"        # kullandığın silah (yukarıdaki listeden)
GUVENLIK_PAYI = 0.05   # saniye; gücün kesin %100 dolması için küçük ek bekleme

VURUS_ARALIGI = 1.0 / SILAH_HIZLARI[SILAH] + GUVENLIK_PAYI

fare = mouse.Controller()

aktif = threading.Event()  # F6 ile açılıp kapanır
cikis = threading.Event()  # F8 ile program biter

sag_klik_kilidi = threading.Lock()
sag_klik_basili = False


def sag_kligi_bastir():
    """Sağ tıkı basılı tutmaya başla (zaten basılıysa bir şey yapma)."""
    global sag_klik_basili
    with sag_klik_kilidi:
        if not sag_klik_basili:
            fare.press(mouse.Button.right)
            sag_klik_basili = True
            print(">> Sağ tık basılı tutuluyor (program kapanana kadar bırakılmaz)")


def sag_kligi_birak():
    """Basılı tutulan sağ tıkı bırak (basılı değilse bir şey yapma)."""
    global sag_klik_basili
    with sag_klik_kilidi:
        if sag_klik_basili:
            fare.release(mouse.Button.right)
            sag_klik_basili = False
            print(">> Sağ tık bırakıldı")


def vurus_dongusu():
    """Güç her dolduğunda bir kez sol tıkla. time.monotonic ile takvimli
    bekleme yapılır ki aralıklar kaymasın ve her vuruş tam güce denk gelsin."""
    while not cikis.is_set():
        if not aktif.wait(timeout=0.2):
            continue
        sonraki_vurus = time.monotonic()
        while aktif.is_set() and not cikis.is_set():
            fare.click(mouse.Button.left)
            sonraki_vurus += VURUS_ARALIGI
            kalan = sonraki_vurus - time.monotonic()
            if kalan > 0:
                time.sleep(kalan)
            else:
                # bilgisayar takıldıysa takvimi sıfırla, art arda tıklama olmasın
                sonraki_vurus = time.monotonic()


def tus_basildi(tus):
    if tus == TOGGLE_KEY:
        if aktif.is_set():
            aktif.clear()
            print(">> DURDU     (başlatmak için F6; sağ tık hâlâ basılı)")
        else:
            sag_kligi_bastir()
            aktif.set()
            print(f">> VURUYOR   (her {VURUS_ARALIGI:.3f} sn'de bir; durdurmak için F6)")

    elif tus == EXIT_KEY:
        aktif.clear()
        cikis.set()
        sag_kligi_birak()
        print("Çıkılıyor... İyi oyunlar!")
        return False  # dinleyiciyi durdurur, program biter


def main():
    print("=" * 50)
    print(" Minecraft Enderman Farmı - Tam Güçte Vuruş")
    print("=" * 50)
    print(f" Silah: {SILAH}  ->  vuruş aralığı {VURUS_ARALIGI:.3f} sn")
    print(" F6 -> vuruşu başlat / durdur (başlarken sağ tık basılı tutulur)")
    print(" F8 -> programdan çık (sağ tık bırakılır)")
    print()
    print(" Minecraft'ta öldürme noktasına geçip F6'ya bas.")
    print("=" * 50)

    dongu = threading.Thread(target=vurus_dongusu, daemon=True)
    dongu.start()

    with keyboard.Listener(on_press=tus_basildi) as dinleyici:
        try:
            dinleyici.join()
        except KeyboardInterrupt:
            aktif.clear()
            cikis.set()
            sag_kligi_birak()
            print("\nÇıkılıyor...")


if __name__ == "__main__":
    main()
