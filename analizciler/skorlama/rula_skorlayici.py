# analizciler/skorlama/rula_skorlayici.py

class RULASkorlayici:
    """
    Bölgesel analizörlerden gelen ham skorları birleştirerek 
    nihai RULA risk skorunu hesaplayan sınıf.
    """
    def __init__(self):
        # Tablo A: Kol ve Bilek Postür Skoru
        # Anahtar formatı: (ust_kol, alt_kol, bilek, bilek_bukulme)
        self.tablo_a = {
            # Üst Kol = 1
            (1, 1, 1, 1): 1, (1, 1, 1, 2): 2, (1, 1, 2, 1): 2, (1, 1, 2, 2): 2,
            (1, 1, 3, 1): 2, (1, 1, 3, 2): 3, (1, 2, 1, 1): 2, (1, 2, 1, 2): 2,
            (1, 2, 2, 1): 2, (1, 2, 2, 2): 2, (1, 2, 3, 1): 3, (1, 2, 3, 2): 3,
            # Üst Kol = 2
            (2, 1, 1, 1): 2, (2, 1, 1, 2): 2, (2, 1, 2, 1): 2, (2, 1, 2, 2): 2,
            (2, 1, 3, 1): 3, (2, 1, 3, 2): 3, (2, 2, 1, 1): 2, (2, 2, 1, 2): 3,
            (2, 2, 2, 1): 3, (2, 2, 2, 2): 3, (2, 2, 3, 1): 3, (2, 2, 3, 2): 4,
            # Not: Sistem çalıştığında buraya 3, 4, 5, 6 için olan kombinasyonlar da eklenebilir.
        }
        
        # Tablo B: Boyun, Gövde ve Bacak Postür Skoru
        # Anahtar formatı: (boyun, govde, bacak)
        self.tablo_b = {
            (1, 1, 1): 1, (1, 1, 2): 3, (1, 2, 1): 2, (1, 2, 2): 3,
            (1, 3, 1): 3, (1, 3, 2): 4, (1, 4, 1): 5, (1, 4, 2): 5,
            (1, 5, 1): 6, (1, 5, 2): 6, (1, 6, 1): 7, (1, 6, 2): 7,
            
            (2, 1, 1): 2, (2, 1, 2): 3, (2, 2, 1): 2, (2, 2, 2): 3,
            (2, 3, 1): 4, (2, 3, 2): 5, (2, 4, 1): 5, (2, 4, 2): 5,
            (2, 5, 1): 6, (2, 5, 2): 7, (2, 6, 1): 7, (2, 6, 2): 7,
            
            (3, 1, 1): 3, (3, 1, 2): 3, (3, 2, 1): 3, (3, 2, 2): 4,
            (3, 3, 1): 4, (3, 3, 2): 5, (3, 4, 1): 5, (3, 4, 2): 6,
            (3, 5, 1): 6, (3, 5, 2): 7, (3, 6, 1): 7, (3, 6, 2): 7,
            
            (4, 1, 1): 5, (4, 1, 2): 5, (4, 2, 1): 5, (4, 2, 2): 6,
            (4, 3, 1): 6, (4, 3, 2): 7, (4, 4, 1): 7, (4, 4, 2): 7,
            (4, 5, 1): 7, (4, 5, 2): 7, (4, 6, 1): 8, (4, 6, 2): 8,
            
            (5, 1, 1): 7, (5, 1, 2): 7, (5, 2, 1): 7, (5, 2, 2): 7,
            (5, 3, 1): 7, (5, 3, 2): 8, (5, 4, 1): 8, (5, 4, 2): 8,
            (5, 5, 1): 8, (5, 5, 2): 8, (5, 6, 1): 8, (5, 6, 2): 8,
            
            (6, 1, 1): 8, (6, 1, 2): 8, (6, 2, 1): 8, (6, 2, 2): 8,
            (6, 3, 1): 8, (6, 3, 2): 8, (6, 4, 1): 8, (6, 4, 2): 9,
            (6, 5, 1): 9, (6, 5, 2): 9, (6, 6, 1): 9, (6, 6, 2): 9,
        }
        
        # Tablo C: Nihai Skor Tablosu
        # Anahtar formatı: (tablo_a_toplam, tablo_b_toplam)
        self.tablo_c = {
            (1, 1): 1, (1, 2): 2, (1, 3): 3, (1, 4): 3, (1, 5): 4, (1, 6): 5, (1, 7): 5,
            (2, 1): 2, (2, 2): 2, (2, 3): 3, (2, 4): 4, (2, 5): 4, (2, 6): 5, (2, 7): 5,
            (3, 1): 3, (3, 2): 3, (3, 3): 3, (3, 4): 4, (3, 5): 4, (3, 6): 5, (3, 7): 6,
            (4, 1): 3, (4, 2): 3, (4, 3): 3, (4, 4): 4, (4, 5): 5, (4, 6): 6, (4, 7): 6,
            (5, 1): 4, (5, 2): 4, (5, 3): 4, (5, 4): 5, (5, 5): 6, (5, 6): 7, (5, 7): 7,
            (6, 1): 4, (6, 2): 4, (6, 3): 5, (6, 4): 6, (6, 5): 6, (6, 6): 7, (6, 7): 7,
            (7, 1): 5, (7, 2): 5, (7, 3): 6, (7, 4): 6, (7, 5): 7, (7, 6): 7, (7, 7): 7,
        }

    def _sinirla(self, deger, min_deger=1, max_deger=7):
        """Hesaplanan skorların Tablo C sınırlarını (1-7) aşmamasını sağlar."""
        return max(min_deger, min(deger, max_deger))

    def hesapla(self, ust_kol, alt_kol, bilek, bilek_bukulme, kas_kullanimi_a, guc_yuku_a, 
                boyun, govde, bacak, kas_kullanimi_b, guc_yuku_b):
        """
        Tüm bölgesel ham skorları ve yük faktörlerini alarak nihai RULA skorunu hesaplar.
        """
        # 1. Adım: Tablo A'dan postür skorunu bul
        # dict.get() kullanıyoruz ki tabloda olmayan bir kombinasyon gelirse varsayılan olarak 1 dönsün ve kod çökmesin.
        skor_a_postur = self.tablo_a.get((ust_kol, alt_kol, bilek, bilek_bukulme), 1)
        
        # 2. Adım: A Grubunun toplam skorunu hesapla (Postür + Kas + Güç)
        skor_a_toplam = skor_a_postur + kas_kullanimi_a + guc_yuku_a
        skor_a_toplam = self._sinirla(skor_a_toplam) # 1-7 arasında tut
        
        # 3. Adım: Tablo B'den postür skorunu bul
        skor_b_postur = self.tablo_b.get((boyun, govde, bacak), 1)
        
        # 4. Adım: B Grubunun toplam skorunu hesapla (Postür + Kas + Güç)
        skor_b_toplam = skor_b_postur + kas_kullanimi_b + guc_yuku_b
        skor_b_toplam = self._sinirla(skor_b_toplam) # 1-7 arasında tut
        
        # 5. Adım: Tablo C'den nihai RULA risk skorunu bul
        nihai_skor = self.tablo_c.get((skor_a_toplam, skor_b_toplam), 1)
        
        # 6. Adım: Skorun risk seviyesini etiketle
        risk_etiketi = self._etiket_belirle(nihai_skor)
        
        return {
            "nihai_skor": nihai_skor,
            "risk_etiketi": risk_etiketi,
            "detaylar": {
                "grup_a_skoru": skor_a_toplam,
                "grup_b_skoru": skor_b_toplam
            }
        }
        
    def _etiket_belirle(self, skor):
        """Nihai skora göre RULA risk durumunu anlaşılır dille döndürür."""
        if skor in [1, 2]:
            return "Güvenli: Vücuduna Yük Binmiyor"
        elif skor in [3, 4]:
            return "Düşük Risk: Duruşunu Düzeltmeye Çalış"
        elif skor in [5, 6]:
            return "Orta Risk: Omurgaya Yük Biniyor, Pozisyonunu Değiştir"
        else: # 7
            return "Yüksek Risk: Çok Tehlikeli Duruş, Hemen Düzelt!"

