from analizciler.temel_analizci import TemelAnalizci, AnalizSonucu

class TekrarliHareketTakipcisi(TemelAnalizci):
    def __init__(self, esik_acisi=90.0):
        # Varsayılan olarak kolun 90 dereceden fazla bükülmesini 1 hareket sayacağız
        self.esik_acisi = esik_acisi
        
        # Sağ ve sol kolun birbirine karışmaması için hafızayı bir sözlükte tutuyoruz
        self.durumlar = {} 
        
    def analiz_et(self, bolge_adi: str, mevcut_aci: float) -> AnalizSonucu:
        """
        Açının zaman içinde belirlenen eşiği aşıp inmediğini sayan durum makinesi.
        """
        # Eğer bu bölge (örn: Sol Kol) hafızada yoksa, sıfırdan ekle
        if bolge_adi not in self.durumlar:
            self.durumlar[bolge_adi] = {"tekrar_sayisi": 0, "esik_asildi_mi": False}
            
        durum = self.durumlar[bolge_adi]
        
        # Kural: Kol büküldükçe açı küçülür. 
        # Eğer açı eşiğin altına indiyse VE daha önce sayılmadıysa:
        if mevcut_aci < self.esik_acisi and not durum["esik_asildi_mi"]:
            durum["esik_asildi_mi"] = True
            durum["tekrar_sayisi"] += 1
            
        # Eğer kol tekrar düzleştiyse (açı büyüdüyse), sayacı serbest bırak (yeni harekete hazır ol)
        elif mevcut_aci >= self.esik_acisi and durum["esik_asildi_mi"]:
            durum["esik_asildi_mi"] = False
            
        tekrar = durum["tekrar_sayisi"]
        
        # Test amaçlı risk kuralı: 5 tekrardan fazlası yorucudur
        if tekrar < 5:
            risk = "GUVENLI"
        elif 5 <= tekrar < 10:
            risk = "ORTA_RISK"
        else:
            risk = "YUKSEK_RISK"
            
        return AnalizSonucu(
            bolge=bolge_adi,
            aci_degeri=tekrar, # Ekrana açı yerine sayacı basacağız
            risk_seviyesi=risk,
            mesaj=f"Toplam Tekrar: {tekrar}"
        )