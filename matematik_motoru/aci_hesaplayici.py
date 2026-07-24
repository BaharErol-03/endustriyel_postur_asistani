import math

def uc_noktadan_aci_hesapla(nokta1, nokta2, nokta3):
    """
    Üç nokta arasındaki açıyı derece cinsinden hesaplar.
    nokta2 her zaman açının merkezidir (köşe noktası).
    Örn: omuz(nokta1) -> dirsek(nokta2) -> bilek(nokta3)
    """
    # 1. Koordinatları ayrıştırıyoruz
    x1, y1 = nokta1
    x2, y2 = nokta2
    x3, y3 = nokta3
    
    # 2. İki doğrunun X ekseniyle yaptığı açıyı radyan cinsinden bulup birbirinden çıkarıyoruz
    radyan = math.atan2(y3 - y2, x3 - x2) - math.atan2(y1 - y2, x1 - x2)
    
    # 3. Radyanı dereceye çeviriyoruz ve mutlak değerini alıyoruz (negatif açı istemiyoruz)
    aci = abs(radyan * (180.0 / math.pi))
    
    # 4. İnsan eklemleri (iç açılar) anatomik olarak 180 dereceden büyük olamaz
    # Eğer sonuç dış açıyı verirse, 360'tan çıkararak iç açıyı buluyoruz
    if aci > 180.0:
        aci = 360.0 - aci
        
    return aci