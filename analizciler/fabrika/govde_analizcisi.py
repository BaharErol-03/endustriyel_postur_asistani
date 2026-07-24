from analizciler.temel_analizci import TemelAnalizci, AnalizSonucu

class GovdeAnalizcisi(TemelAnalizci):
    def analiz_et(self, bolge_adi: str, dikey_egim_acisi: float) -> AnalizSonucu:
        """
        Gövdenin dikey eksenden ne kadar saptığını değerlendirir.
        0 derece: Tam dik duruş
        90 derece: Yere tam paralel eğilme
        """
        # Açı direkt olarak eğilme miktarını temsil ediyor
        if dikey_egim_acisi <= 20:
            risk = "GUVENLI"
            mesaj = "Dik durus"
        elif 20 < dikey_egim_acisi <= 60:
            risk = "ORTA_RISK"
            mesaj = "Bel hafif bukulmus"
        else:
            risk = "YUKSEK_RISK"
            mesaj = "Tehlikeli bel bukulmesi!"
            
        return AnalizSonucu(
            bolge=bolge_adi,
            aci_degeri=dikey_egim_acisi, 
            risk_seviyesi=risk,
            mesaj=mesaj
        )