import cv2

class KameraAkisi:
    def __init__(self, kaynak=0):
        # kaynak=0 genellikle bilgisayarın dahili web kamerasıdır
        self.kaynak = kaynak
        self.kamera = cv2.VideoCapture(self.kaynak)
        
    def kare_oku(self):
        # Kameradan bir anlık görüntüyü okur
        basarili, kare = self.kamera.read()
        
        if basarili:
            # 1: Yatayda çevirir (Ayna etkisi)
            kare = cv2.flip(kare, 1)
            
        return basarili, kare
        
    def serbest_birak(self):
        # İşimiz bitince kamerayı kapatır ve pencereleri temizler
        self.kamera.release()
        cv2.destroyAllWindows()