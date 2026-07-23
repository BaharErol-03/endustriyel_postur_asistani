import cv2
from cekirdek.kamera_akisi import KameraAkisi
from cekirdek.poz_tahminci import PozTahminci
from cekirdek.nokta_semasi import Nokta, guvenilir_mi

def ana_akim():
    kamera = KameraAkisi(kaynak=0) 
    tahminci = PozTahminci() 
    
    print("Kamera başlatılıyor... Çıkmak için 'q' tuşuna basın.")
    
    while True:
        basarili, kare = kamera.kare_oku()
        
        if not basarili:
            print("Kameradan görüntü alınamadı!")
            break
            
        sonuclar = tahminci.poz_bul(kare)
        kare = tahminci.cizim_yap(kare)
        
        # Eğer iskelet tespit edildiyse belirlediğimiz noktayı okuyalım
        if sonuclar.pose_landmarks:
            # Enum kullanarak 11 numaralı sol omuzu çekiyoruz
            sol_omuz = sonuclar.pose_landmarks.landmark[Nokta.SOL_OMUZ.value]
            
            # Görünürlük testi yapıyoruz
            if guvenilir_mi(sol_omuz):
                print(f"Sol Omuz - X: {sol_omuz.x:.2f}, Y: {sol_omuz.y:.2f}, Görünürlük: {sol_omuz.visibility:.2f}")
            else:
                print("Sol Omuz net görünmüyor!")
                
        cv2.imshow("Ergonomi Asistani - Poz Tespiti", kare)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
    kamera.serbest_birak()

if __name__ == "__main__":
    ana_akim()