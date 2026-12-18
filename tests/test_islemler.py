"""Cekirdek goruntu isleme fonksiyonlari icin temel testler."""

import os
import tempfile
import unittest

import numpy as np

import src.core.islemler as F


class TestIslemler(unittest.TestCase):
    def setUp(self):
        # 20x30 boyutunda basit bir test goruntusu (sol yari koyu, sag yari acik)
        self.ornek = np.zeros((20, 30, 3), dtype=np.uint8)
        self.ornek[:, :15] = [40, 80, 120]
        self.ornek[:, 15:] = [220, 200, 60]

    def test_yukle_ve_kaydet(self):
        with tempfile.TemporaryDirectory() as gecici:
            yol = os.path.join(gecici, "test.png")
            F.kaydet(self.ornek, yol)
            okunan = F.yukle(yol)
            self.assertEqual(okunan.shape, self.ornek.shape)
            self.assertTrue(np.array_equal(okunan, self.ornek))

    def test_gri(self):
        sonuc = F.gri(self.ornek)
        self.assertEqual(sonuc.shape, self.ornek.shape)
        # Gri goruntude R = G = B olmali
        self.assertTrue(np.array_equal(sonuc[:, :, 0], sonuc[:, :, 1]))
        self.assertTrue(np.array_equal(sonuc[:, :, 1], sonuc[:, :, 2]))

    def test_parlaklik_tasma_onleme(self):
        parlak = F.parlaklik(self.ornek, 100)
        # 220 + 100 tasmayip 255'te sinirlanmali
        self.assertEqual(int(parlak[0, 20, 0]), 255)

        karanlik = F.parlaklik(self.ornek, -100)
        # 40 - 100 tasmayip 0'da sinirlanmali
        self.assertEqual(int(karanlik[0, 0, 0]), 0)

    def test_negatif_iki_kez_orijinale_doner(self):
        sonuc = F.negatif(F.negatif(self.ornek))
        self.assertTrue(np.array_equal(sonuc, self.ornek))

    def test_esik(self):
        sonuc = F.esik(self.ornek, 128)
        benzersiz = set(np.unique(sonuc).tolist())
        self.assertTrue(benzersiz.issubset({0, 255}))

    def test_sepya_bulanik_kenar_keskinlestir_yumusat(self):
        for fn in (F.sepya, F.bulanik, F.kenar, F.keskinlestir, F.yumusat):
            sonuc = fn(self.ornek)
            self.assertEqual(sonuc.shape, self.ornek.shape)
            self.assertEqual(sonuc.dtype, np.uint8)

    def test_kirmizi_guclendir(self):
        sonuc = F.kirmizi_guclendir(self.ornek, 50)
        self.assertEqual(int(sonuc[0, 0, 0]), 90)
        self.assertEqual(int(sonuc[0, 0, 1]), 80)  # Yesil degismemeli
        self.assertEqual(int(sonuc[0, 20, 0]), 255)  # 220+50 -> 255

    def test_damga_kose_ve_renkler(self):
        buyuk = np.full((120, 180, 3), 100, dtype=np.uint8)
        for kose in ("Sag Alt", "Sol Alt", "Sag Ust", "Sol Ust"):
            sonuc = F.damga(buyuk, "© Furkan", renk="Sari", kose=kose)
            self.assertEqual(sonuc.shape, buyuk.shape)
            self.assertFalse(np.array_equal(sonuc, buyuk))

    def test_geometrik_islemler(self):
        # 4 kez 90 derece dondurunce orijinale doner
        d = self.ornek
        for _ in range(4):
            d = F.dondur(d)
        self.assertTrue(np.array_equal(d, self.ornek))

        # 2 kez yatay / dikey aynalama orijinale doner
        self.assertTrue(np.array_equal(F.aynala(F.aynala(self.ornek)), self.ornek))
        self.assertTrue(np.array_equal(F.dikey_aynala(F.dikey_aynala(self.ornek)), self.ornek))

    def test_kontrast(self):
        # 0 kontrast goruntuyu degistirmemeli
        self.assertTrue(np.array_equal(F.kontrast(self.ornek, 0), self.ornek))
        # -100 kontrast tum pikselleri 128 yapar
        duz = F.kontrast(self.ornek, -100)
        self.assertTrue(np.all(duz == 128))

    def test_kirp(self):
        sonuc = F.kirp(self.ornek, 5, 2, 20, 12)
        self.assertEqual(sonuc.shape, (10, 15, 3))

    def test_sobel_kenar(self):
        sonuc = F.sobel_kenar(self.ornek)
        self.assertEqual(sonuc.shape, self.ornek.shape)
        # 14-15 sutun sinirinda guclu kenar olmali, duz bolgede 0 olmali
        self.assertGreater(int(sonuc[10, 15, 0]), 100)
        self.assertEqual(int(sonuc[10, 2, 0]), 0)

    def test_parlaklik_histogrami(self):
        sayilar, sinirlar = F.parlaklik_histogrami(self.ornek, kutu_sayisi=32)
        self.assertEqual(len(sayilar), 32)
        self.assertEqual(len(sinirlar), 33)
        # Toplam piksel sayisi 20 * 30 = 600 olmali
        self.assertEqual(int(sayilar.sum()), 600)

    def test_boya_kovasi_bfs(self):
        # Sol yariyi (0,0) kirmiziya boya; sag yariya tasmamali
        sonuc = F.boya_kovasi(self.ornek, 2, 2, (255, 0, 0), tolerans=15)
        self.assertEqual(tuple(sonuc[10, 5]), (255, 0, 0))
        self.assertEqual(tuple(sonuc[10, 20]), (220, 200, 60))

    def test_toplu_islem(self):
        with tempfile.TemporaryDirectory() as gecici:
            girdi = os.path.join(gecici, "girdi")
            cikti = os.path.join(gecici, "cikti")
            os.makedirs(girdi)
            F.kaydet(self.ornek, os.path.join(girdi, "a.png"))
            F.kaydet(self.ornek, os.path.join(girdi, "b.png"))

            adet = F.toplu_islem(girdi, cikti, F.gri)
            self.assertEqual(adet, 2)
            self.assertTrue(os.path.exists(os.path.join(cikti, "a.png")))
            self.assertTrue(os.path.exists(os.path.join(cikti, "b.png")))


if __name__ == "__main__":
    unittest.main()
