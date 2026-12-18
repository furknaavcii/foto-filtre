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
