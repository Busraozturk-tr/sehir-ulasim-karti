"""
KART MODELLERİ
==============
Soyut sınıf, kalıtım, kapsülleme ve çok biçimlilik bu dosyada.

Kart tipi artık ekranda görünen yazıyla ("Öğrenci" gibi) değil, Türkçe karakter
içermeyen sabit bir KOD ile ("OGRENCI") saklanır. Eski sürümde "Öğrenci" yazısı farklı
kodlandığında (ör. Mac'te ya da kopyala-yapıştırda) eşleşme bozuluyor ve kart sessizce
"Tam" karta dönüşüyordu. Bilinmeyen bir tip artık hata verir; hiçbir kart başka tipe dönüşmez.
"""
from abc import ABC
from datetime import date, timedelta
import unicodedata

ABONELIK_SURESI_GUN = 30


# ------------------------------------------------------------------
# Hata sınıfları
# ------------------------------------------------------------------
class UlasimHatasi(Exception):
    """Uygulamadaki tüm iş kuralı hatalarının üst sınıfı."""


class YetersizBakiyeHatasi(UlasimHatasi):
    def __init__(self, gereken, mevcut):
        self.gereken = gereken
        self.mevcut = mevcut
        super().__init__(f"Yetersiz bakiye! Gereken: {gereken:.2f} TL, mevcut: {mevcut:.2f} TL")


class GecersizTutarHatasi(UlasimHatasi):
    pass


class GecersizKartTipiHatasi(UlasimHatasi):
    pass


# ------------------------------------------------------------------
# Üst sınıf
# ------------------------------------------------------------------
class Kart(ABC):
    """Tüm kartların ortak özellikleri. Doğrudan nesnesi oluşturulamaz (soyut sınıf)."""

    KOD = ""                 # dosyada saklanan sabit kod
    AD = ""                  # ekranda görünen ad
    GECIS_UCRETI = 0.0
    ABONELIK_UCRETI = 0.0
    RENK = "#4ecca3"         # arayüzde kartın rengi

    def __init__(self, kart_no, sahip, bakiye=0.0, abonelik_bitis=None, olusturma=None):
        if type(self) is Kart:
            raise TypeError("Kart soyut bir sınıftır; TamKart, OgrenciKarti veya YasliKarti kullanın.")
        # [KAPSÜLLEME]: '__' ile gizli, '_' ile korumalı alanlar
        self.__kart_no = int(kart_no)
        self.__sahip = str(sahip)
        self._bakiye = round(float(bakiye), 2)
        self._abonelik_bitis = abonelik_bitis          # date ya da None
        self.__olusturma = olusturma or date.today()

    # --- Salt okunur özellikler (property) ---------------------------
    @property
    def kart_no(self):
        return self.__kart_no

    @property
    def sahip(self):
        return self.__sahip

    @property
    def bakiye(self):
        return self._bakiye

    @property
    def olusturma(self):
        return self.__olusturma

    @property
    def abonelik_bitis(self):
        return self._abonelik_bitis

    def abonelik_aktif(self, bugun=None):
        bugun = bugun or date.today()
        return self._abonelik_bitis is not None and self._abonelik_bitis >= bugun

    # --- İşlemler -----------------------------------------------------
    def bakiye_yukle(self, tutar):
        try:
            tutar = round(float(tutar), 2)
        except (TypeError, ValueError):
            raise GecersizTutarHatasi("Tutar bir sayı olmalı.")
        if tutar <= 0:
            raise GecersizTutarHatasi("Yüklenecek tutar 0'dan büyük olmalı.")
        if tutar > 5000:
            raise GecersizTutarHatasi("Tek seferde en fazla 5000 TL yüklenebilir.")
        self._bakiye = round(self._bakiye + tutar, 2)
        return tutar

    def _bakiyeden_dus(self, tutar):
        if self._bakiye < tutar:
            raise YetersizBakiyeHatasi(tutar, self._bakiye)
        self._bakiye = round(self._bakiye - tutar, 2)

    def abonelik_al(self, bugun=None):
        """Aboneliği 30 gün uzatır. Abonelik sürüyorsa bitiş tarihine eklenir. Kesilen ücreti döndürür."""
        bugun = bugun or date.today()
        self._bakiyeden_dus(self.ABONELIK_UCRETI)
        baslangic = self._abonelik_bitis if self.abonelik_aktif(bugun) else bugun
        self._abonelik_bitis = baslangic + timedelta(days=ABONELIK_SURESI_GUN)
        return self.ABONELIK_UCRETI

    def gecis_yap(self, bugun=None):
        """Turnikeden geçiş. Kesilen ücreti döndürür (abonelikte 0)."""
        if self.abonelik_aktif(bugun):
            return 0.0
        self._bakiyeden_dus(self.GECIS_UCRETI)
        return self.GECIS_UCRETI

    # --- Kaydetme / yükleme --------------------------------------------
    def sozluge_cevir(self):
        return {
            "kart_no": self.kart_no,
            "sahip": self.sahip,
            "tip": self.KOD,
            "bakiye": self.bakiye,
            "abonelik_bitis": self._abonelik_bitis.isoformat() if self._abonelik_bitis else None,
            "olusturma": self.olusturma.isoformat(),
        }

    @staticmethod
    def sozlukten_olustur(veri):
        sinif = kart_sinifi(veri["tip"])
        bitis = veri.get("abonelik_bitis")
        olusturma = veri.get("olusturma")
        return sinif(
            veri["kart_no"],
            veri["sahip"],
            veri.get("bakiye", 0.0),
            date.fromisoformat(bitis) if bitis else None,
            date.fromisoformat(olusturma) if olusturma else None,
        )

    def __repr__(self):
        return f"{type(self).__name__}(no={self.kart_no}, sahip={self.sahip!r}, bakiye={self.bakiye})"


# ------------------------------------------------------------------
# Alt sınıflar [KALITIM]
# ------------------------------------------------------------------
class TamKart(Kart):
    KOD = "TAM"
    AD = "Tam"
    GECIS_UCRETI = 20.0
    ABONELIK_UCRETI = 500.0
    RENK = "#3a86ff"


class OgrenciKarti(Kart):
    KOD = "OGRENCI"
    AD = "Öğrenci"
    GECIS_UCRETI = 10.0
    ABONELIK_UCRETI = 200.0
    RENK = "#4ecca3"


class YasliKarti(Kart):
    KOD = "YASLI"
    AD = "65+"
    GECIS_UCRETI = 0.0
    ABONELIK_UCRETI = 0.0
    RENK = "#ffb703"

    # [ÇOK BİÇİMLİLİK]: 65+ kartta geçiş her zaman ücretsizdir.
    def gecis_yap(self, bugun=None):
        return 0.0


KART_TIPLERI = {sinif.KOD: sinif for sinif in (TamKart, OgrenciKarti, YasliKarti)}


def _sadelestir(metin):
    """'Öğrenci', 'ÖĞRENCİ', 'ogrenci' ve farklı kodlanmış yazımları aynı hale getirir."""
    metin = unicodedata.normalize("NFKD", str(metin).strip())
    metin = "".join(h for h in metin if not unicodedata.combining(h))
    return metin.replace("ı", "i").replace("İ", "I").upper()


_ESKI_ADLAR = {_sadelestir(s.AD): s for s in KART_TIPLERI.values()}


def kart_sinifi(tip):
    """Kod ya da eski sürümdeki ad ile kart sınıfını bulur. Bulamazsa hata verir (sessizce Tam yapmaz)."""
    sade = _sadelestir(tip)
    sinif = KART_TIPLERI.get(sade) or _ESKI_ADLAR.get(sade)
    if sinif is None:
        raise GecersizKartTipiHatasi(f"Bilinmeyen kart tipi: {tip!r}")
    return sinif
