#!/usr/bin/env bash
# Minecraft Enderman Farmı - Linux/macOS başlatıcı
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
    echo "Python 3 bulunamadı! Lütfen önce Python kurun."
    exit 1
fi

if ! python3 -c "import pynput" >/dev/null 2>&1; then
    echo "Gerekli kütüphane kuruluyor: pynput ..."
    python3 -m pip install --user pynput || {
        echo "Kütüphane kurulamadı. İnternet bağlantınızı kontrol edin."
        exit 1
    }
fi

python3 enderman_farm.py
