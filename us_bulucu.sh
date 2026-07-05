#!/usr/bin/env bash
# Minecraft Us Bulucu - Linux/macOS baslatici
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 bulunamadi! Kur: https://www.python.org/downloads/"
    exit 1
fi

if ! command -v node >/dev/null 2>&1; then
    echo "Node.js bulunamadi! Canli sunucu botu icin gerekli."
    echo "Kur: https://nodejs.org/  (LTS surumu)"
    exit 1
fi

echo "Python kutuphaneleri kontrol ediliyor..."
python3 -m pip install --user -r requirements.txt

echo "Node.js kutuphaneleri kontrol ediliyor (npm install)..."
if ! npm install; then
    echo "npm install basarisiz. Internet baglantinizi kontrol edin."
    exit 1
fi

python3 us_bulucu.py
