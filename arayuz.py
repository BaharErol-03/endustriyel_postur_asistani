import customtkinter as ctk
import cv2
import os
import csv
import time
import random
import re
from PIL import Image
from orkestrasyon.ofis_modu_hatti import OfisModuHatti
from orkestrasyon.fabrika_modu_hatti import FabrikaModuHatti
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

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

        self.baslangic_zamani = None
        self.toplam_ihlal_sayisi = 0
        self.aktif_uyari = None

        self.sol_menu_olustur()
        self.ana_ekran_olustur()

    def sol_menu_olustur(self):
        self.sol_frame = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sol_frame.grid(row=0, column=0, sticky="nsew")
        self.sol_frame.grid_rowconfigure(5, weight=1) 

        self.baslik_label = ctk.CTkLabel(self.sol_frame, text="İSG Asistanı\nKontrol Paneli", 
                                         font=ctk.CTkFont(size=20, weight="bold"))
        self.baslik_label.grid(row=0, column=0, padx=20, pady=(20, 30))

        self.btn_fabrika = ctk.CTkButton(self.sol_frame, text="🏭 Fabrika Modunu Başlat", height=40, 
                                         command=self.fabrika_modunu_baslat)
        self.btn_fabrika.grid(row=1, column=0, padx=20, pady=10)

        self.btn_ofis = ctk.CTkButton(self.sol_frame, text="💻 Ofis Modunu Başlat", height=40,
                                      command=self.ofis_modunu_baslat)
        self.btn_ofis.grid(row=2, column=0, padx=20, pady=10)

        self.btn_durdur = ctk.CTkButton(self.sol_frame, text="⏹️ Sistemi Durdur", 
                                        height=40, fg_color="#c0392b", hover_color="#922b21",
                                        command=self.sistemi_durdur)
        self.btn_durdur.grid(row=3, column=0, padx=20, pady=10)

        self.btn_rapor = ctk.CTkButton(self.sol_frame, text="📊 Kayıtlar ve Raporlar", 
                                        height=40, fg_color="#27ae60", hover_color="#2ecc71",
                                        command=self.rapor_penceresi_ac)
        self.btn_rapor.grid(row=4, column=0, padx=20, pady=30)

    def ana_ekran_olustur(self):
        self.ana_frame = ctk.CTkFrame(self, corner_radius=10)
        self.ana_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        # Satır/Sütun ağırlıkları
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

        self.kart_sure = ctk.CTkFrame(self.kpi_frame, corner_radius=8, fg_color="#1F618D")
        self.kart_sure.grid(row=0, column=0, padx=5, pady=5, sticky="ew")
        self.lbl_sure_baslik = ctk.CTkLabel(self.kart_sure, text="Aktif İzleme Süresi", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_sure_baslik.pack(pady=(10, 0))
        self.lbl_sure_deger = ctk.CTkLabel(self.kart_sure, text="00:00:00", font=ctk.CTkFont(size=24, weight="bold"))
        self.lbl_sure_deger.pack(pady=(0, 10))

        self.kart_ihlal = ctk.CTkFrame(self.kpi_frame, corner_radius=8, fg_color="#922B21")
        self.kart_ihlal.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        self.lbl_ihlal_baslik = ctk.CTkLabel(self.kart_ihlal, text="Toplam İhlal", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_ihlal_baslik.pack(pady=(10, 0))
        self.lbl_ihlal_deger = ctk.CTkLabel(self.kart_ihlal, text="0", font=ctk.CTkFont(size=24, weight="bold"))
        self.lbl_ihlal_deger.pack(pady=(0, 10))

        self.kart_durum = ctk.CTkFrame(self.kpi_frame, corner_radius=8, fg_color="#1E8449")
        self.kart_durum.grid(row=0, column=2, padx=5, pady=5, sticky="ew")
        self.lbl_durum_baslik = ctk.CTkLabel(self.kart_durum, text="Sistem Durumu", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_durum_baslik.pack(pady=(10, 0))
        self.lbl_durum_deger = ctk.CTkLabel(self.kart_durum, text="BEKLEMEDE", font=ctk.CTkFont(size=24, weight="bold"))
        self.lbl_durum_deger.pack(pady=(0, 10))

        # 2. BÖLÜM: KAMERA
        # YENİ: rowspan=2 diyerek kameranın hem grafik hem de kartlar hizası boyunca uzamasını sağladık
        self.kamera_label = ctk.CTkLabel(self.ana_frame, text="Kamera Akışı Bekleniyor...", 
                                         font=ctk.CTkFont(size=18), bg_color="#2c3e50", corner_radius=10)
        self.kamera_label.grid(row=1, column=0, rowspan=2, padx=10, pady=10, sticky="nsew")

        # 3. BÖLÜM: GRAFİK
        # YENİ: Sadece column=1'de duruyor.
        self.grafik_frame = ctk.CTkFrame(self.ana_frame, corner_radius=10)
        self.grafik_frame.grid(row=1, column=1, padx=10, pady=(10, 5), sticky="nsew")

        self.figur = Figure(figsize=(4, 3), dpi=100)
        self.figur.patch.set_facecolor('#1e1e1e') 
        self.figur.subplots_adjust(left=0.15, right=0.95, top=0.85, bottom=0.15)
        
        self.eksen = self.figur.add_subplot(111)
        self.eksen.set_facecolor('#1e1e1e')
        self.eksen.tick_params(colors='#a0a0a0', labelsize=9)
        self.eksen.spines['bottom'].set_color('#444444')
        self.eksen.spines['left'].set_color('#444444')
        self.eksen.spines['top'].set_visible(False)
        self.eksen.spines['right'].set_visible(False)
        self.eksen.grid(True, color='#333333', linestyle='-', linewidth=0.5)

        self.eksen.set_title("Canlı Postür Açısı", color='#ffffff', pad=10, fontdict={'weight':'bold'})
        self.eksen.set_ylim(0, 90)

        self.veri_uzunlugu = 60
        self.zaman_verisi = list(range(self.veri_uzunlugu))
        self.risk_verisi = [10] * self.veri_uzunlugu 
        
        self.esik_cizgisi = self.eksen.axhline(y=45, color='#e74c3c', linestyle='--', linewidth=1.5, alpha=0.8, label="Tehlike Eşiği")
        self.eksen.legend(loc="upper left", facecolor='#1e1e1e', edgecolor='#444444', labelcolor='white', fontsize=8)

        self.cizgi, = self.eksen.plot(self.zaman_verisi, self.risk_verisi, color='#3498db', linewidth=2.5)

        self.canvas = FigureCanvasTkAgg(self.figur, master=self.grafik_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        # 4. BÖLÜM: 2x2 ALT DETAY KARTLARI (GRAFİĞİN ALTINDA)
        self.anlik_veri_frame = ctk.CTkFrame(self.ana_frame, fg_color="transparent")
        # YENİ: column=1 diyerek grafiğin tam altına yerleştirdik
        self.anlik_veri_frame.grid(row=2, column=1, padx=10, pady=(5, 10), sticky="ew")
        
        # Sadece 2 sütun (0 ve 1) tanımlıyoruz, 4 kartı 2 satıra böleceğiz
        self.anlik_veri_frame.grid_columnconfigure((0, 1), weight=1) 
        self.anlik_veri_frame.grid_rowconfigure((0, 1), weight=1) 

        kart_yukseklik = 65

        # 1. KART: REBA/RULA (Sol Üst)
        self.kart_skor = ctk.CTkFrame(self.anlik_veri_frame, corner_radius=8, fg_color="#D35400", height=kart_yukseklik) 
        self.kart_skor.grid(row=0, column=0, padx=(0, 5), pady=(0, 5), sticky="ew")
        self.kart_skor.pack_propagate(False) 
        self.lbl_skor_baslik = ctk.CTkLabel(self.kart_skor, text="REBA / RULA Skoru", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_skor_baslik.pack(pady=(5, 0))
        self.lbl_skor_deger = ctk.CTkLabel(self.kart_skor, text="- / -", font=ctk.CTkFont(size=15, weight="bold"))
        self.lbl_skor_deger.pack(pady=(0, 5))

        # 2. KART: Taşıma (Sağ Üst)
        self.kart_tasima = ctk.CTkFrame(self.anlik_veri_frame, corner_radius=8, fg_color="#2980B9", height=kart_yukseklik) 
        self.kart_tasima.grid(row=0, column=1, padx=(5, 0), pady=(0, 5), sticky="ew")
        self.kart_tasima.pack_propagate(False)
        self.lbl_tasima_baslik = ctk.CTkLabel(self.kart_tasima, text="Taşıma / Tespit", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_tasima_baslik.pack(pady=(5, 0))
        self.lbl_tasima_deger = ctk.CTkLabel(self.kart_tasima, text="0s | %0", font=ctk.CTkFont(size=15, weight="bold"))
        self.lbl_tasima_deger.pack(pady=(0, 5))

        # 3. KART: Açı/Mesafe (Sol Alt)
        self.kart_detay = ctk.CTkFrame(self.anlik_veri_frame, corner_radius=8, fg_color="#8E44AD", height=kart_yukseklik) 
        self.kart_detay.grid(row=1, column=0, padx=(0, 5), pady=(5, 0), sticky="ew")
        self.kart_detay.pack_propagate(False)
        self.lbl_detay_baslik = ctk.CTkLabel(self.kart_detay, text="Açı / Mesafe", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_detay_baslik.pack(pady=(5, 0))
        self.lbl_detay_deger = ctk.CTkLabel(self.kart_detay, text="- / -", font=ctk.CTkFont(size=13, weight="bold")) 
        self.lbl_detay_deger.pack(pady=(0, 5))

        # 4. KART: Uyarı (Sağ Alt)
        self.kart_uyari = ctk.CTkFrame(self.anlik_veri_frame, corner_radius=8, fg_color="#C0392B", height=kart_yukseklik) 
        self.kart_uyari.grid(row=1, column=1, padx=(5, 0), pady=(5, 0), sticky="ew")
        self.kart_uyari.pack_propagate(False)
        self.lbl_uyari_baslik = ctk.CTkLabel(self.kart_uyari, text="Kritik Uyarı", font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_uyari_baslik.pack(pady=(5, 0))
        self.lbl_uyari_deger = ctk.CTkLabel(self.kart_uyari, text="GÜVENLİ", font=ctk.CTkFont(size=13, weight="bold")) 
        self.lbl_uyari_deger.pack(pady=(0, 5))

        # 5. BÖLÜM: LOG KUTUSU
        self.log_kutusu = ctk.CTkTextbox(self.ana_frame, font=ctk.CTkFont(size=14))
        self.log_kutusu.grid(row=3, column=0, columnspan=2, padx=10, pady=(0, 10), sticky="nsew")
        self.log_yaz("--- Sistem Hazır. Bir mod seçiniz ---")

    def log_yaz(self, mesaj):
        self.log_kutusu.configure(state="normal")
        self.log_kutusu.insert("end", mesaj + "\n")
        self.log_kutusu.see("end")
        self.log_kutusu.configure(state="disabled")

    def ofis_modunu_baslat(self):
        if self.cap is None:
            self.log_yaz(">>> Ofis Modu Yapay Zeka Motoru Aktifleştirildi.")
            self.aktif_mod = "ofis"
            self.cap = cv2.VideoCapture("test_video1.mp4", cv2.CAP_DSHOW) 
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture("test_video1.mp4")
            
            # --- YENİ: Kartları Güncelle ---
            self.baslangic_zamani = time.time()
            # Ofis moduna özel grafik kalibrasyonu (Eksen: 220, Eşik: 130)
            self.eksen.set_ylim(0, 220) 
            self.esik_cizgisi.set_ydata([130, 130]) 
            self.eksen.set_title("Kambur Açısı ve Mesafe İhlali", color='#ffffff', pad=10, fontdict={'weight':'bold'})
            self.canvas.draw()
            self.lbl_durum_deger.configure(text="AKTİF (OFİS)")
            self.kart_durum.configure(fg_color="#27AE60") # Canlı yeşil renk
            
            self.video_guncelle()
        else:
            self.aktif_mod = "ofis"
            self.lbl_durum_deger.configure(text="AKTİF (OFİS)")
            self.log_yaz(">>> Mod Değiştirildi: Ofis Modu")

    def fabrika_modunu_baslat(self):
        if self.cap is None:
            self.log_yaz(">>> Fabrika Modu Yapay Zeka Motoru Aktifleştirildi.")
            self.aktif_mod = "fabrika"
            self.cap = cv2.VideoCapture("test_video.mp4", cv2.CAP_DSHOW) 
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture("test_video.mp4")
            
            # --- YENİ: Kartları Güncelle ---
            self.baslangic_zamani = time.time()
            # Fabrika moduna özel grafik kalibrasyonu (Eksen: 90, Eşik: 45)
            self.eksen.set_ylim(0, 90) 
            self.esik_cizgisi.set_ydata([45, 45]) 
            self.eksen.set_title("Canlı Postür Açısı (Derece)", color='#ffffff', pad=10, fontdict={'weight':'bold'})
            self.canvas.draw()
            self.lbl_durum_deger.configure(text="AKTİF (FABRİKA)")
            self.kart_durum.configure(fg_color="#27AE60") # Canlı yeşil renk
            
            self.video_guncelle()
        else:
            self.aktif_mod = "fabrika"
            self.lbl_durum_deger.configure(text="AKTİF (FABRİKA)")
            self.log_yaz(">>> Mod Değiştirildi: Fabrika Modu")

    def sistemi_durdur(self):
        self.log_yaz("Sistem durduruldu. Beklemede.")
        self.aktif_mod = None
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.kamera_label.configure(image="", text="Kamera Akışı Bekleniyor...")
        
        # Kartları ve Sayaçları Tamamen Sıfırla
        self.baslangic_zamani = None
        self.aktif_uyari = None
        self.toplam_ihlal_sayisi = 0  
        
        self.lbl_ihlal_deger.configure(text="0")
        self.lbl_sure_deger.configure(text="00:00:00")
        self.lbl_durum_deger.configure(text="BEKLEMEDE")
        self.kart_durum.configure(fg_color="#1E8449") 
        
        # --- YENİ: Grafiği Tamamen Sıfırlama ---
        if hasattr(self, 'risk_verisi'):
            self.risk_verisi = [10] * self.veri_uzunlugu
            self.cizgi.set_ydata(self.risk_verisi)
            self.cizgi.set_color('#3498db')
            self.canvas.draw()

    def kirmizi_parlama_ekle(self, kare):
        yukseklik, genislik = kare.shape[:2]
        parlama_katmani = kare.copy()
        
        # 1. DİNAMİK KALINLIK: Görüntünün boyutuna göre her zaman %3 oranında ince şerit
        x_kalinlik = max(5, int(genislik * 0.03)) 
        y_kalinlik = max(5, int(yukseklik * 0.03))
        
        # Çerçeveleri çiziyoruz
        cv2.rectangle(parlama_katmani, (0, 0), (genislik, y_kalinlik), (0, 0, 255), -1)
        cv2.rectangle(parlama_katmani, (0, yukseklik - y_kalinlik), (genislik, yukseklik), (0, 0, 255), -1)
        cv2.rectangle(parlama_katmani, (0, 0), (x_kalinlik, yukseklik), (0, 0, 255), -1)
        cv2.rectangle(parlama_katmani, (genislik - x_kalinlik, 0), (genislik, yukseklik), (0, 0, 255), -1)
        
        # 2. CANLI KIRMIZI EFEKTİ: 
        # Orijinal görüntüyü %20, Kırmızı katmanı %80 baskın yapıyoruz. 
        # (Orta kısımlar 0.2 + 0.8 = 1.0 ile tamamen orijinal kalır, kenarlar capcanlı kırmızı olur)
        sonuc_karesi = cv2.addWeighted(kare, 0.2, parlama_katmani, 0.8, 0)
        
        return sonuc_karesi

    def video_guncelle(self):
        if self.cap is not None and self.cap.isOpened():
            ret, kare = self.cap.read()
            if ret:
                try:
                    ihlal = None
                    ui_verileri = {}
                    
                    if self.aktif_mod == "ofis":
                        kare, ihlal, ui_verileri = self.ofis_motoru.kare_isle(kare)
                    elif self.aktif_mod == "fabrika":
                        kare, ihlal, ui_verileri = self.fabrika_motoru.kare_isle(kare)
                        
                    # Kartları Güncelle
                    if ui_verileri:
                        self.lbl_skor_deger.configure(text=ui_verileri.get("skor", "-"))
                        self.lbl_tasima_deger.configure(text=ui_verileri.get("tasima", "-"))
                        
                        if self.aktif_mod == "ofis":
                            self.lbl_detay_deger.configure(text=f"Açı: {ui_verileri.get('aci', '-')}° | Mesafe: {ui_verileri.get('mesafe', '-')}px")
                        else:
                            self.lbl_detay_deger.configure(text=ui_verileri.get("detay", "-"))
                            
                        uyari_metni = ui_verileri.get("uyari", "GÜVENLİ")
                        self.lbl_uyari_deger.configure(text=uyari_metni)
                        
                        if uyari_metni == "GÜVENLİ":
                            self.kart_uyari.configure(fg_color="#27AE60") 
                        elif uyari_metni == "İnsan Tespit Edilemedi":
                            self.kart_uyari.configure(fg_color="#7F8C8D") 
                        else:
                            self.kart_uyari.configure(fg_color="#C0392B") 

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
                        self.cizgi.set_color('#e74c3c') 
                        
                        # --- YENİ: EŞİK KONTROLÜ VE SESLİ UYARI TETİKLEMESİ ---
                        sinir_deger = 130 if self.aktif_mod == "ofis" else 45
                        if guncel_deger > sinir_deger:
                            if self.aktif_mod == "ofis" and hasattr(self.ofis_motoru, 'ses_asistani'):
                                # Ofis motorundaki ses nesnesini tetikle (Cooldown koruması zaten motor içinde var)
                                pass # Sesli uyarı motor içinde tetikleniyor zaten, burada sadece çizgi eşiği kontrol ediyoruz
                            elif self.aktif_mod == "fabrika" and hasattr(self.fabrika_motoru, 'ses_sistemi'):
                                pass
                        # ----------------------------------------------------
                        
                        if ihlal != self.aktif_uyari:
                            self.toplam_ihlal_sayisi += 1
                            self.lbl_ihlal_deger.configure(text=str(self.toplam_ihlal_sayisi))
                            self.aktif_uyari = ihlal
                    else:
                        self.aktif_uyari = None
                        if self.aktif_mod == "ofis":
                            hedef_deger = random.randint(90, 105) 
                        else:
                            hedef_deger = random.randint(5, 15)   
                            
                        guncel_deger += (hedef_deger - guncel_deger) * 0.2 
                        self.cizgi.set_color('#3498db') 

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
        
        # Aktif moda göre pencere başlığını güncelliyoruz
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
                    kayit_modu = satir[1] # CSV'deki mod: "Ofis" veya "Fabrika"
                    tehlike = satir[2] 
                    
                    # FİLTRELEME: Eğer aktif mod ile kayıt modu uyuşmuyorsa, bu satırı atla!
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