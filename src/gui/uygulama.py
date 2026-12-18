"""
Mini Foto Filtre - Tkinter Arayuz

Bu dosya sadece pencereyi, butonlari ve kullanici olaylarini yonetir.
Tum goruntu isleme matematigi src/core/islemler.py icindedir.
"""

import os
import tkinter as tk
from tkinter import filedialog, messagebox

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

        # Tkinter'in resmi cope atmamasi icin referansi sakliyoruz
        self.tk_resim = None
        self.gosterim_olcek = 1.0
        self.resim_x0 = 0
        self.resim_y0 = 0
        self._kaydirici_guncelleniyor = False

        self._arayuzu_kur()
        self._ornek_yukle()

    def _arayuzu_kur(self):
        # 1) Goruntu alani
        resim_cerceve = tk.Frame(self.kok, bg="#111827", bd=1, relief="solid")
        resim_cerceve.pack(padx=14, pady=(12, 8))

        self.tuval = tk.Canvas(
            resim_cerceve,
            width=MAX_GORUNTU_G,
            height=MAX_GORUNTU_Y,
            bg="#111827",
            highlightthickness=0,
        )
        self.tuval.pack()

        # 2) Ust islem cubugu
        self._buton_cubugu([
            ("Ac", self.ac),
            ("Sifirla", self.sifirla),
            ("Dondur", lambda: self.uygula(F.dondur, "90° donduruldu")),
            ("Aynala", lambda: self.uygula(F.aynala, "Yatay aynalandi")),
            ("Dikey Aynala", lambda: self.uygula(F.dikey_aynala, "Dikey aynalandi")),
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
        self._kaydiricilari_sifirla()
        self.goster()
        self._durum_guncelle(f"Acildi: {self.dosya_adi}")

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
        self.dizi = self.orijinal.copy()
        self.taban = self.orijinal.copy()
        self._kaydiricilari_sifirla()
        self.goster()
        self._durum_guncelle("Orijinal fotografa donuldu")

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
