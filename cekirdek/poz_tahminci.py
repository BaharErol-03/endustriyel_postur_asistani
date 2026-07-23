import cv2
import mediapipe as mp

class PozTahminci:
    def __init__(self, min_tespit_guveni=0.5, min_takip_guveni=0.5):
        # MediaPipe Pose modelini başlatıyoruz
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            min_detection_confidence=min_tespit_guveni,
            min_tracking_confidence=min_takip_guveni
        )
        # Çizim işlemleri için yardımcı araçlar
        self.mp_cizim = mp.solutions.drawing_utils

    def poz_bul(self, kare):
        # MediaPipe RGB renk uzayında çalışır, OpenCV ise BGR formatında görüntü verir.
        # Bu yüzden önce görüntüyü RGB'ye çeviriyoruz.
        rgb_kare = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
        
        # Performans artışı için görüntüyü yazılmaya kapalı hale getiriyoruz
        rgb_kare.flags.writeable = False
        self.sonuclar = self.pose.process(rgb_kare)
        rgb_kare.flags.writeable = True
        
        return self.sonuclar

    def cizim_yap(self, kare):
        # Eğer bir iskelet (landmark) bulunduysa, orijinal kare üzerine noktaları ve bağları çiz
        if self.sonuclar.pose_landmarks:
            self.mp_cizim.draw_landmarks(
                kare, 
                self.sonuclar.pose_landmarks, 
                self.mp_pose.POSE_CONNECTIONS
            )
        return kare