import cv2
import numpy as np
from ultralytics import YOLO

class KKDKontrolcusu:
    def __init__(self):
        self.model = YOLO("yolov8n.pt")
        self.hedef_sinif_id = 0 
        self.kemer_bellek_sayaci = 0
        self.BELLEK_LIMITI = 30
        
    def kontrol_et(self, kare):
        sonuclar = self.model(kare, verbose=False)
        insan_var = False
        kemer_var = False
        
        if len(sonuclar) > 0:
            kutu_verileri = sonuclar[0].boxes
            
            for kutu in kutu_verileri:
                sinif_id = int(kutu.cls[0])
                guven_skoru = float(kutu.conf[0])
                
                if guven_skoru > 0.50 and sinif_id == self.hedef_sinif_id:
                    insan_var = True
                    x1, y1, x2, y2 = map(int, kutu.xyxy[0])
                    
                    govde_y1 = int(y1 + (y2 - y1) * 0.15)
                    govde_y2 = int(y1 + (y2 - y1) * 0.60)
                    
                    if govde_y2 > govde_y1 and x2 > x1:
                        govde_kare = kare[govde_y1:govde_y2, x1:x2]
                        
                        hsv = cv2.cvtColor(govde_kare, cv2.COLOR_BGR2HSV)
                        
                        alt_sari_yesil = np.array([20, 80, 80])
                        ust_sari_yesil = np.array([85, 255, 255])
                        alt_turuncu = np.array([0, 100, 100])
                        ust_turuncu = np.array([20, 255, 255])
                        
                        maske_sy = cv2.inRange(hsv, alt_sari_yesil, ust_sari_yesil)
                        maske_turuncu = cv2.inRange(hsv, alt_turuncu, ust_turuncu)
                        tam_maske = maske_sy | maske_turuncu
                        
                        neon_piksel = cv2.countNonZero(tam_maske)
                        toplam_piksel = govde_kare.shape[0] * govde_kare.shape[1]
                        
                        if toplam_piksel > 0:
                            oran = neon_piksel / toplam_piksel
                            
                            if oran > 0.005:
                                self.kemer_bellek_sayaci = self.BELLEK_LIMITI
                                kemer_var = True
                            else:
                                if self.kemer_bellek_sayaci > 0:
                                    self.kemer_bellek_sayaci -= 1
                                    kemer_var = True
                                else:
                                    kemer_var = False
                                
                    durum_metni = "Kemer: TAKILI" if kemer_var else "Kemer: YOK!"
                    renk = (0, 255, 0) if kemer_var else (0, 0, 255)
                    
                    cv2.rectangle(kare, (x1, y1), (x2, y2), renk, 2)
                    cv2.putText(kare, durum_metni, (x1, max(15, y1 - 10)), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
                    
        return kare, insan_var, kemer_var