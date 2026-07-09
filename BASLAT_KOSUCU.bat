@echo off
title Minecraft Otomatik Kosucu
cd /d "%~dp0"

rem Python kurulu mu kontrol et
where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo  Python bulunamadi!
    echo  Lutfen once Python kurun: https://www.python.org/downloads/
    echo  Kurulum sirasinda "Add Python to PATH" kutusunu isaretleyin.
    echo.
    pause
    exit /b 1
)

rem Gerekli kutuphane kurulu mu kontrol et, degilse kur
python -c "import pynput" >nul 2>nul
if errorlevel 1 (
    echo Gerekli kutuphane kuruluyor: pynput ...
    python -m pip install pynput
    if errorlevel 1 (
        echo Kutuphane kurulamadi. Internet baglantinizi kontrol edin.
        pause
        exit /b 1
    )
)

python auto_runner.py
pause
