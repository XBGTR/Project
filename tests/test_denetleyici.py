"""Devre denetleyicisinin testleri."""

import json

from kumanda_sim.dosya import devre_yukle, senaryolari_listele
from kumanda_sim.model import Devre
from kumanda_sim.motor import denetle
from kumanda_sim.motor.denetleyici import kilitli


def enversor_verisi():
    yol = [y for y, _ in senaryolari_listele() if y.name.startswith("04")][0]
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def test_enversor_kilitlemesi_taninir():
    devre = Devre.from_dict(enversor_verisi())
    assert kilitli(devre, "K1", "K2")
    assert kilitli(devre, "K2", "K1")


def test_kilitleme_kaldirilinca_kritik_bulgu():
    veri = enversor_verisi()
    # K2_nk kilit kontagini duz telle degistir: d ve e dugumlerini birlestir
    veri["elemanlar"] = [e for e in veri["elemanlar"] if e["ad"] != "K2_nk"]
    for e in veri["elemanlar"]:
        if e["ad"] == "K1":
            e["uclar"]["A1"] = "d"
    devre = Devre.from_dict(veri)
    assert not kilitli(devre, "K1", "K2")
    bulgular = denetle(devre)
    assert any(b.seviye == "kritik" and "kilitleme" in b.mesaj for b in bulgular)


def test_beslenemeyen_yuk_kritik():
    veri = {
        "elemanlar": [
            {"tip": "buton", "ad": "S1", "kontak": "NA", "uclar": {"1": "L", "2": "b"}},
            {"tip": "bobin", "ad": "K1", "uclar": {"A1": "c", "A2": "N"}},  # b'ye degil c'ye!
        ],
        "cihazlar": [],
    }
    bulgular = denetle(Devre.from_dict(veri))
    assert any(b.seviye == "kritik" and "beslenemiyor" in b.mesaj for b in bulgular)


def test_muhursuz_bobin_bilgi_bulgusu():
    yol = [y for y, _ in senaryolari_listele() if y.name.startswith("01")][0]
    bulgular = denetle(devre_yukle(yol))
    assert any(b.seviye == "bilgi" and "mühür" in b.mesaj for b in bulgular)


def test_temiz_devre():
    yol = [y for y, _ in senaryolari_listele() if y.name.startswith("02")][0]
    bulgular = denetle(devre_yukle(yol))
    assert not [b for b in bulgular if b.seviye == "kritik"]
