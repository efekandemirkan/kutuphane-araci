"""Etkileşimli konsol menüsü (seç -> işlem -> tekrar döngüsü)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from kutuphane.cekirdek import (
    gecikenleri_bul,
    gecikme_istatistikleri,
    kitap_ara,
    uye_ceza_ozeti,
)
from kutuphane.rapor import (
    atlanan_satir_bilgisi,
    gecikenler_metin_raporu,
    istatistik_metin_raporu,
    json_rapor_verisi_olustur,
    json_rapor_yaz,
    kitap_arama_metin_raporu,
    uye_ceza_metin_raporu,
)
from kutuphane.veri import KutuphaneVerisi


def _menu_yazdir() -> None:
    """Ana menü seçeneklerini ekrana basar."""
    print(
        "\n--- Kütüphane Yönetim Aracı ---\n"
        "1) Geciken ödünçleri listele\n"
        "2) Üye ceza sorgula\n"
        "3) Kitap adına / yazara göre ara\n"
        "4) Gecikme istatistiklerini göster\n"
        "5) JSON rapor oluştur\n"
        "0) Çıkış"
    )


def menu_calistir(veri: KutuphaneVerisi, bugun: date) -> None:
    """Kullanıcı çıkış yapana kadar çalışan etkileşimli menü döngüsü."""
    print(atlanan_satir_bilgisi(veri.atlanan_satirlar))

    while True:
        _menu_yazdir()
        try:
            secim = input("Seçiminiz: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nÇıkış yapılıyor...")
            break

        if secim == "0":
            print("Güle güle!")
            break
        if secim == "1":
            gecikmeler = gecikenleri_bul(
                veri.oduncler, veri.uyeler, veri.kitaplar, bugun
            )
            print("\n" + gecikenler_metin_raporu(gecikmeler, bugun))
        elif secim == "2":
            uye_id = input("Üye ID (örn. U01): ").strip().upper()
            try:
                uye, gecikmeler, toplam = uye_ceza_ozeti(
                    uye_id, veri.oduncler, veri.uyeler, veri.kitaplar, bugun
                )
            except KeyError as hata:
                print(f"\nHata: {hata.args[0]}")
            else:
                print("\n" + uye_ceza_metin_raporu(uye, gecikmeler, toplam, bugun))
        elif secim == "3":
            sorgu = input("Aranacak kitap adı veya yazar: ").strip()
            try:
                sonuclar = kitap_ara(veri.kitaplar.values(), sorgu)
            except ValueError as hata:
                print(f"\nHata: {hata}")
            else:
                print("\n" + kitap_arama_metin_raporu(sorgu, sonuclar))
        elif secim == "4":
            gecikmeler = gecikenleri_bul(
                veri.oduncler, veri.uyeler, veri.kitaplar, bugun
            )
            istatistik = gecikme_istatistikleri(gecikmeler)
            print("\n" + istatistik_metin_raporu(istatistik, bugun))
        elif secim == "5":
            yol_metin = input("JSON dosya yolu [rapor.json]: ").strip() or "rapor.json"
            try:
                rapor_verisi = json_rapor_verisi_olustur(veri, bugun)
                yazilan = json_rapor_yaz(Path(yol_metin), rapor_verisi)
            except OSError as hata:
                print(f"\nDosya yazma hatası: {hata}")
            else:
                print(f"\nJSON rapor oluşturuldu: {yazilan}")
        else:
            print("\nGeçersiz seçim. Lütfen 0 ile 5 arasında bir değer girin.")
