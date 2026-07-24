import cv2
from cekirdek.kamera_akisi import KameraAkisi
from cekirdek.poz_tahminci import PozTahminci
from cekirdek.nokta_semasi import Nokta, guvenilir_mi
from matematik_motoru.aci_hesaplayici import uc_noktadan_aci_hesapla
from analizciler.fabrika.kol_yuku_analizcisi import KolYukuAnalizcisi
from analizciler.fabrika.govde_analizcisi import GovdeAnalizcisi
from analizciler.fabrika.omuz_asimetri_analizcisi import OmuzAsimetriAnalizcisi 
from analizciler.fabrika.tekrarli_hareket_takipcisi import TekrarliHareketTakipcisi # YENİ

def ana_akim():
    kamera = KameraAkisi(kaynak=0) 
    tahminci = PozTahminci() 
    
    # Analizör nesnelerini başlatıyoruz
    kol_analizcisi = KolYukuAnalizcisi()
    govde_analizcisi = GovdeAnalizcisi()
    asimetri_analizcisi = OmuzAsimetriAnalizcisi()
    tekrarli_takipci = TekrarliHareketTakipcisi(esik_acisi=90.0) 

    print("Sistem başlatılıyor... Çıkmak için 'q' tuşuna basın.")
    
    # Listemizi (Bölge Adı, N1, Merkez, N3, Analizör_Türü) şeklinde genişlettik
    hesaplanacak_bolgeler = [
        ("Sol Kol", Nokta.SOL_OMUZ, Nokta.SOL_DIRSEK, Nokta.SOL_EL_BILEGI, "KOL"),
        ("Sag Kol", Nokta.SAG_OMUZ, Nokta.SAG_DIRSEK, Nokta.SAG_EL_BILEGI, "KOL"),
        ("Sol Govde", Nokta.SOL_OMUZ, Nokta.SOL_KALCA, Nokta.SOL_DIZ, "GOVDE"),
        ("Sag Govde", Nokta.SAG_OMUZ, Nokta.SAG_KALCA, Nokta.SAG_DIZ, "GOVDE"),
        ("Omuz Asimetrisi", Nokta.SAG_OMUZ, Nokta.SOL_OMUZ, Nokta.SOL_OMUZ, "ASIMETRI")
    ]
    
    while True:
        basarili, kare = kamera.kare_oku()
        if not basarili: break
            
        yukseklik, genislik, _ = kare.shape
        sonuclar = tahminci.poz_bul(kare)
        kare = tahminci.cizim_yap(kare)
        
        if sonuclar.pose_landmarks:
            landmarks = sonuclar.pose_landmarks.landmark
            
            for bolge_adi, nokta1_enum, merkez_enum, nokta3_enum, analizor_turu in hesaplanacak_bolgeler:
                n1 = landmarks[nokta1_enum.value]
                merkez = landmarks[merkez_enum.value]
                n3 = landmarks[nokta3_enum.value]
                
                if guvenilir_mi(n1) and guvenilir_mi(merkez) and guvenilir_mi(n3):
                    p1 = (n1.x, n1.y)
                    p2 = (merkez.x, merkez.y) 
                    p3 = (n3.x, n3.y)
                    
                    # Türüne göre özel açı hesabı ve analiz yapıyoruz
                    if analizor_turu == "KOL":
                        # 1. Anlık açı hesaplaması
                        aci = uc_noktadan_aci_hesapla(p1, p2, p3)
                        analiz_sonucu = kol_analizcisi.analiz_et(bolge_adi, aci)
                        
                        # 2. Tekrar sayacı (Hafızalı modül)
                        tekrar_sonucu = tekrarli_takipci.analiz_et(bolge_adi, aci)
                        
                        # Ekrana basılacak metni birleştiriyoruz (Örn: "85 Acı | Rep: 3")
                        gosterilecek_metin = f"{int(aci)} Aci | Rep: {int(tekrar_sonucu.aci_degeri)}"
                        
                    elif analizor_turu == "GOVDE":
                        # Gövde için p2'nin (kalçanın) tam üzerinde sanal bir nokta oluşturuyoruz
                        # Y ekseninde -1.0 demek, kalçadan tam yukarıya doğru bir çizgi çekmek demektir
                        sanal_dikey_nokta = (p2[0], p2[1] - 1.0)
                        
                        # Omuz (p1), Kalça (p2) ve Sanal Dikey Çizgi arasındaki açıyı ölçüyoruz
                        aci = uc_noktadan_aci_hesapla(p1, p2, sanal_dikey_nokta)
                        analiz_sonucu = govde_analizcisi.analiz_et(bolge_adi, aci)

                    elif analizor_turu == "ASIMETRI":
                        # p2 (Sol omuz) merkez kabul edilir. X ekseninde +1.0 ekleyerek tam sağa sanal bir yatay çizgi çekeriz
                        sanal_yatay_nokta = (p2[0] + 1.0, p2[1])
                        
                        # Sağ Omuz (p1), Sol Omuz (p2) ve Sanal Yatay Nokta arasındaki açıyı buluruz
                        aci = uc_noktadan_aci_hesapla(p1, p2, sanal_yatay_nokta)
                        
                        # Açı 180'e tamamlayabilir, bizim için 0-90 arası eğim önemlidir
                        if aci > 90: 
                            aci = 180 - aci
                            
                        analiz_sonucu = asimetri_analizcisi.analiz_et(bolge_adi, aci)
                    
                    if analiz_sonucu.risk_seviyesi == "GUVENLI":
                        renk = (0, 255, 0)
                    elif analiz_sonucu.risk_seviyesi == "ORTA_RISK":
                        renk = (0, 255, 255)
                    else:
                        renk = (0, 0, 255)
                    
                    piksel_x = int(merkez.x * genislik)
                    piksel_y = int(merkez.y * yukseklik)
                    
                    # Kol dışındaki bölgeler için standart metni oluştur
                    if analizor_turu != "KOL":
                        gosterilecek_metin = f"{int(analiz_sonucu.aci_degeri)} - {analiz_sonucu.risk_seviyesi}"
                    
                    cv2.putText(kare, gosterilecek_metin, 
                                (piksel_x + 10, piksel_y - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
                            
        cv2.imshow("Ergonomi Asistani - Fabrika Analizleri", kare)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
            
    kamera.serbest_birak()

if __name__ == "__main__":
    ana_akim()