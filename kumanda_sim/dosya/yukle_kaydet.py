"""Devre dosyalarini (.kdev.json) okuma/yazma ve dogrulama."""

import json
from pathlib import Path

from ..model.devre import Devre

SENARYO_KLASORU = Path(__file__).resolve().parent.parent / "senaryolar"
UZANTI = ".kdev.json"


def dogrula(veri):
    """JSON verisinde temel sema hatalarini yakala (anlasilir mesajlarla)."""
    if not isinstance(veri, dict):
        raise ValueError("Devre dosyası bir JSON nesnesi olmalı")
    adlar = set()
    for ev in veri.get("elemanlar", []) + veri.get("cihazlar", []):
        ad = ev.get("ad")
        if not ad:
            raise ValueError(f"Adsız eleman: {ev!r}")
        if ad in adlar:
            raise ValueError(f"'{ad}' adı birden fazla kez kullanılmış")
        adlar.add(ad)
    for ev in veri.get("elemanlar", []):
        uclar = ev.get("uclar")
        if not isinstance(uclar, dict) or len(uclar) != 2:
            raise ValueError(f"{ev.get('ad')}: 'uclar' tam iki uç içermeli")
    return veri


def devre_yukle(yol):
    yol = Path(yol)
    with open(yol, encoding="utf-8") as f:
        veri = json.load(f)
    dogrula(veri)
    devre = Devre.from_dict(veri)
    if not devre.ad:
        devre.ad = yol.name.replace(UZANTI, "")
    return devre


def devre_kaydet(devre, yol):
    yol = Path(yol)
    yol.parent.mkdir(parents=True, exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(devre.to_dict(), f, ensure_ascii=False, indent=2)
    return yol


def senaryolari_listele(klasor=None):
    """Hazir senaryo dosyalarini sirali listeler: [(yol, ad), ...]"""
    klasor = Path(klasor) if klasor else SENARYO_KLASORU
    sonuc = []
    for yol in sorted(klasor.glob(f"*{UZANTI}")):
        try:
            with open(yol, encoding="utf-8") as f:
                ad = json.load(f).get("ad") or yol.name
        except (OSError, json.JSONDecodeError):
            ad = f"{yol.name} (BOZUK)"
        sonuc.append((yol, ad))
    return sonuc
