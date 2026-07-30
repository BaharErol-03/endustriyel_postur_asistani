import cv2

class BindirmeCizici:
    @staticmethod
    def risk_rengini_al(risk_seviyesi):
        # Renk kodlaması: (B, G, R) formatında
        if risk_seviyesi == "GUVENLI":
            return (0, 255, 0)      # Yeşil
        elif risk_seviyesi == "ORTA_RISK":
            return (0, 255, 255)    # Sarı (Cyan/Sarı - OpenCV BGR olduğu için bu sarıdır)
        else:
            return (0, 0, 255)      # Kırmızı

    @staticmethod
    def aci_metni_ciz(kare, piksel_x, piksel_y, aci_degeri, risk_seviyesi, analizor_turu):
        renk = BindirmeCizici.risk_rengini_al(risk_seviyesi)
        
        if analizor_turu == "MASA_KAMBUR":
            metin = f"{int(aci_degeri)} Derece"
        else:
            metin = f"{int(aci_degeri)}"
            
        cv2.putText(kare, metin, (piksel_x + 10, piksel_y - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
        return kare