@echo off
title Minecraft Us Bulucu
cd /d "%~dp0"

rem Python kurulu mu?
where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo  Python bulunamadi!
    echo  Kur: https://www.python.org/downloads/  ("Add Python to PATH" isaretleyin^)
    echo.
    pause
    exit /b 1
)

rem Node.js kurulu mu? (canli bot icin gerekli)
where node >nul 2>nul
if errorlevel 1 (
    echo.
    echo  Node.js bulunamadi! Canli sunucu botu icin gerekli.
    echo  Kur: https://nodejs.org/  (LTS surumu^)
    echo.
    pause
    exit /b 1
)

echo Python kutuphaneleri kontrol ediliyor...
python -m pip install -r requirements.txt

echo Node.js kutuphaneleri kontrol ediliyor (npm install)...
call npm install
if errorlevel 1 (
    echo npm install basarisiz. Internet baglantinizi kontrol edin.
    pause
    exit /b 1
)

python us_bulucu.py
pause
