import cv2
import math
import mediapipe as mp
import threading
import io
from gtts import gTTS
import pygame
from servisler.veri_kaydedici import VeriKaydedici

# ==========================================
# SESLİ UYARI MOTORU (Asenkron Çalışır)
# ==========================================
class SesliUyari:
    def __init__(self):
        self.mesgul = False
        pygame.mixer.init()

    def _konus(self, metin):
        self.mesgul = True
        try:
            ses = gTTS(text=metin, lang='tr')
            ses_dosyasi = io.BytesIO()
            ses.write_to_fp(ses_dosyasi)
            ses_dosyasi.seek(0)
            
            pygame.mixer.music.load(ses_dosyasi)
            pygame.mixer.music.play()
            
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
                
        except Exception as e:
            print(f"Ses Sistemi Hatası: {e}")
        finally:
            self.mesgul = False

    def uyar(self, metin):
        if not self.mesgul:
            t = threading.Thread(target=self._konus, args=(metin,))
            t.start()

# ==========================================
# GELİŞMİŞ OFİS MOTORU (Kamburluk + Yakınlık)
# ==========================================
class OfisModuHatti:
    def __init__(self, video_kaynagi="test_video1.mp4", kirpma_piksel=(370, 1224, 171, 611)):
        self.video_kaynagi = video_kaynagi
        self.kirpma_piksel = kirpma_piksel 
        
        self.kaydedici = VeriKaydedici()
        self.ses_asistani = SesliUyari() # Ses motorunu başlattık
        
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.mp_cizim = mp.solutions.drawing_utils
        
        # Zamanlayıcılar (Spam engellemek için)
        self.son_kambur_uyari = 0
        self.son_yakinlik_uyari = 0
        
        print(">>> Ofis Modu Motoru Başlatıldı. (Ses Sistemi ve Yakınlık Sensörü Aktif)")

    def aci_hesapla(self, a, b, c):
        aci = math.degrees(math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(a[1] - b[1], a[0] - b[0]))
        if aci < 0:
            aci += 360
        if aci > 180:
            aci = 360 - aci
        return aci

    def kare_isle(self, kare):
        x1, x2, y1, y2 = self.kirpma_piksel
        orijinal_h, orijinal_w, _ = kare.shape
        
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
            
            # --- KAMBURLUK HESAPLAMASI ---
            sag_kulak = [koordinatlar[8].x * w, koordinatlar[8].y * h]
            sag_omuz = [koordinatlar[12].x * w, koordinatlar[12].y * h]
            sag_kalca = [koordinatlar[24].x * w, koordinatlar[24].y * h]
            
            vucut_acisi = self.aci_hesapla(sag_kulak, sag_omuz, sag_kalca)
            
            # --- YAKINLIK HESAPLAMASI ---
            sol_kulak = [koordinatlar[7].x * w, koordinatlar[7].y * h]
            # İki kulak arasındaki piksel mesafesi (Yüz genişliği)
            yuz_genisligi = math.hypot(sol_kulak[0] - sag_kulak[0], sol_kulak[1] - sag_kulak[1])
            
            # Ekrana bilgi yazdırıyoruz
            cv2.putText(islem_karesi, f"Sirt Acisi: {int(vucut_acisi)}", (10, 30), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(islem_karesi, f"Yuz Genisligi (Piksel): {int(yuz_genisligi)}", (10, 55), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            
            su_an = cv2.getTickCount()
            
            # 1. KONTROL: KAMBURLUK İHLALİ
            if vucut_acisi < 140:
                cv2.putText(islem_karesi, "TEHLIKE: KAMBUR!", (10, 90), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
                
                saniye_farki = (su_an - self.son_kambur_uyari) / cv2.getTickFrequency()
                if saniye_farki > 4: # Her 4 saniyede bir uyar (Spam engelleme)
                    self.kaydedici.kaydet(mod="Ofis", bolge="Boyun/Sirt", risk_seviyesi="Yuksek", 
                                          aci_degeri=vucut_acisi, skor=5, kare=islem_karesi)
                    
                    self.ses_asistani.uyar("Kambur duruş tespit edildi, lütfen dik oturun.")
                    
                    self.son_kambur_uyari = su_an
                    ihlal_durumu = f"Kambur Duruş! (Açı: {int(vucut_acisi)})"

            # 2. KONTROL: EKRANA YAKINLIK İHLALİ
            # Eşik değeri 150 piksel olarak belirledik. (İhtiyaca göre ide üzerinde değiştirebilirsin)
            elif yuz_genisligi > 150: 
                cv2.putText(islem_karesi, "UYARI: EKRANA COK YAKINSINIZ!", (10, 120), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
                
                saniye_farki_yakinlik = (su_an - self.son_yakinlik_uyari) / cv2.getTickFrequency()
                if saniye_farki_yakinlik > 4: 
                    self.kaydedici.kaydet(mod="Ofis", bolge="Goz/Boyun", risk_seviyesi="Orta", 
                                          aci_degeri=yuz_genisligi, skor=3, kare=islem_karesi)
                    
                    self.ses_asistani.uyar("Ekrana çok yaklaştınız, lütfen mesafenizi koruyun.")
                    
                    self.son_yakinlik_uyari = su_an
                    ihlal_durumu = f"Ekrana Fazla Yaklaşma! (Mesafe: {int(yuz_genisligi)}px)"

        if y2 <= orijinal_h and x2 <= orijinal_w:
            kare[y1:y2, x1:x2] = islem_karesi
            
        return kare, ihlal_durumu