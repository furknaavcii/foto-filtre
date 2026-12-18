"""
Mini Foto Filtre - Tkinter Arayuz

Bu dosya sadece pencereyi, butonlari ve kullanici olaylarini yonetir.
Tum goruntu isleme matematigi src/core/islemler.py icindedir.
"""

import os
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox

import numpy as np
from PIL import Image, ImageTk

import src.core.islemler as F


# Renk paleti (slayttaki koyu tema)
ARKA_PLAN = "#18202c"
PANEL_RENK = "#1f2937"
BUTON_RENK = "#2c3749"
BUTON_HOVER = "#3b4a62"
VURGU_RENK = "#3478b5"
YAZI_RENK = "#e5e7eb"
ALT_YAZI = "#9ca3af"

MAX_GORUNTU_G = 560
MAX_GORUNTU_Y = 340


class Uygulama:
    def __init__(self, kok: tk.Tk):
        self.kok = kok
        self.kok.title("Mini Foto Filtre")
        self.kok.configure(bg=ARKA_PLAN)

        self.orijinal: np.ndarray | None = None
        self.taban: np.ndarray | None = None
        self.dizi: np.ndarray | None = None
        self.dosya_adi = ""

        # Geri al yigini (en fazla 25 adim saklar)
        self.gecmis: list[np.ndarray] = []
        self.max_gecmis = 25

        # Etkilesimli arac modu: "normal" | "kirp" | "boya"
        self.mod = "normal"
        self._kirp_baslangic: tuple[int, int] | None = None
        self._kirp_kutu_id: int | None = None
        self.boya_rengi: tuple[int, int, int] = (245, 158, 11)
        self.boya_rengi_hex = "#f59e0b"

        # Tkinter'in resmi cope atmamasi icin referansi sakliyoruz
        self.tk_resim = None
        self.gosterim_olcek = 1.0
        self.resim_x0 = 0
        self.resim_y0 = 0
        self._kaydirici_guncelleniyor = False

        self._arayuzu_kur()
        self.kok.bind("<Control-z>", lambda _e: self.geri_al())
        self._ornek_yukle()

    def _arayuzu_kur(self):
        # 1) Ust goruntu alani + sagda canli histogram paneli
        ust_alan = tk.Frame(self.kok, bg=ARKA_PLAN)
        ust_alan.pack(padx=14, pady=(12, 8))

        resim_cerceve = tk.Frame(ust_alan, bg="#111827", bd=1, relief="solid")
        resim_cerceve.pack(side="left")

        self.tuval = tk.Canvas(
            resim_cerceve,
            width=MAX_GORUNTU_G,
            height=MAX_GORUNTU_Y,
            bg="#111827",
            highlightthickness=0,
        )
        self.tuval.pack()
        self.tuval.bind("<ButtonPress-1>", self._tuval_basildi)
        self.tuval.bind("<B1-Motion>", self._tuval_suruklendi)
        self.tuval.bind("<ButtonRelease-1>", self._tuval_birakildi)

        # Canli parlaklik histogrami paneli
        hist_panel = tk.Frame(ust_alan, bg=PANEL_RENK, bd=1, relief="solid", padx=8, pady=8)
        hist_panel.pack(side="left", padx=(10, 0), fill="y")

        tk.Label(
            hist_panel,
            text="Parlaklik Histogrami",
            bg=PANEL_RENK,
            fg=YAZI_RENK,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(0, 6))

        self.hist_g = 210
        self.hist_y = 220
        self.hist_tuval = tk.Canvas(
            hist_panel,
            width=self.hist_g,
            height=self.hist_y,
            bg="#111827",
            highlightthickness=0,
        )
        self.hist_tuval.pack()

        eksen = tk.Frame(hist_panel, bg=PANEL_RENK)
        eksen.pack(fill="x", pady=(2, 6))
        tk.Label(eksen, text="0 (Koyu)", bg=PANEL_RENK, fg=ALT_YAZI, font=("Segoe UI", 8)).pack(side="left")
        tk.Label(eksen, text="255 (Acik)", bg=PANEL_RENK, fg=ALT_YAZI, font=("Segoe UI", 8)).pack(side="right")

        self.hist_ozet = tk.Label(
            hist_panel,
            text="Ort: -",
            bg=PANEL_RENK,
            fg=ALT_YAZI,
            justify="left",
            anchor="w",
            font=("Segoe UI", 8),
        )
        self.hist_ozet.pack(fill="x", pady=(4, 0))

        # 2) Ust islem cubugu
        self._buton_cubugu([
            ("Ac", self.ac),
            ("Geri Al", self.geri_al),
            ("Sifirla", self.sifirla),
            ("Dondur", lambda: self.uygula(F.dondur, "90° donduruldu")),
            ("Aynala", lambda: self.uygula(F.aynala, "Yatay aynalandi")),
            ("Dikey Aynala", lambda: self.uygula(F.dikey_aynala, "Dikey aynalandi")),
            ("Toplu Islem", self.toplu_islem_penceresi),
            ("Kaydet", self.kaydet),
        ])

        # 3) Filtre satiri 1
        self._buton_cubugu([
            ("Gri", lambda: self.uygula(F.gri, "Gri tonlama uygulandi")),
            ("Parlak +", lambda: self.uygula(lambda d: F.parlaklik(d, 40), "Parlaklik +40")),
            ("Karart -", lambda: self.uygula(lambda d: F.parlaklik(d, -40), "Parlaklik -40")),
            ("Negatif", lambda: self.uygula(F.negatif, "Negatif uygulandi")),
            ("Kirmizi +", lambda: self.uygula(lambda d: F.kirmizi_guclendir(d, 40), "Kirmizi guclendirildi")),
            ("Yumusat", lambda: self.uygula(F.yumusat, "Yumusatma uygulandi")),
        ])

        # 4) Filtre satiri 2
        self._buton_cubugu([
            ("Esikle", lambda: self.uygula(lambda d: F.esik(d, 128), "Esikleme (128) uygulandi")),
            ("Sepya", lambda: self.uygula(F.sepya, "Sepya uygulandi")),
            ("Bulanik", lambda: self.uygula(lambda d: F.bulanik(d, 3), "Bulaniklastirma uygulandi")),
            ("Kenar", lambda: self.uygula(F.kenar, "Kenar bulma (Pillow) uygulandi")),
            ("Keskinlestir", lambda: self.uygula(F.keskinlestir, "Keskinlestirme uygulandi")),
            ("Sobel Kenar", lambda: self.uygula(F.sobel_kenar, "Sobel konvolusyon kenar uygulandi")),
        ])

        # 4.5) Etkilesimli araclar satiri
        self.arac_cerceve = tk.Frame(self.kok, bg=ARKA_PLAN)
        self.arac_cerceve.pack(pady=(5, 2))

        self.kirp_btn = tk.Button(
            self.arac_cerceve,
            text="Kirp (Fareyle Sec)",
            command=self._kirp_modu_degistir,
            bg=BUTON_RENK,
            fg=YAZI_RENK,
            activebackground=BUTON_HOVER,
            activeforeground="#ffffff",
            relief="flat",
            padx=10,
            pady=5,
            font=("Segoe UI", 9),
            cursor="hand2",
        )
        self.kirp_btn.pack(side="left", padx=4)

        self.boya_btn = tk.Button(
            self.arac_cerceve,
            text="Boya Kovasi (BFS)",
            command=self._boya_modu_degistir,
            bg=BUTON_RENK,
            fg=YAZI_RENK,
            activebackground=BUTON_HOVER,
            activeforeground="#ffffff",
            relief="flat",
            padx=10,
            pady=5,
            font=("Segoe UI", 9),
            cursor="hand2",
        )
        self.boya_btn.pack(side="left", padx=4)

        self.boya_renk_btn = tk.Button(
            self.arac_cerceve,
            text="Renk Sec",
            command=self._boya_rengi_sec,
            bg=self.boya_rengi_hex,
            fg="#111827",
            relief="flat",
            padx=8,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        )
        self.boya_renk_btn.pack(side="left", padx=4)

        tk.Label(self.arac_cerceve, text="Tolerans:", bg=ARKA_PLAN, fg=ALT_YAZI, font=("Segoe UI", 9)).pack(
            side="left", padx=(8, 3)
        )
        self.tolerans_var = tk.IntVar(value=35)
        tk.Spinbox(
            self.arac_cerceve,
            from_=0,
            to=150,
            increment=5,
            width=4,
            textvariable=self.tolerans_var,
            bg="#111827",
            fg=YAZI_RENK,
            buttonbackground=BUTON_RENK,
            relief="flat",
            font=("Segoe UI", 9),
        ).pack(side="left", padx=(0, 4))

        # 5) Damga satiri (metin + renk + kose + buton)
        damga_cerceve = tk.Frame(self.kok, bg=ARKA_PLAN)
        damga_cerceve.pack(pady=(6, 4))

        self.damga_metni = tk.Entry(
            damga_cerceve,
            width=22,
            bg="#111827",
            fg=YAZI_RENK,
            insertbackground=YAZI_RENK,
            relief="flat",
            font=("Segoe UI", 10),
        )
        self.damga_metni.insert(0, "© Furkan")
        self.damga_metni.pack(side="left", padx=(0, 6), ipady=4)

        self.damga_renk_var = tk.StringVar(value="Beyaz")
        renk_menu = tk.OptionMenu(damga_cerceve, self.damga_renk_var, *F.DAMGA_RENKLERI.keys())
        renk_menu.config(
            bg=BUTON_RENK,
            fg=YAZI_RENK,
            activebackground=BUTON_HOVER,
            activeforeground="#ffffff",
            highlightthickness=0,
            relief="flat",
            font=("Segoe UI", 9),
        )
        renk_menu["menu"].config(bg=PANEL_RENK, fg=YAZI_RENK)
        renk_menu.pack(side="left", padx=3)

        self.damga_kose_var = tk.StringVar(value="Sag Alt")
        kose_menu = tk.OptionMenu(
            damga_cerceve, self.damga_kose_var, "Sag Alt", "Sol Alt", "Sag Ust", "Sol Ust"
        )
        kose_menu.config(
            bg=BUTON_RENK,
            fg=YAZI_RENK,
            activebackground=BUTON_HOVER,
            activeforeground="#ffffff",
            highlightthickness=0,
            relief="flat",
            font=("Segoe UI", 9),
        )
        kose_menu["menu"].config(bg=PANEL_RENK, fg=YAZI_RENK)
        kose_menu.pack(side="left", padx=3)

        tk.Button(
            damga_cerceve,
            text="Damga Ekle",
            command=self.damgala,
            bg=VURGU_RENK,
            fg="#ffffff",
            activebackground="#2563eb",
            activeforeground="#ffffff",
            relief="flat",
            padx=12,
            pady=5,
            font=("Segoe UI", 9, "bold"),
            cursor="hand2",
        ).pack(side="left", padx=(6, 0))

        # 6) Canli kaydiricilar: Parlaklik ve Kontrast
        kaydirici_cerceve = tk.Frame(self.kok, bg=ARKA_PLAN)
        kaydirici_cerceve.pack(pady=(2, 4))

        tk.Label(kaydirici_cerceve, text="Parlaklik", bg=ARKA_PLAN, fg=YAZI_RENK, font=("Segoe UI", 9)).grid(
            row=0, column=0, padx=(0, 8), sticky="e"
        )
        self.parlaklik_kaydirici = tk.Scale(
            kaydirici_cerceve,
            from_=-100,
            to=100,
            orient="horizontal",
            length=220,
            bg=ARKA_PLAN,
            fg=YAZI_RENK,
            troughcolor="#111827",
            highlightthickness=0,
            command=self._kaydiricilari_uygula,
        )
        self.parlaklik_kaydirici.grid(row=0, column=1, padx=(0, 18))

        tk.Label(kaydirici_cerceve, text="Kontrast", bg=ARKA_PLAN, fg=YAZI_RENK, font=("Segoe UI", 9)).grid(
            row=0, column=2, padx=(0, 8), sticky="e"
        )
        self.kontrast_kaydirici = tk.Scale(
            kaydirici_cerceve,
            from_=-100,
            to=100,
            orient="horizontal",
            length=220,
            bg=ARKA_PLAN,
            fg=YAZI_RENK,
            troughcolor="#111827",
            highlightthickness=0,
            command=self._kaydiricilari_uygula,
        )
        self.kontrast_kaydirici.grid(row=0, column=3)

        # Alt durum cubugu
        self.durum_etiketi = tk.Label(
            self.kok,
            text="Hazir",
            bg=ARKA_PLAN,
            fg=ALT_YAZI,
            anchor="w",
            font=("Segoe UI", 9),
        )
        self.durum_etiketi.pack(fill="x", padx=14, pady=(6, 10))

    def _buton_cubugu(self, ogeler: list[tuple[str, object]], ust_bosluk: int = 3):
        cerceve = tk.Frame(self.kok, bg=ARKA_PLAN)
        cerceve.pack(pady=ust_bosluk)
        for metin, komut in ogeler:
            btn = tk.Button(
                cerceve,
                text=metin,
                command=komut,
                bg=BUTON_RENK,
                fg=YAZI_RENK,
                activebackground=BUTON_HOVER,
                activeforeground="#ffffff",
                relief="flat",
                padx=10,
                pady=5,
                font=("Segoe UI", 9),
                cursor="hand2",
            )
            btn.pack(side="left", padx=3)
        return cerceve

    def _ornek_yukle(self):
        # Proje kokundeki ornek/manzara.png dosyasini bul
        proje_koku = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        ornek_yol = os.path.join(proje_koku, "ornek", "manzara.png")
        if os.path.exists(ornek_yol):
            self._dosyadan_yukle(ornek_yol)
        else:
            # Ornek dosya yoksa duz koyu bir tuval olustur
            self.orijinal = np.full((240, 320, 3), 40, dtype=np.uint8)
            self.taban = self.orijinal.copy()
            self.dizi = self.orijinal.copy()
            self.dosya_adi = "bos.png"
            self.goster()

    def _dosyadan_yukle(self, yol: str):
        self.orijinal = F.yukle(yol)
        self.taban = self.orijinal.copy()
        self.dizi = self.orijinal.copy()
        self.dosya_adi = os.path.basename(yol)
        self.gecmis.clear()
        self._mod_ayarla("normal")
        self._kaydiricilari_sifirla()
        self.goster()
        self._durum_guncelle(f"Acildi: {self.dosya_adi}")

    def _gecmise_kaydet(self):
        """Geri alabilmek icin mevcut goruntuyu yigina ekler."""
        if self.dizi is None:
            return
        self.gecmis.append(self.dizi.copy())
        if len(self.gecmis) > self.max_gecmis:
            self.gecmis.pop(0)

    def geri_al(self):
        """Yigindaki son goruntuye bir adim geri doner."""
        if not self.gecmis:
            self._durum_guncelle("Geri alinacak islem yok")
            return
        self.dizi = self.gecmis.pop()
        self.taban = self.dizi.copy()
        self._kaydiricilari_sifirla()
        self.goster()
        self._durum_guncelle(f"Geri alindi (kalan adim: {len(self.gecmis)})")

    def _mod_ayarla(self, yeni_mod: str):
        self.mod = yeni_mod
        self.kirp_btn.config(bg="#d97706" if self.mod == "kirp" else BUTON_RENK)
        self.boya_btn.config(bg="#0d9488" if self.mod == "boya" else BUTON_RENK)
        if self.mod == "kirp":
            self.tuval.config(cursor="crosshair")
        elif self.mod == "boya":
            self.tuval.config(cursor="tcross")
        else:
            self.tuval.config(cursor="")
        if self._kirp_kutu_id is not None:
            self.tuval.delete(self._kirp_kutu_id)
            self._kirp_kutu_id = None

    def _kirp_modu_degistir(self):
        if self.mod == "kirp":
            self._mod_ayarla("normal")
            self._durum_guncelle("Kirpma modu kapatildi")
        else:
            self._mod_ayarla("kirp")
            self._durum_guncelle("Kirpma modu acik: Fotograf uzerinde fareyle alan secin")

    def _boya_modu_degistir(self):
        if self.mod == "boya":
            self._mod_ayarla("normal")
            self._durum_guncelle("Boya kovasi kapatildi")
        else:
            self._mod_ayarla("boya")
            self._durum_guncelle("Boya kovasi acik: Boyamak istediginiz bolgeye tiklayin")

    def _boya_rengi_sec(self):
        rgb, hex_renk = colorchooser.askcolor(color=self.boya_rengi_hex, title="Boya Kovasi Rengi Sec")
        if rgb and hex_renk:
            self.boya_rengi = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
            self.boya_rengi_hex = hex_renk
            # Acik renkte siyah yazi, koyu renkte beyaz yazi sec
            parlak = 0.299 * self.boya_rengi[0] + 0.587 * self.boya_rengi[1] + 0.114 * self.boya_rengi[2]
            yazi = "#111827" if parlak > 140 else "#ffffff"
            self.boya_renk_btn.config(bg=hex_renk, fg=yazi)

    def _tuvalden_piksele(self, tx: int, ty: int) -> tuple[int, int]:
        """Tuval koordinatini gercek numpy goruntu koordinatina cevirir."""
        px = int((tx - self.resim_x0) / self.gosterim_olcek)
        py = int((ty - self.resim_y0) / self.gosterim_olcek)
        return px, py

    def _tuval_basildi(self, olay):
        if self.dizi is None:
            return
        if self.mod == "kirp":
            self._kirp_baslangic = (olay.x, olay.y)
            if self._kirp_kutu_id is not None:
                self.tuval.delete(self._kirp_kutu_id)
            self._kirp_kutu_id = self.tuval.create_rectangle(
                olay.x, olay.y, olay.x, olay.y, outline="#facc15", width=2, dash=(4, 2)
            )
        elif self.mod == "boya":
            px, py = self._tuvalden_piksele(olay.x, olay.y)
            h, w = self.dizi.shape[:2]
            if 0 <= px < w and 0 <= py < h:
                try:
                    tol = max(0, min(255, int(self.tolerans_var.get())))
                except (ValueError, tk.TclError):
                    tol = 35
                self.uygula(
                    lambda d: F.boya_kovasi(d, px, py, self.boya_rengi, tolerans=tol),
                    f"Boya kovasi uygulandi ({px}, {py}) - tolerans: {tol}",
                )

    def _tuval_suruklendi(self, olay):
        if self.mod == "kirp" and self._kirp_baslangic is not None and self._kirp_kutu_id is not None:
            x0, y0 = self._kirp_baslangic
            self.tuval.coords(self._kirp_kutu_id, x0, y0, olay.x, olay.y)

    def _tuval_birakildi(self, olay):
        if self.mod != "kirp" or self._kirp_baslangic is None or self.dizi is None:
            return
        x0, y0 = self._kirp_baslangic
        self._kirp_baslangic = None
        if self._kirp_kutu_id is not None:
            self.tuval.delete(self._kirp_kutu_id)
            self._kirp_kutu_id = None

        px1, py1 = self._tuvalden_piksele(x0, y0)
        px2, py2 = self._tuvalden_piksele(olay.x, olay.y)

        if abs(px2 - px1) >= 5 and abs(py2 - py1) >= 5:
            self.uygula(lambda d: F.kirp(d, px1, py1, px2, py2), "Fotograf kirpildi")
        self._mod_ayarla("normal")

    def _kaydiricilari_sifirla(self):
        self._kaydirici_guncelleniyor = True
        self.parlaklik_kaydirici.set(0)
        self.kontrast_kaydirici.set(0)
        self._kaydirici_guncelleniyor = False

    def _kaydiricilari_uygula(self, _deger=None):
        """Parlaklik ve kontrast kaydiricilarini hep taban goruntu uzerine uygular."""
        if self._kaydirici_guncelleniyor or self.taban is None:
            return
        p = int(self.parlaklik_kaydirici.get())
        k = int(self.kontrast_kaydirici.get())

        sonuc = self.taban
        if p != 0:
            sonuc = F.parlaklik(sonuc, p)
        if k != 0:
            sonuc = F.kontrast(sonuc, k)

        self.dizi = sonuc
        self.goster()
        self._durum_guncelle(f"Parlaklik: {p:+d}, Kontrast: {k:+d}")

    def damgala(self):
        if self.dizi is None:
            return
        metin = self.damga_metni.get()
        renk = self.damga_renk_var.get()
        kose = self.damga_kose_var.get()
        self.uygula(lambda d: F.damga(d, metin, renk=renk, kose=kose), f"Damga eklendi ({kose}, {renk})")

    def goster(self):
        """Guncel numpy dizisini tuvalde ortalayarak gosterir."""
        if self.dizi is None:
            return

        h, w = self.dizi.shape[:2]
        im = Image.fromarray(self.dizi)

        # Cok buyuk fotograflari pencereye sigacak sekilde orantili kucult
        olcek = min(MAX_GORUNTU_G / w, MAX_GORUNTU_Y / h, 1.0)
        self.gosterim_olcek = olcek
        yeni_g = max(1, int(w * olcek))
        yeni_y = max(1, int(h * olcek))
        if olcek < 1.0:
            im = im.resize((yeni_g, yeni_y), Image.Resampling.LANCZOS)

        self.tk_resim = ImageTk.PhotoImage(im)
        self.tuval.delete("all")

        # Resmi tuvalin ortasina yerlestir
        self.resim_x0 = (MAX_GORUNTU_G - yeni_g) // 2
        self.resim_y0 = (MAX_GORUNTU_Y - yeni_y) // 2
        self.tuval.create_image(self.resim_x0, self.resim_y0, anchor="nw", image=self.tk_resim)
        self._histogram_ciz()

    def _histogram_ciz(self):
        """Guncel fotografin parlaklik histogramini cubuk grafik olarak cizer."""
        if self.dizi is None:
            return
        self.hist_tuval.delete("all")
        sayilar, _ = F.parlaklik_histogrami(self.dizi, kutu_sayisi=32)
        en_buyuk = int(sayilar.max()) if sayilar.size else 1
        if en_buyuk == 0:
            en_buyuk = 1

        cubuk_g = self.hist_g / len(sayilar)
        for i, adet in enumerate(sayilar):
            yuk = (adet / en_buyuk) * (self.hist_y - 12)
            x1 = i * cubuk_g + 1
            x2 = (i + 1) * cubuk_g - 1
            y1 = self.hist_y - yuk
            y2 = self.hist_y
            self.hist_tuval.create_rectangle(x1, y1, x2, y2, fill="#60a5fa", outline="")

        gri_kanal = F.gri(self.dizi)[:, :, 0]
        self.hist_ozet.config(
            text=f"Ortalama: {gri_kanal.mean():.1f}\nMin: {int(gri_kanal.min())}  |  Max: {int(gri_kanal.max())}"
        )

    def _durum_guncelle(self, mesaj: str):
        if self.dizi is None:
            self.durum_etiketi.config(text=mesaj)
            return
        h, w = self.dizi.shape[:2]
        self.durum_etiketi.config(text=f"{mesaj}  |  {w}x{h} piksel")

    def uygula(self, fn, aciklama: str = "Filtre uygulandi"):
        """Verilen cekirdek fonksiyonunu guncel goruntuye uygular."""
        if self.dizi is None:
            return
        self._gecmise_kaydet()
        self.dizi = fn(self.dizi)
        self.taban = self.dizi.copy()
        self._kaydiricilari_sifirla()
        self.goster()
        self._durum_guncelle(aciklama)

    def ac(self):
        yol = filedialog.askopenfilename(
            title="Fotograf Sec",
            filetypes=[("Goruntu Dosyalari", "*.png *.jpg *.jpeg *.bmp *.webp"), ("Tum Dosyalar", "*.*")],
        )
        if yol:
            try:
                self._dosyadan_yukle(yol)
            except Exception as hata:
                messagebox.showerror("Hata", f"Dosya acilamadi:\n{hata}")

    def sifirla(self):
        if self.orijinal is None:
            return
        self._gecmise_kaydet()
        self.dizi = self.orijinal.copy()
        self.taban = self.orijinal.copy()
        self._kaydiricilari_sifirla()
        self.goster()
        self._durum_guncelle("Orijinal fotografa donuldu")

    def toplu_islem_penceresi(self):
        """Bir klasordeki tum fotograflara ayni filtreyi uygulamak icin pencere acar."""
        pencere = tk.Toplevel(self.kok)
        pencere.title("Toplu Klasor Islemi")
        pencere.configure(bg=ARKA_PLAN)
        pencere.resizable(False, False)

        filtreler = {
            "Gri": F.gri,
            "Sepya": F.sepya,
            "Negatif": F.negatif,
            "Esikle": lambda d: F.esik(d, 128),
            "Bulanik": lambda d: F.bulanik(d, 3),
            "Kenar (Pillow)": F.kenar,
            "Sobel Kenar": F.sobel_kenar,
            "Keskinlestir": F.keskinlestir,
            "Yumusat": F.yumusat,
            "Kirmizi +": lambda d: F.kirmizi_guclendir(d, 40),
            "Dondur": F.dondur,
            "Aynala": F.aynala,
            "Dikey Aynala": F.dikey_aynala,
        }

        girdi_var = tk.StringVar()
        cikti_var = tk.StringVar()
        filtre_var = tk.StringVar(value="Sepya")

        def klasor_sec(hedef_var):
            secilen = filedialog.askdirectory(title="Klasor Sec")
            if secilen:
                hedef_var.set(secilen)

        tk.Label(pencere, text="Kaynak Klasor:", bg=ARKA_PLAN, fg=YAZI_RENK).grid(
            row=0, column=0, padx=10, pady=8, sticky="e"
        )
        tk.Entry(pencere, textvariable=girdi_var, width=32, bg="#111827", fg=YAZI_RENK, relief="flat").grid(
            row=0, column=1, padx=4, pady=8, ipady=3
        )
        tk.Button(
            pencere, text="Sec", command=lambda: klasor_sec(girdi_var), bg=BUTON_RENK, fg=YAZI_RENK, relief="flat"
        ).grid(row=0, column=2, padx=(4, 10), pady=8)

        tk.Label(pencere, text="Cikti Klasoru:", bg=ARKA_PLAN, fg=YAZI_RENK).grid(
            row=1, column=0, padx=10, pady=8, sticky="e"
        )
        tk.Entry(pencere, textvariable=cikti_var, width=32, bg="#111827", fg=YAZI_RENK, relief="flat").grid(
            row=1, column=1, padx=4, pady=8, ipady=3
        )
        tk.Button(
            pencere, text="Sec", command=lambda: klasor_sec(cikti_var), bg=BUTON_RENK, fg=YAZI_RENK, relief="flat"
        ).grid(row=1, column=2, padx=(4, 10), pady=8)

        tk.Label(pencere, text="Filtre:", bg=ARKA_PLAN, fg=YAZI_RENK).grid(
            row=2, column=0, padx=10, pady=8, sticky="e"
        )
        menu = tk.OptionMenu(pencere, filtre_var, *filtreler.keys())
        menu.config(bg=BUTON_RENK, fg=YAZI_RENK, highlightthickness=0, relief="flat")
        menu["menu"].config(bg=PANEL_RENK, fg=YAZI_RENK)
        menu.grid(row=2, column=1, padx=4, pady=8, sticky="w")

        def baslat():
            girdi = girdi_var.get().strip()
            cikti = cikti_var.get().strip()
            if not girdi or not os.path.isdir(girdi):
                messagebox.showwarning("Uyari", "Lutfen gecerli bir kaynak klasor secin.", parent=pencere)
                return
            if not cikti:
                cikti = os.path.join(girdi, "cikti")
                cikti_var.set(cikti)
            try:
                sayi = F.toplu_islem(girdi, cikti, filtreler[filtre_var.get()])
                messagebox.showinfo(
                    "Tamamlandi",
                    f"{sayi} fotograf '{filtre_var.get()}' filtresiyle islendi.\nKlasor: {cikti}",
                    parent=pencere,
                )
                self._durum_guncelle(f"Toplu islem tamamlandi: {sayi} fotograf")
                pencere.destroy()
            except Exception as hata:
                messagebox.showerror("Hata", f"Toplu islem sirasinda hata:\n{hata}", parent=pencere)

        tk.Button(
            pencere,
            text="Islemi Baslat",
            command=baslat,
            bg=VURGU_RENK,
            fg="#ffffff",
            relief="flat",
            padx=14,
            pady=6,
            font=("Segoe UI", 9, "bold"),
        ).grid(row=3, column=0, columnspan=3, pady=(6, 12))

    def kaydet(self):
        if self.dizi is None:
            return
        yol = filedialog.asksaveasfilename(
            title="Fotografi Kaydet",
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg"), ("BMP", "*.bmp")],
        )
        if yol:
            try:
                F.kaydet(self.dizi, yol)
                self._durum_guncelle(f"Kaydedildi: {os.path.basename(yol)}")
            except Exception as hata:
                messagebox.showerror("Hata", f"Dosya kaydedilemedi:\n{hata}")


def calistir():
    kok = tk.Tk()
    Uygulama(kok)
    kok.mainloop()
