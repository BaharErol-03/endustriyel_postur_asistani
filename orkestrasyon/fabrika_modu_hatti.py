import cv2
from cekirdek.kamera_akisi import KameraAkisi
from cekirdek.poz_tahminci import PozTahminci
from cekirdek.nokta_semasi import Nokta, guvenilir_mi
from matematik_motoru.aci_hesaplayici import uc_noktadan_aci_hesapla
from analizciler.skorlama.reba_skorlayici import REBASkorlayici
from analizciler.fabrika.nesne_tasima_takipcisi import NesneTasimaTakipcisi
from servisler.olay_bekleme_yoneticisi import OlayBeklemeYoneticisi
from servisler.veri_kaydedici import VeriKaydedici
from gorsellestirme.bindirme_cizici import BindirmeCizici
from gorsellestirme.uyari_yigini_yoneticisi import UyariYiginiYoneticisi

class FabrikaModuHatti:
    def __init__(self, video_kaynagi="test_video.mp4"):
        self.kamera = KameraAkisi(kaynak=video_kaynagi)
        self.tahminci = PozTahminci()
        self.reba_hesaplayici = REBASkorlayici()
        self.tasima_takipcisi = NesneTasimaTakipcisi()
        self.bekleme_yoneticisi = OlayBeklemeYoneticisi(bekleme_suresi=2.0)
        self.kaydedici = VeriKaydedici()
        self.uyari_yoneticisi = UyariYiginiYoneticisi(gosterim_suresi=3.0)
        
        self.video_kaynagi = video_kaynagi
        self.hedef_bitis_karesi = self._bitis_karesini_hesapla()
        
        # Sadece Fabrika modunda çalışacak analiz bölgeleri
        self.hesaplanacak_bolgeler = [
            ("Sol Kol", Nokta.SOL_OMUZ, Nokta.SOL_DIRSEK, Nokta.SOL_EL_BILEGI, "KOL"),
            ("Sag Kol", Nokta.SAG_OMUZ, Nokta.SAG_DIRSEK, Nokta.SAG_EL_BILEGI, "KOL"),
            ("Omuz Asimetrisi", Nokta.SAG_OMUZ, Nokta.SOL_OMUZ, Nokta.SOL_OMUZ, "ASIMETRI"),
            ("Ayakta Bel", Nokta.SOL_OMUZ, Nokta.SOL_KALCA, Nokta.SOL_KALCA, "AYAKTA_BEL")
        ]

    def _bitis_karesini_hesapla(self):
        gecici_cap = cv2.VideoCapture(self.video_kaynagi)
        fps = gecici_cap.get(cv2.CAP_PROP_FPS)
        toplam_kare = gecici_cap.get(cv2.CAP_PROP_FRAME_COUNT)
        gecici_cap.release()
        return toplam_kare - (fps * 3) if fps > 0 else float('inf')

    def calistir(self):
        print("Fabrika Modu Başlatılıyor... Nesne Taşıma ve REBA Analizi aktif.")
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
            
            anlik_skorlar = {"ust_kol": 1, "alt_kol": 1, "bilek": 1, "boyun": 1, "govde": 1, "bacak": 1}
            tasima_sonucu = {"tekrar_sayisi": 0, "ortalama_sure": 0.0, "mesaj": ""}

            if sonuclar.pose_landmarks:
                landmarks = sonuclar.pose_landmarks.landmark
                
                for bolge_adi, n1_enum, merkez_enum, n3_enum, analizor_turu in self.hesaplanacak_bolgeler:
                    n1, merkez, n3 = landmarks[n1_enum.value], landmarks[merkez_enum.value], landmarks[n3_enum.value]
                    
                    if guvenilir_mi(n1) and guvenilir_mi(merkez) and (guvenilir_mi(n3) or analizor_turu == "AYAKTA_BEL"):
                        p1, p2, p3 = (n1.x, n1.y), (merkez.x, merkez.y), (n3.x, n3.y)
                        
                        risk_durumu = "GUVENLI"
                        gosterilecek_aci = 0
                        
                        if analizor_turu == "KOL":
                            alt_kol_acisi = uc_noktadan_aci_hesapla(p1, p2, p3)
                            ust_kol_acisi = uc_noktadan_aci_hesapla((p1[0], p1[1] + 1.0), p1, p2)
                            gosterilecek_aci = ust_kol_acisi
                            
                            if ust_kol_acisi <= 20: ust_skor = 1
                            elif ust_kol_acisi <= 45: ust_skor, risk_durumu = 2, "ORTA_RISK"
                            elif ust_kol_acisi <= 90: ust_skor, risk_durumu = 3, "YUKSEK_RISK"
                            else: ust_skor, risk_durumu = 4, "YUKSEK_RISK"
                                
                            anlik_skorlar["ust_kol"] = max(anlik_skorlar["ust_kol"], ust_skor)
                            
                        elif analizor_turu == "ASIMETRI":
                            aci = uc_noktadan_aci_hesapla(p1, p2, (p2[0] + 1.0, p2[1]))
                            if aci > 90: aci = 180 - aci
                            gosterilecek_aci = aci
                            
                            if aci > 10: 
                                anlik_skorlar["govde"] = min(anlik_skorlar["govde"] + 1, 6)
                                risk_durumu = "YUKSEK_RISK"
                                self.uyari_yoneticisi.uyari_ekle("DIKKAT! Omuz Asimetrisi!", risk_durumu)
                                
                        elif analizor_turu == "AYAKTA_BEL":
                            bel_acisi = uc_noktadan_aci_hesapla(p1, p2, (p2[0], p2[1] - 1.0))
                            gosterilecek_aci = bel_acisi
                            tasima_sonucu = self.tasima_takipcisi.analiz_et(bel_acisi)
                            
                            if bel_acisi > 40:
                                risk_durumu = "ORTA_RISK" if bel_acisi < 70 else "YUKSEK_RISK"
                                self.uyari_yoneticisi.uyari_ekle("DIKKAT! Bel Bükülmesi!", risk_durumu)

                        # Ekrana Açıları Çizdirme
                        kare = BindirmeCizici.aci_metni_ciz(kare, int(merkez.x * genislik), int(merkez.y * yukseklik), gosterilecek_aci, risk_durumu, analizor_turu)

            # REBA Skoru ve Arayüz Çizimleri
            reba_sonuc = self.reba_hesaplayici.hesapla(**anlik_skorlar, yuk_skoru_a=0, yuk_skoru_b=0, etkinlik_skoru=0)
            
            # Arka plan kutuları
            cv2.rectangle(kare, (10, 10), (700, 50), (0, 0, 0), -1) 
            cv2.rectangle(kare, (10, 60), (700, 100), (0, 0, 0), -1) 
            
            # Skor ve İstatistik Metinleri
            cv2.putText(kare, f"REBA (Fabrika): {reba_sonuc['nihai_skor']} - {reba_sonuc['risk_etiketi']}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            istatistik_metni = f"Tasima Sayisi: {tasima_sonucu['tekrar_sayisi']} | Ort. Sure: {tasima_sonucu['ortalama_sure']:.1f}s"
            cv2.putText(kare, istatistik_metni, (20, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            
            kare = self.uyari_yoneticisi.uyarilari_ciz(kare)
            cv2.imshow("Ergonomi Asistani - Fabrika Modu", kare)
            
            if cv2.waitKey(30) & 0xFF == ord('q'):
                break
                
        self.kamera.serbest_birak()