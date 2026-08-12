import cv2
import numpy as np

noktalar = []
frame_kopya = None

def fare_olayi(event, x, y, flags, param):
    global noktalar, frame_kopya
    # Sadece sol tıklandığında ve henüz 4 nokta seçilmediyse işlem yap
    if event == cv2.EVENT_LBUTTONDOWN and len(noktalar) < 4:
        noktalar.append([x, y])
        
        # Tıklanan yere kırmızı bir nokta koy
        cv2.circle(frame_kopya, (x, y), 5, (0, 0, 255), -1)
        cv2.imshow("Koordinat Secici", frame_kopya)
        
        # 4 nokta tamamlandığında terminale hazır kod çıktısı ver
        if len(noktalar) == 4:
            print("\n--- İŞLEM TAMAMLANDI ---")
            print("boyut_olcum.py dosyasına kopyalayacağın kod satırı:")
            pts_str = ", ".join([f"[{px}, {py}]" for px, py in noktalar])
            print(f"pts1 = np.float32([{pts_str}])\n")

video_yolu = "test_forklift2.mp4"
cap = cv2.VideoCapture(video_yolu)

# Pencereyi esnek yapıyoruz ki videonun altı da ekrana sığsın
cv2.namedWindow("Koordinat Secici", cv2.WINDOW_NORMAL)
cv2.setMouseCallback("Koordinat Secici", fare_olayi)

duraklatildi = False

print("--- KULLANIM REHBERİ ---")
print("1. Videoyu izle, ürün tam istediğin yere gelince 'BOŞLUK' (Space) tuşuna basıp durdur.")
print("2. Farenle ürünün geçeceği bant sınırlarını belirten 4 köşeye tıkla.")
print("3. Yanlış yerde durdurduysan tekrar BOŞLUK tuşuna basıp oynat.")
print("4. Çıkmak için ESC tuşuna bas.\n")

while True:
    # Eğer duraklatılmadıysa videoyu oynat
    if not duraklatildi:
        ret, frame = cap.read()
        if not ret:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            continue
            
        frame_kopya = frame.copy()
        cv2.imshow("Koordinat Secici", frame_kopya)

    # Klavye tuşlarını dinle
    key = cv2.waitKey(30) & 0xFF
    
    if key == 27: # ESC tuşuna basılırsa çık
        break
    elif key == ord(' '): # BOŞLUK tuşuna basılırsa durumu tersine çevir (Dur/Oynat)
        duraklatildi = not duraklatildi

cap.release()
cv2.destroyAllWindows()