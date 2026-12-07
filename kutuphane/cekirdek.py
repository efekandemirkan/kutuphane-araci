"""Saf iş mantığı: gecikme günü, Decimal TL ceza, kitap arama ve istatistikler.

Bu modül hiçbir dosya okuma/yazma veya ekrana yazdırma işlemi içermez.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from kutuphane.model import GecikmeKaydi, Kitap, Odunc, Uye

VARSAYILAN_GUN_LIMITI: int = 14
GUNLUK_CEZA_TL: Decimal = Decimal("2.50")
IKI_ONDALIK: Decimal = Decimal("0.01")


def gecikme_gunu_hesapla(
    alis_tarihi: date,
    bugun: date,
    gun_limiti: int = VARSAYILAN_GUN_LIMITI,
) -> int:
    """Alış tarihi ve referans tarihine göre gecikme gününü hesaplar.

    Formül: max(0, (bugun - alis_tarihi) - gun_limiti)
    """
    if gun_limiti < 0:
        raise ValueError("Gün limiti negatif olamaz.")
    if bugun < alis_tarihi:
        raise ValueError("Referans tarihi alış tarihinden önce olamaz.")

    gecen_gun = (bugun - alis_tarihi).days
    return max(0, gecen_gun - gun_limiti)


def ceza_hesapla(
    gecikme_gunu: int,
    gunluk_ucret: Decimal = GUNLUK_CEZA_TL,
) -> Decimal:
    """Gecikme gününe göre TL ceza tutarını Decimal (2 ondalık) olarak hesaplar.

    Formül: gecikme_gunu * 2.50 TL
    """
    if not isinstance(gunluk_ucret, Decimal):
        raise TypeError("Günlük ücret Decimal tipinde olmalıdır (float kullanılamaz).")
    if gecikme_gunu < 0:
        raise ValueError("Gecikme günü negatif olamaz.")
    if gunluk_ucret < Decimal("0"):
        raise ValueError("Günlük ücret negatif olamaz.")

    tutar = Decimal(gecikme_gunu) * gunluk_ucret
    return tutar.quantize(IKI_ONDALIK, rounding=ROUND_HALF_UP)


def odunc_gecikme_ve_ceza(
    odunc: Odunc,
    bugun: date,
    gunluk_ucret: Decimal = GUNLUK_CEZA_TL,
) -> tuple[int, Decimal]:
    """Tek bir ödünç kaydı için (gecikme_gunu, ceza_tl) ikilisini döndürür."""
    referans = odunc.referans_tarihi(bugun)
    gecikme = gecikme_gunu_hesapla(odunc.alis_tarihi, referans, odunc.gun_limiti)
    ceza = ceza_hesapla(gecikme, gunluk_ucret)
    return gecikme, ceza


def gecikenleri_bul(
    oduncler: Iterable[Odunc],
    uyeler: Mapping[str, Uye],
    kitaplar: Mapping[str, Kitap],
    bugun: date,
    sadece_aktif: bool = False,
) -> list[GecikmeKaydi]:
    """Gecikmesi bulunan tüm ödünç kayıtlarını azalan gecikme gününe göre listeler."""
    sonuc: list[GecikmeKaydi] = []
    for odunc in oduncler:
        if sadece_aktif and not odunc.aktif_mi():
            continue
        gecikme, ceza = odunc_gecikme_ve_ceza(odunc, bugun)
        if gecikme > 0:
            uye = uyeler.get(odunc.uye_id)
            kitap = kitaplar.get(odunc.kitap_id)
            sonuc.append(
                GecikmeKaydi(
                    odunc=odunc,
                    uye_ad=uye.ad_soyad if uye else f"Bilinmeyen Üye ({odunc.uye_id})",
                    kitap_baslik=(
                        kitap.baslik if kitap else f"Bilinmeyen Kitap ({odunc.kitap_id})"
                    ),
                    gecikme_gunu=gecikme,
                    ceza_tl=ceza,
                )
            )
    sonuc.sort(key=lambda kayit: (-kayit.gecikme_gunu, kayit.odunc.odunc_id))
    return sonuc


def uye_ceza_ozeti(
    uye_id: str,
    oduncler: Iterable[Odunc],
    uyeler: Mapping[str, Uye],
    kitaplar: Mapping[str, Kitap],
    bugun: date,
) -> tuple[Uye, list[GecikmeKaydi], Decimal]:
    """Belirli bir üyenin gecikme kayıtlarını ve toplam TL cezasını hesaplar."""
    if uye_id not in uyeler:
        raise KeyError(f"Üye bulunamadı: {uye_id}")

    uye = uyeler[uye_id]
    uye_oduncleri = [o for o in oduncler if o.uye_id == uye_id]
    gecikmeler = gecikenleri_bul(uye_oduncleri, uyeler, kitaplar, bugun)
    toplam_ceza = sum(
        (kayit.ceza_tl for kayit in gecikmeler),
        start=Decimal("0.00"),
    ).quantize(IKI_ONDALIK, rounding=ROUND_HALF_UP)
    return uye, gecikmeler, toplam_ceza


def kitap_ara(kitaplar: Iterable[Kitap], sorgu: str) -> list[Kitap]:
    """Kitap başlığı veya yazar adına göre büyük/küçük harf duyarsız arama yapar."""
    temiz_sorgu = sorgu.strip().casefold()
    if not temiz_sorgu:
        raise ValueError("Arama sorgusu boş olamaz.")

    return [
        kitap
        for kitap in kitaplar
        if temiz_sorgu in kitap.baslik.casefold()
        or temiz_sorgu in kitap.yazar.casefold()
    ]


def gecikme_istatistikleri(
    gecikmeler: Sequence[GecikmeKaydi],
) -> dict[str, int | Decimal | str | None]:
    """Gecikme kayıtları üzerinden temel istatistikleri hesaplar."""
    if not gecikmeler:
        return {
            "toplam_geciken": 0,
            "toplam_ceza_tl": Decimal("0.00"),
            "ortalama_gecikme_gunu": Decimal("0.00"),
            "en_cok_geciken_uye": None,
        }

    toplam_ceza = sum(
        (k.ceza_tl for k in gecikmeler),
        start=Decimal("0.00"),
    ).quantize(IKI_ONDALIK, rounding=ROUND_HALF_UP)

    toplam_gun = sum(k.gecikme_gunu for k in gecikmeler)
    ortalama_gun = (Decimal(toplam_gun) / Decimal(len(gecikmeler))).quantize(
        IKI_ONDALIK,
        rounding=ROUND_HALF_UP,
    )

    uye_gun_toplami: dict[str, int] = {}
    uye_etiketleri: dict[str, str] = {}
    for kayit in gecikmeler:
        uid = kayit.odunc.uye_id
        uye_gun_toplami[uid] = uye_gun_toplami.get(uid, 0) + kayit.gecikme_gunu
        uye_etiketleri[uid] = f"{uid} - {kayit.uye_ad}"

    en_cok_uid = max(uye_gun_toplami, key=lambda uid: uye_gun_toplami[uid])

    return {
        "toplam_geciken": len(gecikmeler),
        "toplam_ceza_tl": toplam_ceza,
        "ortalama_gecikme_gunu": ortalama_gun,
        "en_cok_geciken_uye": (
            f"{uye_etiketleri[en_cok_uid]} ({uye_gun_toplami[en_cok_uid]} gün)"
        ),
    }
