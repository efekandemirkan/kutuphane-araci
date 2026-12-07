"""Kütüphane Yönetim Aracı paketi.

Katmanlı mimari:
- model: Veri sınıfları (Uye, Kitap, Odunc)
- cekirdek: Saf iş mantığı (gecikme, ceza, arama, istatistik)
- veri: CSV okuma, doğrulama ve hata yönetimi
- rapor: Metin ve JSON rapor üretimi
- menu: Etkileşimli konsol menüsü
- cli: Komut satırı arayüzü (argparse)
"""

__version__ = "1.0.0"
