# Minecraft Otomatik Kazıcı ⛏️

Tek tuşla (**F6**) çalışan otomatik kazma programı. Açıkken karakter **sürekli ileri yürür** ve **önündeki bloğu kırar** (W + sol tık basılı tutulur). Aynı tuşa tekrar basınca durur.

## Kurulum

1. [Python 3](https://www.python.org/downloads/) kurulu olmalı (kurulumda "Add Python to PATH" seçeneğini işaretle).
2. Gerekli kütüphaneyi kur:

```bash
pip install -r requirements.txt
```

## Kullanım

1. Programı başlat:

```bash
python auto_miner.py
```

2. Minecraft'a gir, kazmak istediğin yöne (bloğa) bak.
3. **F6** → kazmayı başlat / durdur (aç–kapa)
4. **F8** → programdan tamamen çık

## Tuşlar

| Tuş | İşlev |
|-----|-------|
| F6  | Kazmayı başlat / durdur |
| F8  | Programdan çık |

## İpuçları ve Notlar

- Kafanı hafifçe göz hizasındaki bloğa doğru tut; böylece hem göz hizası hem ayak hizasındaki blok sırayla kırılır ve düz bir tünel açılır.
- Elinde uygun kazma olduğundan emin ol, yoksa bloklar yavaş kırılır.
- Lav ve uçurumlara dikkat! Program önüne bakmaz, sadece kazar. 🙂
- **Windows'ta** tuşlar oyuna gitmiyorsa programı **yönetici olarak** çalıştırmayı dene (Minecraft yönetici olarak açıksa gereklidir).
- **Linux (Wayland)** kullanıyorsan pynput çalışmayabilir; X11 oturumu ile dene.
- Çok oyunculu sunucularda makro kullanımı yasak olabilir; tek oyunculu dünyada kullanman önerilir.
