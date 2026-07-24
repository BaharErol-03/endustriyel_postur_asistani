from analizciler.temel_analizci import TemelAnalizci, AnalizSonucu

class OmuzAsimetriAnalizcisi(TemelAnalizci):
    def analiz_et(self, bolge_adi: str, omuz_egimi: float) -> AnalizSonucu:
        """
        İki omuz arasındaki yatay eğimi değerlendirir.
        0 derece tam hizalı (terazi) omuzları temsil eder.
        """
        if omuz_egimi <= 5:
            risk = "GUVENLI"
            mesaj = "Omuzlar hizali"
        elif 5 < omuz_egimi <= 15:
            risk = "ORTA_RISK"
            mesaj = "Hafif asimetrik durus"
        else:
            risk = "YUKSEK_RISK"
            mesaj = "Tehlikeli omuz asimetrisi!"
            
        return AnalizSonucu(
            bolge=bolge_adi,
            aci_degeri=omuz_egimi, 
            risk_seviyesi=risk,
            mesaj=mesaj
        )