import customtkinter as ctk

# Arayüz genel ayarları
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class ISGArayuzu(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Ana Pencere (Kasa) Ayarları
        self.title("İSG Postür ve Ergonomi Asistanı")
        self.geometry("900x600") # Dashboard için pencereyi biraz büyüttük
        
        # O an ekranda olan çerçeveyi takip etmek için bir değişken
        self.aktif_cerceve = None

        # Uygulama açıldığında ilk olarak Ana Menüyü göster
        self.ana_menuyu_goster()

    def cerceveyi_temizle(self):
        """Ekranda şu an açık olan bir çerçeve varsa onu yok eder (siler)."""
        if self.aktif_cerceve is not None:
            self.aktif_cerceve.destroy()

    def ana_menuyu_goster(self):
        self.cerceveyi_temizle() # Önce ekranı temizle
        
        # Ana Menü Çerçevesini Oluştur
        self.aktif_cerceve = ctk.CTkFrame(self, fg_color="transparent")
        self.aktif_cerceve.pack(fill="both", expand=True, padx=20, pady=20)

        # Başlık
        baslik = ctk.CTkLabel(self.aktif_cerceve, text="İSG Kurulum ve Yönetim Paneli", font=("Helvetica", 24, "bold"))
        baslik.pack(pady=(50, 40))

        # 🏭 Fabrika Modu Butonu
        btn_fabrika = ctk.CTkButton(self.aktif_cerceve, 
                                    text="🏭 Fabrika Dashboard'una Git", 
                                    font=("Helvetica", 16, "bold"), 
                                    height=50, width=300,
                                    command=self.fabrika_dashboard_goster)
        btn_fabrika.pack(pady=15)

        # 💻 Ofis Modu Butonu
        btn_ofis = ctk.CTkButton(self.aktif_cerceve, 
                                 text="💻 Ofis Dashboard'una Git", 
                                 font=("Helvetica", 16, "bold"), 
                                 height=50, width=300,
                                 command=self.ofis_dashboard_goster)
        btn_ofis.pack(pady=15)

    def ofis_dashboard_goster(self):
        self.cerceveyi_temizle() # Ana menüyü sil
        
        # Ofis Dashboard Çerçevesini Oluştur
        self.aktif_cerceve = ctk.CTkFrame(self)
        self.aktif_cerceve.pack(fill="both", expand=True, padx=10, pady=10)
        
        baslik = ctk.CTkLabel(self.aktif_cerceve, text="💻 Ofis İSG Dashboard", font=("Helvetica", 20, "bold"))
        baslik.pack(pady=20)
        
        bilgi = ctk.CTkLabel(self.aktif_cerceve, text="(Buraya kamera akışı ve RULA skor tabloları gelecek)")
        bilgi.pack(pady=40)
        
        # Geri Dön Butonu
        btn_geri = ctk.CTkButton(self.aktif_cerceve, text="⬅ Ana Menüye Dön", command=self.ana_menuyu_goster)
        btn_geri.pack(side="bottom", pady=20)

    def fabrika_dashboard_goster(self):
        self.cerceveyi_temizle() # Ana menüyü sil
        
        # Fabrika Dashboard Çerçevesini Oluştur
        self.aktif_cerceve = ctk.CTkFrame(self)
        self.aktif_cerceve.pack(fill="both", expand=True, padx=10, pady=10)
        
        baslik = ctk.CTkLabel(self.aktif_cerceve, text="🏭 Fabrika İSG Dashboard", font=("Helvetica", 20, "bold"))
        baslik.pack(pady=20)
        
        bilgi = ctk.CTkLabel(self.aktif_cerceve, text="(Buraya üretim hattı analizleri ve kanıt fotoğrafları gelecek)")
        bilgi.pack(pady=40)
        
        # Geri Dön Butonu
        btn_geri = ctk.CTkButton(self.aktif_cerceve, text="⬅ Ana Menüye Dön", command=self.ana_menuyu_goster)
        btn_geri.pack(side="bottom", pady=20)

if __name__ == "__main__":
    app = ISGArayuzu()
    app.mainloop()