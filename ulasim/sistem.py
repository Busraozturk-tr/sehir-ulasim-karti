"""
SİSTEM YÖNETİMİ
===============
Kartları ve işlem geçmişini JSON dosyasında saklar.

Eski sürümdeki iki hata burada çözüldü:
- Veriler virgülle ayrılmış metin yerine JSON ile saklanır. İsimde virgül olsa da dosya bozulmaz.
- Yeni kart numarası "kart sayısı + 1001" değil, "en büyük numara + 1" olur. Bir kart silinse ya da
  okunamasa bile iki kart aynı numarayı almaz.
Eski sürümün 'sehir_kartlari_veritabani.txt' dosyası varsa ilk açılışta otomatik aktarılır.
"""
from dataclasses import dataclass, asdict
from datetime import date, datetime, timedelta
from pathlib import Path
import json
import os

from .kartlar import Kart, kart_sinifi, UlasimHatasi, ABONELIK_SURESI_GUN

PROJE_KLASORU = Path(__file__).resolve().parent.parent
VARSAYILAN_DOSYA = PROJE_KLASORU / "veri" / "kartlar.json"
ESKI_DOSYA_ADI = "sehir_kartlari_veritabani.txt"
ILK_KART_NO = 1001
EN_UZUN_AD = 40


@dataclass
class Islem:
    zaman: str          # "2026-12-18 14:05"
    kart_no: int
    tur: str            # "Kart çıkarma", "Bakiye yükleme", "Abonelik", "Geçiş", "Kart silme"
    tutar: float        # bakiyeye etkisi: yüklemede +, harcamada -
    aciklama: str = ""


class UlasimSistemi:
    def __init__(self, dosya=VARSAYILAN_DOSYA):
        self.dosya = Path(dosya)
        self.kartlar = {}            # kart_no -> Kart
        self.gecmis = []             # Islem listesi (eskiden yeniye)
        self.uyarilar = []           # yükleme sırasında atlanan kayıtlar
        self._yukle()

    # ------------------------------------------------------------------
    # Dosya işlemleri
    # ------------------------------------------------------------------
    def _yukle(self):
        if self.dosya.exists():
            try:
                veri = json.loads(self.dosya.read_text(encoding="utf-8-sig"))
            except (OSError, ValueError) as e:
                raise UlasimHatasi(f"Veri dosyası okunamadı: {e}")
            for kayit in veri.get("kartlar", []):
                try:
                    kart = Kart.sozlukten_olustur(kayit)
                    self.kartlar[kart.kart_no] = kart
                except (KeyError, ValueError, UlasimHatasi) as e:
                    self.uyarilar.append(f"Atlanan kart kaydı {kayit!r}: {e}")
            self.gecmis = [Islem(**i) for i in veri.get("gecmis", [])]
        else:
            eski = self.dosya.parent.parent / ESKI_DOSYA_ADI
            if eski.exists():
                self._eski_dosyadan_aktar(eski)

    def _eski_dosyadan_aktar(self, yol):
        """Eski sürümün 'no,ad,tip,bakiye,abonelik' satırlarını okur."""
        for satir in yol.read_text(encoding="utf-8-sig").splitlines():
            parcalar = satir.strip().split(",")
            if len(parcalar) < 5:
                continue
            # İsimde virgül varsa: ilk parça no, son üç parça tip/bakiye/abonelik, aradakiler isim
            kart_no, tip, bakiye, abonelik = parcalar[0], parcalar[-3], parcalar[-2], parcalar[-1]
            ad = ",".join(parcalar[1:-3])
            try:
                sinif = kart_sinifi(tip)
                # Eski sürümde abonelik süresizdi; aktarılırken 30 günlük abonelik verilir.
                bitis = date.today() + timedelta(days=ABONELIK_SURESI_GUN) if abonelik.strip() == "True" else None
                self.kartlar[int(kart_no)] = sinif(int(kart_no), ad, float(bakiye), bitis)
            except (ValueError, UlasimHatasi) as e:
                self.uyarilar.append(f"Eski dosyada atlanan satır {satir!r}: {e}")
        if self.kartlar:
            self.kaydet()

    def kaydet(self):
        self.dosya.parent.mkdir(parents=True, exist_ok=True)
        veri = {
            "kartlar": [k.sozluge_cevir() for k in self.kartlar.values()],
            "gecmis": [asdict(i) for i in self.gecmis],
        }
        # Önce geçici dosyaya yaz, sonra değiştir: yazarken program kapanırsa eski veri bozulmaz.
        gecici = self.dosya.with_suffix(".tmp")
        gecici.write_text(json.dumps(veri, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(gecici, self.dosya)

    # ------------------------------------------------------------------
    # Yardımcılar
    # ------------------------------------------------------------------
    def _kaydet_ve_logla(self, kart_no, tur, tutar, aciklama=""):
        zaman = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.gecmis.append(Islem(zaman, kart_no, tur, round(tutar, 2), aciklama))
        self.kaydet()

    def kart(self, kart_no):
        try:
            return self.kartlar[int(kart_no)]
        except (KeyError, ValueError):
            raise UlasimHatasi(f"{kart_no} numaralı kart bulunamadı.")

    def _yeni_no(self):
        kullanilan = set(self.kartlar) | {i.kart_no for i in self.gecmis}
        return max(kullanilan, default=ILK_KART_NO - 1) + 1

    # ------------------------------------------------------------------
    # İşlemler
    # ------------------------------------------------------------------
    def kart_olustur(self, sahip, tip):
        sahip = " ".join(str(sahip).split())
        if not sahip:
            raise UlasimHatasi("Yolcu adı boş olamaz.")
        if len(sahip) > EN_UZUN_AD:
            raise UlasimHatasi(f"Yolcu adı en fazla {EN_UZUN_AD} karakter olabilir.")
        sinif = kart_sinifi(tip)
        kart = sinif(self._yeni_no(), sahip)
        self.kartlar[kart.kart_no] = kart
        self._kaydet_ve_logla(kart.kart_no, "Kart çıkarma", 0, f"{kart.AD} kart · {sahip}")
        return kart

    def kart_sil(self, kart_no):
        kart = self.kart(kart_no)
        del self.kartlar[kart.kart_no]
        self._kaydet_ve_logla(kart.kart_no, "Kart silme", 0, f"{kart.sahip} · kalan bakiye {kart.bakiye:.2f} TL")

    def bakiye_yukle(self, kart_no, tutar):
        kart = self.kart(kart_no)
        yuklenen = kart.bakiye_yukle(tutar)
        self._kaydet_ve_logla(kart.kart_no, "Bakiye yükleme", yuklenen)
        return yuklenen

    def abonelik_al(self, kart_no):
        kart = self.kart(kart_no)
        ucret = kart.abonelik_al()
        self._kaydet_ve_logla(kart.kart_no, "Abonelik", -ucret,
                              f"bitiş {kart.abonelik_bitis.strftime('%d.%m.%Y')}")
        return ucret

    def gecis_yap(self, kart_no):
        kart = self.kart(kart_no)
        ucret = kart.gecis_yap()
        if kart.GECIS_UCRETI == 0:
            aciklama = "ücretsiz geçiş"
        elif ucret == 0:
            aciklama = "abonelik ile"
        else:
            aciklama = ""
        self._kaydet_ve_logla(kart.kart_no, "Geçiş", -ucret, aciklama)
        return ucret

    # ------------------------------------------------------------------
    # Sorgular
    # ------------------------------------------------------------------
    def ara(self, metin="", tip=None):
        metin = metin.strip().casefold()
        sonuc = []
        for k in sorted(self.kartlar.values(), key=lambda k: k.kart_no):
            if tip and k.KOD != tip:
                continue
            if metin and metin not in k.sahip.casefold() and metin not in str(k.kart_no):
                continue
            sonuc.append(k)
        return sonuc

    def kart_gecmisi(self, kart_no=None, adet=100):
        liste = [i for i in self.gecmis if kart_no is None or i.kart_no == kart_no]
        return list(reversed(liste))[:adet]

    def istatistik(self):
        bugun = date.today().isoformat()
        return {
            "kart_sayisi": len(self.kartlar),
            "toplam_bakiye": round(sum(k.bakiye for k in self.kartlar.values()), 2),
            "aktif_abonelik": sum(1 for k in self.kartlar.values() if k.abonelik_aktif()),
            "bugunku_gecis": sum(1 for i in self.gecmis if i.tur == "Geçiş" and i.zaman.startswith(bugun)),
        }
