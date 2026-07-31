import cv2
import math
from cekirdek.kamera_akisi import KameraAkisi
from cekirdek.poz_tahminci import PozTahminci
from cekirdek.nokta_semasi import Nokta, guvenilir_mi
from matematik_motoru.aci_hesaplayici import uc_noktadan_aci_hesapla
from analizciler.skorlama.rula_skorlayici import RULASkorlayici
from servisler.olay_bekleme_yoneticisi import OlayBeklemeYoneticisi
from servisler.veri_kaydedici import VeriKaydedici
from gorsellestirme.bindirme_cizici import BindirmeCizici
from gorsellestirme.uyari_yigini_yoneticisi import UyariYiginiYoneticisi
from analizciler.guvenlik.kkd_kontrolcusu import KKDKontrolcusu
from orkestrasyon.sesli_uyari import SesliUyari

class OperatorModuHatti:
    def __init__(self, video_kaynagi="test_video.mp4"):
        self.kamera = KameraAkisi(kaynak=video_kaynagi)
        self.tahminci = PozTahminci()
        self.rula_hesaplayici = RULASkorlayici()
        self.bekleme_yoneticisi = OlayBeklemeYoneticisi(bekleme_suresi=2.5)
        self.kaydedici = VeriKaydedici()
        self.uyari_yoneticisi = UyariYiginiYoneticisi(gosterim_suresi=3.0)
        self.video_kaynagi = video_kaynagi
        self.kkd = KKDKontrolcusu()
        self.ses_sistemi = SesliUyari()

    def calistir(self):
        print("Operatör Modu Başlatılıyor... Panel Uzanma ve Gövde Dönüşü aktif.")
        
        while True:
            basarili, kare = self.kamera.kare_oku()
            if not basarili:
                break
                
            kare = kare[370:1224, 171:611]
            yukseklik, genislik, _ = kare.shape
            
            # 1. YOLO ile Kişiyi Bul
            kare, insan_var = self.kkd.kontrol_et(kare)
            
            # 2. MediaPipe ile İskelet Çiz
            sonuclar = self.tahminci.poz_bul(kare)
            kare = self.tahminci.cizim_yap(kare)
            
            anlik_skorlar = {"ust_kol": 1, "alt_kol": 1, "bilek": 1, "bilek_bukulme": 1, "boyun": 1, "govde": 1, "bacak": 1}

            if sonuclar.pose_landmarks:
                landmarks = sonuclar.pose_landmarks.landmark
                sol_omuz, sag_omuz = landmarks[Nokta.SOL_OMUZ.value], landmarks[Nokta.SAG_OMUZ.value]
                sol_dirsek, sag_dirsek = landmarks[Nokta.SOL_DIRSEK.value], landmarks[Nokta.SAG_DIRSEK.value]
                sol_bilek, sag_bilek = landmarks[Nokta.SOL_EL_BILEGI.value], landmarks[Nokta.SAG_EL_BILEGI.value]
                sol_kalca = landmarks[Nokta.SOL_KALCA.value]
                
                # 1. Kolların Panele Uzanması (Dirsek Açısı) Analizi
                if guvenilir_mi(sag_omuz) and guvenilir_mi(sag_dirsek) and guvenilir_mi(sag_bilek):
                    p1, p2, p3 = (sag_omuz.x, sag_omuz.y), (sag_dirsek.x, sag_dirsek.y), (sag_bilek.x, sag_bilek.y)
                    dirsek_acisi = uc_noktadan_aci_hesapla(p1, p2, p3)
                    
                    if dirsek_acisi > 150: # Kol dümdüz olmuş, panele uzanıyor
                        anlik_skorlar["alt_kol"] = 3
                        risk_durumu = "YUKSEK_RISK"
                        
                        # Bekleme yöneticisi ile kontrol (Hem veritabanı kaydı hem de sesli uyarı için)
                        if self.bekleme_yoneticisi.yayinlanabilir_mi("operator_uzanma"):
                            self.kaydedici.kaydet(mod="OPERATOR", bolge="Kol_Uzanma", risk_seviyesi=risk_durumu, aci_degeri=dirsek_acisi, skor=3)
                            
                            # SESLİ UYARI BURADA TETİKLENİR
                            self.ses_sistemi.uyar("Lütfen kollarınızı panellere aşırı uzatmayın.")
                            
                        self.uyari_yoneticisi.uyari_ekle("DIKKAT! Panellere Asiri Uzanma!", risk_durumu)
                        kare = BindirmeCizici.aci_metni_ciz(kare, int(sag_dirsek.x * genislik), int(sag_dirsek.y * yukseklik), dirsek_acisi, risk_durumu, "UZANMA")

                # 2. Gövde Dönüşü Analizi
                if guvenilir_mi(sol_omuz) and guvenilir_mi(sag_omuz) and guvenilir_mi(sol_kalca):
                    omuz_genisligi = abs(sol_omuz.x - sag_omuz.x) * genislik
                    govde_yuksekligi = abs(sol_omuz.y - sol_kalca.y) * yukseklik
                    
                    if govde_yuksekligi > 0:
                        donus_orani = omuz_genisligi / govde_yuksekligi
                        
                        if donus_orani < 0.45: # Oran düştükçe dönme artar (Eşik değer)
                            anlik_skorlar["govde"] = 4 
                            risk_durumu = "YUKSEK_RISK"
                            
                            # Bekleme yöneticisi ile kontrol
                            if self.bekleme_yoneticisi.yayinlanabilir_mi("operator_donus"):
                                self.kaydedici.kaydet(mod="OPERATOR", bolge="Govde_Donus", risk_seviyesi=risk_durumu, aci_degeri=donus_orani, skor=4)
                                
                                # SESLİ UYARI BURADA TETİKLENİR
                                self.ses_sistemi.uyar("Tehlikeli gövde dönüşü tespit edildi. Lütfen duruşunuzu düzeltin.")
                                
                            self.uyari_yoneticisi.uyari_ekle("DIKKAT! Tehlikeli Govde Donusu!", risk_durumu)

            # RULA ve Ekrana Çizdirme İşlemleri
            rula_sonuc = self.rula_hesaplayici.hesapla(**anlik_skorlar, kas_kullanimi_a=1, guc_yuku_a=0, kas_kullanimi_b=0, guc_yuku_b=0)
            cv2.rectangle(kare, (10, 10), (700, 50), (0, 0, 0), -1)
            cv2.putText(kare, f"RULA (Operator): {rula_sonuc['nihai_skor']} - {rula_sonuc['risk_etiketi']}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            kare = self.uyari_yoneticisi.uyarilari_ciz(kare)
            cv2.imshow("Ergonomi Asistani - Operator Modu", kare)
            
            # Çıkış işlemi ve pencerelerin temizlenmesi
            if cv2.waitKey(30) & 0xFF == ord('q'):
                break
                
        self.kamera.serbest_birak()
        cv2.destroyAllWindows()