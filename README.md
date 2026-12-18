# 🚌 Akıllı Ulaşım Sistemi

Şehir içi toplu taşıma kartlarını yöneten masaüstü uygulaması. Python ve Tkinter ile yazıldı.
Nesne yönelimli programlama (OOP) dersi projesi olarak başladı, sonra geliştirildi.

![Uygulama ekran görüntüsü](ekran_goruntusu.png)

## Özellikler

- **Kart çıkarma:** Yolcu adı ve kart tipi seçilerek yeni kart oluşturulur. Kart numaraları 1001'den başlar ve hiçbir zaman tekrar kullanılmaz.
- **Üç kart tipi:**

  | Kart tipi | Geçiş ücreti | 30 günlük abonelik |
  |-----------|-------------:|-------------------:|
  | Tam       | 20 TL        | 500 TL             |
  | Öğrenci   | 10 TL        | 200 TL             |
  | 65+       | Ücretsiz     | Ücretsiz           |

- **Bakiye yükleme:** Hazır tutarlar (20, 50, 100, 200 TL) ya da istenen tutar. Tek seferde en fazla 5000 TL.
- **Süreli abonelik:** Abonelik 30 gün geçerlidir. Süre bitmeden yenilenirse bitiş tarihine 30 gün eklenir.
- **Turnike geçişi:** Abonelik varsa ücretsiz geçilir. Yoksa geçiş ücreti bakiyeden düşülür, bakiye yetmezse geçiş reddedilir.
- **Arama ve filtre:** Kartlar isme, kart numarasına ve tipe göre süzülebilir.
- **Kart önizlemesi:** Seçili kart, tipine göre renklendirilmiş bir kart görseli olarak çizilir.
- **İşlem geçmişi:** Her yükleme, abonelik, geçiş ve kart işlemi tarih ve tutarıyla kaydedilir.
- **Özet panosu:** Kayıtlı kart sayısı, toplam bakiye, aktif abonelik ve günün geçiş sayısı.
- **Güvenli kayıt:** Veriler `veri/kartlar.json` dosyasına yazılır. Yazma sırasında program kapanırsa eski veri bozulmaz. Eski sürümün `sehir_kartlari_veritabani.txt` dosyası varsa ilk açılışta otomatik aktarılır.

## Kullanılan OOP kavramları

| Kavram | Kodda nerede? |
|--------|---------------|
| **Soyut sınıf** | `Kart` (`ulasim/kartlar.py`), doğrudan nesnesi oluşturulamaz |
| **Kalıtım** | `TamKart`, `OgrenciKarti`, `YasliKarti` sınıfları `Kart` sınıfından türetilir |
| **Kapsülleme** | Kart numarası ve sahip `__` ile gizli tutulur, `@property` ile sadece okunabilir. Bakiye yalnızca `bakiye_yukle()`, `abonelik_al()` ve `gecis_yap()` ile değişir |
| **Çok biçimlilik** | Ücretler her alt sınıfta tanımlanır. `YasliKarti.gecis_yap()` metodu ezilerek her zaman ücretsiz yapılır |
| **Özel hata sınıfları** | `YetersizBakiyeHatasi`, `GecersizTutarHatasi`, `GecersizKartTipiHatasi` |
| **Dosya işlemleri** | `UlasimSistemi.kaydet()` ve yükleme metotları (`ulasim/sistem.py`) |
| **Hata yönetimi** | `UlasimApp._guvenli()` (`ulasim/arayuz.py`): tüm butonlar buradan geçer, hata olursa program kapanmaz |

## Proje yapısı

```
main.py              Başlatma dosyası
ulasim/
  kartlar.py         Kart sınıfları ve hata sınıfları
  sistem.py          Kartları ve işlem geçmişini yöneten sistem (JSON kayıt)
  arayuz.py          Tkinter arayüzü
tests/
  test_ulasim.py     Otomatik testler
```

## Çalıştırma

Python 3.9 veya üstü yeterli. Ek paket gerekmez (Tkinter Python ile birlikte gelir).

```bash
python main.py
```

Testleri çalıştırmak için:

```bash
python -m unittest -v
```

## İlk sürümden bu yana düzeltilen hatalar

- **Kart tipinin değişmesi:** Tip, ekrandaki "Öğrenci" yazısıyla saklanıyor ve okunurken bu yazıyla karşılaştırılıyordu. Yazı farklı kodlandığında (ör. Mac'te ya da kopyala-yapıştırda) eşleşme bozuluyor ve öğrenci kartı sessizce Tam karta dönüşüyordu. Artık tip, Türkçe karakter içermeyen sabit bir kodla (`OGRENCI`) saklanıyor. Bilinmeyen bir tip hiçbir zaman Tam karta çevrilmiyor.
- **İsimde virgül:** "Can, Deniz" gibi bir isim veri dosyasını bozuyor, sonraki kartlar yüklenmiyor ve yeni kartlar eski kartların numaralarını alıyordu. Artık veriler JSON ile saklanıyor ve kart numaraları hiç tekrar kullanılmıyor.
- **Veri dosyasının yeri:** Dosya, programın başlatıldığı klasöre göre aranıyordu. Başka bir klasörden çalıştırınca kartlar kaybolmuş gibi görünüyordu. Artık her zaman proje içindeki `veri/` klasörü kullanılıyor.

## Lisans

[MIT](LICENSE)
