import cv2
from cekirdek.kamera_akisi import KameraAkisi
from cekirdek.poz_tahminci import PozTahminci
from cekirdek.nokta_semasi import Nokta, guvenilir_mi
from matematik_motoru.aci_hesaplayici import uc_noktadan_aci_hesapla

def ana_akim():
    kamera = KameraAkisi(kaynak=0) 
    tahminci = PozTahminci() 
    
    print("Kamera ve Matematik Motoru başlatılıyor... Çıkmak için 'q' tuşuna basın.")
    
    # HESAPLANACAK AÇILAR LİSTESİ
    # Formül: (Başlangıç Noktası, Merkez Nokta, Bitiş Noktası)
    hesaplanacak_acilar = [
        (Nokta.SOL_OMUZ, Nokta.SOL_DIRSEK, Nokta.SOL_EL_BILEGI), # Sol Kol
        (Nokta.SAG_OMUZ, Nokta.SAG_DIRSEK, Nokta.SAG_EL_BILEGI), # Sağ Kol
        (Nokta.SOL_KALCA, Nokta.SOL_DIZ, Nokta.SOL_AYAK_BILEGI), # Sol Bacak
        (Nokta.SAG_KALCA, Nokta.SAG_DIZ, Nokta.SAG_AYAK_BILEGI)  # Sağ Bacak
    ]
    
    while True:
        basarili, kare = kamera.kare_oku()
        
        if not basarili:
            print("Kameradan görüntü alınamadı!")
            break
            
        yukseklik, genislik, _ = kare.shape
        sonuclar = tahminci.poz_bul(kare)
        kare = tahminci.cizim_yap(kare)
        
        if sonuclar.pose_landmarks:
            landmarks = sonuclar.pose_landmarks.landmark
            
            # Listemizdeki her bir eklem grubu için sırayla dönüyoruz
            for nokta1_enum, merkez_enum, nokta3_enum in hesaplanacak_acilar:
                
                # O anki döngüdeki noktaları alıyoruz
                n1 = landmarks[nokta1_enum.value]
                merkez = landmarks[merkez_enum.value]
                n3 = landmarks[nokta3_enum.value]
                
                # Üç noktanın da kamerada net göründüğünden emin oluyoruz
                if guvenilir_mi(n1) and guvenilir_mi(merkez) and guvenilir_mi(n3):
                    
                    # Matematik motoruna gönderip açıyı hesaplatıyoruz
                    p1 = (n1.x, n1.y)
                    p2 = (merkez.x, merkez.y) 
                    p3 = (n3.x, n3.y)
                    
                    aci = uc_noktadan_aci_hesapla(p1, p2, p3)
                    
                    # Merkez noktanın (örn: dirsek veya diz) piksel koordinatını buluyoruz
                    piksel_x = int(merkez.x * genislik)
                    piksel_y = int(merkez.y * yukseklik)
                    
                    # Açıyı tam o merkezin üzerine basıyoruz
                    cv2.putText(kare, str(int(aci)), (piksel_x + 10, piksel_y - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                            
        cv2.imshow("Ergonomi Asistani - Tum Eklemler", kare)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
    kamera.serbest_birak()

if __name__ == "__main__":
    ana_akim()