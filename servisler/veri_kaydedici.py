import csv
import os
import cv2
from datetime import datetime

class VeriKaydedici:
    def __init__(self, dosya_adi="ergonomi_raporu.csv", kanit_klasoru="kanitlar"):
        self.dosya_adi = dosya_adi
        self.kanit_klasoru = kanit_klasoru
        
        # 'kanitlar' klasörünü oluştur
        if not os.path.exists(self.kanit_klasoru):
            os.makedirs(self.kanit_klasoru)
        
        # CSV Başlıkları
        dosya_yok = not os.path.exists(self.dosya_adi)
        if dosya_yok:
            with open(self.dosya_adi, mode='w', newline='', encoding='utf-8') as dosya:
                yazici = csv.writer(dosya)
                yazici.writerow(["Tarih", "Saat", "Mod", "Vucut_Bolgesi", "Risk_Seviyesi", "Aci_Degeri", "RULA_Skoru", "Kanit_Gorseli"])

    def kaydet(self, mod, bolge, risk_seviyesi, aci_degeri, skor, kare=None):
        simdi = datetime.now()
        tarih = simdi.strftime("%Y-%m-%d")
        saat_dosya = simdi.strftime("%H-%M-%S") 
        saat_csv = simdi.strftime("%H:%M:%S")
        
        foto_ismi = "yok"
        
        # Eğer video karesi geldiyse onu kaydet
        if kare is not None:
            foto_ismi = f"ihlal_{tarih}_{saat_dosya}.jpg"
            # Kanıt klasörünün içine dosya yolunu birleştir
            foto_yolu = os.path.join(self.kanit_klasoru, foto_ismi)
            
            # Görüntüyü diske yaz
            cv2.imwrite(foto_yolu, kare) 
            
        with open(self.dosya_adi, mode='a', newline='', encoding='utf-8') as dosya:
            yazici = csv.writer(dosya)
            yazici.writerow([tarih, saat_csv, mod, bolge, risk_seviyesi, round(aci_degeri, 2), skor, foto_ismi])
            
        print(f" LOG VE KANIT KAYDEDILDI: {saat_csv} | {bolge}")