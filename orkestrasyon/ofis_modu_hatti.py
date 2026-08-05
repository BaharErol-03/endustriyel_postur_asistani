import cv2
import math
import mediapipe as mp
from servisler.veri_kaydedici import VeriKaydedici

class OfisModuHatti:
    def __init__(self, video_kaynagi="test_video.mp4", kirpma_piksel=(94, 680, 351,729)):
        self.video_kaynagi = video_kaynagi
        self.kirpma_piksel = kirpma_piksel
        
        self.kaydedici = VeriKaydedici(dosya_adi="ofis_isg_raporu.csv", kanit_klasoru="ofis_kanitlari")
        
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.mp_cizim = mp.solutions.drawing_utils
        
        self.cap = cv2.VideoCapture(self.video_kaynagi)
        self.son_uyari_zamani = 0
        
        print(">>> Ofis Modu Motoru Başlatıldı. (Arka Plan Kırpma Aktif)")

    def aci_hesapla(self, a, b, c):
        aci = math.degrees(math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(a[1] - b[1], a[0] - b[0]))
        if aci < 0:
            aci += 360
        if aci > 180:
            aci = 360 - aci
        return aci

    def calistir(self):

        x1, x2, y1, y2 = self.kirpma_piksel

        while self.cap.isOpened():
            ret, kare = self.cap.read()
            if not ret:
                break
                
            # 2. GÖRÜNTÜ İŞLEMEDEN ÖNCE KIRPMA (ROI) İŞLEMİ
            kare = kare[y1:y2, x1:x2]
            
            kare_rgb = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
            sonuclar = self.pose.process(kare_rgb)
            
            if sonuclar.pose_landmarks:
                self.mp_cizim.draw_landmarks(kare, sonuclar.pose_landmarks, self.mp_pose.POSE_CONNECTIONS)
                
                koordinatlar = sonuclar.pose_landmarks.landmark
                # Yeni kırpılmış karenin en ve boy oranını alıyoruz
                h, w, c = kare.shape 
                
                # Sağ Kulak (8), Sağ Omuz (12), Sağ Kalça (24) koordinatları
                sag_kulak = [koordinatlar[8].x * w, koordinatlar[8].y * h]
                sag_omuz = [koordinatlar[12].x * w, koordinatlar[12].y * h]
                sag_kalca = [koordinatlar[24].x * w, koordinatlar[24].y * h]
                
                # Sırt/Boyun diklik açısını hesapla
                vucut_acisi = self.aci_hesapla(sag_kulak, sag_omuz, sag_kalca)
                
                cv2.putText(kare, f"Sirt Acisi: {int(vucut_acisi)}", (50, 50), 
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                
                if vucut_acisi < 140:
                    cv2.putText(kare, "TEHLIKE: KAMBUR DURUS!", (50, 100), 
                                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)
                    
                    # 3 Saniyelik Cooldown (Zamanlayıcı)
                    su_an = cv2.getTickCount()
                    saniye_farki = (su_an - self.son_uyari_zamani) / cv2.getTickFrequency()
                    
                    if saniye_farki > 3:
                        self.kaydedici.kaydet(mod="Ofis", bolge="Boyun/Sirt (Kamburluk)", 
                                              risk_seviyesi="Yuksek", aci_degeri=vucut_acisi, 
                                              skor=5, kare=kare)
                        self.son_uyari_zamani = su_an

            cv2.imshow("Is Sagligi ve Guvenligi - Ofis Modu", kare)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        self.cap.release()
        cv2.destroyAllWindows()