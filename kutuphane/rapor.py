"""Metin ve JSON rapor üretimi katmanı."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from kutuphane.cekirdek import gecikenleri_bul, gecikme_istatistikleri
from kutuphane.model import GecikmeKaydi, Kitap, Uye
from kutuphane.veri import KutuphaneVerisi


def atlanan_satir_bilgisi(atlanan_satirlar: Mapping[str, int]) -> str:
    """Bozuk olduğu için atlanan satırların özet bilgisini metin olarak döndürür."""
    toplam = sum(atlanan_satirlar.values())
    if toplam == 0:
        return "Veri doğrulama: tüm CSV satırları geçerli (0 satır atlandı)."

    detaylar = ", ".join(
        f"{dosya}: {adet}"
        for dosya, adet in atlanan_satirlar.items()
        if adet > 0
    )
    return f"Uyarı: Toplam {toplam} bozuk satır atlandı ({detaylar})."


def gecikenler_metin_raporu(
    gecikmeler: Sequence[GecikmeKaydi],
    bugun: date,
) -> str:
    """Geciken ödünç kayıtlarını okunabilir tablo metnine dönüştürür."""
    satirlar = [f"=== Geciken Ödünçler Raporu ({bugun.isoformat()}) ==="]
    if not gecikmeler:
        satirlar.append("Geciken kayıt bulunmamaktadır.")
        return "\n".join(satirlar)

    toplam_ceza = Decimal("0.00")
    for kayit in gecikmeler:
        durum = "Aktif" if kayit.odunc.aktif_mi() else "İade Edildi"
        toplam_ceza += kayit.ceza_tl
        satirlar.append(
            f"- [{kayit.odunc.odunc_id}] {kayit.odunc.uye_id} ({kayit.uye_ad}) | "
            f"{kayit.kitap_baslik} | Gecikme: {kayit.gecikme_gunu} gün | "
            f"Ceza: {kayit.ceza_tl:.2f} TL | Durum: {durum}"
        )

    satirlar.append(f"Toplam geciken kayıt: {len(gecikmeler)} | Toplam ceza: {toplam_ceza:.2f} TL")
    return "\n".join(satirlar)


def uye_ceza_metin_raporu(
    uye: Uye,
    gecikmeler: Sequence[GecikmeKaydi],
    toplam_ceza: Decimal,
    bugun: date,
) -> str:
    """Tek bir üyenin gecikme ve toplam ceza özetini metin olarak döndürür."""
    satirlar = [
        f"=== Üye Ceza Özeti ({bugun.isoformat()}) ===",
        f"Üye: {uye.etiket()} <{uye.eposta}>",
    ]
    if not gecikmeler:
        satirlar.append("Bu üyenin gecikmiş ödünç kaydı ve cezası bulunmamaktadır.")
        satirlar.append("Toplam Ceza: 0.00 TL")
        return "\n".join(satirlar)

    for kayit in gecikmeler:
        durum = "Aktif" if kayit.odunc.aktif_mi() else "İade Edildi"
        satirlar.append(
            f"- [{kayit.odunc.odunc_id}] {kayit.kitap_baslik} | "
            f"Alış: {kayit.odunc.alis_tarihi.isoformat()} | "
            f"Gecikme: {kayit.gecikme_gunu} gün | Ceza: {kayit.ceza_tl:.2f} TL ({durum})"
        )

    satirlar.append(f"Toplam Ceza: {toplam_ceza:.2f} TL")
    return "\n".join(satirlar)


def kitap_arama_metin_raporu(sorgu: str, sonuclar: Sequence[Kitap]) -> str:
    """Kitap arama sonuçlarını metin olarak biçimlendirir."""
    satirlar = [f"=== Kitap Arama Sonuçları: '{sorgu}' ==="]
    if not sonuclar:
        satirlar.append("Eşleşen kitap bulunamadı.")
        return "\n".join(satirlar)

    for kitap in sonuclar:
        durum = f"Stok: {kitap.stok}" if kitap.mevcut_mu() else "Stokta yok"
        satirlar.append(f"- {kitap.etiket()} | {durum}")
    satirlar.append(f"Toplam eşleşme: {len(sonuclar)}")
    return "\n".join(satirlar)


def istatistik_metin_raporu(
    istatistik: Mapping[str, int | Decimal | str | None],
    bugun: date,
) -> str:
    """Gecikme istatistiklerini okunabilir metne dönüştürür."""
    en_cok = istatistik["en_cok_geciken_uye"] or "Yok"
    return "\n".join(
        [
            f"=== Gecikme İstatistikleri ({bugun.isoformat()}) ===",
            f"Toplam geciken kayıt : {istatistik['toplam_geciken']}",
            f"Toplam ceza tutarı   : {istatistik['toplam_ceza_tl']:.2f} TL",
            f"Ortalama gecikme     : {istatistik['ortalama_gecikme_gunu']:.2f} gün",
            f"En çok geciken üye   : {en_cok}",
        ]
    )


def json_rapor_verisi_olustur(
    veri: KutuphaneVerisi,
    bugun: date,
) -> dict[str, Any]:
    """JSON dosyasına yazılacak yapılandırılmış rapor sözlüğünü üretir."""
    gecikmeler = gecikenleri_bul(veri.oduncler, veri.uyeler, veri.kitaplar, bugun)
    istatistik = gecikme_istatistikleri(gecikmeler)

    return {
        "rapor_tarihi": bugun.isoformat(),
        "ozet": {
            "uye_sayisi": len(veri.uyeler),
            "kitap_sayisi": len(veri.kitaplar),
            "odunc_sayisi": len(veri.oduncler),
            "atlanan_satirlar": dict(veri.atlanan_satirlar),
            "toplam_atlanan": veri.toplam_atlanan,
            "toplam_geciken": istatistik["toplam_geciken"],
            "toplam_ceza_tl": f"{istatistik['toplam_ceza_tl']:.2f}",
            "ortalama_gecikme_gunu": f"{istatistik['ortalama_gecikme_gunu']:.2f}",
            "en_cok_geciken_uye": istatistik["en_cok_geciken_uye"],
        },
        "gecikenler": [kayit.sozluge_cevir() for kayit in gecikmeler],
    }


def json_rapor_yaz(hedef_yol: Path, rapor_verisi: Mapping[str, Any]) -> Path:
    """Hazırlanan rapor sözlüğünü UTF-8 kodlamalı JSON dosyasına yazar."""
    hedef_yol.parent.mkdir(parents=True, exist_ok=True)
    with hedef_yol.open("w", encoding="utf-8") as dosya:
        json.dump(rapor_verisi, dosya, ensure_ascii=False, indent=2)
    return hedef_yol
