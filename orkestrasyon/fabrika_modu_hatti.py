import cv2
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
    ASIRI_UZANMA_ACI_ESIGI = 155
    ASIRI_UZANMA_YATAY_ORAN = 0.55
    OMUZ_ASIMETRI_ORTA_ESIK = 10
    OMUZ_ASIMETRI_YUKSEK_ESIK = 20
    VARSAYILAN_TASIMA_YUK_SKORU = 1

    GOVDE_NOTR_ESIGI = 5
    GOVDE_HAFIF_RISK_ESIGI = 20
    GOVDE_YUKSEK_RISK_ESIGI = 60

    BOYUN_NOTR_ESIGI = 20
    BOYUN_YUKSEK_RISK_ESIGI = 45

    DIZ_FLEKSIYON_ORTA_ESIGI = 30
    DIZ_FLEKSIYON_YUKSEK_ESIGI = 60

    def __init__(self, kirpma_piksel=(), goster_genislik=520):  # test_video2 için kirpma_piksel=(370, 1224, 171, 611)
        # test_video3 için kirpma_piksel=()
        self.tahminci = PozTahminci()

        self.reba_hesaplayici = REBASkorlayici()
        self.rula_hesaplayici = RULASkorlayici()

        self.tasima_takipcisi = NesneTasimaTakipcisi()
        self.kkd = KKDKontrolcusu()

        self.kaydedici = VeriKaydedici()
        self.ses_sistemi = SesliUyari() 
        self.uyari_yoneticisi = UyariYiginiYoneticisi(gosterim_suresi=3.0)

        self.kirpma_piksel = kirpma_piksel
        self.goster_genislik = goster_genislik

        self.son_kayit_zamani_uzanma = 0
        self.son_kayit_zamani_govde = 0
        self.kayit_cooldown_saniye = 3.0

        self.aktif_senaryo = "YUKSEKTE_CALISMA"

        self._son_tasima_sonucu = {
            "tekrar_sayisi": 0, "durum": "BEKLIYOR", "tasima_devam_ediyor": False,
            "mesaj": "", "son_teknik": None, "ortalama_sure": 0.0,
        }

        self.hesaplanacak_bolgeler = [
            ("Sol Kol", Nokta.SOL_OMUZ, Nokta.SOL_DIRSEK, Nokta.SOL_EL_BILEGI, "KOL"),
            ("Sag Kol", Nokta.SAG_OMUZ, Nokta.SAG_DIRSEK, Nokta.SAG_EL_BILEGI, "KOL"),
            ("Ayakta Bel", Nokta.SOL_OMUZ, Nokta.SOL_KALCA, Nokta.SOL_KALCA, "AYAKTA_BEL"),
            ("Sol Diz", Nokta.SOL_KALCA, Nokta.SOL_DIZ, Nokta.SOL_AYAK_BILEGI, "DIZ"),
            ("Sag Diz", Nokta.SAG_KALCA, Nokta.SAG_DIZ, Nokta.SAG_AYAK_BILEGI, "DIZ"),
            ("Boyun", Nokta.SOL_KULAK, Nokta.SOL_OMUZ, Nokta.SOL_OMUZ, "BOYUN"),
            ("Omuz Asimetrisi", Nokta.SAG_OMUZ, Nokta.SOL_OMUZ, Nokta.SOL_OMUZ, "ASIMETRI"),
        ]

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

    def _bos_kare_bilgisi_ciz(self, kare, genislik):
        BindirmeCizici.kutu_metni_ciz(kare, "Kisi algilanmadi", 15, 15, 0.5, (0, 165, 255))
        return kare

    def kare_isle(self, kare):
        yakalanan_ihlaller = []

        ui_verileri = {
            "skor": "- / -",
            "tasima": "0 | 0.0s",
            "detay": "- / -",
            "uyari": "GÜVENLİ"
        }

        kare = self._guvenli_kirp(kare)
        yukseklik, genislik, _ = kare.shape

        kare, insan_var, kemer_var = self.kkd.kontrol_et(kare)

        if not insan_var:
            ui_verileri["uyari"] = "İnsan Tespit Edilemedi"
            return kare, None, ui_verileri
            
        # KEMER İHLALİ KONTROLÜ VE SESLİ UYARI
        if not kemer_var:
            yakalanan_ihlaller.append("Emniyet Kemeri Takılmadı!")
            
            simdiki_zaman = cv2.getTickCount()
            if not hasattr(self, 'son_kemer_uyari'): 
                self.son_kemer_uyari = 0
                
            if (simdiki_zaman - self.son_kemer_uyari) / cv2.getTickFrequency() > self.kayit_cooldown_saniye:
                self.kaydedici.kaydet(mod="FABRİKA", bolge="Gövde", risk_seviyesi="YUKSEK_RISK", aci_degeri=0, skor=5, kare=kare)
                self.son_kemer_uyari = simdiki_zaman

        sonuclar = self.tahminci.poz_bul(kare)
        kare = self.tahminci.cizim_yap(kare)

        reba_skorlar = {"ust_kol": 1, "alt_kol": 1, "bilek": 1, "boyun": 1, "govde": 1, "bacak": 1}
        rula_skorlar = {"ust_kol": 1, "alt_kol": 1, "bilek": 1, "bilek_bukulme": 1, "boyun": 1, "govde": 1, "bacak": 1}

        reba_yuk_skoru_a = 0
        govde_bukulme_var = False
        diz_fleksiyon_degerleri = []
        bel_acisi_ham = None
        diz_acilari_ham = []

        if sonuclar.pose_landmarks:
            landmarks = sonuclar.pose_landmarks.landmark

            for bolge_adi, n1_enum, merkez_enum, n3_enum, analizor_turu in self.hesaplanacak_bolgeler:
                n1, merkez, n3 = landmarks[n1_enum.value], landmarks[merkez_enum.value], landmarks[n3_enum.value]

                n1_gerekli = analizor_turu != "BOYUN"
                n3_gerekli = analizor_turu not in ("AYAKTA_BEL", "BOYUN")

                if not (guvenilir_mi(merkez) and (not n1_gerekli or guvenilir_mi(n1)) and (not n3_gerekli or guvenilir_mi(n3))):
                    continue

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
                        govde_bukulme_var = True
                        risk_durumu = "YUKSEK_RISK"
                        yakalanan_ihlaller.append("Omuz Asimetrisi!") # Uyarıyı listeye atıyoruz
                    elif aci > self.OMUZ_ASIMETRI_ORTA_ESIK:
                        risk_durumu = "ORTA_RISK"

                elif analizor_turu == "AYAKTA_BEL":
                    bel_acisi = uc_noktadan_aci_hesapla(p1, p2, (p2[0], p2[1] - 1.0))
                    gosterilecek_aci = bel_acisi
                    bel_acisi_ham = bel_acisi

                    if bel_acisi <= self.GOVDE_NOTR_ESIGI:
                        reba_skorlar["govde"] = max(reba_skorlar["govde"], 1)
                    elif bel_acisi <= self.GOVDE_HAFIF_RISK_ESIGI:
                        reba_skorlar["govde"] = max(reba_skorlar["govde"], 2)
                    elif bel_acisi <= self.GOVDE_YUKSEK_RISK_ESIGI:
                        reba_skorlar["govde"] = max(reba_skorlar["govde"], 3)
                        risk_durumu = "ORTA_RISK"
                        yakalanan_ihlaller.append("Bel Bükülmesi!")
                    else:
                        reba_skorlar["govde"] = max(reba_skorlar["govde"], 4)
                        risk_durumu = "YUKSEK_RISK"
                        yakalanan_ihlaller.append("Aşırı Bel Bükülmesi!")

                elif analizor_turu == "DIZ":
                    diz_acisi = uc_noktadan_aci_hesapla(p1, p2, p3) 
                    fleksiyon = max(0.0, 180 - diz_acisi)
                    diz_fleksiyon_degerleri.append(fleksiyon)
                    diz_acilari_ham.append(diz_acisi)
                    gosterilecek_aci = diz_acisi

                    if fleksiyon < self.DIZ_FLEKSIYON_ORTA_ESIGI:
                        risk_durumu = "GUVENLI"
                    elif fleksiyon < self.DIZ_FLEKSIYON_YUKSEK_ESIGI:
                        risk_durumu = "ORTA_RISK"
                    else:
                        risk_durumu = "YUKSEK_RISK"

                elif analizor_turu == "BOYUN":
                    kafa_noktasi = n1 if guvenilir_mi(n1) else landmarks[Nokta.BURUN.value]
                    if guvenilir_mi(kafa_noktasi):
                        kp = (kafa_noktasi.x, kafa_noktasi.y)
                        boyun_acisi = uc_noktadan_aci_hesapla(kp, p2, (p2[0], p2[1] - 1.0))
                        gosterilecek_aci = boyun_acisi

                        if boyun_acisi <= self.BOYUN_NOTR_ESIGI:
                            reba_skorlar["boyun"] = 1
                        else:
                            reba_skorlar["boyun"] = 2
                            risk_durumu = "ORTA_RISK" if boyun_acisi <= self.BOYUN_YUKSEK_RISK_ESIGI else "YUKSEK_RISK"
                    else:
                        continue  

            if govde_bukulme_var:
                reba_skorlar["govde"] = min(reba_skorlar["govde"] + 1, 6)

            if diz_fleksiyon_degerleri:
                en_yuksek_fleksiyon = max(diz_fleksiyon_degerleri)
                if en_yuksek_fleksiyon < self.DIZ_FLEKSIYON_ORTA_ESIGI:
                    reba_skorlar["bacak"] = 1
                elif en_yuksek_fleksiyon < self.DIZ_FLEKSIYON_YUKSEK_ESIGI:
                    reba_skorlar["bacak"] = 2
                else:
                    reba_skorlar["bacak"] = 3

            if bel_acisi_ham is not None:
                diz_ortalama_ham = (sum(diz_acilari_ham) / len(diz_acilari_ham)) if diz_acilari_ham else None
                
                # Sadece TASIMA senaryosu aktifse taşıma analizi yap
                if hasattr(self, 'aktif_senaryo') and self.aktif_senaryo == "TASIMA":
                    tasima_sonucu = self.tasima_takipcisi.analiz_et(bel_acisi_ham, diz_ortalama_ham)
                else:
                    tasima_sonucu = {"tekrar_sayisi": 0, "son_teknik": None, "ortalama_sure": 0.0}
                    
                self._son_tasima_sonucu = tasima_sonucu
                
                ui_verileri["detay"] = f"Bel: {int(bel_acisi_ham)}° | Diz: {int(diz_ortalama_ham) if diz_ortalama_ham else '-'}°"
            else:
                tasima_sonucu = self._son_tasima_sonucu

            if tasima_sonucu.get("tasima_devam_ediyor", False):
                reba_yuk_skoru_a = self.VARSAYILAN_TASIMA_YUK_SKORU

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
                    uzanma_risk_durumu = "YUKSEK_RISK"

                    simdiki_zaman = cv2.getTickCount()
                    gecen_sure = (simdiki_zaman - self.son_kayit_zamani_uzanma) / cv2.getTickFrequency()

                    if gecen_sure > self.kayit_cooldown_saniye:
                        self.kaydedici.kaydet(
                            mod="OPERATOR", bolge="Kol_Uzanma", risk_seviyesi=uzanma_risk_durumu,
                            aci_degeri=dirsek_acisi, skor=3, kare=kare,
                        )
                        self.son_kayit_zamani_uzanma = simdiki_zaman
                        yakalanan_ihlaller.append("Aşırı Uzanma!")

            if guvenilir_mi(sol_omuz) and guvenilir_mi(sag_omuz) and guvenilir_mi(sol_kalca):
                omuz_genisligi = abs(sol_omuz.x - sag_omuz.x) * genislik
                govde_yuksekligi = abs(sol_omuz.y - sol_kalca.y) * yukseklik

                if govde_yuksekligi > 0:
                    donus_orani = omuz_genisligi / govde_yuksekligi

                    if donus_orani < 0.45:
                        rula_skorlar["govde"] = 4
                        donus_risk_durumu = "YUKSEK_RISK"

                        simdiki_zaman = cv2.getTickCount()
                        gecen_sure = (simdiki_zaman - self.son_kayit_zamani_govde) / cv2.getTickFrequency()

                        if gecen_sure > self.kayit_cooldown_saniye:
                            self.kaydedici.kaydet(
                                mod="OPERATOR", bolge="Govde_Donus", risk_seviyesi=donus_risk_durumu,
                                aci_degeri=donus_orani, skor=4, kare=kare,
                            )
                            self.son_kayit_zamani_govde = simdiki_zaman
                            yakalanan_ihlaller.append("Tehlikeli Gövde Dönüşü!")
        else:
            tasima_sonucu = self._son_tasima_sonucu

        reba_sonuc = self.reba_hesaplayici.hesapla(
            **reba_skorlar, yuk_skoru_a=reba_yuk_skoru_a, yuk_skoru_b=0, etkinlik_skoru=0
        )
        rula_sonuc = self.rula_hesaplayici.hesapla(
            **rula_skorlar, kas_kullanimi_a=1, guc_yuku_a=0, kas_kullanimi_b=0, guc_yuku_b=0
        )

        ui_verileri["skor"] = f"REBA: {reba_sonuc['nihai_skor']} | RULA: {rula_sonuc['nihai_skor']}"
        
        teknik = tasima_sonucu.get("son_teknik")
        if teknik and self.aktif_senaryo == "TASIMA":
            if "SQUAT" in teknik:
                tasima_metni = "DOĞRU (Squat) ✅"
            else:
                tasima_metni = "HATALI (Belden) ❌"
                yakalanan_ihlaller.append("Tehlikeli Yük Kaldırma!")
                
                simdiki_zaman = cv2.getTickCount()
                if (simdiki_zaman - self.son_kayit_zamani_govde) / cv2.getTickFrequency() > self.kayit_cooldown_saniye:
                    self.kaydedici.kaydet(mod="FABRİKA", bolge="Bel_Tasima", risk_seviyesi="YUKSEK_RISK", aci_degeri=0, skor=5, kare=kare)
                    self.son_kayit_zamani_govde = simdiki_zaman
        else:
            if self.aktif_senaryo != "TASIMA":
                tasima_metni = "Analiz Kapalı"
            else:
                tasima_metni = f"{tasima_sonucu.get('ortalama_sure', 0.0):.1f}s"

        ui_verileri["tasima"] = f"{tasima_sonucu.get('tekrar_sayisi', 0)} Kez | {tasima_metni}"
        
        if yakalanan_ihlaller:
            ui_verileri["uyari"] = " | ".join(yakalanan_ihlaller)
        else:
            ui_verileri["uyari"] = "GÜVENLİ" 
        if self.aktif_senaryo == "YUKSEKTE_CALISMA":
            # Yüksekte çalışırken uzanmak/eğilmek doğaldır, sadece kemer ihlallerini dikkate al
            yakalanan_ihlaller = [i for i in yakalanan_ihlaller if "Kemer" in i]
        elif self.aktif_senaryo == "TASIMA":
            # Yerde taşıma yaparken kemer aranmaz, sadece postür hatalarını dikkate al
            yakalanan_ihlaller = [i for i in yakalanan_ihlaller if "Kemer" not in i]

        ihlal_metni = " | ".join(yakalanan_ihlaller) if yakalanan_ihlaller else None
        
        return kare, ihlal_metni, ui_verileri