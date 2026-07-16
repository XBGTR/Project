"""Simulasyon raporu: olay dokumu (metin) ve sinyal gecmisi (CSV)."""

import csv


def rapor_metni(sim):
    """Olay gunlugu + son durumdan okunur bir rapor uretir."""
    satirlar = [
        f"KUMANDA DEVRESİ SİMÜLASYON RAPORU",
        f"Devre : {sim.devre.ad}",
        f"Süre  : {sim.t:.2f} s   (adım: {sim.dt*1000:.0f} ms)",
        "",
        "SON DURUM",
        "-" * 40,
        sim.durum_ozeti(),
        "",
        "OLAY GÜNLÜĞÜ",
        "-" * 40,
    ]
    for olay in sim.olaylar:
        onek = {"bilgi": "  ", "uyari": "! ", "kritik": "!!"}.get(olay.seviye, "  ")
        satirlar.append(f"{onek}{olay}")
    if not sim.olaylar:
        satirlar.append("(olay yok)")
    return "\n".join(satirlar)


def gecmisi_csv_yaz(sim, yol):
    """Sinyal degisim gecmisini CSV'ye yazar: zaman, eleman, durum."""
    with open(yol, "w", newline="", encoding="utf-8") as f:
        y = csv.writer(f)
        y.writerow(["zaman_s", "eleman", "durum"])
        kayitlar = []
        for ad, seri in sim.gecmis.items():
            for t, deger in seri:
                kayitlar.append((t, ad, deger))
        for t, ad, deger in sorted(kayitlar):
            y.writerow([f"{t:.3f}", ad, deger])
    return yol
