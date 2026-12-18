"""
Otomatik testler. Çalıştırmak için proje klasöründe:  python -m unittest -v
"""
from datetime import date, timedelta
from pathlib import Path
import json
import tempfile
import unicodedata
import unittest

from ulasim import (
    Kart, TamKart, OgrenciKarti, YasliKarti, kart_sinifi, UlasimSistemi,
    UlasimHatasi, YetersizBakiyeHatasi, GecersizTutarHatasi, GecersizKartTipiHatasi,
)


class KartTesti(unittest.TestCase):
    def test_soyut_kart_olusturulamaz(self):
        with self.assertRaises(TypeError):
            Kart(1, "Deneme")

    def test_gecis_ucretleri(self):
        self.assertEqual(TamKart(1, "A", 100).gecis_yap(), 20.0)
        self.assertEqual(OgrenciKarti(2, "B", 100).gecis_yap(), 10.0)
        self.assertEqual(YasliKarti(3, "C", 0).gecis_yap(), 0.0)

    def test_yetersiz_bakiye_gecisi_reddeder_ve_bakiyeyi_degistirmez(self):
        kart = TamKart(1, "A", 15)
        with self.assertRaises(YetersizBakiyeHatasi):
            kart.gecis_yap()
        self.assertEqual(kart.bakiye, 15)

    def test_bakiye_yukleme_kurallari(self):
        kart = OgrenciKarti(1, "A")
        self.assertEqual(kart.bakiye_yukle("50"), 50)
        for hatali in (0, -10, "abc", 10000):
            with self.assertRaises(GecersizTutarHatasi):
                kart.bakiye_yukle(hatali)
        self.assertEqual(kart.bakiye, 50)

    def test_abonelik_30_gun_ve_uzatma(self):
        bugun = date(2026, 1, 1)
        kart = OgrenciKarti(1, "A", 500)
        self.assertEqual(kart.abonelik_al(bugun), 200)
        self.assertEqual(kart.abonelik_bitis, bugun + timedelta(days=30))
        kart.abonelik_al(bugun)                       # süre bitmeden uzatma
        self.assertEqual(kart.abonelik_bitis, bugun + timedelta(days=60))
        self.assertEqual(kart.bakiye, 100)

    def test_abonelikte_gecis_ucretsiz_bitince_ucretli(self):
        kart = TamKart(1, "A", 600)
        bugun = date(2026, 1, 1)
        kart.abonelik_al(bugun)
        self.assertEqual(kart.gecis_yap(bugun + timedelta(days=10)), 0)
        self.assertEqual(kart.gecis_yap(bugun + timedelta(days=31)), 20)


class KartTipiTesti(unittest.TestCase):
    """Hocanın gördüğü hata: kart tipi yanlış görünüyordu."""

    def test_her_yazim_dogru_sinifa_gider(self):
        for yazim, sinif in [
            ("Tam", TamKart), ("TAM", TamKart),
            ("Öğrenci", OgrenciKarti), ("ÖĞRENCİ", OgrenciKarti), ("ogrenci", OgrenciKarti),
            (unicodedata.normalize("NFD", "Öğrenci"), OgrenciKarti),   # Mac'te/kopyalamada farklı kodlama
            ("65+", YasliKarti), ("YASLI", YasliKarti),
        ]:
            with self.subTest(yazim=yazim):
                self.assertIs(kart_sinifi(yazim), sinif)

    def test_bilinmeyen_tip_tam_karta_donusmez(self):
        with self.assertRaises(GecersizKartTipiHatasi):
            kart_sinifi("Ogretmen")


class SistemTesti(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.TemporaryDirectory()
        self.dosya = Path(self.klasor.name) / "veri" / "kartlar.json"

    def tearDown(self):
        self.klasor.cleanup()

    def yeni_sistem(self):
        return UlasimSistemi(self.dosya)

    def test_tipler_kaydedip_acinca_degismez(self):
        s = self.yeni_sistem()
        for ad, tip in [("Ayşe", "OGRENCI"), ("Ali", "TAM"), ("Fatma", "YASLI"), ("Can", "TAM")]:
            s.kart_olustur(ad, tip)
        tekrar = self.yeni_sistem()
        self.assertEqual([(k.sahip, k.AD) for k in tekrar.ara()],
                         [("Ayşe", "Öğrenci"), ("Ali", "Tam"), ("Fatma", "65+"), ("Can", "Tam")])

    def test_isimde_virgul_dosyayi_bozmaz(self):
        s = self.yeni_sistem()
        s.kart_olustur("Can, Deniz", "OGRENCI")
        s.kart_olustur("Ece", "YASLI")
        tekrar = self.yeni_sistem()
        self.assertEqual([k.sahip for k in tekrar.ara()], ["Can, Deniz", "Ece"])

    def test_kart_numarasi_tekrar_kullanilmaz(self):
        s = self.yeni_sistem()
        a = s.kart_olustur("A", "TAM")
        b = s.kart_olustur("B", "TAM")
        s.kart_sil(b.kart_no)
        c = s.kart_olustur("C", "OGRENCI")
        self.assertEqual((a.kart_no, b.kart_no, c.kart_no), (1001, 1002, 1003))

    def test_islemler_gecmise_ve_dosyaya_yazilir(self):
        s = self.yeni_sistem()
        k = s.kart_olustur("A", "TAM")
        s.bakiye_yukle(k.kart_no, 100)
        s.gecis_yap(k.kart_no)
        tekrar = self.yeni_sistem()
        self.assertEqual(tekrar.kart(k.kart_no).bakiye, 80)
        self.assertEqual([i.tur for i in tekrar.kart_gecmisi(k.kart_no)], ["Geçiş", "Bakiye yükleme", "Kart çıkarma"])
        self.assertEqual(tekrar.istatistik()["bugunku_gecis"], 1)

    def test_bos_ad_kabul_edilmez(self):
        with self.assertRaises(UlasimHatasi):
            self.yeni_sistem().kart_olustur("   ", "TAM")

    def test_arama_ve_filtre(self):
        s = self.yeni_sistem()
        s.kart_olustur("Ayşe Yılmaz", "OGRENCI")
        s.kart_olustur("Ali Kaya", "TAM")
        self.assertEqual([k.sahip for k in s.ara("ayşe")], ["Ayşe Yılmaz"])
        self.assertEqual([k.sahip for k in s.ara(tip="TAM")], ["Ali Kaya"])
        self.assertEqual([k.sahip for k in s.ara("1002")], ["Ali Kaya"])

    def test_eski_txt_dosyasi_aktarilir(self):
        eski = self.dosya.parent.parent / "sehir_kartlari_veritabani.txt"
        eski.write_text("1001,Ayşe,Öğrenci,140.0,True\n1002,Can, Deniz,Tam,60.0,False\n1003,Fatma,65+,0.0,False\n",
                        encoding="utf-8")
        s = self.yeni_sistem()
        self.assertEqual([(k.kart_no, k.sahip, k.AD) for k in s.ara()],
                         [(1001, "Ayşe", "Öğrenci"), (1002, "Can, Deniz", "Tam"), (1003, "Fatma", "65+")])
        self.assertTrue(s.kart(1001).abonelik_aktif())
        self.assertTrue(self.dosya.exists())

    def test_bozuk_kayit_atlanir_digerleri_yuklenir(self):
        self.dosya.parent.mkdir(parents=True)
        self.dosya.write_text(json.dumps({"kartlar": [
            {"kart_no": 1001, "sahip": "A", "tip": "TAM", "bakiye": 5},
            {"kart_no": 1002, "sahip": "B", "tip": "BILINMEYEN", "bakiye": 5},
        ]}), encoding="utf-8")
        s = self.yeni_sistem()
        self.assertEqual(list(s.kartlar), [1001])
        self.assertEqual(len(s.uyarilar), 1)


if __name__ == "__main__":
    unittest.main()
