import cv2
from ultralytics import YOLO

class KKDKontrolcusu:
    def __init__(self):
        # Kendi kendine standart YOLO modelini indirir ve kullanır
        self.model = YOLO("yolov8n.pt")
        # COCO veri setinde 0 numaralı ID "İnsan" (Person) demektir
        self.hedef_sinif_id = 0 
        
    def kontrol_et(self, kare):
        # verbose=False, terminali gereksiz yazılarla doldurmaz
        sonuclar = self.model(kare, verbose=False)
        insan_var = False
        
        if len(sonuclar) > 0:
            kutu_verileri = sonuclar[0].boxes
            
            for kutu in kutu_verileri:
                sinif_id = int(kutu.cls[0])
                guven_skoru = float(kutu.conf[0])
                
                # Model eminse ve bulduğu şey insansa (ID=0)
                if guven_skoru > 0.50 and sinif_id == self.hedef_sinif_id:
                    insan_var = True
                    
                    # İnsanın etrafına turuncu kutu çiz
                    x1, y1, x2, y2 = map(int, kutu.xyxy[0])
                    cv2.rectangle(kare, (x1, y1), (x2, y2), (0, 165, 255), 2)
                    
                    metin = f"KISI TESPITI: %{int(guven_skoru * 100)}"
                    cv2.putText(kare, metin, (x1, max(15, y1 - 10)), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 2)
                    
        return kare, insan_var