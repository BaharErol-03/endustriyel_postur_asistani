import cv2
import numpy as np
import math

noktalar = ([[41, 239], [1005, 182], [7, 619], [997, 570]])
genislik = 500
yukseklik = 500
secilen_noktalar = []

def fare_tiklama(olay, x, y, flags, param):
    if olay == cv2.EVENT_LBUTTONDOWN:
        secilen_noktalar.append((x, y))
        cv2.circle(kus_bakisi, (x, y), 5, (0, 0, 255), -1)
        cv2.imshow("Mesafe Olcum", kus_bakisi)
        if len(secilen_noktalar) == 2:
            mesafe = math.sqrt((secilen_noktalar[1][0] - secilen_noktalar[0][0])**2 + (secilen_noktalar[1][1] - secilen_noktalar[0][1])**2)
            print(f"Piksel Mesafesi: {mesafe}")

kaynak_noktalar = np.float32(noktalar)
hedef_noktalar = np.float32([
    [0, 0],
    [genislik, 0],
    [0, yukseklik],
    [genislik, yukseklik]
])

matris = cv2.getPerspectiveTransform(kaynak_noktalar, hedef_noktalar)
kamera = cv2.VideoCapture("test_forklift2.mp4")

cv2.namedWindow("Mesafe Olcum")

while True:
    ret, kare = kamera.read()
    if not ret:
        break
        
    kus_bakisi = cv2.warpPerspective(kare, matris, (genislik, yukseklik))
    cv2.imshow("Mesafe Olcum", kus_bakisi)
    
    if cv2.waitKey(30) & 0xFF == ord('s'):
        break

cv2.setMouseCallback("Mesafe Olcum", fare_tiklama)
cv2.waitKey(0)
cv2.destroyAllWindows()
kamera.release()