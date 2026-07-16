#!/bin/sh
# Kumanda Devresi Simulatoru'nu tek dosyalik uygulamaya derler (Linux/macOS).
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then
    echo "Python bulunamadi." >&2
    exit 1
fi
echo "PyInstaller kuruluyor..."
"$PY" -m pip install --quiet pyinstaller || exit 1
echo "Uygulama derleniyor..."
"$PY" -m PyInstaller --clean --noconfirm kumanda-sim.spec || exit 1
echo
echo "Tamamlandi: dist/KumandaSimulatoru"
