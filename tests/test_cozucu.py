"""Iletkenlik cozucusunun birim testleri."""

from kumanda_sim.model import Devre, Buton, Kontak, Sigorta, Bobin, Lamba
from kumanda_sim.motor import coz, Simulator


def basit_devre():
    """L -- S1(NA) -- b -- K1 bobini -- N"""
    d = Devre(ad="test")
    d.ekle(Buton("S1", {"1": "L", "2": "b"}, kontak="NA"))
    d.ekle(Bobin("K1", {"A1": "b", "A2": "N"}))
    return d.bagla()


def test_acik_buton_yuku_beslemez():
    d = basit_devre()
    sonuc = coz(d)
    assert "K1" not in sonuc.enerjili
    assert not sonuc.kisa_devre


def test_kapali_buton_yuku_besler():
    d = basit_devre()
    d.elemanlar["S1"].basili = True
    sonuc = coz(d)
    assert "K1" in sonuc.enerjili
    assert "b" in sonuc.canli


def test_faz_yokken_hicbir_sey_enerjilenmez():
    d = basit_devre()
    d.elemanlar["S1"].basili = True
    sonuc = coz(d, faz_var=False)
    assert not sonuc.enerjili


def test_paralel_yollardan_biri_yeter():
    d = Devre()
    d.ekle(Buton("S1", {"1": "L", "2": "b"}, kontak="NA"))
    d.ekle(Buton("S2", {"1": "L", "2": "b"}, kontak="NA"))
    d.ekle(Bobin("K1", {"A1": "b", "A2": "N"}))
    d.bagla()
    d.elemanlar["S2"].basili = True
    assert "K1" in coz(d).enerjili


def test_seri_yukler_enerjilenmez():
    # iki bobin seri: ikisi de tam gerilim goremez -> enerjilenmis sayilmaz
    d = Devre()
    d.ekle(Bobin("K1", {"A1": "L", "A2": "o"}))
    d.ekle(Bobin("K2", {"A1": "o", "A2": "N"}))
    d.bagla()
    sonuc = coz(d)
    assert sonuc.enerjili == set()


def test_nk_buton_normalde_iletken():
    d = Devre()
    d.ekle(Buton("S0", {"1": "L", "2": "b"}, kontak="NK"))
    d.ekle(Lamba("H1", {"1": "b", "2": "N"}))
    d.bagla()
    assert "H1" in coz(d).enerjili
    d.elemanlar["S0"].basili = True
    assert "H1" not in coz(d).enerjili


def test_kontak_sahibini_izler():
    d = Devre()
    d.ekle(Buton("S1", {"1": "L", "2": "b"}, kontak="NA"))
    d.ekle(Bobin("K1", {"A1": "b", "A2": "N"}))
    d.ekle(Kontak("K1_h", {"1": "L", "2": "x"}, sahip="K1", kontak="NA"))
    d.ekle(Lamba("H1", {"1": "x", "2": "N"}))
    d.bagla()
    assert "H1" not in coz(d).enerjili
    d.elemanlar["K1"].cekili = True
    assert "H1" in coz(d).enerjili


def test_kisa_devre_tespiti_ve_sigorta():
    d = Devre()
    d.ekle(Sigorta("F1", {"1": "L", "2": "a"}))
    d.ekle(Buton("S1", {"1": "a", "2": "N"}, kontak="NA"))  # yuksuz yol!
    d.bagla()
    sim = Simulator(d)
    sim.bas("S1")
    sim.adim()
    assert not d.elemanlar["F1"].saglam
    assert any("sigortası attı" in o.mesaj for o in sim.olaylar)


def test_sigortasiz_kisa_devre_kritik():
    d = Devre()
    d.ekle(Buton("S1", {"1": "L", "2": "N"}, kontak="NA"))
    d.bagla()
    sim = Simulator(d)
    sim.bas("S1")
    sim.adim()
    assert sim.kritik is not None
    assert not sim.faz_var
