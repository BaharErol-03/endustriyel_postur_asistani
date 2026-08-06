import cv2
import math
import mediapipe as mp
from servisler.veri_kaydedici import VeriKaydedici

class OfisModuHatti:
    def __init__(self, video_kaynagi="test_video.mp4", kirpma_piksel=(370, 1224, 171, 611)):
        self.video_kaynagi = video_kaynagi
        self.kirpma_piksel = kirpma_piksel 
        
        # Kanıtlı Veri Kaydediciyi Başlat
        self.kaydedici = VeriKaydedici(dosya_adi="ofis_isg_raporu.csv", kanit_klasoru="ofis_kanitlari")
        
        # MediaPipe Pose (İskelet) Modelini Kur
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.mp_cizim = mp.solutions.drawing_utils
        
        self.son_uyari_zamani = 0
        
        print(">>> Ofis Modu Motoru Başlatıldı. (Arayüz Bağlantısı Hazır)")

    def aci_hesapla(self, a, b, c):
        aci = math.degrees(math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(a[1] - b[1], a[0] - b[0]))
        if aci < 0:
            aci += 360
        if aci > 180:
            aci = 360 - aci
        return aci

    def kare_isle(self, kare):
        """Arayüzden gelen tek bir kareyi iskelet çizimi ve açıyla işler, geri döndürür."""
        x1, x2, y1, y2 = self.kirpma_piksel
        
        orijinal_h, orijinal_w, _ = kare.shape
        
        # Kırpma İşlemi (Güvenlik kontrollü)
        if y2 <= orijinal_h and x2 <= orijinal_w:
            islem_karesi = kare[y1:y2, x1:x2]
        else:
            islem_karesi = kare 
            
        kare_rgb = cv2.cvtColor(islem_karesi, cv2.COLOR_BGR2RGB)
        sonuclar = self.pose.process(kare_rgb)
        
        ihlal_durumu = None 
        
        if sonuclar.pose_landmarks:
            self.mp_cizim.draw_landmarks(islem_karesi, sonuclar.pose_landmarks, self.mp_pose.POSE_CONNECTIONS)
            
            koordinatlar = sonuclar.pose_landmarks.landmark
            h, w, _ = islem_karesi.shape 
            
            sag_kulak = [koordinatlar[8].x * w, koordinatlar[8].y * h]
            sag_omuz = [koordinatlar[12].x * w, koordinatlar[12].y * h]
            sag_kalca = [koordinatlar[24].x * w, koordinatlar[24].y * h]
            
            vucut_acisi = self.aci_hesapla(sag_kulak, sag_omuz, sag_kalca)
            
            cv2.putText(islem_karesi, f"Sirt Acisi: {int(vucut_acisi)}", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            if vucut_acisi < 140:
                cv2.putText(islem_karesi, "TEHLIKE: KAMBUR!", (10, 70), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
                su_an = cv2.getTickCount()
                saniye_farki = (su_an - self.son_uyari_zamani) / cv2.getTickFrequency()
                
                if saniye_farki > 3:
                    self.kaydedici.kaydet(mod="Ofis", bolge="Boyun/Sirt", risk_seviyesi="Yuksek", 
                                          aci_degeri=vucut_acisi, skor=5, kare=islem_karesi)
                    self.son_uyari_zamani = su_an
                    ihlal_durumu = f"Kambur Duruş Tespit Edildi! (Açı: {int(vucut_acisi)})"

        # İşlenmiş kısmı orijinal karenin içine geri koy
        if y2 <= orijinal_h and x2 <= orijinal_w:
            kare[y1:y2, x1:x2] = islem_karesi
            
        return kare, ihlal_durumu