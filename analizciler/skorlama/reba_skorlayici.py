# analizciler/skorlama/reba_skorlayici.py

class REBASkorlayici:
    """
    Gövde, boyun, bacak (Tablo A) ve kol, bilek (Tablo B) skorlarını
    REBA standartlarına göre birleştirerek nihai 1-15 arası risk skorunu hesaplayan sınıf.
    """
    def __init__(self):
        # REBA Tablo A: Gövde, Boyun ve Bacak Kombinasyonları
        # Anahtar formatı: (govde_skoru, boyun_skoru, bacak_skoru)
        self.reba_tablo_a = {
            (1, 1, 1): 1, (1, 1, 2): 2, (1, 1, 3): 3,
            (1, 2, 1): 2, (1, 2, 2): 3, (1, 2, 3): 4,
            (1, 3, 1): 2, (1, 3, 2): 4, (1, 3, 3): 4,
            
            (2, 1, 1): 2, (2, 1, 2): 3, (2, 1, 3): 4,
            (2, 2, 1): 3, (2, 2, 2): 4, (2, 2, 3): 5,
            (2, 3, 1): 4, (2, 3, 2): 5, (2, 3, 3): 6,
            
            (3, 1, 1): 3, (3, 1, 2): 4, (3, 1, 3): 5,
            (3, 2, 1): 4, (3, 2, 2): 5, (3, 2, 3): 6,
            (3, 3, 1): 5, (3, 3, 2): 6, (3, 3, 3): 7,
            
            (4, 1, 1): 4, (4, 1, 2): 5, (4, 1, 3): 6,
            (4, 2, 1): 5, (4, 2, 2): 6, (4, 2, 3): 7,
            (4, 3, 1): 6, (4, 3, 2): 7, (4, 3, 3): 8,
            
            (5, 1, 1): 6, (5, 1, 2): 7, (5, 1, 3): 8,
            (5, 2, 1): 7, (5, 2, 2): 8, (5, 2, 3): 8,
            (5, 3, 1): 8, (5, 3, 2): 9, (5, 3, 3): 9,
        }

        # REBA Tablo B: Üst Kol, Alt Kol ve Bilek Kombinasyonları
        # Anahtar formatı: (ust_kol_skoru, alt_kol_skoru, bilek_skoru)
        self.reba_tablo_b = {
            (1, 1, 1): 1, (1, 1, 2): 2, (1, 1, 3): 2,
            (1, 2, 1): 1, (1, 2, 2): 2, (1, 2, 3): 3,
            
            (2, 1, 1): 2, (2, 1, 2): 3, (2, 1, 3): 4,
            (2, 2, 1): 3, (2, 2, 2): 4, (2, 2, 3): 5,
            
            (3, 1, 1): 2, (3, 1, 2): 4, (3, 1, 3): 4,
            (3, 2, 1): 4, (3, 2, 2): 5, (3, 2, 3): 6,
            
            (4, 1, 1): 3, (4, 1, 2): 5, (4, 1, 3): 5,
            (4, 2, 1): 5, (4, 2, 2): 6, (4, 2, 3): 7,
            
            (5, 1, 1): 4, (5, 1, 2): 5, (5, 1, 3): 6,
            (5, 2, 1): 6, (5, 2, 2): 7, (5, 2, 3): 8,
        }

        # REBA Tablo C: Tablo A ve Tablo B Sonuçlarının Kesişimi (Nihai Skor Matrisi)
        # Anahtar formatı: (tablo_a_sonuc, tablo_b_sonuc) -> Değer: 1-15 arası risk
        self.reba_tablo_c = {
            (1, 1): 1, (1, 2): 1, (1, 3): 1, (1, 4): 2, (1, 5): 3, (1, 6): 4, (1, 7): 5, (1, 8): 6, (1, 9): 7, (1, 10): 8, (1, 11): 9, (1, 12): 10,
            (2, 1): 1, (2, 2): 2, (2, 3): 2, (2, 4): 3, (2, 5): 4, (2, 6): 5, (2, 7): 6, (2, 8): 7, (2, 9): 8, (2, 10): 9, (2, 11): 10, (2, 12): 11,
            (3, 1): 2, (3, 2): 3, (3, 3): 3, (3, 4): 4, (3, 5): 5, (3, 6): 6, (3, 7): 7, (3, 8): 8, (3, 9): 9, (3, 10): 10, (3, 11): 11, (3, 12): 11,
            (4, 1): 3, (4, 2): 4, (4, 3): 4, (4, 4): 5, (4, 5): 6, (4, 6): 7, (4, 7): 8, (4, 8): 9, (4, 9): 10, (4, 10): 11, (4, 11): 11, (4, 12): 12,
            (5, 1): 4, (5, 2): 5, (5, 3): 5, (5, 4): 6, (5, 5): 7, (5, 6): 8, (5, 7): 9, (5, 8): 10, (5, 9): 11, (5, 10): 11, (5, 11): 12, (5, 12): 12,
            (6, 1): 6, (6, 2): 6, (6, 3): 7, (6, 4): 8, (6, 5): 9, (6, 6): 9, (6, 7): 10, (6, 8): 11, (6, 9): 11, (6, 10): 12, (6, 11): 12, (6, 12): 12,
            (7, 1): 7, (7, 2): 7, (7, 3): 8, (7, 4): 9, (7, 5): 9, (7, 6): 10, (7, 7): 11, (7, 8): 11, (7, 9): 12, (7, 10): 12, (7, 11): 12, (7, 12): 12,
            (8, 1): 8, (8, 2): 8, (8, 3): 9, (8, 4): 10, (8, 5): 10, (8, 6): 11, (8, 7): 11, (8, 8): 12, (8, 9): 12, (8, 10): 12, (8, 11): 12, (8, 12): 12,
            (9, 1): 9, (9, 2): 9, (9, 3): 10, (9, 4): 10, (9, 5): 11, (9, 6): 11, (9, 7): 12, (9, 8): 12, (9, 9): 12, (9, 10): 12, (9, 11): 12, (9, 12): 12,
            (10, 1): 10, (10, 2): 10, (10, 3): 11, (10, 4): 11, (10, 5): 12, (10, 6): 12, (10, 7): 12, (10, 8): 12, (10, 9): 12, (10, 10): 12, (10, 11): 12, (10, 12): 12,
            (11, 1): 11, (11, 2): 11, (11, 3): 12, (11, 4): 12, (11, 5): 12, (11, 6): 12, (11, 7): 12, (11, 8): 12, (11, 9): 12, (11, 10): 12, (11, 11): 12, (11, 12): 12,
            (12, 1): 12, (12, 2): 12, (12, 3): 12, (12, 4): 12, (12, 5): 12, (12, 6): 12, (12, 7): 12, (12, 8): 12, (12, 9): 12, (12, 10): 12, (12, 11): 12, (12, 12): 12,
        }

    def hesapla(self, govde, boyun, bacak, yuk_skoru_a, 
                ust_kol, alt_kol, bilek, yuk_skoru_b, etkinlik_skoru):
        """
        REBA adımlarını takip ederek nihai skor hesaplamasını yapar.
        """
        # 1. Adım: Tablo A sonucunu bul ve yük/kuvvet skorunu ekle
        skor_a_temel = self.reba_tablo_a.get((govde, boyun, bacak), 1)
        skor_a_toplam = skor_a_temel + yuk_skoru_a
        
        # 2. Adım: Tablo B sonucunu bul ve yük/kuvvet skorunu ekle
        skor_b_temel = self.reba_tablo_b.get((ust_kol, alt_kol, bilek), 1)
        skor_b_toplam = skor_b_temel + yuk_skoru_b
        
        # 3. Adım: Tablo C ile birleştir ve aktivite skorunu ekle
        tablo_c_sonuc = self.reba_tablo_c.get((skor_a_toplam, skor_b_toplam), 1)
        nihai_skor = tablo_c_sonuc + etkinlik_skoru
        
        risk_etiketi = self._etiket_belirle(nihai_skor)
        
        return {
            "nihai_skor": nihai_skor,
            "risk_etiketi": risk_etiketi,
            "detaylar": {
                "tablo_a_toplam": skor_a_toplam,
                "tablo_b_toplam": skor_b_toplam
            }
        }

    def _etiket_belirle(self, skor):
        """REBA skoruna göre risk seviyesini anlaşılır dille döndürür."""
        if skor == 1:
            return "Güvenli: Vücuduna Yük Binmiyor"
        elif 2 <= skor <= 3:
            return "Hafif Risk: Duruşuna Dikkat Et"
        elif 4 <= skor <= 7:
            return "Orta Risk: Yorgunluk Başlayabilir, Kendini Düzelt"
        elif 8 <= skor <= 10:
            return "Yüksek Risk: Uzun Süre Böyle Durma!"
        else:
            return "Kritik Risk: Fiziksel Hasar Tehlikesi, Derhal Bırak!"

