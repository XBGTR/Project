@echo off
rem Kumanda Devresi Simulatoru'nu tek dosyalik Windows uygulamasina (.exe) derler.
rem Gereksinim: Python 3.10+ (python.org kurulumu, PATH'e ekli)
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python bulunamadi. https://www.python.org/downloads/ adresinden kurun.
    pause
    exit /b 1
)

echo PyInstaller kuruluyor...
python -m pip install --quiet pyinstaller
if errorlevel 1 (
    echo PyInstaller kurulamadi.
    pause
    exit /b 1
)

echo Uygulama derleniyor (birkac dakika surebilir)...
python -m PyInstaller --clean --noconfirm kumanda-sim.spec
if errorlevel 1 (
    echo Derleme basarisiz.
    pause
    exit /b 1
)

echo.
echo Tamamlandi: dist\KumandaSimulatoru.exe
echo Bu dosyayi istediginiz yere kopyalayip cift tiklayarak calistirabilirsiniz.
pause
