import cv2
import math
from cekirdek.kamera_akisi import KameraAkisi
from cekirdek.poz_tahminci import PozTahminci
from cekirdek.nokta_semasi import Nokta, guvenilir_mi
from matematik_motoru.aci_hesaplayici import uc_noktadan_aci_hesapla
from analizciler.skorlama.reba_skorlayici import REBASkorlayici
from analizciler.skorlama.rula_skorlayici import RULASkorlayici
from analizciler.fabrika.nesne_tasima_takipcisi import NesneTasimaTakipcisi
from analizciler.guvenlik.kkd_kontrolcusu import KKDKontrolcusu
from servisler.veri_kaydedici import VeriKaydedici
from gorsellestirme.bindirme_cizici import BindirmeCizici
from gorsellestirme.uyari_yigini_yoneticisi import UyariYiginiYoneticisi
from orkestrasyon.sesli_uyari import SesliUyari


class FabrikaModuHatti:
    ASIRI_UZANMA_ACI_ESIGI = 155          # derece; kolun ne kadar duz olmasi gerektigi
    ASIRI_UZANMA_YATAY_ORAN = 0.55        # bilek-omuz yatay mesafesi / govde yuksekligi
    OMUZ_ASIMETRI_ORTA_ESIK = 10          # derece
    OMUZ_ASIMETRI_YUKSEK_ESIK = 20        # derece
    VARSAYILAN_TASIMA_YUK_SKORU = 1       # REBA: 0=<5kg, 1=5-10kg, 2=>10kg (tahmini)

    def __init__(self, video_kaynagi="test_video.mp4", kirpma_piksel=(370, 1224, 171, 611), goster_genislik=520):
        self.kamera = KameraAkisi(kaynak=video_kaynagi)
        self.tahminci = PozTahminci()

        self.reba_hesaplayici = REBASkorlayici()
        self.rula_hesaplayici = RULASkorlayici()

        self.tasima_takipcisi = NesneTasimaTakipcisi()
        self.kkd = KKDKontrolcusu()

        self.kaydedici = VeriKaydedici()
        self.uyari_yoneticisi = UyariYiginiYoneticisi(gosterim_suresi=3.0)
        self.ses_sistemi = SesliUyari()

        self.video_kaynagi = video_kaynagi
        self.hedef_bitis_karesi = self._bitis_karesini_hesapla()

        self.kirpma_piksel = kirpma_piksel
        self.goster_genislik = goster_genislik

        self.son_kayit_zamani_uzanma = 0
        self.son_kayit_zamani_govde = 0
        self.kayit_cooldown_saniye = 3.0

        self.hesaplanacak_bolgeler = [
            ("Sol Kol", Nokta.SOL_OMUZ, Nokta.SOL_DIRSEK, Nokta.SOL_EL_BILEGI, "KOL"),
            ("Sag Kol", Nokta.SAG_OMUZ, Nokta.SAG_DIRSEK, Nokta.SAG_EL_BILEGI, "KOL"),
            ("Omuz Asimetrisi", Nokta.SAG_OMUZ, Nokta.SOL_OMUZ, Nokta.SOL_OMUZ, "ASIMETRI"),
            ("Ayakta Bel", Nokta.SOL_OMUZ, Nokta.SOL_KALCA, Nokta.SOL_KALCA, "AYAKTA_BEL"),
        ]

        cv2.namedWindow("Ergonomi Asistani - Birlesik Hat", cv2.WINDOW_NORMAL)

    def _guvenli_kirp(self, kare):
        if not self.kirpma_piksel:
            return kare

        yukseklik, genislik = kare.shape[:2]
        ust, alt, sol, sag = self.kirpma_piksel
        y1 = max(0, min(ust, yukseklik))
        y2 = max(0, min(alt, yukseklik))
        x1 = max(0, min(sol, genislik))
        x2 = max(0, min(sag, genislik))

        if y2 <= y1 or x2 <= x1:
            return kare
        return kare[y1:y2, x1:x2]

    def aci_hesapla(self, a, b, c):
        return uc_noktadan_aci_hesapla(a, b, c)

    def _bitis_karesini_hesapla(self):
        gecici_cap = cv2.VideoCapture(self.video_kaynagi)
        fps = gecici_cap.get(cv2.CAP_PROP_FPS)
        toplam_kare = gecici_cap.get(cv2.CAP_PROP_FRAME_COUNT)
        gecici_cap.release()
        return toplam_kare - (fps * 3) if fps > 0 else float("inf")

    def _tek_satira_sigan_olcegi_bul(self, metin, maks_genislik, baslangic_olcek, kalinlik, min_olcek=0.32):
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        olcek = baslangic_olcek
        while olcek > min_olcek:
            (genislik_px, _), _ = cv2.getTextSize(metin, font, olcek, kalinlik)
            if genislik_px <= maks_genislik:
                return olcek
            olcek -= 0.03
        return min_olcek

    def _bilgi_kutusu_ciz(self, kare, metin, x, ust_y, kutu_genislik, font_olcegi, renk, kalinlik=2, dolgu=6):
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        uygun_olcek = self._tek_satira_sigan_olcegi_bul(metin, kutu_genislik - (2 * dolgu), font_olcegi, kalinlik)
        (_, yazi_yuksekligi), taban_cizgisi = cv2.getTextSize(metin, font, uygun_olcek, kalinlik)

        kutu_yuksekligi = yazi_yuksekligi + taban_cizgisi + (2 * dolgu)
        alt_y = ust_y + kutu_yuksekligi

        cv2.rectangle(kare, (x, ust_y), (x + kutu_genislik, alt_y), (0, 0, 0), -1)
        metin_y = alt_y - dolgu - taban_cizgisi
        cv2.putText(kare, metin, (x + dolgu, metin_y), font, uygun_olcek, renk, kalinlik)

        return alt_y

    def calistir(self):
        print("Birlesik Hat Baslatiliyor... REBA, RULA, Nesne Tasima ve KKD Kontrolu aktif.")
        islenen_kare_sayisi = 0

        while True:
            basarili, kare = self.kamera.kare_oku()
            islenen_kare_sayisi += 1

            if not basarili or islenen_kare_sayisi >= self.hedef_bitis_karesi:
                self.kamera.serbest_birak()
                self.kamera = KameraAkisi(kaynak=self.video_kaynagi)
                islenen_kare_sayisi = 0
                continue

            kare = self._guvenli_kirp(kare)
            yukseklik, genislik, _ = kare.shape

            font_olcegi = max(0.45, min(0.7, genislik / 620))
            kenar_bosluk = int(genislik * 0.03)
            kutu_genislik = genislik - (2 * kenar_bosluk)

            kare, insan_var = self.kkd.kontrol_et(kare)

            sonuclar = self.tahminci.poz_bul(kare)
            kare = self.tahminci.cizim_yap(kare)

            reba_skorlar = {"ust_kol": 1, "alt_kol": 1, "bilek": 1, "boyun": 1, "govde": 1, "bacak": 1}
            rula_skorlar = {"ust_kol": 1, "alt_kol": 1, "bilek": 1, "bilek_bukulme": 1, "boyun": 1, "govde": 1, "bacak": 1}
            tasima_sonucu = {"tekrar_sayisi": 0, "ortalama_sure": 0.0, "mesaj": ""}

            reba_yuk_skoru_a = 0

            if sonuclar.pose_landmarks:
                landmarks = sonuclar.pose_landmarks.landmark

                for bolge_adi, n1_enum, merkez_enum, n3_enum, analizor_turu in self.hesaplanacak_bolgeler:
                    n1, merkez, n3 = landmarks[n1_enum.value], landmarks[merkez_enum.value], landmarks[n3_enum.value]

                    if guvenilir_mi(n1) and guvenilir_mi(merkez) and (guvenilir_mi(n3) or analizor_turu == "AYAKTA_BEL"):
                        p1, p2, p3 = (n1.x, n1.y), (merkez.x, merkez.y), (n3.x, n3.y)

                        risk_durumu = "GUVENLI"
                        gosterilecek_aci = 0

                        if analizor_turu == "KOL":
                            ust_kol_acisi = uc_noktadan_aci_hesapla((p1[0], p1[1] + 1.0), p1, p2)
                            gosterilecek_aci = ust_kol_acisi

                            if ust_kol_acisi <= 20:
                                ust_skor = 1
                            elif ust_kol_acisi <= 45:
                                ust_skor, risk_durumu = 2, "ORTA_RISK"
                            elif ust_kol_acisi <= 90:
                                ust_skor, risk_durumu = 3, "YUKSEK_RISK"
                            else:
                                ust_skor, risk_durumu = 4, "YUKSEK_RISK"

                            reba_skorlar["ust_kol"] = max(reba_skorlar["ust_kol"], ust_skor)

                        elif analizor_turu == "ASIMETRI":
                            aci = uc_noktadan_aci_hesapla(p1, p2, (p2[0] + 1.0, p2[1]))
                            if aci > 90:
                                aci = 180 - aci
                            gosterilecek_aci = aci

                            if aci > self.OMUZ_ASIMETRI_YUKSEK_ESIK:
                                reba_skorlar["govde"] = min(reba_skorlar["govde"] + 1, 6)
                                risk_durumu = "YUKSEK_RISK"
                                self.uyari_yoneticisi.uyari_ekle("DIKKAT! Omuz Asimetrisi!", risk_durumu)
                            elif aci > self.OMUZ_ASIMETRI_ORTA_ESIK:
                                risk_durumu = "ORTA_RISK"

                        elif analizor_turu == "AYAKTA_BEL":
                            bel_acisi = uc_noktadan_aci_hesapla(p1, p2, (p2[0], p2[1] - 1.0))
                            gosterilecek_aci = bel_acisi
                            tasima_sonucu = self.tasima_takipcisi.analiz_et(bel_acisi)

                            
                            if tasima_sonucu.get("tasima_devam_ediyor", False):
                                reba_yuk_skoru_a = self.VARSAYILAN_TASIMA_YUK_SKORU

                            if bel_acisi > 40:
                                risk_durumu = "ORTA_RISK" if bel_acisi < 70 else "YUKSEK_RISK"
                                self.uyari_yoneticisi.uyari_ekle("DIKKAT! Bel Bukulmesi!", risk_durumu)

                        kare = BindirmeCizici.aci_metni_ciz(
                            kare, int(merkez.x * genislik), int(merkez.y * yukseklik),
                            gosterilecek_aci, risk_durumu, analizor_turu,
                        )
                sol_omuz, sag_omuz = landmarks[Nokta.SOL_OMUZ.value], landmarks[Nokta.SAG_OMUZ.value]
                sag_dirsek = landmarks[Nokta.SAG_DIRSEK.value]
                sag_bilek = landmarks[Nokta.SAG_EL_BILEGI.value]
                sol_kalca = landmarks[Nokta.SOL_KALCA.value]

                if guvenilir_mi(sag_omuz) and guvenilir_mi(sag_dirsek) and guvenilir_mi(sag_bilek):
                    p1, p2, p3 = (sag_omuz.x, sag_omuz.y), (sag_dirsek.x, sag_dirsek.y), (sag_bilek.x, sag_bilek.y)
                    dirsek_acisi = self.aci_hesapla(p1, p2, p3)

                    govde_yuksekligi_px = abs(sol_omuz.y - sol_kalca.y) * yukseklik
                    yatay_uzaklik_px = abs(sag_bilek.x - sag_omuz.x) * genislik
                    yatay_oran = (yatay_uzaklik_px / govde_yuksekligi_px) if govde_yuksekligi_px > 0 else 0

                    kol_duz_mu = dirsek_acisi > self.ASIRI_UZANMA_ACI_ESIGI
                    yatay_uzanma_var_mi = yatay_oran > self.ASIRI_UZANMA_YATAY_ORAN

                    if kol_duz_mu and yatay_uzanma_var_mi:
                        rula_skorlar["alt_kol"] = 3
                        risk_durumu = "YUKSEK_RISK"

                        cv2.putText(
                            kare, "TEHLIKE: Asiri Uzanma!", (kenar_bosluk, int(yukseklik * 0.22)),
                            cv2.FONT_HERSHEY_SIMPLEX, font_olcegi + 0.2, (0, 0, 255), 2,
                        )

                        simdiki_zaman = cv2.getTickCount()
                        gecen_sure = (simdiki_zaman - self.son_kayit_zamani_uzanma) / cv2.getTickFrequency()

                        if gecen_sure > self.kayit_cooldown_saniye:
                            self.kaydedici.kaydet(
                                mod="OPERATOR", bolge="Kol_Uzanma", risk_seviyesi=risk_durumu,
                                aci_degeri=dirsek_acisi, skor=3, kare=kare,
                            )
                            self.ses_sistemi.uyar("Lutfen kollarinizi panellere asiri uzatmayin.")
                            self.son_kayit_zamani_uzanma = simdiki_zaman

                        self.uyari_yoneticisi.uyari_ekle("DIKKAT! Panellere Asiri Uzanma!", risk_durumu)
                        kare = BindirmeCizici.aci_metni_ciz(
                            kare, int(sag_dirsek.x * genislik), int(sag_dirsek.y * yukseklik),
                            dirsek_acisi, risk_durumu, "UZANMA",
                        )

                if guvenilir_mi(sol_omuz) and guvenilir_mi(sag_omuz) and guvenilir_mi(sol_kalca):
                    omuz_genisligi = abs(sol_omuz.x - sag_omuz.x) * genislik
                    govde_yuksekligi = abs(sol_omuz.y - sol_kalca.y) * yukseklik

                    if govde_yuksekligi > 0:
                        donus_orani = omuz_genisligi / govde_yuksekligi

                        if donus_orani < 0.45:
                            rula_skorlar["govde"] = 4
                            risk_durumu = "YUKSEK_RISK"

                            simdiki_zaman = cv2.getTickCount()
                            gecen_sure = (simdiki_zaman - self.son_kayit_zamani_govde) / cv2.getTickFrequency()

                            if gecen_sure > self.kayit_cooldown_saniye:
                                self.kaydedici.kaydet(
                                    mod="OPERATOR", bolge="Govde_Donus", risk_seviyesi=risk_durumu,
                                    aci_degeri=donus_orani, skor=4, kare=kare,
                                )
                                self.ses_sistemi.uyar("Tehlikeli gövde dönüşü tespit edildi. Lütfen duruşunuzu düzeltin.")
                                self.son_kayit_zamani_govde = simdiki_zaman

                            self.uyari_yoneticisi.uyari_ekle("DIKKAT! Tehlikeli Gövde Dönüşü!", risk_durumu)

            reba_sonuc = self.reba_hesaplayici.hesapla(
                **reba_skorlar, yuk_skoru_a=reba_yuk_skoru_a, yuk_skoru_b=0, etkinlik_skoru=0
            )
            rula_sonuc = self.rula_hesaplayici.hesapla(
                **rula_skorlar, kas_kullanimi_a=1, guc_yuku_a=0, kas_kullanimi_b=0, guc_yuku_b=0
            )

            y_imleci = int(yukseklik * 0.03)
            bosluk_araligi = 4

            y_imleci = self._bilgi_kutusu_ciz(
                kare, f"REBA (Fabrika): {reba_sonuc['nihai_skor']} - {reba_sonuc['risk_etiketi']}",
                kenar_bosluk, y_imleci, kutu_genislik, font_olcegi, (255, 255, 255),
            )
            y_imleci += bosluk_araligi

            y_imleci = self._bilgi_kutusu_ciz(
                kare, f"RULA (Operator): {rula_sonuc['nihai_skor']} - {rula_sonuc['risk_etiketi']}",
                kenar_bosluk, y_imleci, kutu_genislik, font_olcegi, (255, 255, 255),
            )
            y_imleci += bosluk_araligi

            istatistik_metni = f"Tasima Sayisi: {tasima_sonucu['tekrar_sayisi']} | Ort. Sure: {tasima_sonucu['ortalama_sure']:.1f}s"
            y_imleci = self._bilgi_kutusu_ciz(
                kare, istatistik_metni, kenar_bosluk, y_imleci, kutu_genislik, font_olcegi - 0.05, (0, 255, 255),
            )
            y_imleci += bosluk_araligi

            kare = self.uyari_yoneticisi.uyarilari_ciz(kare)

            if self.goster_genislik and genislik > 0:
                olcek = self.goster_genislik / genislik
                gosterim_karesi = cv2.resize(kare, (self.goster_genislik, int(yukseklik * olcek)))
            else:
                gosterim_karesi = kare

            cv2.imshow("Ergonomi Asistani - Birlesik Hat", gosterim_karesi)

            if cv2.waitKey(30) & 0xFF == ord("q"):
                break

        self.kamera.serbest_birak()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    hat = FabrikaModuHatti("test_video.mp4")
    hat.calistir()