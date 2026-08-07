import customtkinter as ctk
import cv2
import os
import csv
from PIL import Image
from orkestrasyon.ofis_modu_hatti import OfisModuHatti
from orkestrasyon.fabrika_modu_hatti import FabrikaModuHatti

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
        self.ana_frame.grid_rowconfigure(0, weight=3)
        self.ana_frame.grid_rowconfigure(1, weight=1)
        self.ana_frame.grid_columnconfigure(0, weight=1)

        self.kamera_label = ctk.CTkLabel(self.ana_frame, text="Kamera Akışı Bekleniyor...", 
                                         font=ctk.CTkFont(size=18), bg_color="#2c3e50", corner_radius=10)
        self.kamera_label.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="nsew")

        self.log_kutusu = ctk.CTkTextbox(self.ana_frame, font=ctk.CTkFont(size=14))
        self.log_kutusu.grid(row=1, column=0, padx=10, pady=(5, 10), sticky="nsew")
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
            self.video_guncelle()
        else:
            self.aktif_mod = "ofis"
            self.log_yaz(">>> Mod Değiştirildi: Ofis Modu")

    def fabrika_modunu_baslat(self):
        if self.cap is None:
            self.log_yaz(">>> Fabrika Modu Yapay Zeka Motoru Aktifleştirildi.")
            self.aktif_mod = "fabrika"
            self.cap = cv2.VideoCapture("test_video.mp4", cv2.CAP_DSHOW) 
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture("test_video.mp4")
            self.video_guncelle()
        else:
            self.aktif_mod = "fabrika"
            self.log_yaz(">>> Mod Değiştirildi: Fabrika Modu")

    def sistemi_durdur(self):
        self.log_yaz("Sistem durduruldu. Beklemede.")
        self.aktif_mod = None
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        self.kamera_label.configure(image="", text="Kamera Akışı Bekleniyor...")

    def video_guncelle(self):
        if self.cap is not None and self.cap.isOpened():
            ret, kare = self.cap.read()
            if ret:
                try:
                    ihlal = None
                    
                    if self.aktif_mod == "ofis":
                        kare, ihlal = self.ofis_motoru.kare_isle(kare)
                    elif self.aktif_mod == "fabrika":
                        kare, ihlal = self.fabrika_motoru.kare_isle(kare)
                        
                    if ihlal: 
                        self.log_yaz(f"⚠️ {ihlal}")

                    kare_rgb = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(kare_rgb)
                    
                    self.guncel_kare = ctk.CTkImage(light_image=img, dark_image=img, size=(640, 480))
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