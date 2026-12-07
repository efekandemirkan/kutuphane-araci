"""Veri okuma, hata yönetimi, JSON rapor ve CLI entegrasyon testleri."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from kutuphane.cli import calistir
from kutuphane.rapor import json_rapor_verisi_olustur, json_rapor_yaz
from kutuphane.veri import (
    BaslikHatasi,
    DosyaBulunamadiHatasi,
    kitaplari_oku,
    oduncleri_oku,
    uyeleri_oku,
    verileri_yukle,
)


def test_bozuk_satirlar_atlanir_ve_sayilir(tmp_path: Path) -> None:
    """Tarih, sayı veya boş alan hatası olan CSV satırları çökmeden atlanır."""
    (tmp_path / "uyeler.csv").write_text(
        "uye_id,ad_soyad,eposta\n"
        "U01,Ayşe Yılmaz,ayse@ornek.edu.tr\n"
        ",Eksik ID,a@b.com\n",
        encoding="utf-8",
    )
    (tmp_path / "kitaplar.csv").write_text(
        "kitap_id,baslik,yazar,stok\n"
        "K01,Suç ve Ceza,Dostoyevski,3\n"
        "K02,Bozuk Stok,Yazar,bes\n",
        encoding="utf-8",
    )
    (tmp_path / "oduncler.csv").write_text(
        "odunc_id,uye_id,kitap_id,alis_tarihi,iade_tarihi,gun_limiti\n"
        "O01,U01,K01,2026-11-01,,14\n"
        "O02,U01,K01,2026-99-99,,14\n"
        "O03,U01,K01,2026-11-10,2026-11-05,14\n",
        encoding="utf-8",
    )

    veri = verileri_yukle(tmp_path)
    assert len(veri.uyeler) == 1
    assert len(veri.kitaplar) == 1
    assert len(veri.oduncler) == 1
    assert veri.atlanan_satirlar == {
        "uyeler.csv": 1,
        "kitaplar.csv": 1,
        "oduncler.csv": 2,
    }
    assert veri.toplam_atlanan == 4


def test_dosya_yoksa_ve_baslik_hataliysa_ozel_istisna(tmp_path: Path) -> None:
    """Eksik dosya ve yanlış CSV başlığı anlamlı özel istisnalar üretir."""
    with pytest.raises(DosyaBulunamadiHatasi):
        uyeleri_oku(tmp_path / "olmayan.csv")

    hatali_kitap = tmp_path / "kitaplar.csv"
    hatali_kitap.write_text("id,ad,yazar\nK01,Deneme,Yazar\n", encoding="utf-8")
    with pytest.raises(BaslikHatasi, match="eksik sütun"):
        kitaplari_oku(hatali_kitap)

    bos_odunc = tmp_path / "oduncler.csv"
    bos_odunc.write_text("", encoding="utf-8")
    with pytest.raises(BaslikHatasi, match="boş"):
        oduncleri_oku(bos_odunc)


def test_json_rapor_olustur_ve_yaz(tmp_path: Path) -> None:
    """JSON raporunun geçerli biçimde ve 2 ondalıklı TL tutarıyla yazıldığını doğrular."""
    veri = verileri_yukle()
    rapor_verisi = json_rapor_verisi_olustur(veri, bugun=date(2026, 12, 7))
    hedef = tmp_path / "rapor.json"

    json_rapor_yaz(hedef, rapor_verisi)
    okunan = json.loads(hedef.read_text(encoding="utf-8"))

    assert okunan["rapor_tarihi"] == "2026-12-07"
    assert okunan["ozet"]["toplam_atlanan"] == 7
    assert okunan["ozet"]["toplam_geciken"] > 0
    assert okunan["ozet"]["toplam_ceza_tl"].endswith(("0", "5"))
    assert len(okunan["gecikenler"]) == okunan["ozet"]["toplam_geciken"]


def test_cli_komutlari_basarili_ve_hata_durumu(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """CLI bayraklarının çıkış kodunu ve çıktılarını doğrular."""
    rapor_yolu = tmp_path / "cikti.json"
    kod = calistir(
        [
            "--gecikenler",
            "--ceza",
            "U01",
            "--ara",
            "Python",
            "--json",
            str(rapor_yolu),
            "--bugun",
            "2026-12-07",
        ]
    )
    assert kod == 0
    assert rapor_yolu.is_file()
    cikti = capsys.readouterr().out
    assert "Geciken Ödünçler Raporu" in cikti
    assert "Üye Ceza Özeti" in cikti
    assert "Python ile Programlama" in cikti

    hata_kodu = calistir(["--ceza", "U99", "--bugun", "2026-12-07"])
    assert hata_kodu == 1
    assert "Üye bulunamadı" in capsys.readouterr().err
