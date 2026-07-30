import sys
from unittest.mock import MagicMock

sys.modules['matplotlib'] = MagicMock()
sys.modules['matplotlib.pyplot'] = MagicMock()
sys.modules['matplotlib._path'] = MagicMock()

import cv2
from cekirdek.kamera_akisi import KameraAkisi
from cekirdek.poz_tahminci import PozTahminci

import cv2
from cekirdek.kamera_akisi import KameraAkisi
from cekirdek.poz_tahminci import PozTahminci
from cekirdek.nokta_semasi import Nokta, guvenilir_mi
from matematik_motoru.aci_hesaplayici import uc_noktadan_aci_hesapla
from analizciler.fabrika.kol_yuku_analizcisi import KolYukuAnalizcisi
from analizciler.fabrika.govde_analizcisi import GovdeAnalizcisi
from analizciler.fabrika.omuz_asimetri_analizcisi import OmuzAsimetriAnalizcisi 
from analizciler.fabrika.tekrarli_hareket_takipcisi import TekrarliHareketTakipcisi
from analizciler.skorlama.rula_skorlayici import RULASkorlayici
from analizciler.skorlama.reba_skorlayici import REBASkorlayici
from analizciler.fabrika.nesne_tasima_takipcisi import NesneTasimaTakipcisi
from servisler.olay_bekleme_yoneticisi import OlayBeklemeYoneticisi
from servisler.veri_kaydedici import VeriKaydedici

def ana_akim():
    kamera = KameraAkisi(kaynak="test_video.mp4") 
    tahminci = PozTahminci() 
    
    kol_analizcisi = KolYukuAnalizcisi()
    govde_analizcisi = GovdeAnalizcisi()
    asimetri_analizcisi = OmuzAsimetriAnalizcisi()
    tekrarli_takipci = TekrarliHareketTakipcisi(esik_acisi=90.0) 
    tasima_takipcisi = NesneTasimaTakipcisi()
    rula_hesaplayici = RULASkorlayici()
    reba_hesaplayici = REBASkorlayici()

    bekleme_yoneticisi = OlayBeklemeYoneticisi(bekleme_suresi=2.0)
    kaydedici = VeriKaydedici()
    
    print("Sistem başlatılıyor... Geometrik Kambur Kalibrasyonu aktif. Çıkmak için 'q' tuşuna basın.")
    
    hesaplanacak_bolgeler = [
        ("Sol Kol", Nokta.SOL_OMUZ, Nokta.SOL_DIRSEK, Nokta.SOL_EL_BILEGI, "KOL"),
        ("Sag Kol", Nokta.SAG_OMUZ, Nokta.SAG_DIRSEK, Nokta.SAG_EL_BILEGI, "KOL"),
        ("Masa Boyun", Nokta.BURUN, Nokta.SOL_OMUZ, Nokta.SAG_OMUZ, "MASA_BOYUN"),
        ("Masa Kambur", Nokta.SOL_OMUZ, Nokta.BURUN, Nokta.SAG_OMUZ, "MASA_KAMBUR"),
        ("Omuz Asimetrisi", Nokta.SAG_OMUZ, Nokta.SOL_OMUZ, Nokta.SOL_OMUZ, "ASIMETRI"),
        ("Ayakta Bel", Nokta.SOL_OMUZ, Nokta.SOL_KALCA, Nokta.SOL_KALCA, "AYAKTA_BEL")
    ]
    tasima_takipcisi = NesneTasimaTakipcisi()

    gecici_cap = cv2.VideoCapture("test_video.mp4")
    fps = gecici_cap.get(cv2.CAP_PROP_FPS)
    toplam_kare = gecici_cap.get(cv2.CAP_PROP_FRAME_COUNT)
    gecici_cap.release()
    
    # Son 3 saniyedeki kareleri toplamdan çıkararak yeni bir "Bitiş Çizgisi" belirliyoruz
    hedef_bitis_karesi = toplam_kare - (fps * 3)
    islenen_kare_sayisi = 0

    while True:
        basarili, kare = kamera.kare_oku()
        islenen_kare_sayisi += 1 # Her okunan karede sayacı 1 artır
        
        # --- GÜNCELLENMİŞ BAŞA SARMA MANTIĞI ---
        # Eğer video bittiyse VEYA bizim belirlediğimiz 3 saniye sınırına çarptıysak başa dön
        if not basarili or islenen_kare_sayisi >= hedef_bitis_karesi: 
            print("Son 3 saniye kesildi, video temiz sekilde basa sariliyor...")
            kamera.serbest_birak() 
            kamera = KameraAkisi(kaynak="test_video.mp4") 
            islenen_kare_sayisi = 0 # Yeni tur için sayacı sıfırla!
            continue
        # ---------------------------------------
        
        # Koordinat seçiciden alınan min-max değerlerle dikdörtgen kesim
        kare = kare[370:1224, 171:611]

        yukseklik, genislik, _ = kare.shape
        sonuclar = tahminci.poz_bul(kare)
        kare = tahminci.cizim_yap(kare)
        
        anlik_skorlar = {
            "ust_kol": 1, "alt_kol": 1, "bilek": 1, "bilek_bukulme": 1, 
            "boyun": 1, "govde": 1, "bacak": 1 
        }

        tasima_sonucu = {"tekrar_sayisi": 0, "ortalama_sure": 0.0, "mesaj": ""}
        
        if sonuclar.pose_landmarks:
            landmarks = sonuclar.pose_landmarks.landmark
                        
            for bolge_adi, nokta1_enum, merkez_enum, nokta3_enum, analizor_turu in hesaplanacak_bolgeler:
                n1 = landmarks[nokta1_enum.value]
                merkez = landmarks[merkez_enum.value]
                n3 = landmarks[nokta3_enum.value]
                
                if guvenilir_mi(n1) and guvenilir_mi(merkez) and (guvenilir_mi(n3) or analizor_turu in ["MASA_KAMBUR", "MASA_BOYUN","AYAKTA_BEL"]):
                    p1 = (n1.x, n1.y)
                    p2 = (merkez.x, merkez.y) 
                    p3 = (n3.x, n3.y)
                    
                    if analizor_turu == "KOL":
                        alt_kol_acisi = uc_noktadan_aci_hesapla(p1, p2, p3)
                        sanal_dikey = (p1[0], p1[1] + 1.0)
                        ust_kol_acisi = uc_noktadan_aci_hesapla(sanal_dikey, p1, p2)
                        
                        if ust_kol_acisi <= 20: ust_skor = 1
                        elif ust_kol_acisi <= 45: ust_skor = 2
                        elif ust_kol_acisi <= 90: ust_skor = 3
                        else: ust_skor = 4
                        anlik_skorlar["ust_kol"] = max(anlik_skorlar["ust_kol"], ust_skor)
                        
                        if 60 <= alt_kol_acisi <= 100: alt_skor = 1
                        else: alt_skor = 2
                        anlik_skorlar["alt_kol"] = max(anlik_skorlar["alt_kol"], alt_skor)
                        
                        class SahteSonuc: risk_seviyesi = "GUVENLI" if ust_skor == 1 else "ORTA_RISK"; aci_degeri = ust_kol_acisi
                        analiz_sonucu = SahteSonuc()
                            
                    elif analizor_turu == "MASA_BOYUN":
                        sanal_dikey_yukari = (p2[0], p2[1] - 1.0)
                        kafa_acisi = uc_noktadan_aci_hesapla(p1, p2, sanal_dikey_yukari)
                        
                        if kafa_acisi <= 15: 
                            boyun_skoru = 1
                            risk_durumu = "GUVENLI"
                        elif kafa_acisi <= 30: 
                            boyun_skoru = 2
                            risk_durumu = "ORTA_RISK"
                        else: 
                            boyun_skoru = 3
                            risk_durumu = "YUKSEK_RISK"
                            
                        anlik_skorlar["boyun"] = max(anlik_skorlar["boyun"], boyun_skoru)
                        class SahteSonuc: risk_seviyesi = risk_durumu; aci_degeri = kafa_acisi
                        analiz_sonucu = SahteSonuc()

                        if boyun_skoru > 1: # Eğer 1'den büyükse (yani Orta veya Yüksek riskliyse)
                            if bekleme_yoneticisi.yayinlanabilir_mi("boyun_egimi"):
                                kaydedici.kaydet(mod="MASA_BASI", bolge="Boyun", risk_seviyesi=risk_durumu, aci_degeri=kafa_acisi, skor=boyun_skoru)

                    elif analizor_turu == "GOVDE":
                        sanal_dikey_nokta = (p2[0], p2[1] - 1.0)
                        aci = uc_noktadan_aci_hesapla(p1, p2, sanal_dikey_nokta)
                        analiz_sonucu = govde_analizcisi.analiz_et(bolge_adi, aci)

                    elif analizor_turu == "AYAKTA_BEL":
                        # Kalçadan aşağıya inen sanal bir dikey çizgi oluşturuyoruz
                        sanal_dikey_asagi = (p2[0], p2[1] - 1.0) 
                        bel_acisi = uc_noktadan_aci_hesapla(p1, p2, sanal_dikey_asagi)
                        
                        # Bel açısını doğrudan staj sorumlusunun istediği taşıma modülüne gönderiyoruz
                        tasima_sonucu = tasima_takipcisi.analiz_et(bel_acisi)
                        
                        class SahteSonuc: risk_seviyesi = "GUVENLI"; aci_degeri = bel_acisi
                        analiz_sonucu = SahteSonuc()    
                    
                    elif analizor_turu == "MASA_KAMBUR":
                        # Merkez nokta burun olduğu için açıyı burundan ölçüyoruz
                        kamburluk_acisi = uc_noktadan_aci_hesapla(p1, p2, p3)
                        if kamburluk_acisi <= 85:
                            govde_skoru = 1
                            risk_durumu = "GUVENLI"
                        elif kamburluk_acisi <= 105:
                            govde_skoru = 2
                            risk_durumu = "ORTA_RISK"
                        else:
                            govde_skoru = 3
                            risk_durumu = "YUKSEK_RISK"
                            
                        anlik_skorlar["govde"] = max(anlik_skorlar["govde"], govde_skoru)
                        tasima_sonucu = tasima_takipcisi.analiz_et(kamburluk_acisi)
                        class SahteSonuc: risk_seviyesi = risk_durumu; aci_degeri = kamburluk_acisi
                        analiz_sonucu = SahteSonuc()
                        
                    elif analizor_turu == "ASIMETRI":
                        sanal_yatay_nokta = (p2[0] + 1.0, p2[1])
                        aci = uc_noktadan_aci_hesapla(p1, p2, sanal_yatay_nokta)
                        if aci > 90: aci = 180 - aci
                        
                        if aci > 10: 
                            anlik_skorlar["govde"] = min(anlik_skorlar["govde"] + 1, 6)
                            risk_durumu = "YUKSEK_RISK"
                        else:
                            risk_durumu = "GUVENLI"
                            
                        class SahteSonuc: risk_seviyesi = risk_durumu; aci_degeri = aci
                        analiz_sonucu = SahteSonuc()
                    
                    if analiz_sonucu.risk_seviyesi == "GUVENLI": renk = (0, 255, 0)
                    elif analiz_sonucu.risk_seviyesi == "ORTA_RISK": renk = (0, 255, 255)
                    else: renk = (0, 0, 255)
                    
                    piksel_x = int(merkez.x * genislik)
                    piksel_y = int(merkez.y * yukseklik)
                    
                    if analizor_turu == "MASA_KAMBUR":
                        gosterilecek_metin = f"{int(analiz_sonucu.aci_degeri)} Derece"
                    else:
                        gosterilecek_metin = f"{int(analiz_sonucu.aci_degeri)}"
                        
                    cv2.putText(kare, gosterilecek_metin, 
                                (piksel_x + 10, piksel_y - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)

            rula_sonuc = rula_hesaplayici.hesapla(
                ust_kol=anlik_skorlar["ust_kol"], alt_kol=anlik_skorlar["alt_kol"], 
                bilek=anlik_skorlar["bilek"], bilek_bukulme=anlik_skorlar["bilek_bukulme"], 
                kas_kullanimi_a=0, guc_yuku_a=0,  
                boyun=anlik_skorlar["boyun"], govde=anlik_skorlar["govde"], bacak=anlik_skorlar["bacak"], 
                kas_kullanimi_b=0, guc_yuku_b=0
            )
            
            reba_sonuc = reba_hesaplayici.hesapla(
                govde=anlik_skorlar["govde"], boyun=anlik_skorlar["boyun"], bacak=anlik_skorlar["bacak"], yuk_skoru_a=0,
                ust_kol=anlik_skorlar["ust_kol"], alt_kol=anlik_skorlar["alt_kol"], bilek=anlik_skorlar["bilek"], yuk_skoru_b=0, 
                etkinlik_skoru=0
            )

            cv2.rectangle(kare, (10, 10), (700, 90), (0, 0, 0), -1) 
            cv2.putText(kare, f"RULA: {rula_sonuc['nihai_skor']} - {rula_sonuc['risk_etiketi']}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(kare, f"REBA: {reba_sonuc['nihai_skor']} - {reba_sonuc['risk_etiketi']}", (20, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.rectangle(kare, (10, 100), (700, 150), (0, 0, 0), -1) 
            mesaj_metni = tasima_sonucu.get("mesaj", "")
            istatistik_metni = f"Toplam Is: {tasima_sonucu['tekrar_sayisi']} | Ortalama Sure: {tasima_sonucu['ortalama_sure']:.1f}s"
            
            cv2.putText(kare, istatistik_metni, (20, 125), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            if mesaj_metni:
                print(f"[BILGI]: {mesaj_metni}")
        cv2.imshow("Ergonomi Asistani - Masa Basi Testi", kare)
        
        if cv2.waitKey(30) & 0xFF == ord('q'):
            break
            
    kamera.serbest_birak()

if __name__ == "__main__":
    ana_akim()