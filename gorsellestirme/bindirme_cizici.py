import cv2


class BindirmeCizici:
    """Kare uzerine metin/kutu ciziminden sorumlu yardimci sinif."""

    @staticmethod
    def risk_rengini_al(risk_seviyesi):
        # Renk kodlamasi: (B, G, R) formatinda
        if risk_seviyesi == "GUVENLI":
            return (0, 255, 0)      # Yesil
        elif risk_seviyesi == "ORTA_RISK":
            return (0, 255, 255)    # Sari
        else:
            return (0, 0, 255)      # Kirmizi

    @staticmethod
    def aci_metni_ciz(kare, piksel_x, piksel_y, aci_degeri, risk_seviyesi, analizor_turu):
        renk = BindirmeCizici.risk_rengini_al(risk_seviyesi)
        metin = f"{int(aci_degeri)} derece" if analizor_turu == "MASA_KAMBUR" else f"{int(aci_degeri)}"

        # DUZELTME: font 0.6/kalinlik 2 -> 0.5/kalinlik 1. Eklem uzerindeki
        # aci etiketleri artik daha kucuk ve daha az goz yorucu (istek: "cok
        # buyuk olmayan" yazilar).
        cv2.putText(
            kare, metin, (piksel_x + 10, piksel_y - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, renk, 1, cv2.LINE_AA,
        )
        return kare

    @staticmethod
    def kutu_metni_ciz(kare, metin, x, ust_y, font_olcegi=0.5, renk=(255, 255, 255),
                        kalinlik=1, dolgu=4, sagdan_hizala=False):
        """
        Otomatik genislikte (metne gore), arka plani siyah dolgulu tek
        satirlik bir bilgi kutusu cizer. Boylece uzun bir metin ekranin
        yarisini kaplamaz, kisa bir metin de gereksiz genis bir kutuya
        sahip olmaz.

        Donen deger: bir alttaki kutunun baslayabilecegi Y koordinati
        (dikey istifleme / kose bazli yerlesim icin kullanilir).
        """
        font = cv2.FONT_HERSHEY_SIMPLEX
        (yazi_genisligi, yazi_yuksekligi), taban_cizgisi = cv2.getTextSize(metin, font, font_olcegi, kalinlik)

        kutu_genislik = yazi_genisligi + (2 * dolgu)
        kutu_yuksekligi = yazi_yuksekligi + taban_cizgisi + (2 * dolgu)

        x_baslangic = (x - kutu_genislik) if sagdan_hizala else x
        alt_y = ust_y + kutu_yuksekligi

        cv2.rectangle(kare, (x_baslangic, ust_y), (x_baslangic + kutu_genislik, alt_y), (0, 0, 0), -1)
        metin_y = alt_y - dolgu - taban_cizgisi
        cv2.putText(kare, metin, (x_baslangic + dolgu, metin_y), font, font_olcegi, renk, kalinlik, cv2.LINE_AA)

        return alt_y