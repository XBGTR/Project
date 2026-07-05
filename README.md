# Minecraft Yardımcı Araçları ⛏️🛰️

Bu depoda Minecraft için iki Python aracı var:

1. **Otomatik Kazıcı** (`auto_miner.py`) — tek tuşla otomatik kazma.
2. **Üs Bulucu** (`us_bulucu.py`) — canlı bir sunucuda gezerek başka oyuncuların üslerini/stash'lerini bulur ve harita çıkarır.

Tek gereksinim: [Python 3](https://www.python.org/downloads/) (kurulumda **"Add Python to PATH"** işaretle). Üs Bulucu ayrıca [Node.js](https://nodejs.org/) (LTS) ister.

---

## 1) Otomatik Kazıcı ⛏️

Tek tuşla (**F6**) çalışan otomatik kazma programı. Açıkken karakter **sürekli ileri yürür** ve **önündeki bloğu kırar** (W + sol tık basılı tutulur). Aynı tuşa tekrar basınca durur.

### Çalıştırma
- **Windows:** `BASLAT.bat` dosyasına çift tıkla.
- **Linux / macOS:** `./calistir.sh`
- **Elle:** `pip install -r requirements.txt` → `python auto_miner.py`

### Tuşlar
| Tuş | İşlev |
|-----|-------|
| F6  | Kazmayı başlat / durdur |
| F8  | Programdan çık |

**Not:** Çok oyunculu sunucularda makro kullanımı yasak olabilir; tek oyunculu dünyada kullanman önerilir.

---

## 2) Üs Bulucu (Canlı Sunucu Stash Finder) 🛰️

Bir Minecraft sunucusuna **normal oyuncu gibi** bağlanır, verdiğin rotayı **yürüyerek** gezer ve yüklenen alanlardaki sandık, varil, shulker box, ender chest, hopper, fırın, brewing stand, **beacon** ve **spawner** gibi blokları toplar. Bunları **kümeler**, skorlar ve iki çıktı üretir:

- `bulunan_usler.csv` / `bulunan_usler.json` — üs koordinatları + skor + döküm
- `us_haritasi.png` — tepeden görünüm **ısı haritası** (parlak nokta = büyük stash)

### Nasıl çalışır?
Güncel Minecraft sürümüne canlı bağlanan bir botu saf Python'da güvenilir yapmak zor olduğu için, protokol ve hareket katmanı ince bir **Node.js/mineflayer işçisi** (`mc_worker.js`) ile sağlanır; `us_bulucu.py` ise **beyin**dir (kümeleme, skorlama, çıktı, harita). mineflayer sunucu sürümünü **otomatik algıladığı** için araç Minecraft'ın güncel sürümüyle çalışır.

> Yalnızca **standart oyun protokolü** kullanılır — sunucunun zaten her istemciye gönderdiği chunk verisi okunur. **X-ray, hile modu veya sunucu açığı sömürüsü yoktur**; bot dünyayı da değiştirmez (kazma/blok koyma kapalı).

### Gereksinimler
- Python 3 + `Pillow` (harita için)
- Node.js (LTS) + `mineflayer` (ilk çalıştırmada `npm install` ile kurulur)

### Çalıştırma
- **Windows:** `US_BULUCU.bat` dosyasına çift tıkla.
- **Linux / macOS:** `./us_bulucu.sh`
- **Elle:**
  ```bash
  pip install -r requirements.txt
  npm install
  python us_bulucu.py
  ```

### Tek dosya sürümü 📦
Uygulamanın tamamı tek Python dosyası olarak da mevcut: **`minecraft_us_bulucu.py`**. Node işçi kodu dosyanın içine gömülüdür; ilk çalıştırmada betik yanına `us_bulucu_calisma/` klasörünü açar, işçiyi oraya çıkarır ve `npm install`'ı kendisi çalıştırır (Pillow eksikse onu da kurmayı dener). Python + Node.js kuruluysa tek komut yeter:
```bash
python minecraft_us_bulucu.py
```

İlk çalıştırmada sana sunucu adresi, port, bot kullanıcı adı, giriş türü ve tarama yarıçapı sorulur; cevaplar `ayarlar.json`'a kaydedilir. Ayarları değiştirmek için dosyayı elle düzenle ya da `python us_bulucu.py --ayarla` çalıştır.

### Giriş türü (auth)
- `offline` — offline-mode / cracked sunucular (sadece kullanıcı adı yeter).
- `microsoft` — online-mode sunucular; ekrandaki cihaz kodu bağlantısından Microsoft hesabınla giriş yaparsın.

### `ayarlar.json` (gelişmiş)
```jsonc
{
  "sunucu": { "host": "127.0.0.1", "port": 25565, "kullanici_adi": "TarayiciBot", "auth": "offline", "surum": false },
  "tarama": { "max_uzaklik": 100, "tara_ms": 3000, "max_blok": 4000, "kutu_yaricapi": 96, "dongu": false },
  "rota": [],            // ör. [[0,0],[500,0],[500,500]] — boşsa spawn çevresinde kare devriye
  "hedef_bloklar": [],   // boşsa varsayılan konteyner/değerli blok listesi kullanılır
  "kume_hucre": 24       // kaç bloğa kadar yakın konteynerler aynı "üs" sayılır
}
```

### İpuçları
- Üsler genelde **highway** (ana eksen: X ve Z=0 hatları) ve spawn çevresinde yoğunlaşır. `rota` alanına bir highway boyunca birkaç waypoint girmek en verimli yöntemdir.
- Sunucunun **view-distance** değeri küçükse konum başına kapsama azdır; daha çok gezmek gerekir. Stash bulmak zaman alır.
- `dongu: true` ile bot rotayı sürekli tekrar eder (uzun taramalar için). Ctrl+C ile durdurunca çıktılar yine yazılır.

### ⚠️ Sorumlu kullanım
Bot kullanımı **birçok sunucuda yasaktır** ve hesabının banlanmasına yol açabilir. Bu aracı yalnızca **kendi sunucunda** veya botların/üs bulmanın **açıkça izinli olduğu (anarşi) sunucularda** kullan. Sorumluluk kullanıcıya aittir.
