"""PyInstaller giris betigi: paketi mutlak yoldan yukler.

(kumanda_sim/main.py goreli iceri aktarmalar kullandigi icin dogrudan
betik olarak calistirilamaz; derleme bu dosyadan baslar.)
"""

from kumanda_sim.main import main

if __name__ == "__main__":
    main()
