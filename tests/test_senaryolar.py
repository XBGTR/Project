"""Hazir senaryolarin davranis testleri.

Her senaryo GUI olmadan, dogrudan simulasyon motoru uzerinden kosturulur
ve beklenen olay dizisi dogrulanir.
"""

import pytest

from kumanda_sim.dosya import devre_yukle, senaryolari_listele
from kumanda_sim.motor import Simulator, denetle


def sim_yap(no, dt=0.05):
    yollar = [y for y, _ in senaryolari_listele() if y.name.startswith(f"{no:02d}")]
    assert yollar, f"{no:02d} numarali senaryo dosyasi bulunamadi"
    return Simulator(devre_yukle(yollar[0]), dt=dt)


def bas_birak(sim, ad, tut=0.3, bekle=0.3):
    sim.bas(ad)
    sim.calistir(tut)
    sim.birak(ad)
    sim.calistir(bekle)


def motor(sim, ad="M1"):
    return sim.devre.cihazlar[ad]


def cekili(sim, ad):
    return sim.devre.elemanlar[ad].cekili


def test_tum_senaryolar_yukleniyor_ve_denetimden_geciyor():
    yollar = senaryolari_listele()
    assert len(yollar) == 10
    for yol, _ in yollar:
        devre = devre_yukle(yol)
        bulgular = denetle(devre)
        kritikler = [b for b in bulgular if b.seviye == "kritik"]
        assert not kritikler, f"{yol.name}: {[str(b) for b in kritikler]}"


def test_01_kesik_calistirma():
    sim = sim_yap(1)
    assert motor(sim).durum == "DURUYOR"
    sim.bas("S1")
    sim.calistir(0.3)
    assert motor(sim).durum == "ÇALIŞIYOR"
    sim.birak("S1")
    sim.calistir(0.3)
    assert motor(sim).durum == "DURUYOR"  # muhur yok, birakinca durur


def test_02_surekli_calistirma_ve_lambalar():
    sim = sim_yap(2)
    assert sim.devre.elemanlar["H2"].yaniyor  # dururken kirmizi
    bas_birak(sim, "S1")
    assert motor(sim).durum == "ÇALIŞIYOR"     # muhurledi
    assert sim.devre.elemanlar["H1"].yaniyor and not sim.devre.elemanlar["H2"].yaniyor
    bas_birak(sim, "S0")
    assert motor(sim).durum == "DURUYOR"
    assert sim.devre.elemanlar["H2"].yaniyor


def test_02_termik_atinca_motor_durur_ve_start_etkisiz():
    sim = sim_yap(2)
    bas_birak(sim, "S1")
    sim.termik_attir("F2")
    sim.calistir(0.3)
    assert motor(sim).durum == "DURUYOR"
    bas_birak(sim, "S1")
    assert motor(sim).durum == "DURUYOR"
    sim.termik_kur("F2")
    bas_birak(sim, "S1")
    assert motor(sim).durum == "ÇALIŞIYOR"


def test_02_asiri_yuk_termigi_attirir():
    sim = sim_yap(2)
    bas_birak(sim, "S1")
    sim.asiri_yuk("M1")
    sim.calistir(2.5)
    assert sim.devre.cihazlar["F2"].atik
    assert motor(sim).durum == "DURUYOR"


def test_03_iki_yerden_kumanda():
    sim = sim_yap(3)
    bas_birak(sim, "S2")
    assert motor(sim).durum == "ÇALIŞIYOR"
    bas_birak(sim, "S3")
    assert motor(sim).durum == "DURUYOR"
    bas_birak(sim, "S1")
    assert motor(sim).durum == "ÇALIŞIYOR"
    bas_birak(sim, "S0")
    assert motor(sim).durum == "DURUYOR"


def _cakisma_yok(sim, a, b, sure):
    adimlar = int(sure / sim.dt)
    for _ in range(adimlar):
        sim.adim()
        assert not (cekili(sim, a) and cekili(sim, b)), \
            f"t={sim.t:.2f}: {a} ve {b} ayni anda cekili!"


def test_04_enversor_yon_degistirme_ve_kilitleme():
    sim = sim_yap(4)
    bas_birak(sim, "S1")
    assert motor(sim).durum == "İLERİ"
    # motor donerken geri butonuna bas: cakismadan yon degistirmeli
    sim.bas("S2")
    _cakisma_yok(sim, "K1", "K2", 0.5)
    sim.birak("S2")
    sim.calistir(0.3)
    assert motor(sim).durum == "GERİ"
    assert motor(sim).ariza is None
    bas_birak(sim, "S0")
    assert motor(sim).durum == "DURUYOR"


def test_05_yildiz_ucgen_gecisi():
    sim = sim_yap(5)
    bas_birak(sim, "S1")
    assert motor(sim).durum == "YILDIZ"
    _cakisma_yok(sim, "K2", "K3", 5.5)
    assert motor(sim).durum == "ÜÇGEN"
    bas_birak(sim, "S0")
    assert motor(sim).durum == "DURUYOR"


def test_06_sirali_calistirma():
    sim = sim_yap(6)
    bas_birak(sim, "S1")
    assert motor(sim, "M1").durum == "ÇALIŞIYOR"
    assert motor(sim, "M2").durum == "DURUYOR"
    sim.calistir(4.5)
    assert motor(sim, "M2").durum == "ÇALIŞIYOR"
    bas_birak(sim, "S0")
    assert motor(sim, "M1").durum == "DURUYOR"
    assert motor(sim, "M2").durum == "DURUYOR"


def test_06_ikinci_motorun_termigi_yalniz_onu_durdurur():
    sim = sim_yap(6)
    bas_birak(sim, "S1")
    sim.calistir(4.5)
    sim.termik_attir("F3")
    sim.calistir(0.3)
    assert motor(sim, "M1").durum == "ÇALIŞIYOR"
    assert motor(sim, "M2").durum == "DURUYOR"


def test_07_otomatik_enversor_gidip_gelir():
    sim = sim_yap(7)
    bas_birak(sim, "S1")
    assert motor(sim).durum == "İLERİ"
    _cakisma_yok(sim, "K1", "K2", 2.5)   # konum 50 -> 100 (hiz 30)
    assert motor(sim).durum == "GERİ"
    _cakisma_yok(sim, "K1", "K2", 4.0)   # konum 100 -> 0
    assert motor(sim).durum == "İLERİ"   # tekrar dondu
    assert motor(sim).ariza is None
    bas_birak(sim, "S0")
    assert motor(sim).durum == "DURUYOR"


def test_08_dinamik_frenleme():
    sim = sim_yap(8)
    bas_birak(sim, "S1")
    assert motor(sim).durum == "ÇALIŞIYOR"
    sim.bas("S0")
    sim.calistir(0.3)
    sim.birak("S0")
    assert motor(sim).durum == "FRENLEME"
    _cakisma_yok(sim, "K1", "K2", 3.5)
    assert motor(sim).durum == "DURUYOR"


def test_08_ilk_aciliste_fren_cekmez():
    sim = sim_yap(8)
    sim.calistir(0.5)
    assert motor(sim).durum == "DURUYOR"
    assert not cekili(sim, "K2")


def test_09_rotor_direncli_kademeler():
    sim = sim_yap(9)
    bas_birak(sim, "S1")
    assert motor(sim).durum == "DİRENÇLİ YOL ALIYOR (KADEME 0)"
    sim.calistir(3.2)
    assert motor(sim).durum == "DİRENÇLİ YOL ALIYOR (KADEME 1)"
    sim.calistir(3.2)
    assert motor(sim).durum == "TAM YOLDA"
    bas_birak(sim, "S0")
    assert motor(sim).durum == "DURUYOR"


def test_10_sinyalizasyon():
    sim = sim_yap(10)
    lamba = lambda ad: sim.devre.elemanlar[ad].yaniyor
    sim.calistir(0.2)
    assert lamba("H2") and not lamba("H1") and not lamba("H3")
    bas_birak(sim, "S1")
    assert lamba("H1") and not lamba("H2")
    sim.termik_attir("F2")
    sim.calistir(0.3)
    assert lamba("H3") and lamba("H2") and not lamba("H1")
    sim.termik_kur("F2")
    sim.calistir(0.3)
    assert not lamba("H3")


def test_sifirla_baslangica_doner():
    sim = sim_yap(2)
    bas_birak(sim, "S1")
    sim.sifirla()
    assert sim.t == 0.0
    assert motor(sim).durum == "DURUYOR"
    assert not sim.olaylar
