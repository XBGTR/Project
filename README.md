# Kumanda Devresi Simülatörü

Kontaktör–röle temelli **motor kumanda devrelerini** bilgisayarda simüle eden
eğitim amaçlı program. 10 hazır devre senaryosuyla gelir; kendi devrenizi
kurabileceğiniz bir editör, sinyal-zaman çizelgesi, arıza enjeksiyonu ve devre
denetleyicisi içerir. Tasarım ayrıntıları için [PLAN.md](PLAN.md) dosyasına bakın.

![Simülatör](docs/ekran_sema.png)

## Kurulum ve Çalıştırma

Yalnızca **Python 3.10+** ve `tkinter` gerekir (Windows/macOS Python kurulumlarında
hazır gelir; Ubuntu/Debian'da `sudo apt install python3-tk`).

```bash
# Windows
BASLAT.bat

# Linux / macOS
./calistir.sh

# ya da doğrudan
python -m kumanda_sim.main

# ya da pip ile kurup
pip install .
kumanda-sim
```

### Tek Dosyalık Uygulama (.exe) Olarak

Python kurulumu gerektirmeyen, çift tıklamayla açılan uygulama üretmek için:

```
Windows : uygulama_derle.bat   ->  dist\KumandaSimulatoru.exe
Linux   : ./uygulama_derle.sh  ->  dist/KumandaSimulatoru
```

Betik, PyInstaller'ı kurup `kumanda-sim.spec` tanımıyla tüm senaryoları
gömülü tek dosya üretir; çıkan dosya başka bilgisayarlara kopyalanabilir.
Ayrıca her push'ta GitHub Actions (`Uygulama Derle` iş akışı) Windows .exe
ve Linux ikilisini derleyip **Actions → ilgili koşum → Artifacts**
bölümüne yükler; oradan indirebilirsiniz. (İkili hangi işletim sisteminde
derlendiyse orada çalışır: .exe için Windows'ta derleyin ya da Actions
çıktısını kullanın.)

GUI'siz (komut satırı) demo koşumu:

```bash
python -m kumanda_sim.main --listele          # senaryoları listele
python -m kumanda_sim.main --kos 5 --sure 8   # yıldız-üçgeni koştur, raporu bas
python -m kumanda_sim.main --kos 7 --csv sinyaller.csv
```

## Hazır Senaryolar

| # | Devre | Kavramlar |
|---|-------|-----------|
| 01 | Kesik çalıştırma (jog) | start butonu, kontaktör |
| 02 | Sürekli çalıştırma | mühürleme, stop, sinyal lambaları |
| 03 | İki yerden başlatma-durdurma | seri stoplar, paralel startlar |
| 04 | Enversör (ileri-geri) | elektriksel + buton kilitlemesi |
| 05 | Yıldız-üçgen yol verme | zaman rölesi, açık geçiş, kilitleme |
| 06 | Sıralı çalıştırma | düz (on-delay) zaman rölesi, iki motor |
| 07 | Otomatik enversör | sınır anahtarları, konum simülasyonu |
| 08 | Dinamik frenleme | ters (off-delay) zaman rölesi |
| 09 | Rotor dirençli yol verme | kademeli hızlanma |
| 10 | Sinyalizasyon | çalışıyor/duruyor/arıza lambaları |

## Kullanım

* **Kumanda Paneli**: butonlara fareyle *basılı tutun* — gerçek buton gibi
  davranır (bırakınca döner). `▶ Başlat` ile simülasyon saatini akıtın,
  `⏭ Tek Adım` ile 50 ms'lik adımlarla ilerleyin.
* **Kısayollar**: `Boşluk` başlat/duraklat, `F2` tek adım, `F5` sıfırla;
  şema üzerinde fare tekerleğiyle kaydırma.
* **Kumanda Şeması** sekmesi: faza bağlı hatlar kırmızı, nötre bağlı hatlar
  mavi, ölü hatlar gri çizilir; kontaklar açılıp kapanır, bobinler dolgu
  rengiyle çekili durumunu gösterir.
* **Güç Devresi** sekmesi: kontaktör güç kontakları, termik, motor durumu ve
  (enversörlerde) konum çubuğu.
* **Zaman Çizelgesi** sekmesi: tüm elemanların sinyal-zaman diyagramı.
* **Arıza Enjeksiyonu**: termik attırma, faz kesme, motora aşırı yük bindirme,
  kontak yapıştırma (kaynama) arızaları.
* **🔍 Denetle**: kurulu devrede kilitleme eksikliği, beslenemeyen bobin,
  mühürleme yokluğu gibi tasarım kusurlarını raporlar.
* **💾 Rapor Kaydet**: olay günlüğünü metin, sinyal geçmişini CSV olarak yazar.
* **Devre Editörü**: paletten eleman yerleştirip uçları tıklayarak bağlayın;
  `Simüle Et` ile ana pencerede çalıştırın, `Kaydet` ile `.kdev.json` yazın.

## Devre Dosyası Biçimi (.kdev.json)

Devreler düğüm (node) grafı olarak tanımlanır; `L` faz, `N` nötr baralarıdır:

```json
{
  "ad": "Örnek",
  "elemanlar": [
    {"tip": "buton",  "ad": "S1", "kontak": "NA", "uclar": {"1": "L", "2": "b"}},
    {"tip": "bobin",  "ad": "K1", "uclar": {"A1": "b", "A2": "N"}},
    {"tip": "kontak", "ad": "K1_m", "sahip": "K1", "kontak": "NA",
     "uclar": {"1": "L", "2": "b"}}
  ],
  "cihazlar": [
    {"tip": "termik", "ad": "F2"},
    {"tip": "motor",  "ad": "M1", "hat": "K1", "termik": "F2"}
  ],
  "panel": ["S1"]
}
```

Eleman tipleri: `buton` (NA/NK, `kalici`, mekanik `grup`), `kontak`
(bir `sahip`in yardımcı kontağı), `bobin`, `zaman` (`sure`, `calisma:
duz|ters`), `lamba`, `sigorta`, `sinir` (elle ya da `motor`+`esik` ile
otomatik). Cihazlar: `motor` (hat/ileri/geri/yildiz/ucgen/fren/kademeler/termik)
ve `termik`.

## Mimari

```
kumanda_sim/
├── model/       # eleman/cihaz modelleri ve devre grafı
├── motor/       # iletkenlik çözücü, simülatör, denetleyici
├── senaryolar/  # hazır .kdev.json devreleri
├── arayuz/      # tkinter arayüzü (şema, güç, çizelge, editör)
├── dosya/       # dosya okuma/yazma ve raporlama
└── main.py      # giriş noktası (GUI + komut satırı)
tests/           # pytest birim ve senaryo testleri
```

Çözüm mantıksal düzeydedir: her adımda (varsayılan 50 ms) fazdan nötre kapalı
yol arayan iletkenlik çözücüsü bobinleri/lambaları enerjilendirir; kontaktör
çekme/bırakma gecikmeleri (20 ms) sayesinde durum değişimleri adımlar üzerinden
gerçekçi sırayla yayılır. Kısa devre sigortayı attırır, faz çakışması kritik
arıza üretir, salınan devreler osilasyon uyarısıyla yakalanır.

## Testler

```bash
pip install pytest
python -m pytest tests/
```

38 test; çözücü, elemanlar, zaman röleleri, denetleyici ve 10 senaryonun
tamamının davranışını (kilitleme/çakışma dahil) doğrular.
