"""
ARAYÜZ (Tkinter)
================
Tüm iş kuralları ulasim/sistem.py ve ulasim/kartlar.py içinde. Bu dosya sadece ekranı çizer,
kullanıcıdan gelen tıklamaları sisteme iletir ve hataları (try/except) kullanıcıya gösterir.
"""
import tkinter as tk
from tkinter import ttk, messagebox

from .kartlar import KART_TIPLERI, UlasimHatasi, YetersizBakiyeHatasi
from .sistem import UlasimSistemi

# --- Renkler --------------------------------------------------------------
ARKA = "#1a1a2e"
PANEL = "#16213e"
PANEL_KOYU = "#0f3460"
VURGU = "#4ecca3"
TEHLIKE = "#e94560"
SARI = "#ffc107"
YAZI = "#eaeaea"
SOLUK = "#9aa5b1"

YAZI_TIPI = "Segoe UI"
HIZLI_TUTARLAR = (20, 50, 100, 200)


def tl(tutar):
    """1234.5 -> '1.234,50 TL'"""
    metin = f"{tutar:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{metin} TL"


class UlasimApp:
    def __init__(self, root, sistem=None):
        self.root = root
        self.sistem = sistem or UlasimSistemi()
        self.secili_no = None

        root.title("Akıllı Ulaşım Sistemi")
        root.configure(bg=ARKA)
        self._boyut_ayarla(1200, 860)

        self._stil_ayarla()
        self._ust_bolum()
        self._istatistik_bolumu()
        self._durum_cubugu()          # gövdeden önce yerleşir ki pencere küçülünce kaybolmasın
        govde = tk.Frame(root, bg=ARKA)
        govde.pack(fill="both", expand=True, padx=20, pady=(0, 10))
        govde.columnconfigure(0, weight=3)
        govde.columnconfigure(1, weight=2)
        govde.rowconfigure(0, weight=1)
        self._sol_bolum(govde)
        self._sag_bolum(govde)

        self.yenile()
        for uyari in self.sistem.uyarilar:
            print("UYARI:", uyari)
        if self.sistem.uyarilar:
            self.durum(f"{len(self.sistem.uyarilar)} kayıt okunamadı ve atlandı (ayrıntılar terminalde).", TEHLIKE)

    # ======================================================================
    # Görünüm
    # ======================================================================
    def _boyut_ayarla(self, genislik, yukseklik):
        """Pencereyi ekran ölçeğine (%100, %125, %150...) göre büyütür, ekrandan taşırmaz."""
        olcek = max(1.0, self.root.winfo_fpixels("1i") / 96)
        ekran_g, ekran_y = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        g = min(int(genislik * olcek), int(ekran_g * 0.95))
        y = min(int(yukseklik * olcek), int(ekran_y * 0.90))
        self.root.geometry(f"{g}x{y}+{(ekran_g - g) // 2}+{max(0, (ekran_y - y) // 2 - 20)}")
        self.root.minsize(int(900 * olcek), int(640 * olcek))
        if g < genislik * olcek or y < yukseklik * olcek:
            self.root.state("zoomed")        # küçük ekranda tam ekran aç

    def _stil_ayarla(self):
        s = ttk.Style(self.root)
        s.theme_use("clam")
        s.configure("Treeview", background=PANEL_KOYU, fieldbackground=PANEL_KOYU, foreground=YAZI,
                    rowheight=28, borderwidth=0, font=(YAZI_TIPI, 10))
        s.configure("Treeview.Heading", background=PANEL, foreground=VURGU, relief="flat",
                    font=(YAZI_TIPI, 10, "bold"), padding=6)
        s.map("Treeview", background=[("selected", VURGU)], foreground=[("selected", "black")])
        s.map("Treeview.Heading", background=[("active", PANEL_KOYU)])
        s.configure("TCombobox", fieldbackground="white", padding=4)
        s.configure("Vertical.TScrollbar", background=PANEL, troughcolor=ARKA, borderwidth=0, arrowcolor=SOLUK)

    def _panel(self, ust, baslik):
        cerceve = tk.Frame(ust, bg=PANEL, padx=14, pady=12)
        tk.Label(cerceve, text=baslik, bg=PANEL, fg=YAZI, font=(YAZI_TIPI, 12, "bold")).pack(anchor="w", pady=(0, 8))
        return cerceve

    def _buton(self, ust, metin, komut, renk=VURGU, yazi="black", **kw):
        b = tk.Button(ust, text=metin, command=komut, bg=renk, fg=yazi, activebackground=renk,
                      activeforeground=yazi, relief="flat", cursor="hand2", bd=0,
                      font=kw.pop("font", (YAZI_TIPI, 10, "bold")), padx=kw.pop("padx", 12),
                      pady=kw.pop("pady", 6), **kw)
        return b

    def _ust_bolum(self):
        ust = tk.Frame(self.root, bg=ARKA)
        ust.pack(fill="x", padx=20, pady=(18, 6))
        tk.Label(ust, text="🚌 Akıllı Ulaşım Sistemi", bg=ARKA, fg=VURGU,
                 font=(YAZI_TIPI, 22, "bold")).pack(side="left")
        tk.Label(ust, text="Şehir içi toplu taşıma kart yönetimi", bg=ARKA, fg=SOLUK,
                 font=(YAZI_TIPI, 11)).pack(side="left", padx=14, pady=(10, 0))

    def _istatistik_bolumu(self):
        satir = tk.Frame(self.root, bg=ARKA)
        satir.pack(fill="x", padx=20, pady=(6, 12))
        self.istatistik_etiketleri = {}
        kutular = [
            ("kart_sayisi", "Kayıtlı kart", "💳"),
            ("toplam_bakiye", "Toplam bakiye", "💰"),
            ("aktif_abonelik", "Aktif abonelik", "🔄"),
            ("bugunku_gecis", "Bugünkü geçiş", "🚏"),
        ]
        for i, (anahtar, baslik, simge) in enumerate(kutular):
            satir.columnconfigure(i, weight=1)
            kutu = tk.Frame(satir, bg=PANEL, padx=16, pady=10)
            kutu.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 10, 0))
            tk.Label(kutu, text=f"{simge}  {baslik}", bg=PANEL, fg=SOLUK, font=(YAZI_TIPI, 10)).pack(anchor="w")
            deger = tk.Label(kutu, text="-", bg=PANEL, fg=YAZI, font=(YAZI_TIPI, 18, "bold"))
            deger.pack(anchor="w")
            self.istatistik_etiketleri[anahtar] = deger

    def _sol_bolum(self, ust):
        sol = self._sol = tk.Frame(ust, bg=ARKA)
        sol.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        # --- Yeni kart -------------------------------------------------
        yeni = self._panel(sol, "Yeni kart çıkar")
        yeni.pack(fill="x", pady=(0, 10))
        satir = tk.Frame(yeni, bg=PANEL)
        satir.pack(fill="x")
        tk.Label(satir, text="Yolcu adı", bg=PANEL, fg=SOLUK, font=(YAZI_TIPI, 10)).pack(side="left")
        self.ad_girisi = tk.Entry(satir, font=(YAZI_TIPI, 11), width=28, relief="flat")
        self.ad_girisi.pack(side="left", padx=8, ipady=4)
        self.ad_girisi.bind("<Return>", lambda e: self.kart_cikar())
        self._buton(satir, "＋ Kart çıkar", self.kart_cikar).pack(side="right")

        tip_satiri = tk.Frame(yeni, bg=PANEL)
        tip_satiri.pack(fill="x", pady=(8, 0))
        tk.Label(tip_satiri, text="Kart tipi", bg=PANEL, fg=SOLUK, font=(YAZI_TIPI, 10)).pack(side="left")
        self.secili_tip = tk.StringVar(value="TAM")
        for sinif in KART_TIPLERI.values():
            ucret = "ücretsiz" if sinif.GECIS_UCRETI == 0 else tl(sinif.GECIS_UCRETI)
            tk.Radiobutton(tip_satiri, text=f"{sinif.AD} ({ucret})", variable=self.secili_tip, value=sinif.KOD,
                           bg=PANEL, fg=YAZI, selectcolor=PANEL_KOYU, activebackground=PANEL,
                           activeforeground=sinif.RENK, font=(YAZI_TIPI, 10), cursor="hand2"
                           ).pack(side="left", padx=(12, 0))

        # --- Kart listesi ----------------------------------------------
        liste = self._panel(sol, "Kayıtlı kartlar")
        liste.pack(fill="both", expand=True)
        filtre = tk.Frame(liste, bg=PANEL)
        filtre.pack(fill="x", pady=(0, 8))
        tk.Label(filtre, text="🔍", bg=PANEL, fg=SOLUK).pack(side="left")
        self.arama = tk.StringVar()
        self.arama.trace_add("write", lambda *a: self.listeyi_doldur())
        tk.Entry(filtre, textvariable=self.arama, font=(YAZI_TIPI, 10), relief="flat", width=28
                 ).pack(side="left", padx=6, ipady=3)
        self.tip_filtresi = ttk.Combobox(filtre, state="readonly", width=10,
                                         values=["Tümü"] + [s.AD for s in KART_TIPLERI.values()])
        self.tip_filtresi.current(0)
        self.tip_filtresi.bind("<<ComboboxSelected>>", lambda e: self.listeyi_doldur())
        self.tip_filtresi.pack(side="left", padx=6)
        self.liste_sayaci = tk.Label(filtre, text="", bg=PANEL, fg=SOLUK, font=(YAZI_TIPI, 9))
        self.liste_sayaci.pack(side="right")

        kolonlar = ("no", "sahip", "tip", "bakiye", "abonelik")
        tablo_cerceve = tk.Frame(liste, bg=PANEL)
        tablo_cerceve.pack(fill="both", expand=True)
        self.tablo = ttk.Treeview(tablo_cerceve, columns=kolonlar, show="headings", selectmode="browse", height=7)
        for kolon, baslik, genislik, hiza in [
            ("no", "Kart No", 80, "center"), ("sahip", "Yolcu", 200, "w"), ("tip", "Tip", 80, "center"),
            ("bakiye", "Bakiye", 110, "e"), ("abonelik", "Abonelik", 130, "center"),
        ]:
            self.tablo.heading(kolon, text=baslik)
            self.tablo.column(kolon, width=genislik, anchor=hiza, stretch=(kolon == "sahip"))
        for sinif in KART_TIPLERI.values():
            self.tablo.tag_configure(sinif.KOD, foreground=sinif.RENK)
        kaydirma = ttk.Scrollbar(tablo_cerceve, orient="vertical", command=self.tablo.yview)
        self.tablo.configure(yscrollcommand=kaydirma.set)
        self.tablo.pack(side="left", fill="both", expand=True)
        kaydirma.pack(side="right", fill="y")
        self.tablo.bind("<<TreeviewSelect>>", self._secim_degisti)

    def _sag_bolum(self, ust):
        sag = tk.Frame(ust, bg=ARKA)
        sag.grid(row=0, column=1, sticky="nsew")

        # --- Kart önizleme ---------------------------------------------
        on = self._panel(sag, "Seçili kart")
        on.pack(fill="x", pady=(0, 10))
        self.kart_tuvali = tk.Canvas(on, width=380, height=200, bg=PANEL, highlightthickness=0)
        self.kart_tuvali.pack()

        # --- İşlemler ---------------------------------------------------
        islem = self._panel(sag, "İşlemler")
        islem.pack(fill="x", pady=(0, 10))

        tk.Label(islem, text="Bakiye yükle", bg=PANEL, fg=SOLUK, font=(YAZI_TIPI, 10)).pack(anchor="w")
        yukleme = tk.Frame(islem, bg=PANEL)
        yukleme.pack(fill="x", pady=(4, 10))
        for tutar in HIZLI_TUTARLAR:
            self._buton(yukleme, f"{tutar} TL", lambda t=tutar: self.bakiye_yukle(t), renk="#28a745",
                        yazi="white", padx=10).pack(side="left", padx=(0, 6))
        self.tutar_girisi = tk.Entry(yukleme, width=7, font=(YAZI_TIPI, 11), relief="flat", justify="right")
        self.tutar_girisi.pack(side="left", padx=(6, 4), ipady=4)
        self.tutar_girisi.bind("<Return>", lambda e: self.bakiye_yukle(self.tutar_girisi.get()))
        self._buton(yukleme, "Yükle", lambda: self.bakiye_yukle(self.tutar_girisi.get()),
                    renk="#28a745", yazi="white").pack(side="left")

        self.abonelik_butonu = self._buton(islem, "🔄 Abonelik al", self.abonelik_al, renk=SARI)
        self.abonelik_butonu.pack(fill="x", pady=(0, 8))
        self.turnike_butonu = self._buton(islem, "🚌  TURNİKEDEN GEÇ", self.gecis_yap, renk=TEHLIKE, yazi="white",
                                          font=(YAZI_TIPI, 14, "bold"), pady=8)
        self.turnike_butonu.pack(fill="x")
        self._buton(islem, "🗑 Kartı sil", self.kart_sil, renk=PANEL, yazi=TEHLIKE,
                    font=(YAZI_TIPI, 9)).pack(anchor="e", pady=(8, 0))

        # --- İşlem geçmişi ----------------------------------------------
        gecmis = self._panel(self._sol, "İşlem geçmişi")
        gecmis.pack(fill="both", expand=True, pady=(10, 0))
        self.gecmis_basligi = gecmis.winfo_children()[0]
        kolonlar = ("zaman", "kart", "islem", "tutar")
        self.gecmis_tablosu = ttk.Treeview(gecmis, columns=kolonlar, show="headings", height=5)
        for kolon, baslik, genislik, hiza in [
            ("zaman", "Zaman", 150, "w"), ("kart", "Kart", 70, "center"),
            ("islem", "İşlem", 300, "w"), ("tutar", "Tutar", 110, "e"),
        ]:
            self.gecmis_tablosu.heading(kolon, text=baslik)
            self.gecmis_tablosu.column(kolon, width=genislik, anchor=hiza, stretch=(kolon == "islem"))
        self.gecmis_tablosu.tag_configure("arti", foreground=VURGU)
        self.gecmis_tablosu.tag_configure("eksi", foreground="#ff8fa3")
        self.gecmis_tablosu.pack(fill="both", expand=True)

    def _durum_cubugu(self):
        self.durum_etiketi = tk.Label(self.root, text="", bg=PANEL_KOYU, fg=YAZI, anchor="w",
                                      font=(YAZI_TIPI, 10), padx=20, pady=6)
        self.durum_etiketi.pack(fill="x", side="bottom")

    # ======================================================================
    # Ekranı güncelleme
    # ======================================================================
    def yenile(self):
        self.listeyi_doldur()
        self._istatistikleri_guncelle()
        self._karti_ciz()
        self._gecmisi_doldur()
        self._butonlari_guncelle()

    def listeyi_doldur(self):
        metin = self.arama.get()
        secim = self.tip_filtresi.get()
        tip = next((s.KOD for s in KART_TIPLERI.values() if s.AD == secim), None)
        kartlar = self.sistem.ara(metin, tip)

        self.tablo.delete(*self.tablo.get_children())
        for k in kartlar:
            if k.abonelik_aktif():
                abonelik = f"✔ {k.abonelik_bitis.strftime('%d.%m.%Y')}"
            else:
                abonelik = "—"
            self.tablo.insert("", "end", iid=str(k.kart_no), tags=(k.KOD,),
                              values=(k.kart_no, k.sahip, k.AD, tl(k.bakiye), abonelik))
        self.liste_sayaci.config(text=f"{len(kartlar)} / {len(self.sistem.kartlar)} kart")

        if self.secili_no is not None and self.tablo.exists(str(self.secili_no)):
            self.tablo.selection_set(str(self.secili_no))
            self.tablo.see(str(self.secili_no))

    def _istatistikleri_guncelle(self):
        ist = self.sistem.istatistik()
        for anahtar, etiket in self.istatistik_etiketleri.items():
            deger = ist[anahtar]
            etiket.config(text=tl(deger) if anahtar == "toplam_bakiye" else str(deger))

    def _yuvarlak_dikdortgen(self, x1, y1, x2, y2, r, **kw):
        noktalar = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                    x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.kart_tuvali.create_polygon(noktalar, smooth=True, **kw)

    def _karti_ciz(self):
        c = self.kart_tuvali
        c.delete("all")
        kart = self.sistem.kartlar.get(self.secili_no)
        if kart is None:
            self._yuvarlak_dikdortgen(10, 10, 370, 190, 24, fill=PANEL_KOYU, outline=SOLUK, dash=(4, 4))
            c.create_text(190, 100, text="Listeden bir kart seçin", fill=SOLUK, font=(YAZI_TIPI, 12))
            return
        self._yuvarlak_dikdortgen(10, 10, 370, 190, 24, fill=kart.RENK)
        self._yuvarlak_dikdortgen(10, 120, 370, 190, 24, fill=PANEL_KOYU)
        c.create_rectangle(10, 120, 370, 140, fill=PANEL_KOYU, outline=PANEL_KOYU)
        c.create_text(30, 34, text="AKILLI ULAŞIM", anchor="w", fill="#10131f", font=(YAZI_TIPI, 11, "bold"))
        c.create_text(350, 34, text=kart.AD.upper(), anchor="e", fill="#10131f", font=(YAZI_TIPI, 11, "bold"))
        c.create_rectangle(30, 56, 72, 86, fill="#f4d58d", outline="#c9a227")          # çip
        c.create_text(90, 71, text=f"No {kart.kart_no}", anchor="w", fill="#10131f", font=("Consolas", 15, "bold"))
        c.create_text(30, 104, text=kart.sahip.upper(), anchor="w", fill="#10131f", font=(YAZI_TIPI, 12, "bold"))
        c.create_text(30, 158, text=tl(kart.bakiye), anchor="w", fill=YAZI, font=(YAZI_TIPI, 18, "bold"))
        if kart.abonelik_aktif():
            abonelik, renk = f"Abonelik: {kart.abonelik_bitis.strftime('%d.%m.%Y')}'e kadar", VURGU
        else:
            abonelik, renk = "Abonelik yok", SOLUK
        c.create_text(350, 152, text=abonelik, anchor="e", fill=renk, font=(YAZI_TIPI, 9))
        ucret = "Ücretsiz geçiş" if kart.GECIS_UCRETI == 0 else f"Geçiş: {tl(kart.GECIS_UCRETI)}"
        c.create_text(350, 170, text=ucret, anchor="e", fill=SOLUK, font=(YAZI_TIPI, 9))

    def _gecmisi_doldur(self):
        self.gecmis_tablosu.delete(*self.gecmis_tablosu.get_children())
        kayitlar = self.sistem.kart_gecmisi(self.secili_no)
        baslik = f"İşlem geçmişi · Kart {self.secili_no}" if self.secili_no else "İşlem geçmişi · tüm kartlar"
        self.gecmis_basligi.config(text=baslik)
        for i in kayitlar:
            tutar = "" if i.tutar == 0 else (f"+{tl(i.tutar)}" if i.tutar > 0 else f"−{tl(-i.tutar)}")
            islem = f"{i.tur} ({i.aciklama})" if i.aciklama else i.tur
            etiket = "arti" if i.tutar > 0 else ("eksi" if i.tutar < 0 else "")
            tarih, saat = i.zaman.split(" ")
            zaman = f"{tarih[8:10]}.{tarih[5:7]}.{tarih[:4]} {saat}"      # 2026-12-18 -> 18.12.2026
            self.gecmis_tablosu.insert("", "end", values=(zaman, i.kart_no, islem, tutar), tags=(etiket,))

    def _butonlari_guncelle(self):
        kart = self.sistem.kartlar.get(self.secili_no)
        if kart is None:
            self.abonelik_butonu.config(text="🔄 Abonelik al (30 gün)")
            return
        ucret = "ücretsiz" if kart.ABONELIK_UCRETI == 0 else tl(kart.ABONELIK_UCRETI)
        eylem = "Aboneliği uzat" if kart.abonelik_aktif() else "Abonelik al"
        self.abonelik_butonu.config(text=f"🔄 {eylem} (30 gün · {ucret})")

    def durum(self, metin, renk=VURGU):
        self.durum_etiketi.config(text=metin, fg=renk)

    # ======================================================================
    # Olaylar
    # ======================================================================
    def _secim_degisti(self, _olay=None):
        secim = self.tablo.selection()
        yeni = int(secim[0]) if secim else None
        if yeni != self.secili_no:
            self.secili_no = yeni
            self._karti_ciz()
            self._gecmisi_doldur()
            self._butonlari_guncelle()

    def _secili_kart_no(self):
        if self.secili_no is None or self.secili_no not in self.sistem.kartlar:
            raise UlasimHatasi("Lütfen önce listeden bir kart seçin.")
        return self.secili_no

    def _guvenli(self, islem):
        """[HATA YÖNETİMİ]: Tüm buton işlemleri buradan geçer; hata olursa program kapanmaz.
        İşlem başarılıysa True döndürür."""
        basarili = False
        try:
            islem()
            basarili = True
        except YetersizBakiyeHatasi as e:
            self.durum(str(e), TEHLIKE)
            messagebox.showerror("İşlem reddedildi", f"{e}\n\nLütfen bakiye yükleyin.")
        except UlasimHatasi as e:
            self.durum(str(e), TEHLIKE)
            messagebox.showwarning("Uyarı", str(e))
        except Exception as e:  # beklenmeyen hata
            self.durum(f"Beklenmeyen hata: {e}", TEHLIKE)
            messagebox.showerror("Beklenmeyen hata", str(e))
        self.yenile()
        return basarili

    def kart_cikar(self):
        def islem():
            kart = self.sistem.kart_olustur(self.ad_girisi.get(), self.secili_tip.get())
            self.ad_girisi.delete(0, tk.END)
            self.arama.set("")
            self.secili_no = kart.kart_no
            self.durum(f"✔ {kart.sahip} adına {kart.kart_no} numaralı {kart.AD} kart çıkarıldı.")
        self._guvenli(islem)

    def bakiye_yukle(self, tutar):
        def islem():
            no = self._secili_kart_no()
            if isinstance(tutar, str) and not tutar.strip():
                raise UlasimHatasi("Yüklenecek tutarı yazın ya da hazır tutarlardan birini seçin.")
            yuklenen = self.sistem.bakiye_yukle(no, str(tutar).replace(",", "."))
            self.tutar_girisi.delete(0, tk.END)
            self.durum(f"✔ Kart {no}: {tl(yuklenen)} yüklendi. Yeni bakiye {tl(self.sistem.kart(no).bakiye)}.")
        self._guvenli(islem)

    def abonelik_al(self):
        def islem():
            no = self._secili_kart_no()
            ucret = self.sistem.abonelik_al(no)
            kart = self.sistem.kart(no)
            self.durum(f"✔ Kart {no}: abonelik {kart.abonelik_bitis.strftime('%d.%m.%Y')} tarihine kadar aktif"
                       + (f" ({tl(ucret)} kesildi)." if ucret else "."))
        self._guvenli(islem)

    def gecis_yap(self):
        def islem():
            no = self._secili_kart_no()
            ucret = self.sistem.gecis_yap(no)
            kart = self.sistem.kart(no)
            if ucret:
                self.durum(f"✔ Geçiş onaylandı · {tl(ucret)} kesildi · kalan bakiye {tl(kart.bakiye)}. İyi yolculuklar!")
            else:
                self.durum("✔ Geçiş onaylandı · ücretsiz. İyi yolculuklar!")
        self._turnike_isigi(VURGU if self._guvenli(islem) else "#7a1022")

    def _turnike_isigi(self, renk):
        """Turnike butonunu kısa süre yeşil/kırmızı yakar."""
        self.turnike_butonu.config(bg=renk, activebackground=renk)
        self.root.after(700, lambda: self.turnike_butonu.config(bg=TEHLIKE, activebackground=TEHLIKE))

    def kart_sil(self):
        def islem():
            no = self._secili_kart_no()
            kart = self.sistem.kart(no)
            uyari = f"{kart.kart_no} numaralı kart ({kart.sahip}) silinsin mi?"
            if kart.bakiye > 0:
                uyari += f"\n\nKartta {tl(kart.bakiye)} bakiye var."
            if not messagebox.askyesno("Kartı sil", uyari):
                return
            self.sistem.kart_sil(no)
            self.secili_no = None
            self.durum(f"Kart {no} silindi.", SARI)
        self._guvenli(islem)


def calistir():
    try:  # Windows'ta yazıların bulanık görünmemesi için (ekran ölçeği %125, %150 ise)
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    root = tk.Tk()
    try:
        sistem = UlasimSistemi()
    except UlasimHatasi as e:
        root.withdraw()
        messagebox.showerror("Veri dosyası okunamadı", str(e))
        root.destroy()
        return
    UlasimApp(root, sistem)
    root.mainloop()
