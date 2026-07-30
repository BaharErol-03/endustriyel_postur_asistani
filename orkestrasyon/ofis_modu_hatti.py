import cv2
from cekirdek.kamera_akisi import KameraAkisi
from cekirdek.poz_tahminci import PozTahminci
from cekirdek.nokta_semasi import Nokta, guvenilir_mi
from matematik_motoru.aci_hesaplayici import uc_noktadan_aci_hesapla
from analizciler.skorlama.rula_skorlayici import RULASkorlayici
from servisler.olay_bekleme_yoneticisi import OlayBeklemeYoneticisi
from servisler.veri_kaydedici import VeriKaydedici
from gorsellestirme.bindirme_cizici import BindirmeCizici
from gorsellestirme.uyari_yigini_yoneticisi import UyariYiginiYoneticisi

class OfisModuHatti:
    def __init__(self, video_kaynagi="test_video.mp4"):
        self.kamera = KameraAkisi(kaynak=video_kaynagi)
        self.tahminci = PozTahminci()
        self.rula_hesaplayici = RULASkorlayici()
        self.bekleme_yoneticisi = OlayBeklemeYoneticisi(bekleme_suresi=2.0)
        self.kaydedici = VeriKaydedici()
        self.uyari_yoneticisi = UyariYiginiYoneticisi(gosterim_suresi=3.0)
        
        self.video_kaynagi = video_kaynagi
        self.hedef_bitis_karesi = self._bitis_karesini_hesapla()

    def _bitis_karesini_hesapla(self):
        gecici_cap = cv2.VideoCapture(self.video_kaynagi)
        fps = gecici_cap.get(cv2.CAP_PROP_FPS)
        toplam_kare = gecici_cap.get(cv2.CAP_PROP_FRAME_COUNT)
        gecici_cap.release()
        return toplam_kare - (fps * 3) if fps > 0 else float('inf')

    def calistir(self):
        print("Ofis Modu Başlatılıyor... Sadece boyun ve kambur analizi aktif.")
        islenen_kare_sayisi = 0
        
        while True:
            basarili, kare = self.kamera.kare_oku()
            islenen_kare_sayisi += 1
            
            if not basarili or islenen_kare_sayisi >= self.hedef_bitis_karesi:
                self.kamera.serbest_birak()
                self.kamera = KameraAkisi(kaynak=self.video_kaynagi)
                islenen_kare_sayisi = 0
                continue
                
            kare = kare[370:1224, 171:611]
            yukseklik, genislik, _ = kare.shape
            sonuclar = self.tahminci.poz_bul(kare)
            kare = self.tahminci.cizim_yap(kare)
            
            # Sadece ofis için varsayılan skorlar
            anlik_skorlar = {"ust_kol": 1, "alt_kol": 1, "bilek": 1, "bilek_bukulme": 1, "boyun": 1, "govde": 1, "bacak": 1}

            if sonuclar.pose_landmarks:
                landmarks = sonuclar.pose_landmarks.landmark
                
                #BOYUN ANALİZİ
                n1, merkez, n3 = landmarks[Nokta.BURUN.value], landmarks[Nokta.SOL_OMUZ.value], landmarks[Nokta.SAG_OMUZ.value]
                if guvenilir_mi(n1) and guvenilir_mi(merkez):
                    p1, p2 = (n1.x, n1.y), (merkez.x, merkez.y)
                    kafa_acisi = uc_noktadan_aci_hesapla(p1, p2, (p2[0], p2[1] - 1.0))
                    
                    if kafa_acisi <= 15: boyun_skoru, risk_durumu = 1, "GUVENLI"
                    elif kafa_acisi <= 30: boyun_skoru, risk_durumu = 2, "ORTA_RISK"
                    else: boyun_skoru, risk_durumu = 3, "YUKSEK_RISK"
                        
                    anlik_skorlar["boyun"] = boyun_skoru
                    
                    if boyun_skoru > 1:
                        if self.bekleme_yoneticisi.yayinlanabilir_mi("boyun_egimi"):
                            self.kaydedici.kaydet(mod="OFİS", bolge="Boyun", risk_seviyesi=risk_durumu, aci_degeri=kafa_acisi, skor=boyun_skoru)
                        self.uyari_yoneticisi.uyari_ekle("DIKKAT! Boyun 30 Dereceden Fazla Egik!", risk_durumu)
                    
                    kare = BindirmeCizici.aci_metni_ciz(kare, int(merkez.x * genislik), int(merkez.y * yukseklik), kafa_acisi, risk_durumu, "MASA_BOYUN")
            # --- KAMBUR (GÖVDE) ANALİZİ ---
                n1_k, merkez_k, n3_k = landmarks[Nokta.SOL_OMUZ.value], landmarks[Nokta.BURUN.value], landmarks[Nokta.SAG_OMUZ.value]
                
                if guvenilir_mi(n1_k) and guvenilir_mi(merkez_k) and guvenilir_mi(n3_k):
                    p1_k, p2_k, p3_k = (n1_k.x, n1_k.y), (merkez_k.x, merkez_k.y), (n3_k.x, n3_k.y)
                    kamburluk_acisi = uc_noktadan_aci_hesapla(p1_k, p2_k, p3_k)
                    
                    if kamburluk_acisi <= 85: 
                        govde_skoru, risk_durumu_k = 1, "GUVENLI"
                    elif kamburluk_acisi <= 105: 
                        govde_skoru, risk_durumu_k = 2, "ORTA_RISK"
                    else: 
                        govde_skoru, risk_durumu_k = 3, "YUKSEK_RISK"
                        
                    anlik_skorlar["govde"] = govde_skoru
                    
                    if govde_skoru > 1:
                        if self.bekleme_yoneticisi.yayinlanabilir_mi("masa_kambur"):
                            self.kaydedici.kaydet(mod="OFİS", bolge="Govde", risk_seviyesi=risk_durumu_k, aci_degeri=kamburluk_acisi, skor=govde_skoru)
                        self.uyari_yoneticisi.uyari_ekle("DIKKAT! Kambur Postur Tespit Edildi!", risk_durumu_k)
                    
                    kare = BindirmeCizici.aci_metni_ciz(kare, int(merkez_k.x * genislik), int(merkez_k.y * yukseklik), kamburluk_acisi, risk_durumu_k, "MASA_KAMBUR")
            # RULA Skorunu hesapla ve ekrana bas
            rula_sonuc = self.rula_hesaplayici.hesapla(**anlik_skorlar, kas_kullanimi_a=0, guc_yuku_a=0, kas_kullanimi_b=0, guc_yuku_b=0)
            cv2.rectangle(kare, (10, 10), (700, 50), (0, 0, 0), -1)
            cv2.putText(kare, f"RULA (Ofis): {rula_sonuc['nihai_skor']} - {rula_sonuc['risk_etiketi']}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            kare = self.uyari_yoneticisi.uyarilari_ciz(kare)
            cv2.imshow("Ergonomi Asistani - Ofis Modu", kare)
            
            if cv2.waitKey(30) & 0xFF == ord('q'):
                break
                
        self.kamera.serbest_birak()