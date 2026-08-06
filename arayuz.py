import customtkinter as ctk
import cv2
from PIL import Image
from orkestrasyon.ofis_modu_hatti import OfisModuHatti # Arka plan motorumuzu içeri alıyoruz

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
        self.aktif_mod = None # Hangi modun çalıştığını takip edeceğiz
        
        # Ofis Motorunu Başlat (Kamera açmadan, sadece analiz modülü olarak)
        self.ofis_motoru = OfisModuHatti() 

        self.sol_menu_olustur()
        self.ana_ekran_olustur()

    def sol_menu_olustur(self):
        self.sol_frame = ctk.CTkFrame(self, width=250, corner_radius=0)
        self.sol_frame.grid(row=0, column=0, sticky="nsew")
        self.sol_frame.grid_rowconfigure(4, weight=1)

        self.baslik_label = ctk.CTkLabel(self.sol_frame, text="İSG Asistanı\nKontrol Paneli", 
                                         font=ctk.CTkFont(size=20, weight="bold"))
        self.baslik_label.grid(row=0, column=0, padx=20, pady=(20, 30))

        self.btn_fabrika = ctk.CTkButton(self.sol_frame, text="🏭 Fabrika Modu (Yakında)", height=40, state="disabled")
        self.btn_fabrika.grid(row=1, column=0, padx=20, pady=10)

        # Ofis Modu butonuna görev atıyoruz
        self.btn_ofis = ctk.CTkButton(self.sol_frame, text="💻 Ofis Modunu Başlat", height=40,
                                      command=self.ofis_modunu_baslat)
        self.btn_ofis.grid(row=2, column=0, padx=20, pady=10)

        self.btn_durdur = ctk.CTkButton(self.sol_frame, text="⏹️ Sistemi Durdur", 
                                        height=40, fg_color="#c0392b", hover_color="#922b21",
                                        command=self.sistemi_durdur)
        self.btn_durdur.grid(row=3, column=0, padx=20, pady=10)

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
            
            self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) 
            if not self.cap.isOpened():
                self.cap = cv2.VideoCapture(0) 
                
            self.video_guncelle()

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
                    if self.aktif_mod == "ofis":
                        kare, ihlal = self.ofis_motoru.kare_isle(kare)
                        if ihlal: 
                            self.log_yaz(f"⚠️ {ihlal}")

                    kare_rgb = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
                    img = Image.fromarray(kare_rgb)
                    
                    self.guncel_kare = ctk.CTkImage(light_image=img, dark_image=img, size=(640, 480))
                    self.kamera_label.configure(image=self.guncel_kare, text="")
                
                except Exception as e:
                    self.log_yaz(f"MOTOR HATASI: {e}")
                
            self.after(15, self.video_guncelle)

if __name__ == "__main__":
    uygulama = ISGArayuz()
    uygulama.mainloop()