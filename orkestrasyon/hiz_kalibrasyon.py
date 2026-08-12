import cv2
import numpy as np
import math

noktalar = ([[41, 239], [1005, 182], [7, 619], [997, 570]])
genislik = 500
yukseklik = 500

kaynak_noktalar = np.float32(noktalar)
hedef_noktalar = np.float32([
    [0, 0],
    [genislik, 0],
    [0, yukseklik],
    [genislik, yukseklik]
])

matris = cv2.getPerspectiveTransform(kaynak_noktalar, hedef_noktalar)

kamera = cv2.VideoCapture("test_forklift2.mp4")
fps = kamera.get(cv2.CAP_PROP_FPS)

if fps == 0 or math.isnan(fps):
    fps = 30

ret, ilk_kare = kamera.read()

if not ret:
    exit()

takipci = cv2.TrackerCSRT_create()
kutu = cv2.selectROI("Araci Sec", ilk_kare, False)
takipci.init(ilk_kare, kutu)
cv2.destroyWindow("Araci Sec")

onceki_kx, onceki_ky = None, None
piksel_metre_orani = 0.0056
hiz_km_saat = 0
hiz_gecmisi = []

while True:
    ret, kare = kamera.read()
    if not ret:
        break
        
    basarili, yeni_kutu = takipci.update(kare)
    kus_bakisi = cv2.warpPerspective(kare, matris, (genislik, yukseklik))
    
    guncel_uyari = ""
    
    if basarili:
        x, y, w, h = [int(v) for v in yeni_kutu]
        
        alt_merkez = np.array([[[x + w/2.0, y + h]]], dtype=np.float32)
        donusmus_nokta = cv2.perspectiveTransform(alt_merkez, matris)
        
        kx, ky = int(donusmus_nokta[0][0][0]), int(donusmus_nokta[0][0][1])
        cv2.circle(kus_bakisi, (kx, ky), 5, (0, 0, 255), -1)
        
        if onceki_kx is not None and onceki_ky is not None:
            piksel_mesafe = math.sqrt((kx - onceki_kx)**2 + (ky - onceki_ky)**2)
            metre_mesafe = piksel_mesafe * piksel_metre_orani
            hiz_m_s = metre_mesafe * fps
            anlik_hiz = hiz_m_s * 3.6
            
            hiz_gecmisi.append(anlik_hiz)
            if len(hiz_gecmisi) > 10:
                hiz_gecmisi.pop(0)
            hiz_km_saat = sum(hiz_gecmisi) / len(hiz_gecmisi)
            
        onceki_kx, onceki_ky = kx, ky
        
        renk = (0, 255, 0)
        
        if hiz_km_saat > 7:
            renk = (0, 0, 255)
            guncel_uyari = "HIZ ASIMI"
            
        cv2.rectangle(kare, (x, y), (x + w, y + h), renk, 2)

    cv2.imshow("Orjinal Takip", kare)
    cv2.imshow("Kus Bakisi Takip", kus_bakisi)
    
    if cv2.waitKey(30) & 0xFF == ord('q'):
        break

kamera.release()
cv2.destroyAllWindows()