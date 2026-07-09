@echo off
title Makro Kaydedici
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

rem Tkinter var mi kontrol et (standart Python kurulumunda vardir)
python -c "import tkinter" >nul 2>nul
if errorlevel 1 (
    echo Tkinter bulunamadi. Python'u python.org kurulumuyla yukleyin
    echo ve kurulumda "tcl/tk and IDLE" secenegi isaretli olsun.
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

python makro.py
pause
