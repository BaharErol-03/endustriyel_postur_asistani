from analizciler.temel_analizci import TemelAnalizci, AnalizSonucu

class KolYukuAnalizcisi(TemelAnalizci):
    def analiz_et(self, bolge_adi: str, dirsek_acisi: float) -> AnalizSonucu:
        """
        Dirsek açısını ergonomi literatürüne (RULA) göre değerlendirir.
        Kural: 
        60 ile 100 derece arası ideal çalışma açısıdır (Güvenli).
        100 ile 150 derece arası kolların uzatıldığı yorucu bölgedir (Orta Risk).
        60 altı (çok bükülü) veya 150 üstü (tam gergin) tehlikelidir (Yüksek Risk).
        """
        if 60 <= dirsek_acisi <= 100:
            risk = "GUVENLI"
            mesaj = "Aci ideal aralikta"
        elif 100 < dirsek_acisi <= 150:
            risk = "ORTA_RISK"
            mesaj = "Kol fazla uzanmis"
        else:
            risk = "YUKSEK_RISK"
            mesaj = "Riskli aci! Kol cok gergin"
            
        return AnalizSonucu(
            bolge=bolge_adi,
            aci_degeri=dirsek_acisi,
            risk_seviyesi=risk,
            mesaj=mesaj
        )