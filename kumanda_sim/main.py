"""Giris noktasi.

  python -m kumanda_sim.main                 -> grafik arayuzu acar
  python -m kumanda_sim.main --listele       -> hazir senaryolari listeler
  python -m kumanda_sim.main --kos 5         -> 5 no'lu senaryoyu basliksiz
                                                (GUI'siz) kosturur, raporu basar
  python -m kumanda_sim.main --kos 5 --sure 8 --csv cikti.csv
"""

import argparse
import sys

from .dosya import devre_yukle, senaryolari_listele, rapor_metni, gecmisi_csv_yaz
from .model.elemanlar import Buton
from .motor import Simulator, denetle


def _senaryo_yolu(no):
    for yol, _ in senaryolari_listele():
        if yol.name.startswith(f"{no:02d}"):
            return yol
    raise SystemExit(f"{no:02d} numaralı senaryo bulunamadı (--listele ile bakın)")


def basliksiz_kos(no, sure, csv_yolu=None):
    """GUI olmadan demo kosum: start butonuna basar, olaylari basar."""
    devre = devre_yukle(_senaryo_yolu(no))
    print(f"— {devre.ad} —")
    for b in denetle(devre):
        print(f"  denetim: {b}")
    sim = Simulator(devre)

    # senaryonun ilk NA start butonunu bul ve bas
    start = next((e for e in devre.elemanlar.values()
                  if isinstance(e, Buton) and e.kontak == "NA"), None)
    if start is not None:
        sim.bas(start.ad)
        sim.calistir(0.3)
        sim.birak(start.ad)
    sim.calistir(max(0.0, sure - 0.3))

    print(rapor_metni(sim))
    if csv_yolu:
        gecmisi_csv_yaz(sim, csv_yolu)
        print(f"\nSinyal geçmişi yazıldı: {csv_yolu}")


def _konsolu_hazirla():
    """Windows konsolu (cp1252 vb.) Türkçe karakterlerde çökmesin;
    pencereli (konsolsuz) derlemede stdout hiç olmayabilir."""
    import io, os
    for ad in ("stdout", "stderr"):
        akis = getattr(sys, ad)
        if akis is None:
            setattr(sys, ad, io.TextIOWrapper(
                open(os.devnull, "wb"), encoding="utf-8"))
        elif hasattr(akis, "reconfigure"):
            try:
                akis.reconfigure(errors="replace")
            except (ValueError, OSError):
                pass


def main(argv=None):
    _konsolu_hazirla()
    parser = argparse.ArgumentParser(
        prog="kumanda_sim", description="Kumanda devresi simülatörü")
    parser.add_argument("--listele", action="store_true",
                        help="hazır senaryoları listele")
    parser.add_argument("--kos", type=int, metavar="NO",
                        help="senaryoyu GUI olmadan koştur (demo)")
    parser.add_argument("--sure", type=float, default=10.0,
                        help="başlıksız koşum süresi (s, varsayılan 10)")
    parser.add_argument("--csv", metavar="DOSYA",
                        help="başlıksız koşumda sinyal geçmişini CSV'ye yaz")
    args = parser.parse_args(argv)

    if args.listele:
        for yol, ad in senaryolari_listele():
            print(f"{yol.name:40s} {ad}")
        return

    if args.kos is not None:
        basliksiz_kos(args.kos, args.sure, args.csv)
        return

    try:
        import tkinter  # noqa: F401
    except ImportError:
        print("tkinter bulunamadı. Grafik arayüz için python3-tk paketini kurun\n"
              "(örn. Ubuntu: sudo apt install python3-tk) ya da GUI'siz demo için\n"
              "  python -m kumanda_sim.main --kos 2", file=sys.stderr)
        raise SystemExit(1)
    from .arayuz.uygulama import calistir
    calistir()


if __name__ == "__main__":
    main()
