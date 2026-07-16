"""Eleman davranislarinin birim testleri (bobin gecikmesi, zaman roleleri, osilasyon)."""

from kumanda_sim.model import Devre, Buton, Kontak, Bobin, ZamanRolesi
from kumanda_sim.motor import Simulator


def muhurlu_devre():
    """Klasik muhurleme: S0(NK) - S1(NA) // K1_m - K1 bobini."""
    d = Devre()
    d.ekle(Buton("S0", {"1": "L", "2": "b"}, kontak="NK"))
    d.ekle(Buton("S1", {"1": "b", "2": "c"}, kontak="NA"))
    d.ekle(Kontak("K1_m", {"1": "b", "2": "c"}, sahip="K1", kontak="NA"))
    d.ekle(Bobin("K1", {"A1": "c", "A2": "N"}))
    return d.bagla()


def test_bobin_cekme_gecikmesi():
    sim = Simulator(muhurlu_devre(), dt=0.01)
    sim.bas("S1")
    sim.adim()  # 10 ms: gecikme (20 ms) dolmadi
    assert not sim.devre.elemanlar["K1"].cekili
    sim.adim()  # 20 ms: ceker
    assert sim.devre.elemanlar["K1"].cekili


def test_muhurleme_butonu_birakinca_tutar():
    sim = Simulator(muhurlu_devre())
    sim.bas("S1")
    sim.calistir(0.3)
    sim.birak("S1")
    sim.calistir(0.3)
    assert sim.devre.elemanlar["K1"].cekili
    sim.bas("S0")
    sim.calistir(0.3)
    assert not sim.devre.elemanlar["K1"].cekili


def test_kalici_buton_toggle():
    d = Devre()
    d.ekle(Buton("A1", {"1": "L", "2": "b"}, kontak="NA", kalici=True))
    d.ekle(Bobin("K1", {"A1": "b", "A2": "N"}))
    d.bagla()
    sim = Simulator(d)
    sim.bas("A1"); sim.birak("A1"); sim.calistir(0.2)
    assert d.elemanlar["K1"].cekili
    sim.bas("A1"); sim.birak("A1"); sim.calistir(0.2)
    assert not d.elemanlar["K1"].cekili


def test_mekanik_grup_birlikte_basilir():
    d = Devre()
    d.ekle(Buton("S1", {"1": "L", "2": "a"}, kontak="NA", grup="S1"))
    d.ekle(Buton("S1k", {"1": "L", "2": "b"}, kontak="NK", grup="S1"))
    d.ekle(Bobin("K1", {"A1": "a", "A2": "N"}))
    d.ekle(Bobin("K2", {"A1": "b", "A2": "N"}))
    d.bagla()
    sim = Simulator(d)
    sim.calistir(0.2)
    assert not d.elemanlar["K1"].cekili and d.elemanlar["K2"].cekili
    sim.bas("S1")
    sim.calistir(0.2)
    assert d.elemanlar["K1"].cekili and not d.elemanlar["K2"].cekili


def zamanli_devre(calisma, sure=0.5):
    d = Devre()
    d.ekle(Buton("S1", {"1": "L", "2": "b"}, kontak="NA", kalici=True))
    d.ekle(ZamanRolesi("ZR", {"1": "b", "2": "N"}, sure=sure, calisma=calisma))
    d.ekle(Kontak("ZR_na", {"1": "L", "2": "c"}, sahip="ZR", kontak="NA"))
    d.ekle(Bobin("K1", {"A1": "c", "A2": "N"}))
    return d.bagla()


def test_duz_zaman_rolesi():
    sim = Simulator(zamanli_devre("duz", sure=0.5))
    sim.bas("S1")
    sim.calistir(0.3)
    assert not sim.devre.elemanlar["ZR"].kontak_etkin
    sim.calistir(0.4)  # toplam 0.7 s > 0.5 s
    assert sim.devre.elemanlar["ZR"].kontak_etkin
    assert sim.devre.elemanlar["K1"].cekili
    sim.bas("S1")  # kalici butonu kapat -> enerji kesilir, kontak aninda doner
    sim.calistir(0.2)
    assert not sim.devre.elemanlar["ZR"].kontak_etkin
    assert not sim.devre.elemanlar["K1"].cekili


def test_ters_zaman_rolesi():
    sim = Simulator(zamanli_devre("ters", sure=0.5))
    sim.bas("S1")
    sim.calistir(0.2)
    assert sim.devre.elemanlar["ZR"].kontak_etkin  # aninda cekti
    sim.bas("S1")  # enerjiyi kes
    sim.calistir(0.3)
    assert sim.devre.elemanlar["ZR"].kontak_etkin  # hala tutuyor
    sim.calistir(0.4)  # 0.7 s > 0.5 s
    assert not sim.devre.elemanlar["ZR"].kontak_etkin


def test_osilasyon_uyarisi():
    # bobin kendi NK kontagi uzerinden besleniyor -> vizir gibi salinir
    d = Devre()
    d.ekle(Kontak("K1_nk", {"1": "L", "2": "b"}, sahip="K1", kontak="NK"))
    d.ekle(Bobin("K1", {"A1": "b", "A2": "N"}))
    d.bagla()
    sim = Simulator(d)
    sim.calistir(2.0)
    assert any("OSİLASYON" in o.mesaj for o in sim.olaylar)


def test_kontak_yapistirma_arizasi():
    sim = Simulator(muhurlu_devre())
    sim.kontak_yapistir("K1_m")
    sim.calistir(0.2)
    assert sim.devre.elemanlar["K1"].cekili  # start'a basilmadan cekti!
    sim.bas("S0")
    sim.calistir(0.2)
    assert not sim.devre.elemanlar["K1"].cekili  # stop yine keser
