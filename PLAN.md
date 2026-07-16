# Kumanda Devresi Simülasyon Programı — Eksiksiz Program Planı

Bu belge, elektrik motor **kumanda devrelerinin** (kontaktör–röle temelli devreler)
bilgisayar ortamında simüle edilmesini sağlayan eksiksiz bir programın planıdır.
Program; standart kumanda devrelerini hazır senaryo olarak sunar, kullanıcının
kendi devresini kurmasına izin verir ve devrenin gerçek zamanlı davranışını
(buton basma, kontaktör çekme, zaman rölesi sayma, termik atma vb.) adım adım
gösterir.

---

## 1. Amaç ve Kapsam

### 1.1 Amaç
- Kumanda devrelerinin çalışma mantığını **gerçeğe uygun** şekilde simüle etmek.
- Eğitim amaçlı kullanım: öğrencinin butona basıp devrenin tepkisini görmesi.
- Kurulan devrenin **doğruluğunu test etme**: kilitleme eksikliği, çakışma,
  mühürleme hatası gibi kusurların tespiti.

### 1.2 Hazır Gelecek Devre Senaryoları (Simülasyon Kütüphanesi)
| # | Devre | İçerdiği Kavramlar |
|---|-------|--------------------|
| 1 | Kesik çalıştırma (jog) | Start butonu, kontaktör bobini |
| 2 | Sürekli çalıştırma (mühürleme) | Mühür kontağı, stop butonu |
| 3 | İki yerden başlatma–durdurma | Paralel start, seri stop |
| 4 | Enversör (ileri–geri) devresi | Elektriksel + buton kilitlemesi |
| 5 | Yıldız–üçgen yol verme | Zaman rölesi, kilitleme, güç devresi geçişi |
| 6 | Zaman röleli sıralı çalıştırma | Düz (on-delay) ve ters (off-delay) zaman rölesi |
| 7 | Otomatik enversör (sınır anahtarlı) | Limit switch, otomatik yön değişimi |
| 8 | Dinamik frenleme | Frenleme kontaktörü, zaman rölesi |
| 9 | Rotoru sargılı motora dirençle yol verme | Kademeli kontaktör devreye alma |
| 10 | Paket şalter / sinyal lambalı devreler | Sinyalizasyon, arıza lambası |

Her senaryo; kumanda şeması, güç şeması ve açıklama metniyle birlikte gelir.

### 1.3 Kapsam Dışı
- Analog devre analizi (SPICE düzeyi gerilim/akım çözümü) — devre **mantıksal**
  (iletken/kesik) düzeyde çözülür.
- PLC programlama (ileride eklenti olarak düşünülebilir).

---

## 2. Teknoloji Seçimi

| Katman | Seçim | Gerekçe |
|--------|-------|---------|
| Dil | **Python 3.10+** | Depodaki diğer projelerle uyumlu, kolay kurulum |
| Arayüz | **tkinter (Canvas)** | Ek bağımlılık yok, her platformda çalışır |
| Veri formatı | **JSON** (devre dosyaları `.kdev.json`) | Okunabilir, sürümlenebilir |
| Test | **pytest** | Motor mantığının birim testleri |
| Paketleme | `requirements.txt` + `BASLAT.bat` / `calistir.sh` | Depodaki mevcut alışkanlıkla aynı |

İleride isteğe bağlı: web sürümü (aynı çekirdek motor + tarayıcı arayüzü).

---

## 3. Mimari

```
kumanda-sim/
├── BASLAT.bat                  # Windows başlatıcı
├── calistir.sh                 # Linux/macOS başlatıcı
├── requirements.txt
├── README.md                   # Kullanım kılavuzu
├── kumanda_sim/
│   ├── __init__.py
│   ├── main.py                 # Giriş noktası (uygulamayı açar)
│   ├── model/                  # ── ÇEKİRDEK: devre modeli ──
│   │   ├── eleman.py           # Temel eleman sınıfı (Node, iki uçlu eleman)
│   │   ├── elemanlar.py        # Buton, kontak, bobin, lamba, sigorta, termik…
│   │   ├── zaman_rolesi.py     # On-delay / off-delay zaman röleleri
│   │   ├── motor.py            # Motor (güç devresi tarafı, yön/durum)
│   │   └── devre.py            # Devre grafı: elemanlar + bağlantılar
│   ├── motor/                  # ── SİMÜLASYON MOTORU ──
│   │   ├── cozucu.py           # İletkenlik çözücü (enerjilenen hatları bulur)
│   │   ├── simulator.py        # Zaman adımlı döngü, olay sırası, kararlılık
│   │   └── denetleyici.py      # Hata/uyarı tespiti (çakışma, kısa devre…)
│   ├── senaryolar/             # Hazır devre dosyaları (JSON)
│   │   ├── 01_kesik_calistirma.kdev.json
│   │   ├── 02_surekli_calistirma.kdev.json
│   │   ├── ...                 # (Bölüm 1.2'deki 10 senaryo)
│   ├── arayuz/                 # ── GUI ──
│   │   ├── uygulama.py         # Ana pencere, menüler
│   │   ├── canvas_cizim.py     # Şema çizimi (IEC sembolleri)
│   │   ├── panel.py            # Buton/anahtar etkileşim paneli
│   │   ├── zaman_cizelgesi.py  # Sinyal-zaman diyagramı (timing diagram)
│   │   └── editor.py           # Devre kurma/düzenleme modu
│   └── dosya/                  # (planda io/; stdlib adıyla çakışmasın diye dosya/)
│       ├── yukle_kaydet.py     # JSON okuma/yazma, şema doğrulama
│       └── rapor.py            # Simülasyon raporu (CSV/metin dışa aktarım)
└── tests/
    ├── test_cozucu.py
    ├── test_elemanlar.py
    ├── test_zaman_rolesi.py
    └── test_senaryolar.py      # Her hazır devre için davranış testi
```

---

## 4. Çekirdek Model (model/)

### 4.1 Eleman Tipleri
- **Kaynak**: Faz (L) ve nötr (N) uçları.
- **Butonlar**: Normalde açık (NA/NO, start) ve normalde kapalı (NK/NC, stop);
  basılıyken durum değiştirir, bırakınca geri döner. Kalıcı anahtar seçeneği.
- **Kontaktör**: Bobin + istenildiği kadar NA/NK yardımcı kontak + güç kontakları.
  Bobin enerjilenince kontaklar (ayarlanabilir gecikmeyle, örn. 20 ms) konum
  değiştirir.
- **Zaman rölesi**: Düz (çekmede gecikmeli) ve ters (bırakmada gecikmeli);
  ayarlanabilir süre, saniye hassasiyeti.
- **Termik (aşırı akım) rölesi**: Simülasyonda elle tetiklenebilir "arıza enjeksiyonu"
  + motor aşırı yük senaryosunda otomatik atma; NK kontağı kumanda devresini keser.
- **Sigorta**: Kısa devre tespitinde açar.
- **Sinyal lambası**: Enerjilenince yanar (yeşil/kırmızı/sarı).
- **Sınır anahtarı (limit switch)**: Motor konumuna bağlı otomatik tetiklenir.
- **Motor**: Güç kontaklarının durumuna göre DURUYOR / İLERİ / GERİ / YILDIZ /
  ÜÇGEN durumları; iki yön aynı anda beslenirse **faz çakışması hatası** üretir.

### 4.2 Devre Grafı
- Devre bir **düğüm (node) grafı**dır: elemanların uçları düğümlere bağlanır.
- JSON şeması: `{"elemanlar": [...], "baglantilar": [...], "yerlesim": {...}}`
  — yerleşim bilgisi yalnız çizim içindir, mantığı etkilemez.

---

## 5. Simülasyon Motoru (motor/)

### 5.1 Çözüm Yöntemi
1. **İletkenlik taraması**: Faz düğümünden başlayarak, kapalı kontaklar üzerinden
   BFS/DFS ile erişilebilen düğümler bulunur; nötre kadar kapalı yol kuran her
   bobin/lamba **enerjilenmiş** sayılır.
2. **Durum güncelleme**: Enerjilenen bobinler kontaklarını değiştirir.
3. **Kararlılığa kadar yineleme**: Kontak değişimi yeni yollar açabileceği için
   2–3 adım yinelenir; N adımda kararlılık sağlanamazsa **osilasyon uyarısı**
   verilir (ör. yanlış bağlanmış kendi kontağıyla kesme).
4. **Zaman ilerletme**: Sabit adım (varsayılan 50 ms). Zaman röleleri ve kontak
   gecikmeleri bu saatle sayar. Hızlandırma/yavaşlatma (0.25×–10×) ve tek-adım
   modu desteklenir.

### 5.2 Olay Kaydı
Her durum değişimi zaman damgasıyla kaydedilir:
`t=1.250s  K1 bobini enerjilendi → K1 kontakları çekti`.
Bu kayıt hem zaman çizelgesini besler hem rapora yazılır.

### 5.3 Hata / Uyarı Denetleyicisi
- **Kısa devre**: Faz–nötr arası dirençsiz yol (bobinsiz/lambasız) → sigorta atar.
- **Çakışma**: Enversörde iki yön kontaktörünün aynı anda çekmesi → kritik hata.
- **Kilitleme eksikliği**: Enversör/yıldız-üçgen şablonlarında karşı kontak
  kilitlemesi yoksa uyarı.
- **Mühürleme yok**: Start bırakılınca devre düşüyorsa (sürekli çalışma
  senaryosunda) bilgilendirme.

---

## 6. Arayüz (arayuz/)

### 6.1 Simülasyon Modu
- Sol panel: senaryo listesi + açıklaması.
- Orta: **kumanda şeması** (üstte) ve **güç şeması** (altta), IEC sembolleriyle;
  enerjili hatlar **kırmızı/kalın**, enerjisiz hatlar gri çizilir.
- Butonlara fareyle basılı tutarak gerçek buton davranışı; kontaktör çekince
  sembol animasyonu; motor dönüş yönü ok animasyonu; lambalar yanar/söner.
- Alt panel: olay günlüğü + **zaman çizelgesi** (her elemanın sinyal grafiği).
- Araç çubuğu: Başlat / Duraklat / Tek adım / Sıfırla / Hız / Arıza enjeksiyonu
  (termik attır, faz kes, kontak yapıştır).

### 6.2 Editör Modu
- Palet üzerinden eleman sürükle-bırak, uçları tıklayarak bağlama.
- Kaydet/Yükle (`.kdev.json`), hazır senaryodan kopyalayıp değiştirme.
- "Denetle" düğmesi: Bölüm 5.3'teki denetleyiciyi çalıştırıp rapor gösterir.

---

## 7. Test Planı

1. **Birim testleri**: çözücü (basit seri/paralel yollar), her eleman tipi,
   zaman rölesi süre doğruluğu.
2. **Senaryo testleri** (GUI'siz, motor doğrudan sürülür): her hazır devre için
   beklenen olay dizisi doğrulanır. Örnek — yıldız-üçgen:
   - Start'a bas → K1+K2 (yıldız) çeker, motor YILDIZ.
   - t = ayarlanan süre → K2 düşer, K3 (üçgen) çeker, motor ÜÇGEN.
   - K2 ile K3 hiçbir anda birlikte çekik olamaz (kilitleme testi).
   - Stop → hepsi düşer; termik attır → hepsi düşer.
3. **Hata testleri**: kısa devre, çakışma, osilasyon tespiti.
4. **Regresyon**: `pytest` tüm senaryoları CI'da koşar.

---

## 8. Uygulama Aşamaları (Yol Haritası)

| Aşama | İçerik | Çıktı |
|-------|--------|-------|
| **A1 – Çekirdek** | Eleman modelleri, devre grafı, iletkenlik çözücü, birim testler | GUI'siz çalışan motor |
| **A2 – Zaman ve olaylar** | Zaman röleleri, kontak gecikmesi, olay kaydı, kararlılık denetimi | Komut satırından senaryo koşumu |
| **A3 – Hazır senaryolar** | 10 devrenin JSON tanımı + senaryo testleri | Doğrulanmış kütüphane |
| **A4 – Arayüz (simülasyon)** | Canvas çizim, etkileşim paneli, animasyon, günlük | Kullanılabilir simülatör |
| **A5 – Zaman çizelgesi + rapor** | Timing diagram, CSV/metin rapor | Analiz araçları |
| **A6 – Editör** | Devre kurma, kaydetme, denetleyici entegrasyonu | Tam ürün |
| **A7 – Cila** | Arıza enjeksiyonu, hız kontrolü, README, başlatıcı betikler | Yayına hazır sürüm |

Her aşama kendi içinde çalışır ve test edilir; A1–A3 arayüzden tamamen bağımsızdır.

---

## 9. Riskler ve Kararlar

- **Mantıksal çözüm yeterli mi?** Kumanda devreleri aç/kapa mantığıyla çalıştığı
  için evet; analog analiz gerekirse çözücü katmanı değiştirilebilir (mimari
  buna izin verir).
- **Osilasyonlu devreler**: Yanlış kurulmuş devrelerde sonsuz salınım olabilir;
  yineleme sınırı + uyarı ile güvenli şekilde raporlanır.
- **Sembol çizimi**: IEC 60617 sembolleri Canvas'ta elle çizilecek; her eleman
  tipi için tek bir çizim fonksiyonu yeterli.
