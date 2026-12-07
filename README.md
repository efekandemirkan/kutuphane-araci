# Kütüphane Yönetim Aracı

Python 9. Hafta Lab Projesi kapsamında geliştirilen, CSV tabanlı **Kütüphane Yönetim Aracı** konsol uygulaması.
Üye, kitap ve ödünç kayıtlarını CSV dosyalarından okur; bozuk satırları çökmeden temizler; `Decimal` kullanarak TL cinsinden gecikme cezası hesaplar; hem komut satırı (CLI) hem de etkileşimli menü üzerinden çalışır ve metin + JSON rapor üretir.

---

## 1. Hızlı Başlangıç

### Gereksinimler
- Python 3.10 veya üzeri
- Testler için `pytest` (`pip install -r requirements.txt`)

### Çalıştırma Komutları

```bash
# Geciken tüm ödünçleri listele
python -m kutuphane --gecikenler

# Belirli bir üyenin gecikme ve TL ceza özetini gör
python -m kutuphane --ceza U01

# Raporu JSON dosyasına yaz
python -m kutuphane --json rapor.json

# Etkileşimli menü modunu başlat
python -m kutuphane

# Serbest ek özellik: kitap başlığı veya yazara göre arama
python -m kutuphane --ara "Python"

# Gecikme istatistikleri (ortalama gecikme, en çok geciken üye)
python -m kutuphane --istatistik

# Belirli bir tarih için deterministik hesaplama
python -m kutuphane --gecikenler --bugun 2026-12-07

# Testleri çalıştır
python -m pytest -q
```

---

## 2. Serbest Ek Özellik

- **Kitap Adına / Yazara Göre Arama (`--ara`) ve Gecikme İstatistikleri (`--istatistik`)**: Kullanıcılar hem CLI bayraklarıyla hem de menü üzerinden kitap başlığı/yazar adına göre büyük-küçük harf duyarsız arama yapabilir ve ortalama gecikme günü ile en çok geciken üye özetini görüntüleyebilir.

---

## 3. Sekiz Haftalık Konuların Projedeki Karşılığı

| Hafta | Konu | Projedeki Karşılığı |
|---|---|---|
| 1–2 | Koşul, döngü, girdi | `kutuphane/menu.py` içinde `while True` ile `seç -> işlem -> tekrar` menü döngüsü |
| 3 | Sınıflar | `kutuphane/model.py` içinde `Uye`, `Kitap`, `Odunc`, `GecikmeKaydi` sınıfları ve metotları |
| 4 | Modüller | Tek dosya yerine katmanlı paket: `model`, `cekirdek`, `veri`, `rapor`, `menu`, `cli` |
| 5 | Dosya / istisna / CLI | `csv.DictReader`, özel istisnalar (`DosyaBulunamadiHatasi`, `BaslikHatasi`), `argparse` CLI |
| 6 | Kalite | Tüm imzalarda tip ipuçları (`type hints`), modül/fonksiyon docstring'leri, `pytest` testleri |
| 7 | Proje / Git | `.gitignore`, kademeli ve anlamlı commit geçmişi |
| 8 | Veri katmanı | Bozuk satırların çökmeden atlanıp raporlanması, `Decimal` (2 ondalık) TL ceza, JSON çıktı |

---

## 4. Proje Mimarisi

```text
kutuphane-araci/
├── data/
│   ├── uyeler.csv          # Örnek üye kayıtları (bilinçli bozuk satırlar dahil)
│   ├── kitaplar.csv        # Örnek kitap kayıtları (bilinçli bozuk satırlar dahil)
│   └── oduncler.csv        # Örnek ödünç kayıtları (bilinçli bozuk satırlar dahil)
├── kutuphane/
│   ├── __init__.py         # Paket tanımı ve sürüm
│   ├── __main__.py         # `python -m kutuphane` giriş noktası
│   ├── model.py            # Uye, Kitap, Odunc, GecikmeKaydi veri sınıfları
│   ├── cekirdek.py         # Saf iş mantığı (I/O ve print içermez)
│   ├── veri.py             # CSV okuma, doğrulama, bozuk satır temizleme, özel istisnalar
│   ├── rapor.py            # Metin biçimlendirme ve JSON rapor yazma
│   ├── menu.py             # Etkileşimli konsol menüsü
│   └── cli.py              # argparse komut satırı arayüzü
├── tests/
│   ├── test_cekirdek.py    # parametrize + raises içeren saf fonksiyon testleri
│   └── test_veri_ve_rapor.py # CSV hata/temizleme, JSON ve CLI testleri
├── .gitignore
├── pyproject.toml
├── requirements.txt
└── README.md
```

### Ceza ve Gecikme Kuralı
- `gecikme_gunu = max(0, (referans_tarihi - alis_tarihi).days - gun_limiti)` (varsayılan limit: `14` gün)
- İade edilmemiş kayıtlarda `referans_tarihi = bugun`, iade edilmiş kayıtlarda `referans_tarihi = iade_tarihi` kullanılır.
- `ceza = (Decimal(gecikme_gunu) * Decimal("2.50")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`

---

## 5. Tasarım Günlüğü ve Yapay Zekâ Kullanımı (Savunma)

### Mimari Kararlar
1. **Saf çekirdek ayrımı**: `cekirdek.py` hiçbir dosya okuma veya `print` çağrısı yapmaz. Bu sayede `gecikme_gunu_hesapla` ve `ceza_hesapla` fonksiyonları dış bağımlılık olmadan doğrudan `pytest` ile test edilebilir.
2. **Hata toleranslı CSV okuma**: Eksik dosya veya bozuk başlık satırı yapısal bir hata olduğu için özel istisna (`DosyaBulunamadiHatasi`, `BaslikHatasi`) fırlatılır ve CLI bunu kullanıcıya düzgün bir mesajla bildirir. Satır düzeyindeki bozulmalar (boş zorunlu alan, geçersiz ISO tarih, sayı olmayan stok/limit) ise programı çökertmeden atlanır ve kaç satırın atlandığı raporlanır.
3. **Değişmez (immutable) veri modelleri**: `Uye`, `Kitap`, `Odunc` ve `GecikmeKaydi` sınıfları `@dataclass(frozen=True)` ile tanımlanarak beklenmeyen yan etkiler önlenmiştir.

### Yapay Zekâ Kullanımı
- **Yardım alınan alanlar**: Katmanlı paket yapısının taslağını oluşturma, `argparse` argüman şemasını düzenleme, `pytest.mark.parametrize` test senaryolarını çeşitlendirme ve bozuk CSV satırı kenar durumlarını (ör. `iade_tarihi < alis_tarihi`, UTF-8 BOM `utf-8-sig`) listeleme.
- **Yapay zekânın önerip DEĞİŞTİRDİĞİM / REDDETTİĞİM karar**:
  - **Öneri**: Yapay zekâ ilk taslakta JSON çıktısında `ceza_tl` alanını `float(ceza)` şeklinde sayısal yazmayı ve `ceza_hesapla` fonksiyonunda `gunluk_ucret` parametresini `float | Decimal` kabul edecek şekilde esnek bırakmayı önerdi.
  - **Değişiklik ve Neden**: Para hesabında `float` kullanımı ikili kayan nokta yuvarlama hatalarına yol açabildiği ve ders standardı her yerde `Decimal` zorunlu kıldığı için bu öneriyi reddettim. `ceza_hesapla` fonksiyonunda `Decimal` dışında bir tip gelirse açıkça `TypeError` fırlatacak koruma ekledim ve JSON raporunda parasal değerleri kesinliğini korumak için iki ondalıklı metin (`"65.00"`) olarak yazdım.

---

## 6. GitHub'a Yükleme Adımları

```bash
git remote add origin https://github.com/<kullanici>/kutuphane-araci.git
git push -u origin main
```
