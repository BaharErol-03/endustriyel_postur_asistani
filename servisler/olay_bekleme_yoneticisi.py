import time

class OlayBeklemeYoneticisi:
    def __init__(self, bekleme_suresi=2.0):
        # Varsayılan olarak olaylar arasına 2 saniye bekleme süresi (cooldown) koyuyoruz
        self.bekleme_suresi = bekleme_suresi
        self.son_olay_zamanlari = {}

    def yayinlanabilir_mi(self, olay_turu):
        simdiki_zaman = time.time()
        son_zaman = self.son_olay_zamanlari.get(olay_turu, 0.0)
        
        # Eğer son kaydın üzerinden belirlediğimiz süre (örn. 2sn) geçtiyse
        if simdiki_zaman - son_zaman >= self.bekleme_suresi:
            # Zaman damgasını güncelle ve yayına izin ver
            self.son_olay_zamanlari[olay_turu] = simdiki_zaman
            return True
            
        # Süre geçmediyse olayı bastır (suppress)
        return False