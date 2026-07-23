import cv2

class KameraAkisi:
    def __init__(self, kaynak=0):
        # kaynak=0 genellikle bilgisayarın dahili web kamerasıdır
        self.kaynak = kaynak
        self.kamera = cv2.VideoCapture(self.kaynak)
        
    def kare_oku(self):
        # Kameradan bir anlık görüntüyü okur
        basarili, kare = self.kamera.read()
        return basarili, kare
        
    def serbest_birak(self):
        # İşimiz bitince kamerayı kapatır ve pencereleri temizler
        self.kamera.release()
        cv2.destroyAllWindows()