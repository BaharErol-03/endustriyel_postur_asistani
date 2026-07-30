import time
import cv2
from gorsellestirme.bindirme_cizici import BindirmeCizici

class UyariYiginiYoneticisi:
    def __init__(self, gosterim_suresi=3.0):
        # Uyarıların ekranda kalma süresi (örn: 3 saniye)
        self.gosterim_suresi = gosterim_suresi
        self.aktif_uyarilar = {} # {"Uyari Metni": {"zaman": 12345.6, "risk": "YUKSEK_RISK"}}

    def uyari_ekle(self, mesaj, risk_seviyesi):
        # Aynı uyarı zaten varsa süresini günceller, yoksa yeni ekler
        self.aktif_uyarilar[mesaj] = {
            "zaman": time.time(),
            "risk": risk_seviyesi
        }

    def uyarilari_ciz(self, kare):
        simdiki_zaman = time.time()
        # Uyarıların başlayacağı Y koordinatı (Sol üstteki RULA/REBA mesajlarının altında bir yer)
        y_konumu = 170 
        silinecek_mesajlar = []

        for mesaj, detay in self.aktif_uyarilar.items():
            gecen_sure = simdiki_zaman - detay["zaman"]
            
            # Eğer uyarı süresini doldurduysa silinecekler listesine at
            if gecen_sure > self.gosterim_suresi:
                silinecek_mesajlar.append(mesaj)
            else:
                renk = BindirmeCizici.risk_rengini_al(detay["risk"])
                
                # Siyah transparan bir arkaplan kutusu çizerek okunabilirliği artırıyoruz
                cv2.rectangle(kare, (10, y_konumu - 20), (500, y_konumu + 5), (0, 0, 0), -1)
                
                # Metni ekrana bas
                cv2.putText(kare, mesaj, (15, y_konumu), cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
                
                # Bir sonraki uyarı için Y koordinatını 30 piksel aşağı kaydır
                y_konumu += 30 

        # Süresi dolan uyarıları yığından temizle
        for mesaj in silinecek_mesajlar:
            del self.aktif_uyarilar[mesaj]
            
        return kare