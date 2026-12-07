"""Kütüphane veri modelleri (Uye, Kitap, Odunc, GecikmeKaydi)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal


@dataclass(frozen=True)
class Uye:
    """Kütüphane üyesini temsil eden veri sınıfı."""

    uye_id: str
    ad_soyad: str
    eposta: str

    def etiket(self) -> str:
        """Üyenin kısa görünüm etiketini döndürür."""
        return f"{self.uye_id} - {self.ad_soyad}"

    def sozluge_cevir(self) -> dict[str, str]:
        """Üye bilgilerini JSON uyumlu sözlüğe dönüştürür."""
        return {
            "uye_id": self.uye_id,
            "ad_soyad": self.ad_soyad,
            "eposta": self.eposta,
        }


@dataclass(frozen=True)
class Kitap:
    """Kütüphane kitabını temsil eden veri sınıfı."""

    kitap_id: str
    baslik: str
    yazar: str
    stok: int

    def mevcut_mu(self) -> bool:
        """Kitabın stokta olup olmadığını döndürür."""
        return self.stok > 0

    def etiket(self) -> str:
        """Kitabın kısa görünüm etiketini döndürür."""
        return f"{self.kitap_id} - {self.baslik} ({self.yazar})"

    def sozluge_cevir(self) -> dict[str, str | int]:
        """Kitap bilgilerini JSON uyumlu sözlüğe dönüştürür."""
        return {
            "kitap_id": self.kitap_id,
            "baslik": self.baslik,
            "yazar": self.yazar,
            "stok": self.stok,
        }


@dataclass(frozen=True)
class Odunc:
    """Bir kitabın bir üyeye ödünç verilme kaydını temsil eder."""

    odunc_id: str
    uye_id: str
    kitap_id: str
    alis_tarihi: date
    iade_tarihi: date | None = None
    gun_limiti: int = 14

    def aktif_mi(self) -> bool:
        """Kitap henüz iade edilmediyse True döndürür."""
        return self.iade_tarihi is None

    def teslim_son_tarihi(self) -> date:
        """Ceza uygulanmadan iade edilebilecek son günü döndürür."""
        return self.alis_tarihi + timedelta(days=self.gun_limiti)

    def referans_tarihi(self, bugun: date) -> date:
        """Gecikme hesabında kullanılacak tarihi döndürür.

        İade edildiyse iade tarihini, edilmediyse bugünün tarihini verir.
        """
        return self.iade_tarihi if self.iade_tarihi is not None else bugun

    def sozluge_cevir(self) -> dict[str, str | int | None]:
        """Ödünç kaydını JSON uyumlu sözlüğe dönüştürür."""
        return {
            "odunc_id": self.odunc_id,
            "uye_id": self.uye_id,
            "kitap_id": self.kitap_id,
            "alis_tarihi": self.alis_tarihi.isoformat(),
            "iade_tarihi": self.iade_tarihi.isoformat() if self.iade_tarihi else None,
            "gun_limiti": self.gun_limiti,
        }


@dataclass(frozen=True)
class GecikmeKaydi:
    """Hesaplanmış gecikme günü ve TL ceza bilgisini tutar."""

    odunc: Odunc
    uye_ad: str
    kitap_baslik: str
    gecikme_gunu: int
    ceza_tl: Decimal

    def sozluge_cevir(self) -> dict[str, str | int | bool | None]:
        """Gecikme kaydını JSON uyumlu sözlüğe dönüştürür."""
        return {
            "odunc_id": self.odunc.odunc_id,
            "uye_id": self.odunc.uye_id,
            "uye_ad": self.uye_ad,
            "kitap_id": self.odunc.kitap_id,
            "kitap_baslik": self.kitap_baslik,
            "alis_tarihi": self.odunc.alis_tarihi.isoformat(),
            "iade_tarihi": (
                self.odunc.iade_tarihi.isoformat()
                if self.odunc.iade_tarihi
                else None
            ),
            "aktif": self.odunc.aktif_mi(),
            "gecikme_gunu": self.gecikme_gunu,
            "ceza_tl": f"{self.ceza_tl:.2f}",
        }
