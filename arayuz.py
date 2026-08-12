import customtkinter as ctk
import cv2
import os
import csv
import time
import random
import re
import math
import numpy as np
from PIL import Image
from orkestrasyon.ofis_modu_hatti import OfisModuHatti
from orkestrasyon.fabrika_modu_hatti import FabrikaModuHatti
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from orkestrasyon.sesli_uyari import SesliUyari
from ultralytics import YOLO

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ISGArayuz(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("İSG Postür ve Ergonomi Asistanı")
        self.geometry("1000x650")
        
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.cap = None
        self.aktif_mod = None 
        
        self.ofis_motoru = OfisModuHatti() 
        self.fabrika_motoru = FabrikaModuHatti()
        self.ses_motoru = SesliUyari() 

        self.baslangic_zamani = None
        self.toplam_ihlal_sayisi = 0
        self.aktif_uyari = None

        self.forklift_takipci = None
        self.matris = None
        self.onceki_kx = None
        self.onceki_ky = None
        self.hiz_gecmisi = []
        self.piksel_metre_orani = 0.0056
        
        self.sol_menu_olustur()
        self.ana_ekran_olustur()

        self.log_yaz(">>> YOLOv8 Yapay Zeka Modeli Yükleniyor, lütfen bekleyin...")
        self.yolo_model = YOLO("yolov8s.pt")

        self.secim_baslangic = None
        self.ilk_kare_orjinal = None
        
        # Kamera ekranında fare hareketlerini dinlemek için:
        self.kamera_label.bind("<ButtonPress-1>", self.fare_basildi)
        self.kamera_label.bind("<B1-Motion>", self.fare_suruklendi)
        self.kamera_label.bind("<ButtonRelease-1>", self.fare_birakildi)

    def sol_menu_olustur(self):
        # 1. MENÜ ARKA PLANI: Ana ekrandan bir tık daha koyu yaparak derinlik kattık
        self.sol_frame = ctk.CTkFrame(self, width=250, corner_radius=0, fg_color="#212121")
        self.sol_frame.grid(row=0, column=0, sticky="nsew")
        self.sol_frame.grid_rowconfigure(9, weight=1) 

        # 2. ANA BAŞLIK: Daha sade, temiz ve modern bir font
        self.baslik_label = ctk.CTkLabel(self.sol_frame, text="İSG ASİSTANI\nKONTROL PANELİ", 
                                         font=ctk.CTkFont(size=18, weight="bold"), text_color="#E0E0E0")
        self.baslik_label.grid(row=0, column=0, padx=20, pady=(30, 30))

        # 3. KATEGORİ BAŞLIKLARI: Ana ekrandaki gibi soluk gri, küçük ve sola dayalı (sticky="w")
        self.lbl_fabrika_baslik = ctk.CTkLabel(self.sol_frame, text="FABRİKA SENARYOLARI", 
                                               font=ctk.CTkFont(size=11, weight="bold"), text_color="#888888")
        self.lbl_fabrika_baslik.grid(row=1, column=0, padx=20, pady=(10, 5), sticky="w")

        # *** TASARIM KISAYOLU ***
        # Bütün butonlara tek tek aynı renkleri yazmamak için bir ayar paketi oluşturduk.
        # anchor="w" metni butonun ortasına değil, profesyonel panellerdeki gibi sola yaslar.
        buton_ayarlari = {
            "height": 38, 
            "width": 210, 
            "fg_color": "#2B2B2B",      # Butonun normal rengi
            "hover_color": "#3A3A3A",   # Fareyle üzerine gelinceki rengi
            "text_color": "#CCCCCC",    # Yazı rengi
            "corner_radius": 8,         # Hafif yuvarlatılmış köşeler
            "anchor": "w"               # Yazıyı sola hizala
        }

        # 4. FABRİKA BUTONLARI (Ayar paketini **buton_ayarlari ile içine aktarıyoruz)
        self.btn_lojistik = ctk.CTkButton(self.sol_frame, text="  📦  Lojistik / Taşıma", 
                                          command=lambda: self.fabrika_modunu_baslat("TASIMA", "test_video.mp4"),
                                          **buton_ayarlari)
        self.btn_lojistik.grid(row=2, column=0, padx=20, pady=5)

        self.btn_santiye = ctk.CTkButton(self.sol_frame, text="  🏗️  Yüksekte Çalışma", 
                                         command=lambda: self.fabrika_modunu_baslat("YUKSEKTE_CALISMA", "test_video3.mp4"),
                                         **buton_ayarlari)
        self.btn_santiye.grid(row=3, column=0, padx=20, pady=5)

        self.btn_forklift = ctk.CTkButton(self.sol_frame, text="  🚜  Forklift Hızı", 
                                          command=self.forklift_modunu_baslat,
                                          **buton_ayarlari)
        self.btn_forklift.grid(row=4, column=0, padx=20, pady=5)

        # 5. OFİS KATEGORİSİ VE BUTONU
        self.lbl_ofis_baslik = ctk.CTkLabel(self.sol_frame, text="OFİS SENARYOLARI", 
                                            font=ctk.CTkFont(size=11, weight="bold"), text_color="#888888")
        self.lbl_ofis_baslik.grid(row=5, column=0, padx=20, pady=(25, 5), sticky="w")

        self.btn_ofis = ctk.CTkButton(self.sol_frame, text="  💻  Masabaşı Ergonomi", 
                                      command=self.ofis_modunu_baslat,
                                      **buton_ayarlari)
        self.btn_ofis.grid(row=6, column=0, padx=20, pady=5)

        # 6. AKSİYON BUTONLARI (DURDUR VE RAPOR)
        # Bunlar ana işlemler olduğu için renklerini canlı tuttuk, boyutlarını ve köşe yuvarlaklıklarını artırdık.
        self.btn_durdur = ctk.CTkButton(self.sol_frame, text="⏹️ SİSTEMİ DURDUR", 
                                        height=45, width=210, corner_radius=12,
                                        fg_color="#E74C3C", hover_color="#C0392B", text_color="#FFFFFF",
                                        font=ctk.CTkFont(weight="bold"),
                                        command=self.sistemi_durdur)
        self.btn_durdur.grid(row=7, column=0, padx=20, pady=(30, 10))

        # Spotify tarzı modern bir dokunuş: Yeşil zemin üzerine siyah yazı her zaman daha profesyonel durur.
        self.btn_rapor = ctk.CTkButton(self.sol_frame, text="📊 KAYITLAR VE RAPORLAR", 
                                       height=45, width=210, corner_radius=12,
                                       fg_color="#2ECC71", hover_color="#27AE60", text_color="#1E1E1E",
                                       font=ctk.CTkFont(weight="bold"),
                                       command=self.rapor_penceresi_ac)
        self.btn_rapor.grid(row=8, column=0, padx=20, pady=10)

    def ana_ekran_olustur(self):
        self.ana_frame = ctk.CTkFrame(self, corner_radius=10)
        self.ana_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        self.ana_frame.grid_rowconfigure(0, weight=0) 
        self.ana_frame.grid_rowconfigure(1, weight=3) # Kamera ve Grafiğin olduğu üst kısım
        self.ana_frame.grid_rowconfigure(2, weight=0) # 2x2 Kartların geleceği alt kısım
        self.ana_frame.grid_rowconfigure(3, weight=1) # Log Kutusu
        self.ana_frame.grid_columnconfigure(0, weight=2) # Sol (Kamera) daha geniş
        self.ana_frame.grid_columnconfigure(1, weight=1) # Sağ (Grafik ve Kartlar) daha dar

        # 1. BÖLÜM: ÜST KPI KARTLARI
        self.kpi_frame = ctk.CTkFrame(self.ana_frame, fg_color="transparent")
        self.kpi_frame.grid(row=0, column=0, columnspan=2, padx=10, pady=(10, 0), sticky="ew")
        self.kpi_frame.grid_columnconfigure((0, 1, 2), weight=1) 

        # KART 1: SÜRE 
        self.kart_sure = ctk.CTkFrame(self.kpi_frame, corner_radius=12, fg_color="#2B2B2B")
        self.kart_sure.grid(row=0, column=0, padx=8, pady=5, sticky="ew")
        self.lbl_sure_baslik = ctk.CTkLabel(self.kart_sure, text="AKTİF İZLEME SÜRESİ", font=ctk.CTkFont(size=11, weight="bold"), text_color="#888888")
        self.lbl_sure_baslik.pack(pady=(12, 0))
        self.lbl_sure_deger = ctk.CTkLabel(self.kart_sure, text="00:00:00", font=ctk.CTkFont(size=28, weight="bold"), text_color="#3498DB")
        self.lbl_sure_deger.pack(pady=(2, 12))

        # KART 2: İHLAL 
        self.kart_ihlal = ctk.CTkFrame(self.kpi_frame, corner_radius=12, fg_color="#2B2B2B")
        self.kart_ihlal.grid(row=0, column=1, padx=8, pady=5, sticky="ew")
        self.lbl_ihlal_baslik = ctk.CTkLabel(self.kart_ihlal, text="TOPLAM İHLAL", font=ctk.CTkFont(size=11, weight="bold"), text_color="#888888")
        self.lbl_ihlal_baslik.pack(pady=(12, 0))
        self.lbl_ihlal_deger = ctk.CTkLabel(self.kart_ihlal, text="0", font=ctk.CTkFont(size=28, weight="bold"), text_color="#E74C3C")
        self.lbl_ihlal_deger.pack(pady=(2, 12))

        # KART 3: DURUM 
        self.kart_durum = ctk.CTkFrame(self.kpi_frame, corner_radius=12, fg_color="#2B2B2B")
        self.kart_durum.grid(row=0, column=2, padx=8, pady=5, sticky="ew")
        self.lbl_durum_baslik = ctk.CTkLabel(self.kart_durum, text="SİSTEM DURUMU", font=ctk.CTkFont(size=11, weight="bold"), text_color="#888888")
        self.lbl_durum_baslik.pack(pady=(12, 0))
        self.lbl_durum_deger = ctk.CTkLabel(self.kart_durum, text="BEKLEMEDE", font=ctk.CTkFont(size=28, weight="bold"), text_color="#2ECC71")
        self.lbl_durum_deger.pack(pady=(2, 12))

        # 2. BÖLÜM: KAMERA
        # Arka planı koyulaştırdık, yazıyı soluklaştırdık
        self.kamera_label = ctk.CTkLabel(self.ana_frame, text="Kamera Akışı Bekleniyor...", 
                                         font=ctk.CTkFont(size=18, weight="bold"), 
                                         fg_color="#1E1E1E", text_color="#555555", corner_radius=12)
        self.kamera_label.grid(row=1, column=0, rowspan=2, padx=10, pady=10, sticky="nsew")

        # 3. BÖLÜM: GRAFİK
        # Grafiği koyu temaya tam uyumlu hale getirdik
        self.grafik_frame = ctk.CTkFrame(self.ana_frame, corner_radius=12, fg_color="#1E1E1E")
        self.grafik_frame.grid(row=1, column=1, padx=10, pady=(10, 5), sticky="nsew")

        self.figur = Figure(figsize=(4, 3), dpi=100)
        self.figur.patch.set_facecolor('#1E1E1E') 
        self.figur.subplots_adjust(left=0.15, right=0.95, top=0.85, bottom=0.15)
        
        self.eksen = self.figur.add_subplot(111)
        self.eksen.set_facecolor('#1E1E1E')
        self.eksen.tick_params(colors='#888888', labelsize=9)
        self.eksen.spines['bottom'].set_color('#333333')
        self.eksen.spines['left'].set_color('#333333')
        self.eksen.spines['top'].set_visible(False)
        self.eksen.spines['right'].set_visible(False)
        self.eksen.grid(True, color='#2A2A2A', linestyle='--', linewidth=0.5)

        self.eksen.set_title("CANLI POSTÜR AÇISI", color='#BBBBBB', pad=10, fontdict={'weight':'bold', 'size':11})
        self.eksen.set_ylim(0, 90)

        self.veri_uzunlugu = 60
        self.zaman_verisi = list(range(self.veri_uzunlugu))
        self.risk_verisi = [10] * self.veri_uzunlugu 
        
        self.esik_cizgisi = self.eksen.axhline(y=45, color='#E74C3C', linestyle='--', linewidth=1.5, alpha=0.8, label="Tehlike Eşiği")
        self.eksen.legend(loc="upper left", facecolor='#1E1E1E', edgecolor='#333333', labelcolor='#BBBBBB', fontsize=8)

        self.cizgi, = self.eksen.plot(self.zaman_verisi, self.risk_verisi, color='#3498DB', linewidth=2.5)

        self.canvas = FigureCanvasTkAgg(self.figur, master=self.grafik_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        # 4. BÖLÜM: 2x2 ALT DETAY KARTLARI
        self.anlik_veri_frame = ctk.CTkFrame(self.ana_frame, fg_color="transparent")
        self.anlik_veri_frame.grid(row=2, column=1, padx=10, pady=(5, 10), sticky="ew")
        
        self.anlik_veri_frame.grid_columnconfigure((0, 1), weight=1) 
        self.anlik_veri_frame.grid_rowconfigure((0, 1), weight=1) 

        # Kartlar daha ferah dursun diye yüksekliği biraz artırdık
        kart_yukseklik = 75 

        # 1. KART: REBA/RULA
        self.kart_skor = ctk.CTkFrame(self.anlik_veri_frame, corner_radius=12, fg_color="#2B2B2B", height=kart_yukseklik) 
        self.kart_skor.grid(row=0, column=0, padx=(0, 5), pady=(0, 5), sticky="ew")
        self.kart_skor.pack_propagate(False) 
        self.lbl_skor_baslik = ctk.CTkLabel(self.kart_skor, text="REBA / RULA SKORU", font=ctk.CTkFont(size=10, weight="bold"), text_color="#888888")
        self.lbl_skor_baslik.pack(pady=(10, 0))
        self.lbl_skor_deger = ctk.CTkLabel(self.kart_skor, text="- / -", font=ctk.CTkFont(size=18, weight="bold"), text_color="#F39C12")
        self.lbl_skor_deger.pack(pady=(0, 5))

        # 2. KART: Taşıma
        self.kart_tasima = ctk.CTkFrame(self.anlik_veri_frame, corner_radius=12, fg_color="#2B2B2B", height=kart_yukseklik) 
        self.kart_tasima.grid(row=0, column=1, padx=(5, 0), pady=(0, 5), sticky="ew")
        self.kart_tasima.pack_propagate(False)
        self.lbl_tasima_baslik = ctk.CTkLabel(self.kart_tasima, text="TAŞIMA / TESPİT", font=ctk.CTkFont(size=10, weight="bold"), text_color="#888888")
        self.lbl_tasima_baslik.pack(pady=(10, 0))
        self.lbl_tasima_deger = ctk.CTkLabel(self.kart_tasima, text="0s | %0", font=ctk.CTkFont(size=18, weight="bold"), text_color="#3498DB")
        self.lbl_tasima_deger.pack(pady=(0, 5))

        # 3. KART: Açı/Mesafe
        self.kart_detay = ctk.CTkFrame(self.anlik_veri_frame, corner_radius=12, fg_color="#2B2B2B", height=kart_yukseklik) 
        self.kart_detay.grid(row=1, column=0, padx=(0, 5), pady=(5, 0), sticky="ew")
        self.kart_detay.pack_propagate(False)
        self.lbl_detay_baslik = ctk.CTkLabel(self.kart_detay, text="AÇI / MESAFE", font=ctk.CTkFont(size=10, weight="bold"), text_color="#888888")
        self.lbl_detay_baslik.pack(pady=(10, 0))
        self.lbl_detay_deger = ctk.CTkLabel(self.kart_detay, text="- / -", font=ctk.CTkFont(size=18, weight="bold"), text_color="#9B59B6") 
        self.lbl_detay_deger.pack(pady=(0, 5))

        # 4. KART: Uyarı
        self.kart_uyari = ctk.CTkFrame(self.anlik_veri_frame, corner_radius=12, fg_color="#2B2B2B", height=kart_yukseklik) 
        self.kart_uyari.grid(row=1, column=1, padx=(5, 0), pady=(5, 0), sticky="ew")
        self.kart_uyari.pack_propagate(False)
        self.lbl_uyari_baslik = ctk.CTkLabel(self.kart_uyari, text="KRİTİK UYARI", font=ctk.CTkFont(size=10, weight="bold"), text_color="#888888")
        self.lbl_uyari_baslik.pack(pady=(10, 0))
        self.lbl_uyari_deger = ctk.CTkLabel(self.kart_uyari, text="GÜVENLİ", font=ctk.CTkFont(size=18, weight="bold"), text_color="#2ECC71") 
        self.lbl_uyari_deger.pack(pady=(0, 5))

        # 5. BÖLÜM: LOG KUTUSU
        # Etrafına hafif bir çizgi (border) ekleyip koyu temaya uydurduk
        self.log_kutusu = ctk.CTkTextbox(self.ana_frame, font=ctk.CTkFont(size=13), 
                                         fg_color="#1E1E1E", text_color="#CCCCCC", 
                                         border_color="#333333", border_width=1, corner_radius=12)
        self.log_kutusu.grid(row=3, column=0, columnspan=2, padx=10, pady=(0, 10), sticky="nsew")
        self.log_yaz("--- Sistem Hazır. Bir mod seçiniz ---")

    def log_yaz(self, mesaj):
        self.log_kutusu.configure(state="normal")
        self.log_kutusu.insert("end", mesaj + "\n")
        self.log_kutusu.see("end")
        self.log_kutusu.configure(state="disabled")

    def ofis_modunu_baslat(self):
        # OFİS MODU BAŞLIKLARI (Modern tasarıma uygun şekilde hepsi BÜYÜK HARF)
        self.lbl_skor_baslik.configure(text="ERGONOMİ SKORU")
        self.lbl_tasima_baslik.configure(text="İHLAL / SÜRE")
        self.lbl_detay_baslik.configure(text="KAMBUR AÇI / MESAFE")
        self.lbl_uyari_baslik.configure(text="KRİTİK UYARI")

        if self.cap is None:
            self.log_yaz(">>> Ofis Modu Yapay Zeka Motoru Aktifleştirildi.")
            self.aktif_mod = "ofis"
            self.cap = cv2.VideoCapture("test_video1.mp4", cv2.CAP_DSHOW) 
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture("test_video1.mp4")
            
            self.baslangic_zamani = time.time()
            self.eksen.set_ylim(0, 220) 
            self.esik_cizgisi.set_ydata([130, 130]) 
            
            # Grafik başlığını yeni temaya uygun renk (#BBBBBB) ve formatla güncelledik
            self.eksen.set_title("KAMBUR AÇISI VE MESAFE İHLALİ", color='#BBBBBB', pad=10, fontdict={'weight':'bold', 'size':11})
            self.canvas.draw()
            
            # ÖNEMLİ: Kart arka planını yeşil yapmak yerine (koyu temayı bozmamak için)
            # Sadece "AKTİF (OFİS)" yazısını fosforlu yeşil yapıyoruz. Arka plan sabit kalıyor.
            self.lbl_durum_deger.configure(text="AKTİF (OFİS)", text_color="#2ECC71")
            self.kart_durum.configure(fg_color="#2B2B2B") 
            
            self.video_guncelle()
        else:
            self.aktif_mod = "ofis"
            
            # Aynı kuralı mod değiştirme kısmına da uyguluyoruz
            self.lbl_durum_deger.configure(text="AKTİF (OFİS)", text_color="#2ECC71")
            self.kart_durum.configure(fg_color="#2B2B2B")
            
            self.log_yaz(">>> Mod Değiştirildi: Ofis Modu")

    def fabrika_modunu_baslat(self, senaryo="TASIMA", video_adi="test_video.mp4"):
        
        # FABRİKA SENARYOLARINA GÖRE BAŞLIKLARI AYARLA (Modern tasarıma uygun hepsi BÜYÜK HARF)
        if senaryo == "TASIMA":
            self.lbl_skor_baslik.configure(text="REBA / RULA SKORU")
            self.lbl_tasima_baslik.configure(text="TAŞIMA / TESPİT")
            self.lbl_detay_baslik.configure(text="BEL / DİZ AÇISI")
            self.lbl_uyari_baslik.configure(text="KRİTİK UYARI")
            
        elif senaryo == "YUKSEKTE_CALISMA":
            self.lbl_skor_baslik.configure(text="GÜVENLİK SKORU")
            self.lbl_tasima_baslik.configure(text="DONANIM (KEMER/BARET)")
            self.lbl_detay_baslik.configure(text="RİSK / POZİSYON")
            self.lbl_uyari_baslik.configure(text="KRİTİK UYARI")
        
        self.fabrika_motoru.aktif_senaryo = senaryo
        
        if self.cap is None:
            self.log_yaz(f">>> Fabrika Modu ({senaryo}) Aktiflestirildi.")
            self.aktif_mod = "fabrika"
            
            self.cap = cv2.VideoCapture(video_adi, cv2.CAP_DSHOW) 
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture(video_adi)
                
            self.baslangic_zamani = time.time()
            self.eksen.set_ylim(0, 90) 
            self.esik_cizgisi.set_ydata([45, 45]) 
            
            # Grafik başlığını yeni temaya uygun renk ve formatla güncelledik
            self.eksen.set_title("CANLI POSTÜR AÇISI (DERECE)", color='#BBBBBB', pad=10, fontdict={'weight':'bold', 'size':11})
            self.canvas.draw()
            
            # Kart arka planı yerine sadece yazıyı yeşil yapıyoruz
            self.lbl_durum_deger.configure(text=f"AKTİF ({senaryo})", text_color="#2ECC71")
            self.kart_durum.configure(fg_color="#2B2B2B") 
            
            self.video_guncelle()
        else:
            self.aktif_mod = "fabrika"
            
            # Aynı kuralı mod değiştirme kısmına da uyguluyoruz
            self.lbl_durum_deger.configure(text=f"AKTİF ({senaryo})", text_color="#2ECC71")
            self.kart_durum.configure(fg_color="#2B2B2B")
            self.log_yaz(f">>> Mod Degistirildi: Fabrika Modu - {senaryo}")
            
            self.cap.release()
            self.cap = cv2.VideoCapture(video_adi, cv2.CAP_DSHOW)
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture(video_adi)

    def forklift_modunu_baslat(self):
        self.log_yaz(">>> Forklift Hız Kontrol Modu Başlatılıyor...")
        
        self.cap = cv2.VideoCapture("test_forklift2.mp4")
        if not self.cap.isOpened():
            self.log_yaz("❌ Hata: Video bulunamadı!")
            return

        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        if self.fps == 0 or math.isnan(self.fps):
            self.fps = 30

        ret, ilk_kare = self.cap.read()
        if not ret:
            self.log_yaz("❌ Hata: Video okunamadı!")
            return

        # Sadece ilk kareyi al ve ekrana bas, döngüyü BAŞLATMA (seçimi bekle)
        self.ilk_kare_orjinal = ilk_kare.copy()
        
        kare_rgb = cv2.cvtColor(ilk_kare, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(kare_rgb)
        guncel_kare = ctk.CTkImage(light_image=img, dark_image=img, size=(600, 400))
        self.kamera_label.configure(image=guncel_kare, text="")
        self.kamera_label.image = guncel_kare
        
        # Sistemi "Seçim Bekleniyor" moduna al
        self.aktif_mod = "forklift_secim" 
        self.log_yaz("LÜTFEN EKRANDAKİ FORKLİFTİ FARENİZLE KUTU İÇİNE ALIN.")

        # Kuş bakışı matrisini oluştur
        noktalar = ([[41, 239], [1005, 182], [7, 619], [997, 570]])
        genislik = 500
        yukseklik = 500
        kaynak_noktalar = np.float32(noktalar)
        hedef_noktalar = np.float32([
            [0, 0], [genislik, 0], [0, yukseklik], [genislik, yukseklik]
        ])
        self.matris = cv2.getPerspectiveTransform(kaynak_noktalar, hedef_noktalar)

        self.onceki_kx, self.onceki_ky = None, None
        self.hiz_gecmisi = []
        self.baslangic_zamani = time.time()
        self.toplam_ihlal_sayisi = 0
        self.aktif_uyari = None
        
        # Kart arka planı yerine sadece yazıyı turuncu (bekleme rengi) yapıyoruz
        self.lbl_durum_deger.configure(text="SEÇİM BEKLENİYOR", text_color="#F39C12")
        self.kart_durum.configure(fg_color="#2B2B2B") 
        self.lbl_ihlal_deger.configure(text="0")
        
        # Alt başlıklar da modern tasarıma uygun olarak BÜYÜK HARF
        self.lbl_skor_baslik.configure(text="ANLIK HIZ")
        self.lbl_skor_deger.configure(text="0 km/s")
        self.lbl_tasima_baslik.configure(text="DURUM")
        self.lbl_tasima_deger.configure(text="BEKLİYOR")
        self.lbl_detay_baslik.configure(text="HIZ SINIRI")
        self.lbl_detay_deger.configure(text="7 km/s")

    def fare_basildi(self, event):
        if getattr(self, 'aktif_mod', None) == "forklift_secim":
            self.secim_baslangic = (event.x, event.y)

    def fare_suruklendi(self, event):
        if getattr(self, 'aktif_mod', None) == "forklift_secim" and self.secim_baslangic:
            kopya_kare = self.ilk_kare_orjinal.copy()
            orj_h, orj_w = kopya_kare.shape[:2]
            
            # Dashboard üzerindeki (600x400) farenin konumunu videonun gerçek boyutuna oranlıyoruz
            bx = int(self.secim_baslangic[0] * (orj_w / 600))
            by = int(self.secim_baslangic[1] * (orj_h / 400))
            gx = int(event.x * (orj_w / 600))
            gy = int(event.y * (orj_h / 400))
            
            cv2.rectangle(kopya_kare, (bx, by), (gx, gy), (0, 255, 0), 2)
            
            kare_rgb = cv2.cvtColor(kopya_kare, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(kare_rgb)
            guncel_kare = ctk.CTkImage(light_image=img, dark_image=img, size=(600, 400))
            self.kamera_label.configure(image=guncel_kare, text="")
            self.kamera_label.image = guncel_kare

    def fare_birakildi(self, event):
        if getattr(self, 'aktif_mod', None) == "forklift_secim" and self.secim_baslangic:
            orj_h, orj_w = self.ilk_kare_orjinal.shape[:2]
            
            bx = int(self.secim_baslangic[0] * (orj_w / 600))
            by = int(self.secim_baslangic[1] * (orj_h / 400))
            gx = int(event.x * (orj_w / 600))
            gy = int(event.y * (orj_h / 400))
            
            x = min(bx, gx)
            y = min(by, gy)
            w = abs(gx - bx)
            h = abs(gy - by)
            
            if w > 10 and h > 10:
                self.forklift_takipci = cv2.TrackerCSRT_create()
                self.forklift_takipci.init(self.ilk_kare_orjinal, (x, y, w, h))
                
                self.log_yaz(">>> Araç başarıyla seçildi, hız takibi başlıyor...")
                self.aktif_mod = "forklift"
                self.lbl_durum_deger.configure(text="AKTİF (FORKLİFT)")
                self.kart_durum.configure(fg_color="#2B2B2B")
                
                self.secim_baslangic = None
                self.video_guncelle() # Seçim bitince videoyu oynatmaya başla
    
    def sistemi_durdur(self):
        self.log_yaz("Sistem durduruldu. Beklemede.")
        self.aktif_mod = None
        if self.cap is not None:
            self.cap.release()
            self.cap = None
            
        # Kamera yazısı ana ekrandaki orijinal haline dönüyor
        self.kamera_label.configure(image="", text="Kamera Akışı Bekleniyor...")
        
        # KARTLARI VE BAŞLIKLARI SIFIRLAMA (Modern formata uygun hepsi BÜYÜK HARF)
        self.lbl_skor_baslik.configure(text="METRİK BEKLENİYOR")
        self.lbl_skor_deger.configure(text="- / -")
        
        self.lbl_tasima_baslik.configure(text="DURUM BEKLENİYOR")
        self.lbl_tasima_deger.configure(text="-")
        
        self.lbl_detay_baslik.configure(text="ANALİZ BEKLENİYOR")
        self.lbl_detay_deger.configure(text="-")
        
        self.lbl_uyari_baslik.configure(text="KRİTİK UYARI")
        # Uyarı kartının arka planını koyu gride tutuyoruz, yazıyı da soluk gri yapıyoruz
        self.lbl_uyari_deger.configure(text="BEKLEMEDE", text_color="#888888")
        self.kart_uyari.configure(fg_color="#2B2B2B") 

        self.baslangic_zamani = None
        self.aktif_uyari = None
        self.toplam_ihlal_sayisi = 0  
        
        self.lbl_ihlal_deger.configure(text="0")
        self.lbl_sure_deger.configure(text="00:00:00")
        
        # Durum kartı arka planı koyu gri kalıyor, yazı rengi ana ekrandaki ilk haline (Yeşil) dönüyor
        self.lbl_durum_deger.configure(text="BEKLEMEDE", text_color="#2ECC71")
        self.kart_durum.configure(fg_color="#2B2B2B") 
        
        if hasattr(self, 'risk_verisi'):
            self.risk_verisi = [10] * self.veri_uzunlugu
            self.cizgi.set_ydata(self.risk_verisi)
            self.cizgi.set_color('#3498DB')
            
            # Grafik başlığını yeni temaya uygun renk ve boyutla (BÜYÜK HARF) sıfırlıyoruz
            self.eksen.set_title("VERİ BEKLENİYOR", color='#BBBBBB', pad=10, fontdict={'weight':'bold', 'size':11})
            self.canvas.draw()
            
    def kirmizi_parlama_ekle(self, kare):
        yukseklik, genislik = kare.shape[:2]
        parlama_katmani = kare.copy()
        
        x_kalinlik = max(5, int(genislik * 0.03)) 
        y_kalinlik = max(5, int(yukseklik * 0.03))
        
        cv2.rectangle(parlama_katmani, (0, 0), (genislik, y_kalinlik), (0, 0, 255), -1)
        cv2.rectangle(parlama_katmani, (0, yukseklik - y_kalinlik), (genislik, yukseklik), (0, 0, 255), -1)
        cv2.rectangle(parlama_katmani, (0, 0), (x_kalinlik, yukseklik), (0, 0, 255), -1)
        cv2.rectangle(parlama_katmani, (genislik - x_kalinlik, 0), (genislik, yukseklik), (0, 0, 255), -1)
        
        sonuc_karesi = cv2.addWeighted(kare, 0.2, parlama_katmani, 0.8, 0)
        
        return sonuc_karesi

    def kkd_analizi_yap(self, kare):
        sonuclar = self.yolo_model(kare, classes=[0], verbose=False) 
        kkd_uyari = "GÜVENLİ"
        
        for kutu in sonuclar[0].boxes:
            x1, y1, x2, y2 = map(int, kutu.xyxy[0])
            w, h = x2 - x1, y2 - y1
            
            if w < 10 or h < 10:
                continue
            
            # BARET KONTROLÜ
            bas_y2 = y1 + int(h * 0.2)
            bas_bolgesi = kare[y1:bas_y2, x1:x2]
            
            baret_var = False
            if bas_bolgesi.size > 0:
                hsv_bas = cv2.cvtColor(bas_bolgesi, cv2.COLOR_BGR2HSV)
                maske_sari = cv2.inRange(hsv_bas, np.array([15, 50, 50]), np.array([35, 255, 255]))
                maske_beyaz = cv2.inRange(hsv_bas, np.array([0, 0, 200]), np.array([180, 30, 255]))
                baret_maske = cv2.bitwise_or(maske_sari, maske_beyaz)
                if cv2.countNonZero(baret_maske) > (bas_bolgesi.shape[0] * bas_bolgesi.shape[1] * 0.05): 
                    baret_var = True
                    
            # YELEK KONTROLÜ 
            govde_y1 = y1 + int(h * 0.2)
            govde_y2 = y1 + int(h * 0.6)
            govde_bolgesi = kare[govde_y1:govde_y2, x1:x2]
            
            yelek_var = False
            if govde_bolgesi.size > 0:
                hsv_govde = cv2.cvtColor(govde_bolgesi, cv2.COLOR_BGR2HSV)
                maske_yelek = cv2.inRange(hsv_govde, np.array([10, 100, 100]), np.array([45, 255, 255]))
                if cv2.countNonZero(maske_yelek) > (govde_bolgesi.shape[0] * govde_bolgesi.shape[1] * 0.1):
                    yelek_var = True
            
            if baret_var and yelek_var:
                cv2.putText(kare, "Baret/Yelek: TAM", (x1, y1 - 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            else:
                eksikler = []
                if not baret_var: eksikler.append("Baret")
                if not yelek_var: eksikler.append("Yelek")
                uyari_metni = "KKD Eksik: " + ", ".join(eksikler)
                
                cv2.putText(kare, uyari_metni, (x1, y1 - 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                kkd_uyari = "KKD EKSİK!"
                
        return kare, kkd_uyari

    def carpisma_kontrolu_yap(self, kare, forklift_bbox):
        # 1. Forkliftin alt-merkez noktasını bul
        fx, fy, fw, fh = [int(v) for v in forklift_bbox]
        forklift_alt_merkez = np.array([[[fx + fw / 2.0, fy + fh]]], dtype=np.float32)
        
        # Forkliftin zemin noktasını kuş bakışı matrisine çevir
        forklift_kusbakisi = cv2.perspectiveTransform(forklift_alt_merkez, self.matris)
        fkx, fky = forklift_kusbakisi[0][0][0], forklift_kusbakisi[0][0][1]
        
        # 2. YOLO ile yayaları tespit et
        sonuclar = self.yolo_model(kare, classes=[0], verbose=False)
        carpisma_riski = False
        
        # Tehlike sınırı: Gerçek dünyada 2.5 Metre
        tehlike_siniri_metre = 2.5 
        
        for kutu in sonuclar[0].boxes:
            hx1, hy1, hx2, hy2 = map(int, kutu.xyxy[0])
            
            # Yayanın ayak bastığı zemin noktasını al (alt-merkez)
            insan_alt_merkez = np.array([[[hx1 + (hx2 - hx1) / 2.0, hy2]]], dtype=np.float32)
            
            # Yayanın zemin noktasını da kuş bakışı matrisine çevir
            insan_kusbakisi = cv2.perspectiveTransform(insan_alt_merkez, self.matris)
            ikx, iky = insan_kusbakisi[0][0][0], insan_kusbakisi[0][0][1]
            
            # 3. İki nokta arasındaki GERÇEK piksel mesafesini hesapla
            kusbakisi_piksel_mesafe = math.sqrt((fkx - ikx)**2 + (fky - iky)**2)
            
            # Piksel mesafesini METREYE çevir
            gercek_mesafe_metre = kusbakisi_piksel_mesafe * self.piksel_metre_orani
            
            # Yayayı ekranda sarı kutu ile belli et ve mesafesini yaz
            cv2.rectangle(kare, (hx1, hy1), (hx2, hy2), (0, 255, 255), 2)
            cv2.putText(kare, f"Yaya ({gercek_mesafe_metre:.1f}m)", (hx1, hy1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)
            
            # 4. Yaya forklifte gerçekte çok yakınsa (2.5 metreden azsa) UYARI VER!
            if gercek_mesafe_metre < tehlike_siniri_metre:
                carpisma_riski = True
                
        return kare, carpisma_riski
    
    def video_guncelle(self):
        if self.cap is not None and self.cap.isOpened():
            ret, kare = self.cap.read()
            if not ret:
                self.sistemi_durdur()
                return
                
            # Sadece Fabrika modundaysak KKD analizi yap
            if self.aktif_mod == "fabrika":
                kare, anlik_kkd_uyari = self.kkd_analizi_yap(kare)
            if ret:
                try:
                    ihlal = None
                    ui_verileri = {}
                    
                    if self.aktif_mod == "ofis":
                        kare, ihlal, ui_verileri = self.ofis_motoru.kare_isle(kare)
                    elif self.aktif_mod == "fabrika":
                        kare, ihlal, ui_verileri = self.fabrika_motoru.kare_isle(kare)
                        
                    # FORKLİFT MODU
                    elif self.aktif_mod == "forklift":
                        basarili, yeni_kutu = self.forklift_takipci.update(kare)
                        hiz_km_saat = 0
                        
                        if basarili:
                            x, y, w, h = [int(v) for v in yeni_kutu]
                            alt_merkez = np.array([[[x + w/2.0, y + h]]], dtype=np.float32)
                            donusmus_nokta = cv2.perspectiveTransform(alt_merkez, self.matris)
                            kx, ky = int(donusmus_nokta[0][0][0]), int(donusmus_nokta[0][0][1])
                            
                            if self.onceki_kx is not None and self.onceki_ky is not None:
                                piksel_mesafe = math.sqrt((kx - self.onceki_kx)**2 + (ky - self.onceki_ky)**2)
                                metre_mesafe = piksel_mesafe * self.piksel_metre_orani
                                hiz_m_s = metre_mesafe * self.fps
                                anlik_hiz = hiz_m_s * 3.6
                                
                                self.hiz_gecmisi.append(anlik_hiz)
                                if len(self.hiz_gecmisi) > 10:
                                    self.hiz_gecmisi.pop(0)
                                hiz_km_saat = sum(self.hiz_gecmisi) / len(self.hiz_gecmisi)
                                
                            self.onceki_kx, self.onceki_ky = kx, ky
                            
                            renk = (0, 255, 0)
                            uyari_durumu = "GÜVENLİ"
                            tasima_durumu = "Güvenli"
                            
                            if hiz_km_saat > 7:
                                renk = (0, 0, 255)
                                uyari_durumu = "HIZ AŞIMI"
                                tasima_durumu = "Tehlikeli Hız"
                                ihlal = f"Hız Aşımı! {int(hiz_km_saat)} km/s"
                                
                            cv2.rectangle(kare, (x, y), (x + w, y + h), renk, 2)
                            
                            kare, yaya_tehlikesi = self.carpisma_kontrolu_yap(kare, yeni_kutu)
                            if yaya_tehlikesi:
                                uyari_durumu = "ÇARPIŞMA RİSKİ!"
                                tasima_durumu = "Yaya Yaklaştı!"
                                ihlal = "Çarpışma Riski!"
                                self.log_yaz("⚠️ DİKKAT: Yaya forkliftin çalışma alanına girdi!")
                            
                            ui_verileri = {
                                "skor": f"{int(hiz_km_saat)} km/s",
                                "tasima": tasima_durumu,
                                "detay": "Sınır: 7 km/s",
                                "uyari": uyari_durumu
                            }

                    # Kartları Güncelle
                    if ui_verileri:
                        uyari_metni = ui_verileri.get("uyari", "GÜVENLİ")
                        
                        # Modlara Göre Veri Dağıtımı
                        if self.aktif_mod == "ofis":
                            self.lbl_skor_deger.configure(text=ui_verileri.get("skor", "-"))
                            self.lbl_tasima_deger.configure(text=ui_verileri.get("tasima", "-"))
                            self.lbl_detay_deger.configure(text=f"Açı: {ui_verileri.get('aci', '-')}° | Mesafe: {ui_verileri.get('mesafe', '-')}px")
                            
                        elif self.aktif_mod == "fabrika":
                            if self.fabrika_motoru.aktif_senaryo == "TASIMA":
                                self.lbl_skor_deger.configure(text=ui_verileri.get("skor", "-"))
                                self.lbl_tasima_deger.configure(text=ui_verileri.get("tasima", "-"))
                                self.lbl_detay_deger.configure(text=ui_verileri.get("detay", "-"))
                                
                            elif self.fabrika_motoru.aktif_senaryo == "YUKSEKTE_CALISMA":
                                kemer_sorunu = "Kemer" in uyari_metni
                                kkd_uyarisi_var_mi = locals().get('anlik_kkd_uyari', "GÜVENLİ")
                                kkd_sorunu = (kkd_uyarisi_var_mi == "KKD EKSİK!")
                                
                                if not kemer_sorunu and ("Bel" in uyari_metni or "Diz" in uyari_metni):
                                    uyari_metni = "GÜVENLİ"
                                
                                eksikler_listesi = []
                                if kemer_sorunu: 
                                    eksikler_listesi.append("Kemer Yok")
                                if kkd_sorunu: 
                                    eksikler_listesi.append("Baret/Yelek Yok")
                                
                                donanim_metni = " + ".join(eksikler_listesi) if eksikler_listesi else "Tümü Takılı"
                                
                                if kemer_sorunu or kkd_sorunu:
                                    skor = "Kritik Risk!"
                                    risk = "Tehlikeli"
                                    uyari_metni = "DONANIM EKSİKLİĞİ!" 
                                else:
                                    skor = "Güvenli"
                                    risk = "Stabil"
                                
                                self.lbl_skor_deger.configure(text=skor)
                                self.lbl_tasima_deger.configure(text=donanim_metni)
                                self.lbl_detay_deger.configure(text=risk)
                                
                        elif self.aktif_mod == "forklift":
                            self.lbl_skor_deger.configure(text=ui_verileri.get("skor", "-"))
                            self.lbl_tasima_deger.configure(text=ui_verileri.get("tasima", "-"))
                            self.lbl_detay_deger.configure(text=ui_verileri.get("detay", "-"))

                        # --- DEĞİŞEN KISIM: UYARI KUTUSU RENK GÜNCELLEMESİ ---
                        if uyari_metni == "GÜVENLİ":
                            self.lbl_uyari_deger.configure(text=uyari_metni, text_color="#2ECC71") # Yazı Yeşil
                        elif uyari_metni == "İnsan Tespit Edilemedi":
                            self.lbl_uyari_deger.configure(text=uyari_metni, text_color="#888888") # Yazı Gri
                        else:
                            self.lbl_uyari_deger.configure(text=uyari_metni, text_color="#E74C3C") # Yazı Kırmızı
                            
                        # Arka planı her zaman sabit koyu gride tutmayı garantiliyoruz.
                        self.kart_uyari.configure(fg_color="#2B2B2B")

                    # Grafik ve İhlal Sayacı Güncelleme
                    guncel_deger = self.risk_verisi[-1]
                    if ihlal: 
                        self.log_yaz(f"⚠️ {ihlal}")
                        kare = self.kirmizi_parlama_ekle(kare)
                        
                        sayilar = re.findall(r'\d+', ihlal)
                        if sayilar:
                            hedef_deger = int(sayilar[0])
                        else:
                            hedef_deger = 150 if self.aktif_mod == "ofis" else 60
                            
                        guncel_deger += (hedef_deger - guncel_deger) * 0.5 
                        self.cizgi.set_color('#E74C3C') 
                        
                        sinir_deger = 130 if self.aktif_mod == "ofis" else 45
                        if self.aktif_mod == "forklift":
                            sinir_deger = 7 
                            
                        if guncel_deger > sinir_deger:
                            if not self.ses_motoru.mesgul:
                                temiz_metin = ihlal.split('!')[0] 
                                self.ses_motoru.uyar(f"Dikkat, {temiz_metin}")
                        
                        if ihlal != self.aktif_uyari:
                            self.toplam_ihlal_sayisi += 1
                            self.lbl_ihlal_deger.configure(text=str(self.toplam_ihlal_sayisi))
                            self.aktif_uyari = ihlal
                    else:
                        self.aktif_uyari = None
                        if self.aktif_mod == "ofis":
                            hedef_deger = random.randint(90, 105) 
                        elif self.aktif_mod == "forklift":
                            hiz_km = int(ui_verileri.get("skor", "0").split(" ")[0]) if ui_verileri else 0
                            hedef_deger = hiz_km
                        else:
                            hedef_deger = random.randint(5, 15)   
                            
                        guncel_deger += (hedef_deger - guncel_deger) * 0.2 
                        self.cizgi.set_color('#3498DB') 

                    self.risk_verisi.pop(0)
                    self.risk_verisi.append(guncel_deger)
                    self.cizgi.set_ydata(self.risk_verisi)
                    self.canvas.draw()

                    # Süre Güncellemesi
                    if self.baslangic_zamani is not None:
                        gecen_sure = int(time.time() - self.baslangic_zamani)
                        saat = gecen_sure // 3600
                        dakika = (gecen_sure % 3600) // 60
                        saniye = gecen_sure % 60
                        self.lbl_sure_deger.configure(text=f"{saat:02d}:{dakika:02d}:{saniye:02d}")

                    # Görüntüyü Ekrana Bas
                    kare_rgb = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(kare_rgb)
                    self.guncel_kare = ctk.CTkImage(light_image=img, dark_image=img, size=(600, 400))
                    self.kamera_label.configure(image=self.guncel_kare, text="")
                
                except Exception as e:
                    self.log_yaz(f"MOTOR HATASI: {e}")
                
            self.after(15, self.video_guncelle)

    def rapor_penceresi_ac(self):
        if hasattr(self, "rapor_penceresi") and self.rapor_penceresi is not None and self.rapor_penceresi.winfo_exists():
            self.rapor_penceresi.focus()
            return

        self.rapor_penceresi = ctk.CTkToplevel(self)
        
        if self.aktif_mod == "ofis":
            baslik_metni = "Geçmiş İhlal Kayıtları - SADECE OFİS"
        elif self.aktif_mod == "fabrika":
            baslik_metni = "Geçmiş İhlal Kayıtları - SADECE FABRİKA"
        else:
            baslik_metni = "Tüm İhlal Kayıtları (Karma)"
            
        self.rapor_penceresi.title(baslik_metni)
        self.rapor_penceresi.geometry("700x500")
        self.rapor_penceresi.attributes("-topmost", True)

        baslik = ctk.CTkLabel(self.rapor_penceresi, text=baslik_metni, font=ctk.CTkFont(size=18, weight="bold"))
        baslik.pack(pady=15)

        kayit_listesi = ctk.CTkScrollableFrame(self.rapor_penceresi, width=650, height=400)
        kayit_listesi.pack(pady=10, padx=20, fill="both", expand=True)

        csv_dosyalari = [f for f in os.listdir() if f.endswith('.csv')]
        
        if not csv_dosyalari:
            bilgi_label = ctk.CTkLabel(kayit_listesi, text="Henüz kaydedilmiş bir ihlal raporu bulunamadı.", text_color="gray")
            bilgi_label.pack(pady=20)
            return

        dosya_adi = csv_dosyalari[0] 
        gosterilen_kayit_sayisi = 0
        
        try:
            with open(dosya_adi, mode='r', encoding='utf-8') as dosya:
                okuyucu = csv.reader(dosya)
                satirlar = list(okuyucu)
                
                if len(satirlar) <= 1:
                    bilgi_label = ctk.CTkLabel(kayit_listesi, text="Kayıt dosyası boş.", text_color="gray")
                    bilgi_label.pack(pady=20)
                    return

                for satir in reversed(satirlar[1:]):
                    if len(satir) < 4: continue 
                    
                    zaman = satir[0]
                    kayit_modu = satir[1] 
                    tehlike = satir[2] 
                    
                    if self.aktif_mod == "ofis" and kayit_modu != "Ofis":
                        continue
                    if self.aktif_mod == "fabrika" and kayit_modu != "Fabrika":
                        continue
                        
                    gosterilen_kayit_sayisi += 1
                    
                    dosya_yolu = None
                    for hucre in satir:
                        if ".jpg" in hucre or ".png" in hucre:
                            dosya_yolu = hucre
                            break
                    
                    if not dosya_yolu:
                        dosya_yolu = satir[-1] 
                    
                    satir_frame = ctk.CTkFrame(kayit_listesi, corner_radius=5)
                    satir_frame.pack(fill="x", pady=5, padx=5)
                    
                    metin_label = ctk.CTkLabel(satir_frame, text=f"🕒 {zaman} | ⚠️ {kayit_modu}: {tehlike}", 
                                               font=ctk.CTkFont(size=13))
                    metin_label.pack(side="left", padx=15, pady=10)
                    
                    btn_kanit = ctk.CTkButton(satir_frame, text="📸 Kanıtı Gör", width=100,
                                              command=lambda d=dosya_yolu: self.kanit_goster(d))
                    btn_kanit.pack(side="right", padx=15, pady=10)
                    
                if gosterilen_kayit_sayisi == 0:
                    bilgi_label = ctk.CTkLabel(kayit_listesi, text="Bu mod için henüz bir ihlal kaydedilmemiş.", text_color="gray")
                    bilgi_label.pack(pady=20)
                    
        except Exception as e:
            hata_label = ctk.CTkLabel(kayit_listesi, text=f"Rapor okunurken hata oluştu: {e}", text_color="red")
            hata_label.pack(pady=20)

    def kanit_goster(self, dosya_yolu):
        gercek_dosya_yolu = None
        
        if os.path.exists(dosya_yolu):
            gercek_dosya_yolu = dosya_yolu
        else:
            aranan_dosya = os.path.basename(dosya_yolu)
            for root, dirs, files in os.walk("."): 
                if aranan_dosya in files:
                    gercek_dosya_yolu = os.path.join(root, aranan_dosya)
                    break
        
        if gercek_dosya_yolu is None:
            self.log_yaz(f"❌ Hata: Kanıt dosyası sistemde bulunamadı ({dosya_yolu})")
            return
            
        try:
            img = Image.open(gercek_dosya_yolu)
            img_ctk = ctk.CTkImage(light_image=img, dark_image=img, size=(640, 480))
            
            if hasattr(self, "kanit_penceresi_aktif") and self.kanit_penceresi_aktif is not None and self.kanit_penceresi_aktif.winfo_exists():
                self.kanit_penceresi_aktif.title(f"İhlal Kanıtı - {os.path.basename(gercek_dosya_yolu)}")
                self.lbl_kanit_resim.configure(image=img_ctk)
                self.kanit_penceresi_aktif.focus() 
            else:
                self.kanit_penceresi_aktif = ctk.CTkToplevel(self)
                self.kanit_penceresi_aktif.title(f"İhlal Kanıtı - {os.path.basename(gercek_dosya_yolu)}")
                self.kanit_penceresi_aktif.geometry("680x520")
                self.kanit_penceresi_aktif.attributes("-topmost", True)
                
                self.lbl_kanit_resim = ctk.CTkLabel(self.kanit_penceresi_aktif, image=img_ctk, text="")
                self.lbl_kanit_resim.pack(padx=20, pady=20)
                
        except Exception as e:
            self.log_yaz(f"❌ Resim yüklenirken hata oluştu: {e}")

if __name__ == "__main__":
    uygulama = ISGArayuz()
    uygulama.mainloop()