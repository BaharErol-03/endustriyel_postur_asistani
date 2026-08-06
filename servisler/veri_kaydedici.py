import os
import cv2
import csv
from datetime import datetime

class VeriKaydedici:
    def __init__(self, ana_klasor="kanitlar", csv_dosya="isg_rapor.csv"):
        self.ana_klasor = ana_klasor
        self.csv_dosya = csv_dosya
        
        # Senin istediğin iç içe klasör hiyerarşisi
        self.fabrika_klasor = os.path.join(self.ana_klasor, "fabrika")
        self.ofis_klasor = os.path.join(self.ana_klasor, "ofis")
        
        # Klasörler yoksa otomatik oluşturur
        os.makedirs(self.fabrika_klasor, exist_ok=True)
        os.makedirs(self.ofis_klasor, exist_ok=True)
        
        # CSV dosyası yoksa başlıklarla oluşturur
        if not os.path.exists(self.csv_dosya):
            with open(self.csv_dosya, mode='w', newline='', encoding='utf-8') as dosya:
                yazici = csv.writer(dosya)
                yazici.writerow(["Tarih_Saat", "Mod", "Tehlike_Turu", "Aci_Degeri", "Risk_Skoru", "Kanit_Dosyasi"])

    def kaydet(self, mod, bolge, risk_seviyesi, aci_degeri, skor, kare):
        zaman = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dosya_zaman = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Gelen moda göre doğru alt klasörü seçiyoruz
        if mod.upper() in ["OPERATOR", "FABRIKA"]:
            hedef_klasor = self.fabrika_klasor
            kayit_modu = "Fabrika"
        else:
            hedef_klasor = self.ofis_klasor
            kayit_modu = "Ofis"
            
        dosya_adi = f"ihlal_{bolge}_{dosya_zaman}.jpg"
        tam_yol = os.path.join(hedef_klasor, dosya_adi)
        
        # Fotoğrafı ilgili klasöre kaydet
        cv2.imwrite(tam_yol, kare)
        
        with open(self.csv_dosya, mode='a', newline='', encoding='utf-8') as dosya:
            yazici = csv.writer(dosya)
            tehlike_aciklamasi = f"{bolge} ({risk_seviyesi})"
            yazici.writerow([zaman, kayit_modu, tehlike_aciklamasi, f"{float(aci_degeri):.1f}", skor, tam_yol])