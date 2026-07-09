# Klavye & Fare Araçları 🎮

Bu depoda iki küçük araç var:

| Program | Dosya | Ne yapar? |
|---------|-------|-----------|
| **Makro Kaydedici** 🎹 | `makro.py` | Basılan klavye/fare tuşlarını ekranda sembolik olarak gösterir, kaydeder ve sınırsız tekrar oynatır |
| **Minecraft Otomatik Kazıcı** ⛏️ | `auto_miner.py` | F6 ile açılıp kapanan otomatik kazma (W + sol tık basılı tutar) |

## Hızlı Başlangıç (tek tık)

Tek gereksinim: [Python 3](https://www.python.org/downloads/) kurulu olmalı (kurulumda "Add Python to PATH" seçeneğini işaretle).

- **Windows:** Makro için `MAKRO_BASLAT.bat`, kazıcı için `BASLAT.bat` dosyasına çift tıkla. Gerekli kütüphaneyi kendileri kurar.
- **Linux / macOS:** `./makro_calistir.sh` veya `./calistir.sh` çalıştır.

## Elle Kurulum (isteğe bağlı)

```bash
pip install -r requirements.txt
python makro.py       # makro kaydedici
python auto_miner.py  # otomatik kazıcı
```

---

## 🎹 Makro Kaydedici (`makro.py`)

Pencerede **mini bir klavye ve fare çizimi** vardır: bastığın her tuş çizim üzerinde
anlık olarak yanar, son basılan tuş sembolüyle (⇧ ⌃ ⏎ ␣ 🖱 …) büyükçe gösterilir,
o an basılı tuttuğun tuşlar listelenir ve her olay zaman damgalı günlüğe yazılır.

### Tuşlar

| Tuş | İşlev |
|-----|-------|
| F6  | Kaydı başlat / durdur |
| F7  | Oynat / durdur |
| F8  | Programdan çık |

Kısayollar **globaldir**: pencere arka plandayken, örneğin oyunun içindeyken de çalışır.

### Özellikler

- Klavye tuşları, fare tıkları, tekerlek ve (istersen) fare hareketi kaydedilir
- Kayıt, **gerçek zamanlamasıyla** (basımlar arasındaki beklemelerle) oynatılır
- ♾ **Sınırsız** ya da belirli sayıda tekrar; F7 ile istediğin an durur
- Oynatma yarıda kesilirse basılı kalan tuşlar otomatik bırakılır
- Makroyu **JSON dosyasına kaydet / dosyadan yükle** (💾 / 📂 düğmeleri)
- Oynatma sırasında basılan tuşlar da mini klavyede yanar

### Kullanım

1. Programı başlat, **F6**'ya bas ve kaydetmek istediğin tuş/fare hareketlerini yap.
2. **F6** ile kaydı bitir.
3. ♾ Sınırsız kutusunu işaretle (veya tekrar sayısı gir) ve **F7** ile oynat.
4. Durdurmak için tekrar **F7**, çıkmak için **F8**.

---

## ⛏️ Minecraft Otomatik Kazıcı (`auto_miner.py`)

Tek tuşla (**F6**) çalışan otomatik kazma programı. Açıkken karakter **sürekli ileri yürür** ve **önündeki bloğu kırar** (W + sol tık basılı tutulur). Aynı tuşa tekrar basınca durur.

### Kullanım

1. Programı başlat, Minecraft'a gir, kazmak istediğin yöne (bloğa) bak.
2. **F6** → kazmayı başlat / durdur (aç–kapa)
3. **F8** → programdan tamamen çık

### İpuçları

- Kafanı hafifçe göz hizasındaki bloğa doğru tut; böylece hem göz hizası hem ayak hizasındaki blok sırayla kırılır ve düz bir tünel açılır.
- Elinde uygun kazma olduğundan emin ol, yoksa bloklar yavaş kırılır.
- Lav ve uçurumlara dikkat! Program önüne bakmaz, sadece kazar. 🙂

---

## Genel Notlar

- **Windows'ta** tuşlar oyuna gitmiyorsa programı **yönetici olarak** çalıştırmayı dene (oyun yönetici olarak açıksa gereklidir).
- **Linux (Wayland)** kullanıyorsan pynput çalışmayabilir; X11 oturumu ile dene.
- Çok oyunculu sunucularda makro kullanımı yasak olabilir; kendi sorumluluğunda kullan.
