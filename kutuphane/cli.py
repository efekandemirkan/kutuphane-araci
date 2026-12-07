"""Komut satırı arayüzü (argparse) ve uygulama giriş noktası."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from kutuphane.cekirdek import (
    gecikenleri_bul,
    gecikme_istatistikleri,
    kitap_ara,
    uye_ceza_ozeti,
)
from kutuphane.menu import menu_calistir
from kutuphane.rapor import (
    atlanan_satir_bilgisi,
    gecikenler_metin_raporu,
    istatistik_metin_raporu,
    json_rapor_verisi_olustur,
    json_rapor_yaz,
    kitap_arama_metin_raporu,
    uye_ceza_metin_raporu,
)
from kutuphane.veri import VeriHatasi, verileri_yukle


def arguman_ayristirici_olustur() -> argparse.ArgumentParser:
    """CLI argümanlarını tanımlayan ArgumentParser nesnesini oluşturur."""
    ayristirici = argparse.ArgumentParser(
        prog="python -m kutuphane",
        description="Kütüphane Yönetim Aracı: gecikme, TL ceza, arama ve JSON rapor.",
    )
    ayristirici.add_argument(
        "--gecikenler",
        action="store_true",
        help="Geciken tüm ödünç kayıtlarını listeler.",
    )
    ayristirici.add_argument(
        "--ceza",
        metavar="UYE_ID",
        help="Belirtilen üyenin gecikme ve toplam TL ceza özetini gösterir (örn. U01).",
    )
    ayristirici.add_argument(
        "--json",
        metavar="DOSYA",
        dest="json_dosya",
        help="Raporu belirtilen JSON dosyasına yazar (örn. rapor.json).",
    )
    ayristirici.add_argument(
        "--ara",
        metavar="SORGU",
        help="Kitap başlığı veya yazar adına göre arama yapar.",
    )
    ayristirici.add_argument(
        "--istatistik",
        action="store_true",
        help="Gecikme özet istatistiklerini gösterir.",
    )
    ayristirici.add_argument(
        "--bugun",
        metavar="YYYY-AA-GG",
        help="Hesaplamada kullanılacak referans tarih (varsayılan: bugünün tarihi).",
    )
    ayristirici.add_argument(
        "--veri-dizini",
        metavar="DIZIN",
        type=Path,
        help="CSV dosyalarının bulunduğu dizin (varsayılan: data/).",
    )
    return ayristirici


def _tarih_cozumle(tarih_metni: str | None) -> date:
    """Opsiyonel ISO tarih metnini date nesnesine çevirir."""
    if tarih_metni is None:
        return date.today()
    try:
        return date.fromisoformat(tarih_metni)
    except ValueError as hata:
        raise ValueError(
            f"Geçersiz tarih biçimi: '{tarih_metni}'. Beklenen biçim: YYYY-AA-GG"
        ) from hata


def calistir(argv: Sequence[str] | None = None) -> int:
    """Uygulamayı verilen CLI argümanlarıyla çalıştırır ve çıkış kodu döndürür."""
    ayristirici = arguman_ayristirici_olustur()
    argumanlar = ayristirici.parse_args(argv)

    try:
        bugun = _tarih_cozumle(argumanlar.bugun)
        veri = verileri_yukle(argumanlar.veri_dizini)
    except (VeriHatasi, ValueError) as hata:
        print(f"Hata: {hata}", file=sys.stderr)
        return 1

    komut_secildi = any(
        [
            argumanlar.gecikenler,
            argumanlar.ceza,
            argumanlar.json_dosya,
            argumanlar.ara is not None,
            argumanlar.istatistik,
        ]
    )

    if not komut_secildi:
        menu_calistir(veri, bugun)
        return 0

    if veri.toplam_atlanan > 0:
        print(atlanan_satir_bilgisi(veri.atlanan_satirlar))

    if argumanlar.gecikenler:
        gecikmeler = gecikenleri_bul(veri.oduncler, veri.uyeler, veri.kitaplar, bugun)
        print(gecikenler_metin_raporu(gecikmeler, bugun))

    if argumanlar.ceza:
        uye_id = argumanlar.ceza.strip().upper()
        try:
            uye, gecikmeler, toplam = uye_ceza_ozeti(
                uye_id, veri.oduncler, veri.uyeler, veri.kitaplar, bugun
            )
        except KeyError as hata:
            print(f"Hata: {hata.args[0]}", file=sys.stderr)
            return 1
        print(uye_ceza_metin_raporu(uye, gecikmeler, toplam, bugun))

    if argumanlar.ara is not None:
        try:
            sonuclar = kitap_ara(veri.kitaplar.values(), argumanlar.ara)
        except ValueError as hata:
            print(f"Hata: {hata}", file=sys.stderr)
            return 1
        print(kitap_arama_metin_raporu(argumanlar.ara, sonuclar))

    if argumanlar.istatistik:
        gecikmeler = gecikenleri_bul(veri.oduncler, veri.uyeler, veri.kitaplar, bugun)
        istatistik = gecikme_istatistikleri(gecikmeler)
        print(istatistik_metin_raporu(istatistik, bugun))

    if argumanlar.json_dosya:
        try:
            rapor_verisi = json_rapor_verisi_olustur(veri, bugun)
            yazilan = json_rapor_yaz(Path(argumanlar.json_dosya), rapor_verisi)
        except OSError as hata:
            print(f"Hata: JSON dosyası yazılamadı: {hata}", file=sys.stderr)
            return 1
        print(f"JSON rapor yazıldı: {yazilan}")

    return 0
