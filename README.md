# Minecraft Botları ⛏️🏃

Tek tuşla (**F6**) çalışan iki ayrı Minecraft yardımcı programı:

| Program | Dosya | Ne yapar? |
|---------|-------|-----------|
| **Otomatik Kazıcı** ⛏️ | `auto_miner.py` | Sürekli ileri yürür ve önündeki bloğu kırar (W + sol tık basılı) |
| **Otomatik Koşucu** 🏃 | `auto_runner.py` | Sürekli koşar ve zıplar; acıktığı an eldeki yemeği yer (W + Ctrl + Boşluk + sağ tık basılı) |

## Hızlı Başlangıç (tek tık)

Tek gereksinim: [Python 3](https://www.python.org/downloads/) kurulu olmalı (kurulumda "Add Python to PATH" seçeneğini işaretle).

- **Windows:** Kazıcı için `BASLAT.bat`, Koşucu için `BASLAT_KOSUCU.bat` dosyasına çift tıkla. Gerekli kütüphaneyi kendisi kurar ve programı başlatır.
- **Linux / macOS:** Kazıcı için `./calistir.sh`, Koşucu için `./calistir_kosucu.sh` çalıştır.

## Elle Kurulum (isteğe bağlı)

```bash
pip install -r requirements.txt
python auto_miner.py    # Otomatik Kazıcı
python auto_runner.py   # Otomatik Koşucu
```

## Kullanım

### Otomatik Kazıcı ⛏️

1. Programı başlat, Minecraft'a gir, kazmak istediğin yöne (bloğa) bak.
2. **F6** → kazmayı başlat / durdur (aç–kapa)
3. **F8** → programdan tamamen çık

### Otomatik Koşucu 🏃

1. Programı başlat, Minecraft'a gir.
2. **Eline yemek al** (hotbar'da yemek seçili olsun — örn. pişmiş et, ekmek).
3. **F6** → koşmayı başlat / durdur (aç–kapa)
4. **F8** → programdan tamamen çık

Açıkken karakter sürekli ileri koşar (sprint) ve boşluk basılı tutulduğu için yere her değdiğinde zıplar. Sağ fare tuşu da sürekli basılı tutulur: Minecraft'ta açlık barı doluyken sağ tık hiçbir şey yapmaz, ama karakter acıktığı **an** eldeki yemeği otomatik olarak yemeye başlar. Yemek bitince koşmaya kendiliğinden devam eder.

## Tuşlar

| Tuş | İşlev |
|-----|-------|
| F6  | Başlat / durdur (her iki programda) |
| F8  | Programdan çık (her iki programda) |

## İpuçları ve Notlar

- **Kazıcı:** Kafanı hafifçe göz hizasındaki bloğa doğru tut; böylece hem göz hizası hem ayak hizasındaki blok sırayla kırılır ve düz bir tünel açılır. Elinde uygun kazma olduğundan emin ol.
- **Koşucu:** Elinde yemek yerine blok varsa sağ tık basılı olduğu için blok yerleştirir — mutlaka yemek seçili olsun. Bol yemek taşı; koşup zıplamak açlığı hızlı tüketir.
- **Koşucu:** Koşma tuşun varsayılan (Sol Ctrl) değilse oyun ayarlarından varsayılana döndür ya da `auto_runner.py` içindeki `SPRINT_KEY` satırını düzenle.
- Lav ve uçurumlara dikkat! Programlar önüne bakmaz. 🙂
- **Windows'ta** tuşlar oyuna gitmiyorsa programı **yönetici olarak** çalıştırmayı dene (Minecraft yönetici olarak açıksa gereklidir).
- **Linux (Wayland)** kullanıyorsan pynput çalışmayabilir; X11 oturumu ile dene.
- Çok oyunculu sunucularda makro kullanımı yasak olabilir; tek oyunculu dünyada kullanman önerilir.
