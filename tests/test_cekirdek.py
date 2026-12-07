"""Çekirdek saf iş mantığı fonksiyonları için birim testleri."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from kutuphane.cekirdek import (
    ceza_hesapla,
    gecikenleri_bul,
    gecikme_gunu_hesapla,
    gecikme_istatistikleri,
    kitap_ara,
    uye_ceza_ozeti,
)
from kutuphane.model import Kitap, Odunc, Uye


@pytest.mark.parametrize(
    ("alis_tarihi", "bugun", "gun_limiti", "beklenen"),
    [
        (date(2026, 11, 1), date(2026, 11, 1), 14, 0),
        (date(2026, 11, 1), date(2026, 11, 15), 14, 0),
        (date(2026, 11, 1), date(2026, 11, 16), 14, 1),
        (date(2026, 11, 1), date(2026, 11, 25), 14, 10),
        (date(2026, 11, 1), date(2026, 11, 10), 7, 2),
    ],
)
def test_gecikme_gunu_hesapla(
    alis_tarihi: date,
    bugun: date,
    gun_limiti: int,
    beklenen: int,
) -> None:
    """Farklı tarih ve gün limiti senaryolarında gecikme gününü doğrular."""
    assert gecikme_gunu_hesapla(alis_tarihi, bugun, gun_limiti) == beklenen


@pytest.mark.parametrize(
    ("gecikme_gunu", "gunluk_ucret", "beklenen"),
    [
        (0, Decimal("2.50"), Decimal("0.00")),
        (1, Decimal("2.50"), Decimal("2.50")),
        (4, Decimal("2.50"), Decimal("10.00")),
        (7, Decimal("2.50"), Decimal("17.50")),
        (3, Decimal("3.335"), Decimal("10.01")),
    ],
)
def test_ceza_hesapla_decimal(
    gecikme_gunu: int,
    gunluk_ucret: Decimal,
    beklenen: Decimal,
) -> None:
    """TL ceza hesabının Decimal tipinde ve 2 ondalıkla döndüğünü doğrular."""
    sonuc = ceza_hesapla(gecikme_gunu, gunluk_ucret)
    assert isinstance(sonuc, Decimal)
    assert sonuc == beklenen
    assert f"{sonuc:.2f}" == f"{beklenen:.2f}"


def test_gecikme_gunu_hata_durumlari() -> None:
    """Negatif limit veya alış tarihinden önceki bugun için ValueError bekler."""
    with pytest.raises(ValueError, match="negatif"):
        gecikme_gunu_hesapla(date(2026, 11, 10), date(2026, 11, 20), gun_limiti=-1)

    with pytest.raises(ValueError, match="önce olamaz"):
        gecikme_gunu_hesapla(date(2026, 11, 20), date(2026, 11, 10), gun_limiti=14)


def test_ceza_hesapla_hata_durumlari() -> None:
    """Negatif gün, negatif ücret ve float kullanımında istisna fırlatır."""
    with pytest.raises(ValueError, match="Gecikme günü"):
        ceza_hesapla(-3)

    with pytest.raises(ValueError, match="Günlük ücret"):
        ceza_hesapla(3, Decimal("-1.00"))

    with pytest.raises(TypeError, match="Decimal"):
        ceza_hesapla(3, 2.50)  # type: ignore[arg-type]


def test_uye_ceza_ozeti_ve_bilinmeyen_uye() -> None:
    """Üye ceza özetini ve bilinmeyen üye hatasını doğrular."""
    uyeler = {"U01": Uye("U01", "Ayşe Yılmaz", "ayse@ornek.edu.tr")}
    kitaplar = {"K01": Kitap("K01", "Tutunamayanlar", "Oğuz Atay", 2)}
    oduncler = [
        Odunc("O01", "U01", "K01", date(2026, 11, 1), None, 14),
    ]

    uye, gecikmeler, toplam = uye_ceza_ozeti(
        "U01", oduncler, uyeler, kitaplar, bugun=date(2026, 11, 20)
    )
    assert uye.uye_id == "U01"
    assert len(gecikmeler) == 1
    assert gecikmeler[0].gecikme_gunu == 5
    assert toplam == Decimal("12.50")

    with pytest.raises(KeyError, match="U99"):
        uye_ceza_ozeti("U99", oduncler, uyeler, kitaplar, bugun=date(2026, 11, 20))


def test_kitap_ara_ve_bos_sorgu() -> None:
    """Serbest ek özellik olan kitap arama fonksiyonunu doğrular."""
    kitaplar = [
        Kitap("K01", "Tutunamayanlar", "Oğuz Atay", 3),
        Kitap("K02", "Python ile Programlama", "Ahmet Yıldız", 5),
        Kitap("K03", "Suç ve Ceza", "Fyodor Dostoyevski", 2),
    ]

    baslik_eslesme = kitap_ara(kitaplar, "python")
    assert [k.kitap_id for k in baslik_eslesme] == ["K02"]

    yazar_eslesme = kitap_ara(kitaplar, "atay")
    assert [k.kitap_id for k in yazar_eslesme] == ["K01"]

    with pytest.raises(ValueError, match="boş olamaz"):
        kitap_ara(kitaplar, "   ")


def test_gecikme_istatistikleri() -> None:
    """Ortalama gecikme, toplam ceza ve en çok geciken üye hesabını doğrular."""
    uyeler = {
        "U01": Uye("U01", "Ayşe Yılmaz", "ayse@ornek.edu.tr"),
        "U02": Uye("U02", "Mehmet Demir", "mehmet@ornek.edu.tr"),
    }
    kitaplar = {"K01": Kitap("K01", "Suç ve Ceza", "Dostoyevski", 2)}
    oduncler = [
        Odunc("O01", "U01", "K01", date(2026, 11, 1), None, 14),
        Odunc("O02", "U02", "K01", date(2026, 11, 10), None, 14),
    ]

    gecikmeler = gecikenleri_bul(oduncler, uyeler, kitaplar, bugun=date(2026, 11, 26))
    istatistik = gecikme_istatistikleri(gecikmeler)

    assert istatistik["toplam_geciken"] == 2
    assert istatistik["toplam_ceza_tl"] == Decimal("32.50")
    assert istatistik["ortalama_gecikme_gunu"] == Decimal("6.50")
    assert istatistik["en_cok_geciken_uye"] == "U01 - Ayşe Yılmaz (11 gün)"
