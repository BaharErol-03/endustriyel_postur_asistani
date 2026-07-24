from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class AnalizSonucu:
    """Tüm analizörlerin ortak olarak döndüreceği standart veri yapısı"""
    bolge: str             # Örn: "Sol Kol", "Gövde"
    aci_degeri: float      # Örn: 87.5
    risk_seviyesi: str     # "GUVENLI", "ORTA_RISK", "YUKSEK_RISK"
    mesaj: str             # Örn: "Kol açısı normal", "Dirsek fazla bükülü!"

class TemelAnalizci(ABC):
    """
    Tüm bölgesel analizörlerin uymak zorunda olduğu standart şablon.
    """
    
    @abstractmethod
    def analiz_et(self, *args, **kwargs) -> AnalizSonucu:
        """
        Bu fonksiyonu miras alan her alt sınıf kendi iş kuralını (RULA/REBA) yazmak zorundadır.
        Her zaman bir 'AnalizSonucu' nesnesi döndürmelidir.
        """
        pass