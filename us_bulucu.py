#!/usr/bin/env python3
"""
Minecraft Us Bulucu (Canli Sunucu Stash Finder)
================================================

Bir Minecraft sunucusuna normal oyuncu gibi baglanir, dunyayi gezerek
diger oyuncularin uslerini/stash'lerini bulur ve iki cikti uretir:

  * bulunan_usler.csv / bulunan_usler.json  -> koordinat + skor listesi
  * us_haritasi.png                         -> tepeden gorunum isi haritasi

Nasil calisir:
  Protokol ve hareket katmani icin ince bir Node.js/mineflayer iscisi
  (mc_worker.js) kullanilir; bu betik ise "beyin"dir: iscinin buldugu
  bloklari kumeler, skorlar ve ciktilari yazar. mineflayer sunucu surumunu
  otomatik algiladigi icin arac Minecraft'in guncel surumuyle calisir.

Sadece standart oyun protokolu kullanilir (sunucunun her istemciye zaten
gonderdigi veri). X-ray / hile modu / sunucu acigi somurusu YOKTUR.

SORUMLU KULLANIM: Bot kullanimi bircok sunucuda yasaktir. Bu araci yalnizca
KENDI sunucunda veya botun acikca izinli oldugu (anarsi) sunucularda kullan.
"""

import csv
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections import defaultdict

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None  # heatmap opsiyonel; yoksa uyarilir

BETIK_DIZIN = os.path.dirname(os.path.abspath(__file__))
AYAR_YOLU = os.path.join(BETIK_DIZIN, "ayarlar.json")
ISCI_YOLU = os.path.join(BETIK_DIZIN, "mc_worker.js")
CSV_YOLU = os.path.join(BETIK_DIZIN, "bulunan_usler.csv")
JSON_YOLU = os.path.join(BETIK_DIZIN, "bulunan_usler.json")
PNG_YOLU = os.path.join(BETIK_DIZIN, "us_haritasi.png")

# Blok turune gore "us degeri" agirligi (skorlama icin)
AGIRLIK = {
    "beacon": 25.0,
    "spawner": 15.0, "mob_spawner": 15.0,
    "ender_chest": 8.0,
    "chest": 1.0, "trapped_chest": 1.0, "barrel": 1.0,
    "brewing_stand": 1.0, "crafter": 1.0,
    "hopper": 0.5, "dropper": 0.5, "dispenser": 0.5,
    "furnace": 0.5, "blast_furnace": 0.5, "smoker": 0.5,
}
ONEMLI = {"beacon", "spawner", "mob_spawner", "ender_chest"}


def blok_agirligi(ad):
    if "shulker_box" in ad:
        return 6.0
    return AGIRLIK.get(ad, 0.7)


# ---------------------------------------------------------------------------
# Ayarlar
# ---------------------------------------------------------------------------

def varsayilan_ayar():
    return {
        "sunucu": {
            "host": "127.0.0.1",
            "port": 25565,
            "kullanici_adi": "TarayiciBot",
            "auth": "offline",
            "surum": False,
        },
        "tarama": {
            "max_uzaklik": 100,
            "tara_ms": 3000,
            "max_blok": 4000,
            "kutu_yaricapi": 96,
            "dongu": False,
        },
        "rota": [],
        "hedef_bloklar": [],
        "kume_hucre": 24,
    }


def girdi(soru, varsayilan):
    try:
        cevap = input("%s [%s]: " % (soru, varsayilan)).strip()
    except EOFError:
        cevap = ""
    return cevap if cevap else str(varsayilan)


def ilk_kurulum():
    print("=" * 56)
    print(" Us Bulucu - ilk kurulum (bos birakip Enter = varsayilan)")
    print("=" * 56)
    a = varsayilan_ayar()
    a["sunucu"]["host"] = girdi("Sunucu adresi", a["sunucu"]["host"])
    a["sunucu"]["port"] = int(girdi("Port", a["sunucu"]["port"]) or 25565)
    a["sunucu"]["kullanici_adi"] = girdi("Bot kullanici adi", a["sunucu"]["kullanici_adi"])
    auth = girdi("Giris turu (offline/microsoft)", a["sunucu"]["auth"]).lower()
    a["sunucu"]["auth"] = "microsoft" if auth.startswith("m") else "offline"
    a["tarama"]["kutu_yaricapi"] = int(girdi("Tarama yaricapi (blok)", a["tarama"]["kutu_yaricapi"]) or 96)
    dongu = girdi("Rotayi surekli tekrarla? (e/h)", "h").lower()
    a["tarama"]["dongu"] = dongu.startswith("e")
    with open(AYAR_YOLU, "w", encoding="utf-8") as f:
        json.dump(a, f, ensure_ascii=False, indent=2)
    print("\nAyarlar kaydedildi: %s" % AYAR_YOLU)
    print("(Gelismis ayarlar icin bu dosyayi elle duzenleyebilirsin: rota, hedef_bloklar...)\n")
    return a


def ayarlari_yukle():
    yeniden = "--ayarla" in sys.argv or "--yeniden" in sys.argv
    if yeniden or not os.path.exists(AYAR_YOLU):
        return ilk_kurulum()
    with open(AYAR_YOLU, "r", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# Kumeleme (union-find ile bitisik hucreleri birlestir)
# ---------------------------------------------------------------------------

def kumele(bloklar, hucre=24):
    """bloklar: {(x,y,z): ad} -> skora gore sirali kume listesi dondurur."""
    if not bloklar:
        return []
    hucreler = defaultdict(list)
    for (x, y, z), ad in bloklar.items():
        hucreler[(x // hucre, z // hucre)].append((x, y, z, ad))

    ebeveyn = {c: c for c in hucreler}

    def bul(c):
        kok = c
        while ebeveyn[kok] != kok:
            kok = ebeveyn[kok]
        while ebeveyn[c] != kok:
            ebeveyn[c], c = kok, ebeveyn[c]
        return kok

    def birlestir(a, b):
        ra, rb = bul(a), bul(b)
        if ra != rb:
            ebeveyn[ra] = rb

    for (cx, cz) in list(hucreler):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                komsu = (cx + dx, cz + dz)
                if komsu in hucreler:
                    birlestir((cx, cz), komsu)

    gruplar = defaultdict(list)
    for c in hucreler:
        gruplar[bul(c)].extend(hucreler[c])

    kumeler = []
    for uyeler in gruplar.values():
        sayim = defaultdict(int)
        tx = ty = tz = 0
        ys = []
        for (x, y, z, ad) in uyeler:
            sayim[ad] += 1
            tx += x
            ty += y
            tz += z
            ys.append(y)
        n = len(uyeler)
        skor = round(sum(blok_agirligi(ad) * c for ad, c in sayim.items()), 1)
        kumeler.append({
            "merkez_x": round(tx / n),
            "merkez_z": round(tz / n),
            "y_ort": round(ty / n),
            "y_min": min(ys),
            "y_max": max(ys),
            "toplam_konteyner": n,
            "skor": skor,
            "dokum": dict(sorted(sayim.items(), key=lambda kv: -kv[1])),
        })
    kumeler.sort(key=lambda k: (-k["skor"], -k["toplam_konteyner"]))
    for i, k in enumerate(kumeler, 1):
        k["us_no"] = i
    return kumeler


# ---------------------------------------------------------------------------
# Cikti dosyalari
# ---------------------------------------------------------------------------

def dokum_metni(dokum):
    return ", ".join("%s:%d" % (k, v) for k, v in dokum.items())


def ciktilari_yaz(kumeler):
    with open(CSV_YOLU, "w", newline="", encoding="utf-8") as f:
        yazici = csv.writer(f)
        yazici.writerow(["us_no", "merkez_x", "merkez_z", "y_ort",
                         "toplam_konteyner", "skor", "dokum"])
        for k in kumeler:
            yazici.writerow([k["us_no"], k["merkez_x"], k["merkez_z"], k["y_ort"],
                             k["toplam_konteyner"], k["skor"], dokum_metni(k["dokum"])])
    with open(JSON_YOLU, "w", encoding="utf-8") as f:
        json.dump(kumeler, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Isi haritasi (Pillow)
# ---------------------------------------------------------------------------

def _renk(t):
    # 0..1 -> koyu -> kirmizi -> turuncu -> sari -> beyaz
    duraklar = [
        (0.0, (18, 18, 40)),
        (0.30, (140, 0, 45)),
        (0.60, (232, 92, 0)),
        (0.85, (250, 210, 45)),
        (1.0, (255, 255, 240)),
    ]
    t = max(0.0, min(1.0, t))
    for i in range(len(duraklar) - 1):
        t0, c0 = duraklar[i]
        t1, c1 = duraklar[i + 1]
        if t <= t1:
            u = 0 if t1 == t0 else (t - t0) / (t1 - t0)
            return tuple(int(c0[j] + (c1[j] - c0[j]) * u) for j in range(3))
    return duraklar[-1][1]


def heatmap_olustur(bloklar, yol, kumeler, dosya, max_px=1200):
    if Image is None:
        print("[uyari] Pillow kurulu degil, isi haritasi atlandi (pip install pillow).")
        return False
    if not bloklar and not yol:
        return False

    xs = [x for (x, y, z) in bloklar] + [p[0] for p in yol]
    zs = [z for (x, y, z) in bloklar] + [p[1] for p in yol]
    minx, maxx = min(xs), max(xs)
    minz, maxz = min(zs), max(zs)
    spanx = max(maxx - minx, 1)
    spanz = max(maxz - minz, 1)
    olcek = min(max_px / spanx, max_px / spanz, 3.0)
    kenar = 24
    W = int(spanx * olcek) + kenar * 2
    H = int(spanz * olcek) + kenar * 2
    W, H = max(W, 240), max(H, 240)

    def px(x, z):
        return (int((x - minx) * olcek) + kenar, int((z - minz) * olcek) + kenar)

    yog = defaultdict(float)
    for (x, y, z), ad in bloklar.items():
        w = blok_agirligi(ad)
        a, b = px(x, z)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                yog[(a + dx, b + dy)] += w * (1.0 if dx == 0 and dy == 0 else 0.4)
    enb = max(yog.values()) if yog else 1.0

    img = Image.new("RGB", (W, H), (10, 12, 22))
    pix = img.load()
    for (a, b), w in yog.items():
        if 0 <= a < W and 0 <= b < H:
            pix[a, b] = _renk((w / enb) ** 0.6)

    draw = ImageDraw.Draw(img)
    if len(yol) >= 2:
        draw.line([px(x, z) for (x, z) in yol], fill=(70, 90, 130), width=1)

    try:
        font = ImageFont.load_default()
    except Exception:
        font = None
    for k in kumeler[:15]:
        a, b = px(k["merkez_x"], k["merkez_z"])
        r = 4
        draw.ellipse([a - r, b - r, a + r, b + r], outline=(255, 255, 255), width=1)
        etiket = "%d,%d (%d)" % (k["merkez_x"], k["merkez_z"], k["toplam_konteyner"])
        draw.text((a + 6, b - 6), etiket, fill=(235, 235, 235), font=font)

    draw.text((6, 6), "Minecraft Us Haritasi - parlak = buyuk stash",
              fill=(200, 200, 210), font=font)
    img.save(dosya)
    return True


# ---------------------------------------------------------------------------
# Isci (mc_worker.js) surecini yonet
# ---------------------------------------------------------------------------

def stderr_aktar(proc):
    for satir in iter(proc.stderr.readline, ""):
        if satir:
            sys.stderr.write(satir if satir.startswith("[isci]") else "[isci] " + satir)


def ozet_yaz(kumeler):
    print("\n" + "=" * 56)
    print(" BULUNAN USLER (skora gore ilk 10)")
    print("=" * 56)
    if not kumeler:
        print(" Hicbir us/konteyner bulunamadi.")
    for k in kumeler[:10]:
        print(" #%-2d  (%d, %d)  konteyner=%d  skor=%.1f  [%s]" % (
            k["us_no"], k["merkez_x"], k["merkez_z"],
            k["toplam_konteyner"], k["skor"], dokum_metni(k["dokum"])))
    print("=" * 56)
    print(" Liste : %s" % CSV_YOLU)
    print("         %s" % JSON_YOLU)
    print(" Harita: %s" % PNG_YOLU)


def main():
    print("=" * 56)
    print(" Minecraft Us Bulucu")
    print("=" * 56)

    if not os.path.exists(ISCI_YOLU):
        print("HATA: mc_worker.js bulunamadi (%s)." % ISCI_YOLU)
        sys.exit(1)
    if shutil.which("node") is None:
        print("HATA: Node.js bulunamadi. Canli bot icin gerekli.")
        print("Kur: https://nodejs.org/  (LTS surumu)")
        sys.exit(1)
    if not os.path.isdir(os.path.join(BETIK_DIZIN, "node_modules")):
        print("Uyari: node_modules yok. Once 'npm install' calistir.")

    ayar = ayarlari_yukle()
    hucre = int(ayar.get("kume_hucre", 24))

    print("\nSunucuya baglaniliyor: %s:%s (%s)  [durdurmak icin Ctrl+C]\n" % (
        ayar["sunucu"]["host"], ayar["sunucu"]["port"], ayar["sunucu"]["auth"]))

    proc = subprocess.Popen(
        ["node", "--no-deprecation", ISCI_YOLU, AYAR_YOLU],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, bufsize=1,
    )
    threading.Thread(target=stderr_aktar, args=(proc,), daemon=True).start()

    bloklar = {}          # (x,y,z) -> ad
    yol = []              # [(x,z), ...] botun izledigi rota
    son_yazma = 0.0
    son_harita = 0.0
    blok_sayaci = 0

    try:
        for satir in proc.stdout:
            satir = satir.strip()
            if not satir:
                continue
            try:
                olay = json.loads(satir)
            except json.JSONDecodeError:
                continue

            tur = olay.get("type")
            if tur == "block":
                anahtar = (olay["x"], olay["y"], olay["z"])
                if anahtar not in bloklar:
                    bloklar[anahtar] = olay["blok"]
                    blok_sayaci += 1
                    if olay["blok"] in ONEMLI or "shulker_box" in olay["blok"]:
                        print("  ! %-16s (%d, %d, %d)" % (
                            olay["blok"], olay["x"], olay["y"], olay["z"]))
                    elif blok_sayaci % 25 == 0:
                        print("  ... %d konteyner bulundu" % blok_sayaci)
            elif tur == "pos":
                yol.append((olay["x"], olay["z"]))
            elif tur == "auth":
                print("  >> MICROSOFT GIRISI: %s" % olay.get("mesaj"))
            elif tur == "status":
                durum = olay.get("durum")
                if durum == "baglandi":
                    print("  Baglandi. Surum=%s, hedef blok turu=%s" % (
                        olay.get("surum"), olay.get("hedef_blok_sayisi")))
                elif durum == "gidiyor":
                    print("  -> hedefe gidiliyor: %s" % olay.get("hedef"))
                elif durum == "rota_bitti":
                    print("  Rota tamamlandi.")
                elif durum == "ulasilamadi":
                    print("  (hedefe ulasilamadi: %s)" % olay.get("hedef"))
            elif tur == "error":
                print("  HATA (%s): %s" % (olay.get("hata"), olay.get("mesaj")))
                if olay.get("olumcul"):
                    break
            elif tur == "done":
                print("  Isci bitti: %s" % olay.get("neden"))
                break

            simdi = time.time()
            if simdi - son_yazma > 5 and bloklar:
                ciktilari_yaz(kumele(bloklar, hucre))
                son_yazma = simdi
            if simdi - son_harita > 30 and bloklar:
                heatmap_olustur(bloklar, yol, kumele(bloklar, hucre), PNG_YOLU)
                son_harita = simdi

    except KeyboardInterrupt:
        print("\nDurduruluyor (Ctrl+C)...")
    finally:
        try:
            proc.terminate()
        except Exception:
            pass

    kumeler = kumele(bloklar, hucre)
    ciktilari_yaz(kumeler)
    heatmap_olustur(bloklar, yol, kumeler, PNG_YOLU)
    ozet_yaz(kumeler)


if __name__ == "__main__":
    main()
