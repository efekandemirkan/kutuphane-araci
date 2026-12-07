"""CSV veri okuma, bozuk satır temizleme ve özel istisna katmanı."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from kutuphane.cekirdek import VARSAYILAN_GUN_LIMITI
from kutuphane.model import Kitap, Odunc, Uye

UYE_BASLIKLARI: set[str] = {"uye_id", "ad_soyad", "eposta"}
KITAP_BASLIKLARI: set[str] = {"kitap_id", "baslik", "yazar", "stok"}
ODUNC_BASLIKLARI: set[str] = {
    "odunc_id",
    "uye_id",
    "kitap_id",
    "alis_tarihi",
    "iade_tarihi",
    "gun_limiti",
}


class VeriHatasi(Exception):
    """Veri katmanı için temel istisna sınıfı."""


class DosyaBulunamadiHatasi(VeriHatasi):
    """Beklenen CSV dosyası bulunamadığında fırlatılır."""


class BaslikHatasi(VeriHatasi):
    """CSV başlık satırı eksik veya hatalı olduğunda fırlatılır."""


@dataclass(frozen=True)
class KutuphaneVerisi:
    """CSV dosyalarından yüklenen tüm geçerli kayıtları ve atlanan satır sayılarını tutar."""

    uyeler: dict[str, Uye]
    kitaplar: dict[str, Kitap]
    oduncler: list[Odunc]
    atlanan_satirlar: dict[str, int]

    @property
    def toplam_atlanan(self) -> int:
        """Tüm CSV dosyalarında atlanan toplam bozuk satır sayısını döndürür."""
        return sum(self.atlanan_satirlar.values())


def varsayilan_veri_dizini() -> Path:
    """Proje içindeki varsayılan data/ dizininin yolunu döndürür."""
    return Path(__file__).resolve().parent.parent / "data"


def _csv_satirlari_oku(
    dosya_yolu: Path,
    beklenen_basliklar: set[str],
) -> list[dict[str, str]]:
    """CSV dosyasını okur, dosya varlığını ve başlıkları doğrular."""
    if not dosya_yolu.is_file():
        raise DosyaBulunamadiHatasi(f"CSV dosyası bulunamadı: {dosya_yolu}")

    try:
        with dosya_yolu.open("r", encoding="utf-8-sig", newline="") as dosya:
            okuyucu = csv.DictReader(dosya)
            if okuyucu.fieldnames is None:
                raise BaslikHatasi(f"CSV dosyası boş veya başlık satırı yok: {dosya_yolu.name}")

            mevcut_basliklar = {alan.strip() for alan in okuyucu.fieldnames if alan}
            eksik = beklenen_basliklar - mevcut_basliklar
            if eksik:
                eksik_str = ", ".join(sorted(eksik))
                raise BaslikHatasi(
                    f"Hatalı CSV başlığı ({dosya_yolu.name}): eksik sütun(lar): {eksik_str}"
                )

            return list(okuyucu)
    except OSError as hata:
        raise VeriHatasi(f"Dosya okunamadı ({dosya_yolu}): {hata}") from hata


def _temizle(deger: str | None) -> str:
    """None olabilecek CSV hücresini güvenli biçimde kırpar."""
    return (deger or "").strip()


def uyeleri_oku(dosya_yolu: Path) -> tuple[dict[str, Uye], int]:
    """Üye CSV dosyasını okur, bozuk satırları atlar ve (uyeler, atlanan_sayisi) döndürür."""
    satirlar = _csv_satirlari_oku(dosya_yolu, UYE_BASLIKLARI)
    uyeler: dict[str, Uye] = {}
    atlanan = 0

    for satir in satirlar:
        uye_id = _temizle(satir.get("uye_id"))
        ad_soyad = _temizle(satir.get("ad_soyad"))
        eposta = _temizle(satir.get("eposta"))

        if not uye_id or not ad_soyad or not eposta:
            atlanan += 1
            continue

        uyeler[uye_id] = Uye(uye_id=uye_id, ad_soyad=ad_soyad, eposta=eposta)

    return uyeler, atlanan


def kitaplari_oku(dosya_yolu: Path) -> tuple[dict[str, Kitap], int]:
    """Kitap CSV dosyasını okur, bozuk satırları atlar ve (kitaplar, atlanan_sayisi) döndürür."""
    satirlar = _csv_satirlari_oku(dosya_yolu, KITAP_BASLIKLARI)
    kitaplar: dict[str, Kitap] = {}
    atlanan = 0

    for satir in satirlar:
        kitap_id = _temizle(satir.get("kitap_id"))
        baslik = _temizle(satir.get("baslik"))
        yazar = _temizle(satir.get("yazar"))
        stok_metin = _temizle(satir.get("stok"))

        if not kitap_id or not baslik or not yazar or not stok_metin:
            atlanan += 1
            continue

        try:
            stok = int(stok_metin)
        except ValueError:
            atlanan += 1
            continue

        if stok < 0:
            atlanan += 1
            continue

        kitaplar[kitap_id] = Kitap(
            kitap_id=kitap_id,
            baslik=baslik,
            yazar=yazar,
            stok=stok,
        )

    return kitaplar, atlanan


def oduncleri_oku(dosya_yolu: Path) -> tuple[list[Odunc], int]:
    """Ödünç CSV dosyasını okur, bozuk satırları atlar ve (oduncler, atlanan_sayisi) döndürür."""
    satirlar = _csv_satirlari_oku(dosya_yolu, ODUNC_BASLIKLARI)
    oduncler: list[Odunc] = []
    atlanan = 0

    for satir in satirlar:
        odunc_id = _temizle(satir.get("odunc_id"))
        uye_id = _temizle(satir.get("uye_id"))
        kitap_id = _temizle(satir.get("kitap_id"))
        alis_metin = _temizle(satir.get("alis_tarihi"))
        iade_metin = _temizle(satir.get("iade_tarihi"))
        limit_metin = _temizle(satir.get("gun_limiti"))

        if not odunc_id or not uye_id or not kitap_id or not alis_metin:
            atlanan += 1
            continue

        try:
            alis_tarihi = date.fromisoformat(alis_metin)
            iade_tarihi = date.fromisoformat(iade_metin) if iade_metin else None
            gun_limiti = int(limit_metin) if limit_metin else VARSAYILAN_GUN_LIMITI
        except ValueError:
            atlanan += 1
            continue

        if gun_limiti < 0:
            atlanan += 1
            continue
        if iade_tarihi is not None and iade_tarihi < alis_tarihi:
            atlanan += 1
            continue

        oduncler.append(
            Odunc(
                odunc_id=odunc_id,
                uye_id=uye_id,
                kitap_id=kitap_id,
                alis_tarihi=alis_tarihi,
                iade_tarihi=iade_tarihi,
                gun_limiti=gun_limiti,
            )
        )

    return oduncler, atlanan


def verileri_yukle(veri_dizini: Path | None = None) -> KutuphaneVerisi:
    """Belirtilen dizindeki üye, kitap ve ödünç CSV dosyalarının tamamını yükler."""
    dizin = veri_dizini if veri_dizini is not None else varsayilan_veri_dizini()
    if not dizin.is_dir():
        raise DosyaBulunamadiHatasi(f"Veri dizini bulunamadı: {dizin}")

    uyeler, atlanan_uye = uyeleri_oku(dizin / "uyeler.csv")
    kitaplar, atlanan_kitap = kitaplari_oku(dizin / "kitaplar.csv")
    oduncler, atlanan_odunc = oduncleri_oku(dizin / "oduncler.csv")

    return KutuphaneVerisi(
        uyeler=uyeler,
        kitaplar=kitaplar,
        oduncler=oduncler,
        atlanan_satirlar={
            "uyeler.csv": atlanan_uye,
            "kitaplar.csv": atlanan_kitap,
            "oduncler.csv": atlanan_odunc,
        },
    )
