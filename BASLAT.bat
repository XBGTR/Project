@echo off
rem Kumanda Devresi Simulatoru - Windows baslatici
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo Python bulunamadi. https://www.python.org/downloads/ adresinden kurun
    echo ve kurulumda "Add Python to PATH" secenegini isaretleyin.
    pause
    exit /b 1
)
python -m kumanda_sim.main %*
if errorlevel 1 pause
