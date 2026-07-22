import cv2
import math
import mediapipe as mp

import mediapipe.python.solutions.pose as mp_pose
import mediapipe.python.solutions.drawing_utils as mp_cizim

# Doğruluğu maksimize etmek için ayarlarımız
pose = mp_pose.Pose(
    model_complexity=2, 
    min_detection_confidence=0.7, 
    min_tracking_confidence=0.7
)

# Kamerayı başlat
kamera = cv2.VideoCapture(0)

while True:
    basarili_mi, kare = kamera.read()
    if not basarili_mi:
        print("Kameradan görüntü alınamadı!")
        break

    # Çerçeve boyutlarını alıyoruz (Piksel hesabı için gerekli)
    yukseklik, genislik, _ = kare.shape
    rgb_kare = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)

    # İskelet kilit noktalarını tespit et
    sonuc = pose.process(rgb_kare)

    if sonuc.pose_landmarks:
        # İskeleti çiz
        mp_cizim.draw_landmarks(kare, sonuc.pose_landmarks, mp_pose.POSE_CONNECTIONS)

        # Sağ omuz ve sağ bilek kilit noktalarını alıyoruz
        sag_omuz = sonuc.pose_landmarks.landmark[mp_pose.PoseLandmark.RIGHT_SHOULDER]
        sag_bilek = sonuc.pose_landmarks.landmark[mp_pose.PoseLandmark.RIGHT_WRIST]

        # MediaPipe verileri 0.0 ile 1.0 arasında oransal verir.
        # Gerçek piksel koordinatlarını bulmak için genişlik ve yükseklikle çarpıyoruz.
        omuz_x, omuz_y = int(sag_omuz.x * genislik), int(sag_omuz.y * yukseklik)
        bilek_x, bilek_y = int(sag_bilek.x * genislik), int(sag_bilek.y * yukseklik)

        # İki nokta arasındaki vektörel mesafeyi (piksel cinsinden) hesaplıyoruz
        mesafe = math.hypot(bilek_x - omuz_x, bilek_y - omuz_y)

        # Ekrana görselleştirme amaçlı omuzdan bileğe bir çizgi ve mesafe değeri ekleyelim
        cv2.line(kare, (omuz_x, omuz_y), (bilek_x, bilek_y), (255, 0, 0), 3)
        cv2.putText(kare, f"Mesafe: {int(mesafe)} px", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)

        # Aşırı uzanma (Over-reaching) durumu tespiti
        # Kameraya olan uzaklığına göre bu eşik değerini (şu an 350) sonradan ayarlayabiliriz.
        if mesafe > 350:
            print("Aşırı Uzanma Riski") # Dokümanın bizden istediği terminal çıktısı
            cv2.putText(kare, "UYARI: ASIRI UZANMA!", (20, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)

    cv2.imshow("Endustriyel Postur Asistani - Gun 3-4", kare)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

kamera.release()
cv2.destroyAllWindows()