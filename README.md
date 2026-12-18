# Mini Foto Filtre

Python ile Programlama atölyesi kapsamında geliştirilen masaüstü görüntü işleme uygulaması.  
Görüntü işleme mantığı (`src/core/islemler.py`) ile grafik arayüz (`src/gui/uygulama.py`) birbirinden ayrı katmanlar hâlinde tasarlanmıştır.

## Özellikler

### Temel Filtreler ve İşlemler
- **Dosya işlemleri:** Fotoğraf açma, orijinale sıfırlama ve kaydetme
- **Piksel filtreleri:** Gri tonlama, parlaklık (+/−), negatif, eşikleme (siyah-beyaz), sepya
- **Pillow hazır filtreleri:** Bulanıklaştırma (Gauss), kenar bulma, keskinleştirme, yumuşatma
- **Geometrik işlemler:** 90° saat yönünde döndürme, yatay aynalama, dikey aynalama
- **Ek renk filtresi:** Kırmızı kanal güçlendirme
- **Yarı saydam damga:** İstenen metin, renk ve köşe seçimiyle fotoğraf üzerine yarı saydam şeritli imza ekleme

### İleri Özellikler
- **Canlı Parlaklık ve Kontrast kaydırıcıları:** Taban görüntü üzerinden birikme yapmadan anlık güncelleme
- **Geri Al yığını (Undo):** Yapılan işlemleri adım adım geri alma (`Geri Al` butonu veya `Ctrl+Z`)
- **Fareyle Kırpma (Crop):** Fotoğraf üzerinde sürükleyerek seçilen bölgeyi kırpma
- **Toplu Klasör İşlemi:** Bir klasördeki tüm fotoğraflara seçilen filtreyi uygulayıp çıktı klasörüne kaydetme
- **Kenar Bulma (Sobel):** 3×3 `Gx` ve `Gy` çekirdekleri ile konvolüsyon tabanlı kenar tespiti
- **Canlı Histogram:** Piksel parlaklık dağılımını (`0–255`) çubuk grafikte anlık izleme
- **Boya Kovası (BFS):** Tıklanan pikselden başlayarak renk toleransı içindeki komşuları iteratif kuyruk (`deque`) ve ziyaret matrisiyle boyama

## Klasör Yapısı

```text
foto_filtre/
├── main.py                  # Uygulama giriş noktası
├── requirements.txt         # Gerekli kütüphaneler
├── ornek/
│   └── manzara.png          # Açılışta yüklenen örnek fotoğraf
├── src/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   └── islemler.py      # Saf NumPy/Pillow görüntü işleme fonksiyonları
│   └── gui/
│       ├── __init__.py
│       └── uygulama.py      # Tkinter masaüstü arayüzü
└── tests/
    └── test_islemler.py     # Çekirdek fonksiyonların birim testleri
```

## Kurulum ve Çalıştırma

Gerekli kütüphaneleri kurun (`tkinter` Python ile birlikte gelir):

```bash
pip install -r requirements.txt
```

Uygulamayı başlatın:

```bash
python main.py
```

Birim testlerini çalıştırmak için:

```bash
python -m unittest discover -s tests -v
```
