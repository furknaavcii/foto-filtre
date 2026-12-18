"""
Mini Foto Filtre - Cekirdek Goruntu Islemleri

Bu dosyadaki fonksiyonlar sadece numpy dizisi alir ve numpy dizisi dondurur.
Arayuz (Tkinter) kodundan bagimsizdir, bu yuzden tek basina test edilebilir.
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def yukle(yol: str) -> np.ndarray:
    """Fotografi dosyadan ac, RGB'ye cevir ve numpy dizisi dondur."""
    return np.array(Image.open(yol).convert("RGB"))


def kaydet(d: np.ndarray, yol: str) -> None:
    """Numpy dizisini goruntu dosyasina kaydet."""
    Image.fromarray(d.astype(np.uint8)).save(yol)


# =============================================================================
# TEMEL PIKSEL FILTRELERI
# =============================================================================

def gri(d: np.ndarray) -> np.ndarray:
    """Gri tonlama. Insan gozu yesili en cok, maviyi en az gorur."""
    g = 0.299 * d[:, :, 0] + 0.587 * d[:, :, 1] + 0.114 * d[:, :, 2]
    g = g.astype(np.uint8)
    # Ekran RGB bekledigi icin tek kanalli griyi 3 kanala kopyaliyoruz
    return np.stack([g, g, g], axis=2)


def parlaklik(d: np.ndarray, miktar: int) -> np.ndarray:
    """Her piksele 'miktar' ekle veya cikar. Tasmayi clip ile onler."""
    # uint8'de toplama tasma yapacagi icin once int16'ya ceviriyoruz
    sonuc = d.astype(np.int16) + miktar
    return np.clip(sonuc, 0, 255).astype(np.uint8)


def negatif(d: np.ndarray) -> np.ndarray:
    """Negatif filtre: her degeri 255'ten cikarir, renkler tersine doner."""
    return (255 - d).astype(np.uint8)


def esik(d: np.ndarray, t: int = 128) -> np.ndarray:
    """Esikleme: once gri yap, t'den buyukse beyaz (255) degilse siyah (0)."""
    g = gri(d)[:, :, 0]
    bw = np.where(g >= t, 255, 0).astype(np.uint8)
    return np.stack([bw, bw, bw], axis=2)


def sepya(d: np.ndarray) -> np.ndarray:
    """Sepya (eski fotograf tonu): her kanali uc kanalin agirlikli toplamiyla hesaplar."""
    r, g, b = d[:, :, 0], d[:, :, 1], d[:, :, 2]
    yr = 0.393 * r + 0.769 * g + 0.189 * b
    yg = 0.349 * r + 0.686 * g + 0.168 * b
    yb = 0.272 * r + 0.534 * g + 0.131 * b
    out = np.stack([yr, yg, yb], axis=2)
    return np.clip(out, 0, 255).astype(np.uint8)


# =============================================================================
# PILLOW HAZIR FILTRELERI VE DAMGA
# =============================================================================

def bulanik(d: np.ndarray, yaricap: float = 3) -> np.ndarray:
    """Bulaniklastirma (Gauss). Komsu piksellerin ortalamasina yaklastirir."""
    im = Image.fromarray(d).filter(ImageFilter.GaussianBlur(yaricap))
    return np.array(im)


def kenar(d: np.ndarray) -> np.ndarray:
    """Kenar bulma (Pillow FIND_EDGES). Ani piksel degisimlerini isaretler."""
    im = Image.fromarray(d).convert("L").filter(ImageFilter.FIND_EDGES)
    k = np.array(im).astype(np.uint8)
    return np.stack([k, k, k], axis=2)


def keskinlestir(d: np.ndarray) -> np.ndarray:
    """Keskinlestirme (bulanigin tersi): komsu pikseller arasi farki artirir."""
    im = Image.fromarray(d).filter(ImageFilter.SHARPEN)
    return np.array(im)


def _yazi_tipi_bul(boyut: int):
    """Turkce karakter destekleyen sistem fontunu dener, yoksa varsayilani verir."""
    adaylar = [
        "arial.ttf",
        "segoeui.ttf",
        "DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ]
    for ad in adaylar:
        try:
            return ImageFont.truetype(ad, boyut)
        except OSError:
            continue
    return ImageFont.load_default()


def damga(d: np.ndarray, metin: str = "© Foto Filtre") -> np.ndarray:
    """Fotografin sag alt kosesine yari saydam serit uzerinde yazi basar."""
    if not metin or not metin.strip():
        return d.copy()

    im = Image.fromarray(d).convert("RGBA")
    genislik, yukseklik = im.size

    # Ayri, tamamen seffaf bir katman aciyoruz
    katman = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ciz = ImageDraw.Draw(katman)

    font_boyut = max(14, int(min(genislik, yukseklik) * 0.065))
    font = _yazi_tipi_bul(font_boyut)

    # Yazinin kaplayacagi alani olcelim
    kutu = ciz.textbbox((0, 0), metin, font=font)
    yazi_g = kutu[2] - kutu[0]
    yazi_y = kutu[3] - kutu[1]

    pad_x, pad_y = 10, 6
    kenar_bosluk = 10

    x2 = genislik - kenar_bosluk
    y2 = yukseklik - kenar_bosluk
    x1 = max(0, x2 - yazi_g - 2 * pad_x)
    y1 = max(0, y2 - yazi_y - 2 * pad_y)

    # Yari saydam siyah serit + beyaz yazi
    ciz.rectangle([x1, y1, x2, y2], fill=(0, 0, 0, 110))
    ciz.text((x1 + pad_x - kutu[0], y1 + pad_y - kutu[1]), metin, font=font, fill=(255, 255, 255, 235))

    # Iki katmani alpha_composite ile birlestirip RGB'ye donuyoruz
    return np.array(Image.alpha_composite(im, katman).convert("RGB"))



