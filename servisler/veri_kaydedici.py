import csv
import os
from datetime import datetime
from servisler.veritabani import Veritabani

class VeriKaydedici:
    def __init__(self, csv_yolu="ergonomi_olaylari.csv"):
        self.csv_yolu = csv_yolu
        self.veritabani = Veritabani()
        self.csv_basliklari_yaz()

    def csv_basliklari_yaz(self):
        # Eğer CSV dosyası yoksa ilk satıra başlıkları ekle
        dosya_var_mi = os.path.exists(self.csv_yolu)
        with open(self.csv_yolu, mode='a', newline='', encoding='utf-8') as dosya:
            yazici = csv.writer(dosya)
            if not dosya_var_mi:
                yazici.writerow(["zaman_damgasi", "mod", "bolge", "risk_seviyesi", "aci_degeri", "skor"])

    def kaydet(self, mod, bolge, risk_seviyesi, aci_degeri, skor):
        # Yıl-Ay-Gün Saat:Dakika:Saniye formatında zaman damgası üret
        zaman_damgasi = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 1. Adım: Veritabanına (SQLite) Yaz
        self.veritabani.olay_ekle(zaman_damgasi, mod, bolge, risk_seviyesi, aci_degeri, skor)
        
        # 2. Adım: Taşınabilir CSV Dosyasına Yaz
        with open(self.csv_yolu, mode='a', newline='', encoding='utf-8') as dosya:
            yazici = csv.writer(dosya)
            yazici.writerow([zaman_damgasi, mod, bolge, risk_seviyesi, aci_degeri, skor])
        
        print(f"[KALICI KAYIT] {zaman_damgasi} | {bolge} -> {risk_seviyesi} (Skor: {skor})")