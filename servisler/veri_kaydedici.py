import csv
import os
import cv2
import sqlite3
from datetime import datetime

class VeriKaydedici:
    def __init__(self, dosya_adi="ergonomi_raporu.csv", kanit_klasoru="kanitlar", db_adi="isg_veritabani.db"):
        self.dosya_adi = dosya_adi
        self.kanit_klasoru = kanit_klasoru
        self.db_adi = db_adi
        
        # 1. Kanıt Klasörünü Oluştur
        if not os.path.exists(self.kanit_klasoru):
            os.makedirs(self.kanit_klasoru)
        
        # 2. CSV Başlıklarını Kur
        dosya_yok = not os.path.exists(self.dosya_adi)
        if dosya_yok:
            with open(self.dosya_adi, mode='w', newline='', encoding='utf-8') as dosya:
                yazici = csv.writer(dosya)
                yazici.writerow(["Tarih", "Saat", "Mod", "Vucut_Bolgesi", "Risk_Seviyesi", "Aci_Degeri", "RULA_Skoru", "Kanit_Gorseli"])

        # 3. SQLite Veritabanını ve Tabloyu Kur
        self.db_kurulum()

    def db_kurulum(self):
        """Veritabanı yoksa oluşturur ve içine isg_kayitlari tablosunu ekler."""
        baglanti = sqlite3.connect(self.db_adi)
        imlec = baglanti.cursor()
        
        # SQL Tablo Şeması
        imlec.execute('''
            CREATE TABLE IF NOT EXISTS isg_kayitlari (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tarih TEXT,
                saat TEXT,
                mod TEXT,
                vucut_bolgesi TEXT,
                risk_seviyesi TEXT,
                aci_degeri REAL,
                rula_skoru INTEGER,
                kanit_gorseli TEXT
            )
        ''')
        baglanti.commit()
        baglanti.close()

    def kaydet(self, mod, bolge, risk_seviyesi, aci_degeri, skor, kare=None):
        simdi = datetime.now()
        tarih = simdi.strftime("%Y-%m-%d")
        saat_dosya = simdi.strftime("%H-%M-%S") 
        saat_csv = simdi.strftime("%H:%M:%S")
        
        foto_ismi = "yok"
        
        # Fotoğrafı Diske Yaz
        if kare is not None:
            foto_ismi = f"ihlal_{tarih}_{saat_dosya}.jpg"
            foto_yolu = os.path.join(self.kanit_klasoru, foto_ismi)
            cv2.imwrite(foto_yolu, kare) 
            
        # 1. Veriyi CSV Dosyasına Ekle
        with open(self.dosya_adi, mode='a', newline='', encoding='utf-8') as dosya:
            yazici = csv.writer(dosya)
            yazici.writerow([tarih, saat_csv, mod, bolge, risk_seviyesi, round(aci_degeri, 2), skor, foto_ismi])
            
        # 2. Veriyi SQLite Veritabanına Ekle 
        baglanti = sqlite3.connect(self.db_adi)
        imlec = baglanti.cursor()
        imlec.execute('''
            INSERT INTO isg_kayitlari 
            (tarih, saat, mod, vucut_bolgesi, risk_seviyesi, aci_degeri, rula_skoru, kanit_gorseli)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (tarih, saat_csv, mod, bolge, risk_seviyesi, round(aci_degeri, 2), skor, foto_ismi))
        baglanti.commit()
        baglanti.close()
        
        print(f" LOG KAYDEDILDI (CSV + SQLite): {saat_csv} | {bolge}")