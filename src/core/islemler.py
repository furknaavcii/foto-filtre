"""
Mini Foto Filtre - Cekirdek Goruntu Islemleri

Bu dosyadaki fonksiyonlar sadece numpy dizisi alir ve numpy dizisi dondurur.
Arayuz (Tkinter) kodundan bagimsizdir, bu yuzden tek basina test edilebilir.
"""

import numpy as np
from PIL import Image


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

