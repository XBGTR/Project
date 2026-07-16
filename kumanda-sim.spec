# -*- mode: python ; coding: utf-8 -*-
# PyInstaller derleme tanimi: tek dosyalik masaustu uygulamasi uretir.
#   python -m PyInstaller --clean --noconfirm kumanda-sim.spec
# Cikti: dist/KumandaSimulatoru(.exe)

import sys

a = Analysis(
    ["baslatici.py"],
    pathex=[],
    binaries=[],
    datas=[
        # hazir senaryolar pakete gomulur
        ("kumanda_sim/senaryolar", "kumanda_sim/senaryolar"),
    ],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="KumandaSimulatoru",
    debug=False,
    strip=False,
    upx=False,
    console=False,          # pencereli uygulama (Windows'ta konsol acilmaz)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    icon=None,
)
