import time

class NesneTasimaTakipcisi:
    def __init__(self):
        self.durum = "BEKLIYOR"
        self.tekrar_sayisi = 0
        self.islem_baslangic_zamani = None
        self.gecmis_sureler = []
        
        # Filtreyi 5'ten 10 kareye çıkarıyoruz (daha pürüzsüz açı için)
        self.aci_gecmisi = []
        
        # Çift saymayı engellemek için Cooldown (Bekleme) süresi
        self.son_islem_bitis_zamani = 0 

    def analiz_et(self, ham_bel_acisi):
        simdiki_zaman = time.time()
        mesaj = ""

        # Gelen açıyı 10 karelik filtreye sokuyoruz
        self.aci_gecmisi.append(ham_bel_acisi)
        if len(self.aci_gecmisi) > 10:
            self.aci_gecmisi.pop(0)
        
        bel_acisi = sum(self.aci_gecmisi) / len(self.aci_gecmisi)

        # COOLDOWN KONTROLÜ: Bir işlem bittikten sonra 1.5 saniye boyunca yeni işlem sayılamaz!
        # Bu sayede eğilirken ve kalkarken yaşanan o "çift sayma" hatası tamamen yok olur.
        if simdiki_zaman - self.son_islem_bitis_zamani < 1.5:
            return {
                "tekrar_sayisi": self.tekrar_sayisi,
                "durum": "COOLDOWN (BEKLEMEDE)",
                "mesaj": "Yeni islem bekleniyor...",
                "ortalama_sure": self.ortalama_sure_hesapla()
            }

        # 1. Aşama: Eğilme barajını 45 yapıyoruz.
        if self.durum == "BEKLIYOR" and bel_acisi > 70:
            self.durum = "EGILDI"
            self.islem_baslangic_zamani = simdiki_zaman
            mesaj = "Nesne aliniyor..."

        # 2. Aşama: Dikleşme barajını 20 yapıyoruz.
        elif self.durum == "EGILDI" and bel_acisi < 39:
            if self.islem_baslangic_zamani:
                gecen_sure = simdiki_zaman - self.islem_baslangic_zamani
                
                # GERÇEKLİK KONTROLÜ: Yerden bir şey alıp masaya koymak en az 1 saniye sürer.
                # Eğer 1 saniyeden kısaysa bu kameranın titreme hatasıdır, sayma!
                if gecen_sure > 1.0:
                    self.gecmis_sureler.append(gecen_sure)
                    self.tekrar_sayisi += 1
                    self.son_islem_bitis_zamani = simdiki_zaman  # Cooldown'ı başlat!
                    mesaj = f"Islem tamam! Sure: {gecen_sure:.1f}s"
                
                # Durumu sıfırla
                self.durum = "BEKLIYOR"
                self.islem_baslangic_zamani = None

        print(f"Ortalama Açı: {bel_acisi:.1f} | Durum: {self.durum} | Sayaç: {self.tekrar_sayisi}")

        return {
            "tekrar_sayisi": self.tekrar_sayisi,
            "durum": self.durum,
            "mesaj": mesaj,
            "ortalama_sure": self.ortalama_sure_hesapla()
        }

    def ortalama_sure_hesapla(self):
        if not self.gecmis_sureler:
            return 0.0
        return sum(self.gecmis_sureler) / len(self.gecmis_sureler)