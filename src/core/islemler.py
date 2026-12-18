"""
Mini Foto Filtre - Cekirdek Goruntu Islemleri

Bu dosyadaki fonksiyonlar sadece numpy dizisi alir ve numpy dizisi dondurur.
Arayuz (Tkinter) kodundan bagimsizdir, bu yuzden tek basina test edilebilir.
"""

from collections import deque
import os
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


DAMGA_RENKLERI = {
    "Beyaz": (255, 255, 255, 235),
    "Sari": (255, 224, 90, 235),
    "Kirmizi": (255, 110, 110, 235),
    "Mavi": (125, 200, 255, 235),
    "Siyah": (20, 20, 20, 235),
}


def damga(
    d: np.ndarray,
    metin: str = "© Foto Filtre",
    renk: str = "Beyaz",
    kose: str = "Sag Alt",
) -> np.ndarray:
    """Fotografa secilen kose ve renkte yari saydam damga basar."""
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
    kutu_g = yazi_g + 2 * pad_x
    kutu_y = yazi_y + 2 * pad_y

    # Kose secimine gore konum hesapla
    if kose == "Sol Ust":
        x1, y1 = kenar_bosluk, kenar_bosluk
    elif kose == "Sag Ust":
        x1, y1 = max(0, genislik - kenar_bosluk - kutu_g), kenar_bosluk
    elif kose == "Sol Alt":
        x1, y1 = kenar_bosluk, max(0, yukseklik - kenar_bosluk - kutu_y)
    else:  # Sag Alt (varsayilan)
        x1 = max(0, genislik - kenar_bosluk - kutu_g)
        y1 = max(0, yukseklik - kenar_bosluk - kutu_y)

    x2 = min(genislik, x1 + kutu_g)
    y2 = min(yukseklik, y1 + kutu_y)

    yazi_rengi = DAMGA_RENKLERI.get(renk, (255, 255, 255, 235))
    # Siyah yazi secildiyse arkasi hafif beyaz serit olsun ki okunsun
    serit_rengi = (255, 255, 255, 140) if renk == "Siyah" else (0, 0, 0, 110)

    ciz.rectangle([x1, y1, x2, y2], fill=serit_rengi)
    ciz.text((x1 + pad_x - kutu[0], y1 + pad_y - kutu[1]), metin, font=font, fill=yazi_rengi)

    # Iki katmani alpha_composite ile birlestirip RGB'ye donuyoruz
    return np.array(Image.alpha_composite(im, katman).convert("RGB"))


# =============================================================================
# GEOMETRIK ISLEMLER VE EK KOLAY FILTRELER
# =============================================================================

def dondur(d: np.ndarray) -> np.ndarray:
    """90 derece saat yonunde dondurur. Piksel degeri degil, yeri degisir."""
    # k=-1 saat yonu; .copy() diziyi bellekte bitisik tutar (Pillow icin)
    return np.rot90(d, k=-1).copy()


def aynala(d: np.ndarray) -> np.ndarray:
    """Yatay aynalama (sag-sol ters cevir)."""
    return np.fliplr(d).copy()


def dikey_aynala(d: np.ndarray) -> np.ndarray:
    """Dikey aynalama (ust-alt ters cevir)."""
    return np.flipud(d).copy()


def kirmizi_guclendir(d: np.ndarray, miktar: int = 40) -> np.ndarray:
    """Sadece kirmizi (R) kanalini artirir, tasmayi clip ile engeller."""
    sonuc = d.astype(np.int16)
    sonuc[:, :, 0] += miktar
    return np.clip(sonuc, 0, 255).astype(np.uint8)


def yumusat(d: np.ndarray) -> np.ndarray:
    """Yumusatma filtresi (keskinlestirmenin tersi, Pillow SMOOTH)."""
    im = Image.fromarray(d).filter(ImageFilter.SMOOTH)
    return np.array(im)


# =============================================================================
# ILERI ISLEMLER: KONTRAST, KIRPMA, TOPLU ISLEM, SOBEL, HISTOGRAM, BOYA KOVASI
# =============================================================================

def kontrast(d: np.ndarray, miktar: int) -> np.ndarray:
    """Kontrast ayari (-100..+100). Pikselleri orta nokta 128'den uzaklastirir/yaklastirir."""
    faktor = (100 + miktar) / 100.0
    sonuc = (d.astype(np.float32) - 128.0) * faktor + 128.0
    return np.clip(sonuc, 0, 255).astype(np.uint8)


def kirp(d: np.ndarray, x1: int, y1: int, x2: int, y2: int) -> np.ndarray:
    """Verilen dikdortgen koordinatlarina gore fotografi kirpar."""
    h, w = d.shape[:2]
    sol = max(0, min(x1, x2))
    sag = min(w, max(x1, x2))
    ust = max(0, min(y1, y2))
    alt = min(h, max(y1, y2))

    # Cok kucuk veya gecersiz secimse fotografi bozma
    if sag - sol < 2 or alt - ust < 2:
        return d.copy()
    return d[ust:alt, sol:sag].copy()


DESTEKLENEN_UZANTILAR = (".png", ".jpg", ".jpeg", ".bmp", ".webp")


def toplu_islem(girdi_klasor: str, cikti_klasor: str, filtre_fn) -> int:
    """Bir klasordeki tum fotograflara verilen filtreyi uygulayip kaydeder."""
    os.makedirs(cikti_klasor, exist_ok=True)
    islenen = 0

    for dosya_adi in sorted(os.listdir(girdi_klasor)):
        if not dosya_adi.lower().endswith(DESTEKLENEN_UZANTILAR):
            continue
        girdi_yolu = os.path.join(girdi_klasor, dosya_adi)
        if not os.path.isfile(girdi_yolu):
            continue

        dizi = yukle(girdi_yolu)
        sonuc = filtre_fn(dizi)
        cikti_yolu = os.path.join(cikti_klasor, dosya_adi)
        kaydet(sonuc, cikti_yolu)
        islenen += 1

    return islenen


def sobel_kenar(d: np.ndarray) -> np.ndarray:
    """
    3x3 Sobel cekirdegi (konvolusyon) ile kenar bulma.
    Yatay (Gx) ve dikey (Gy) cekirdekleri kayan pencere ile gezdirir.
    """
    g = gri(d)[:, :, 0].astype(np.float64)
    h, w = g.shape

    # Kenar pikselleri tasmadan okuyabilmek icin 1 piksel kenar dolgu ekliyoruz
    dolgulu = np.pad(g, 1, mode="edge")

    cekirdek_x = [
        [-1, 0, 1],
        [-2, 0, 2],
        [-1, 0, 1],
    ]
    cekirdek_y = [
        [-1, -2, -1],
        [0, 0, 0],
        [1, 2, 1],
    ]

    gx = np.zeros((h, w), dtype=np.float64)
    gy = np.zeros((h, w), dtype=np.float64)

    # 3x3 kayan pencere (konvolusyon)
    for dy in range(3):
        for dx in range(3):
            pencere = dolgulu[dy : dy + h, dx : dx + w]
            gx += cekirdek_x[dy][dx] * pencere
            gy += cekirdek_y[dy][dx] * pencere

    # Yatay ve dikey degisimlerin bileskesi (Pisagor)
    buyukluk = np.hypot(gx, gy)
    kenar_u8 = np.clip(buyukluk, 0, 255).astype(np.uint8)
    return np.stack([kenar_u8, kenar_u8, kenar_u8], axis=2)


def parlaklik_histogrami(d: np.ndarray, kutu_sayisi: int = 32) -> tuple[np.ndarray, np.ndarray]:
    """Piksel parlaklik dagilimini (0-255) sayar. Grafik cizimi icin kullanilir."""
    g = gri(d)[:, :, 0]
    sayilar, sinirlar = np.histogram(g, bins=kutu_sayisi, range=(0, 256))
    return sayilar, sinirlar


def boya_kovasi(
    d: np.ndarray,
    bas_x: int,
    bas_y: int,
    yeni_renk: tuple[int, int, int],
    tolerans: int = 35,
) -> np.ndarray:
    """
    Tiklanan pikselden baslayip renk toleransi icindeki komsulari BFS ile boyar.
    Saf ozyineleme (DFS) buyuk fotolarda recursion limit'e takilacagi icin
    iteratif kuyruk (deque) ve ziyaret matrisi kullaniyoruz.
    """
    h, w = d.shape[:2]
    if not (0 <= bas_x < w and 0 <= bas_y < h):
        return d.copy()

    sonuc = d.copy()
    hedef_r, hedef_g, hedef_b = int(d[bas_y, bas_x, 0]), int(d[bas_y, bas_x, 1]), int(d[bas_y, bas_x, 2])
    yr, yg, yb = yeni_renk

    # Zaten ayni renge tiklandiysa bosuna gezme
    if hedef_r == yr and hedef_g == yg and hedef_b == yb:
        return sonuc

    # Renk toleransina uyan pikselleri onceden isaretleyelim (BFS cok daha hizli calisir)
    d_int = d.astype(np.int16)
    uygun = (
        (np.abs(d_int[:, :, 0] - hedef_r) <= tolerans)
        & (np.abs(d_int[:, :, 1] - hedef_g) <= tolerans)
        & (np.abs(d_int[:, :, 2] - hedef_b) <= tolerans)
    )

    ziyaret = np.zeros((h, w), dtype=bool)
    kuyruk = deque([(bas_x, bas_y)])
    ziyaret[bas_y, bas_x] = True

    while kuyruk:
        x, y = kuyruk.popleft()
        sonuc[y, x, 0] = yr
        sonuc[y, x, 1] = yg
        sonuc[y, x, 2] = yb

        # 4 komsuyu kontrol et (sag, sol, alt, ust)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not ziyaret[ny, nx] and uygun[ny, nx]:
                ziyaret[ny, nx] = True
                kuyruk.append((nx, ny))

    return sonuc





