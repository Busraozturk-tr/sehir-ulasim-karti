"""
Akıllı Ulaşım Sistemi - başlatma dosyası.

Çalıştırmak için:  python main.py

Kod yapısı:
    ulasim/kartlar.py  -> Kart sınıfları (soyut sınıf, kalıtım, kapsülleme, çok biçimlilik)
    ulasim/sistem.py   -> Kartları ve işlem geçmişini JSON dosyasında saklayan sistem
    ulasim/arayuz.py   -> Tkinter arayüzü ve hata yönetimi
    tests/             -> Otomatik testler (python -m unittest)
"""
from ulasim.arayuz import calistir

if __name__ == "__main__":
    calistir()
