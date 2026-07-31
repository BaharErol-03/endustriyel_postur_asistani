import csv
import os
from datetime import datetime

class VeriKaydedici:
    def __init__(self, dosya_adi="ergonomi_raporu.csv"):
        self.dosya_adi = dosya_adi
        
        # Program ilk çalıştığında klasörde böyle bir dosya var mı diye bakar
        dosya_yok = not os.path.exists(self.dosya_adi)
        
        # Eğer dosya yoksa, önce dosyayı yaratır ve en üste başlıkları yazar (mode='w' -> write)
        if dosya_yok:
            with open(self.dosya_adi, mode='w', newline='', encoding='utf-8') as dosya:
                yazici = csv.writer(dosya)
                yazici.writerow(["Tarih", "Saat", "Mod", "Vucut_Bolgesi", "Risk_Seviyesi", "Aci_Degeri", "RULA_Skoru"])

    def kaydet(self, mod, bolge, risk_seviyesi, aci_degeri, skor):
        # Olayın yaşandığı anlık zamanı yakala
        simdi = datetime.now()
        tarih = simdi.strftime("%Y-%m-%d")
        saat = simdi.strftime("%H:%M:%S")
        
        # Veriyi eski kayıtları silmeden, dosyanın en altına ekle (mode='a' -> append/ekle)
        with open(self.dosya_adi, mode='a', newline='', encoding='utf-8') as dosya:
            yazici = csv.writer(dosya)
            
            # Açı değeri çok uzun küsuratlı olmasın diye virgülden sonra 2 basamak bırakıyoruz
            aci_yuvarlanmis = round(aci_degeri, 2)
            
            # Yeni satırı oluştur ve CSV'ye yaz
            yazici.writerow([tarih, saat, mod, bolge, risk_seviyesi, aci_yuvarlanmis, skor])
            
        print(f" LOG KAYDEDILDI: {saat} | {bolge} | Risk: {risk_seviyesi}")