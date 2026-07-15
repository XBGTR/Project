# Minecraft Makroları ⛏️⚔️

Bu depoda iki küçük yardımcı program var:

1. **Otomatik Kazıcı** (`auto_miner.py`): Açıkken karakter **sürekli ileri yürür** ve **önündeki bloğu kırar** (W + sol tık basılı tutulur).
2. **Enderman Farmı - Tam Güçte Vuruş** (`enderman_farm.py`): Kılıcın saldırı gücü (attack cooldown) **tam %100 dolduğu anda** otomatik sol tıklar. Minecraft 1.9+ sürümlerinde erken vuruş çok az hasar verir; bu program her vuruşun tam hasar vermesini sağlar (kılıç için 0.625 sn'de bir vuruş). Ayrıca F6 ile başlattığın andan itibaren **sağ tık basılı tutulur** ve program kapanana kadar bırakılmaz.

İkisi de **F6** ile açılıp kapanır, **F8** ile tamamen kapanır.

## Hızlı Başlangıç (tek tık)

Tek gereksinim: [Python 3](https://www.python.org/downloads/) kurulu olmalı (kurulumda "Add Python to PATH" seçeneğini işaretle).

| Program | Windows | Linux / macOS |
|---------|---------|---------------|
| Otomatik Kazıcı | `BASLAT.bat` (çift tık) | `./calistir.sh` |
| Enderman Farmı | `ENDERMAN_BASLAT.bat` (çift tık) | `./enderman_calistir.sh` |

Başlatıcılar gerekli kütüphaneyi kendileri kurar.

## Elle Kurulum (isteğe bağlı)

```bash
pip install -r requirements.txt
python auto_miner.py      # otomatik kazıcı
python enderman_farm.py   # enderman farmı vuruşçusu
```

## Kullanım

### Otomatik Kazıcı

1. Programı başlat, Minecraft'a gir, kazmak istediğin yöne (bloğa) bak.
2. **F6** → kazmayı başlat / durdur (aç–kapa)
3. **F8** → programdan tamamen çık

### Enderman Farmı - Tam Güçte Vuruş

1. Programı başlat, Minecraft'a gir.
2. Farmın öldürme noktasında dur, elinde kılıçla (Yağma/Looting III önerilir) endermanların geldiği yere nişan al.
3. **F6** → vuruşu başlat / durdur (aç–kapa). Program sol tıkı tam güç dolduğunda basar; ilk başlatmayla birlikte sağ tık da basılı tutulmaya başlar. F6 ile duraklatmak yalnızca vuruşları durdurur, sağ tık basılı kalır.
4. **F8** → programdan tamamen çık (sağ tık bırakılır)

Farklı silah kullanıyorsan `enderman_farm.py` içindeki `SILAH` ayarını değiştir (kılıç, balta, trident için hazır değerler var).

## Tuşlar

| Tuş | İşlev |
|-----|-------|
| F6  | Başlat / durdur (aç–kapa) |
| F8  | Programdan çık |

## İpuçları ve Notlar

- **Kazıcı:** Kafanı hafifçe göz hizasındaki bloğa doğru tut; böylece hem göz hizası hem ayak hizasındaki blok sırayla kırılır ve düz bir tünel açılır. Lav ve uçurumlara dikkat! Program önüne bakmaz, sadece kazar. 🙂
- **Enderman farmı:** Vuruş aralığı kılıç için 0.625 sn + küçük bir güvenlik payıdır (`GUVENLIK_PAYI` ayarı). Kritik vuruş da istiyorsan bu program yeterli değildir; kritik için zıplayıp düşerken vurmak gerekir.
- **Windows'ta** tuşlar oyuna gitmiyorsa programı **yönetici olarak** çalıştırmayı dene (Minecraft yönetici olarak açıksa gereklidir).
- **Linux (Wayland)** kullanıyorsan pynput çalışmayabilir; X11 oturumu ile dene.
- Çok oyunculu sunucularda makro kullanımı yasak olabilir; tek oyunculu dünyada kullanman önerilir.
