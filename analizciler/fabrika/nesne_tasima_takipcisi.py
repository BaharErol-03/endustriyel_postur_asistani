import time
from collections import deque


class NesneTasimaTakipcisi:
    """
    Bel ve diz acilarini zaman icinde izleyerek 'egilme -> nesne alma ->
    dikleşme' donguisunu bir durum makinesi ile takip eder.

    Her tamamlanan donguyu bir tekrar (repetition) olarak sayar, suresini
    kaydeder ve dongru boyunca govdenin mi (stoop - riskli) yoksa dizlerin
    mi (squat - guvenli) agirlikli kullanildigini siniflandirir.

    ONEMLI DUZELTME (eski koddaki hata): Eski versiyonda "egilme" esigi
    yorumda 45 yaziyordu ama kodda 70 kullaniliyordu; "dikleşme" esigi
    yorumda 20 yaziyordu ama kodda 39 kullaniliyordu. Bu, yorum ile
    davranisin celistigi, farkedilmesi zor bir hataydi. Asagida degerler
    yorumlarla birebir eslesecek sekilde sabitlendi.
    """

    # Bel acisi (dikeyden sapma, derece) esikleri
    EGILME_BASLANGIC_ESIGI = 45   # Bu acinin uzerine cikilince "egilme" basladi sayilir
    DIKLESME_BITIS_ESIGI = 15     # Bu acinin altina dusulunce "dikleşme tamamlandi" sayilir

    # Diz fleksiyonu (180 - diz_acisi, derece) esigi: squat/stoop ayrimi icin.
    # Fleksiyon bu degerin uzerindeyse dizler "belirgin bukulu" kabul edilir.
    SQUAT_DIZ_FLEKSIYON_ESIGI = 30

    MINIMUM_ISLEM_SURESI_SN = 0.5   # Bundan kisa sureler kamera titremesi/gurultu sayilir, sayilmaz
    COOLDOWN_SURESI_SN = 1.0        # Bir islem bittikten sonra cift saymayi engelleyen bekleme suresi

    AKI_FILTRE_UZUNLUGU = 10        # Aci degerlerini yumusatmak icin kayan ortalama pencere boyu

    def __init__(self):
        self.durum = "BEKLIYOR"
        self.tekrar_sayisi = 0
        self.islem_baslangic_zamani = None
        self.gecmis_sureler = deque(maxlen=100)

        self.bel_aci_filtresi = deque(maxlen=self.AKI_FILTRE_UZUNLUGU)
        self.diz_aci_filtresi = deque(maxlen=self.AKI_FILTRE_UZUNLUGU)

        # Aktif dongru sirasindaki aci ornekleri (teknik siniflandirmasi icin)
        self.donguru_bel_ornekleri = []
        self.donguru_diz_ornekleri = []

        self.son_islem_bitis_zamani = 0.0
        self._son_teknik = None

    def _teknik_siniflandir(self):
        if not self.donguru_diz_ornekleri:
            return "BELIRSIZ (diz verisi yok)"

        ort_bel = sum(self.donguru_bel_ornekleri) / len(self.donguru_bel_ornekleri)
        ort_diz_fleksiyon = sum(180 - d for d in self.donguru_diz_ornekleri) / len(self.donguru_diz_ornekleri)

        if ort_diz_fleksiyon >= self.SQUAT_DIZ_FLEKSIYON_ESIGI:
            return "SQUAT (dizle egilme - guvenli)"
        elif ort_bel >= self.EGILME_BASLANGIC_ESIGI:
            return "STOOP (belle egilme - riskli)"
        return "BELIRSIZ"

    def analiz_et(self, ham_bel_acisi, ham_diz_acisi=None):
        """
        ham_bel_acisi: dikeyden sapma acisi (derece), her zaman gerekli.
        ham_diz_acisi: kalca-diz-ayak bilegi ic acisi (derece, 180=duz bacak).
                       None gelirse teknik siniflandirmasi "BELIRSIZ" doner
                       ama tekrar sayaci yine calisir (geriye donuk uyumluluk).
        """
        simdiki_zaman = time.time()
        mesaj = ""

        # DUZELTME: eski kodda cooldown sirasinda filtre GUNCELLENMIYORDU,
        # bu da cooldown bitince aniden eski/durgun bir ortalamaya zipliyordu.
        # Artik filtre her karede guncellenir, sadece durum gecisleri kilitlenir.
        self.bel_aci_filtresi.append(ham_bel_acisi)
        bel_acisi = sum(self.bel_aci_filtresi) / len(self.bel_aci_filtresi)

        diz_acisi = None
        if ham_diz_acisi is not None:
            self.diz_aci_filtresi.append(ham_diz_acisi)
            diz_acisi = sum(self.diz_aci_filtresi) / len(self.diz_aci_filtresi)

        cooldown_icinde = (simdiki_zaman - self.son_islem_bitis_zamani) < self.COOLDOWN_SURESI_SN

        if not cooldown_icinde:
            if self.durum == "BEKLIYOR" and bel_acisi > self.EGILME_BASLANGIC_ESIGI:
                self.durum = "EGILDI"
                self.islem_baslangic_zamani = simdiki_zaman
                self.donguru_bel_ornekleri = [bel_acisi]
                self.donguru_diz_ornekleri = [diz_acisi] if diz_acisi is not None else []
                mesaj = "Nesne aliniyor..."

            elif self.durum == "EGILDI":
                self.donguru_bel_ornekleri.append(bel_acisi)
                if diz_acisi is not None:
                    self.donguru_diz_ornekleri.append(diz_acisi)

                if bel_acisi < self.DIKLESME_BITIS_ESIGI and self.islem_baslangic_zamani:
                    gecen_sure = simdiki_zaman - self.islem_baslangic_zamani

                    # GERCEKLIK KONTROLU: cok kisa surdiyse (titreme/false-positive) sayma
                    if gecen_sure > self.MINIMUM_ISLEM_SURESI_SN:
                        teknik = self._teknik_siniflandir()
                        self.gecmis_sureler.append(gecen_sure)
                        self.tekrar_sayisi += 1
                        self.son_islem_bitis_zamani = simdiki_zaman
                        mesaj = f"Islem tamam! Sure: {gecen_sure:.1f}s | {teknik}"
                        self._son_teknik = teknik

                    self.durum = "BEKLIYOR"
                    self.islem_baslangic_zamani = None

        return {
            "tekrar_sayisi": self.tekrar_sayisi,
            "durum": self.durum,
            # DUZELTME: eski kodda bu anahtar hic doldurulmuyordu, ana pipeline'daki
            # tasima_sonucu.get("tasima_devam_ediyor", False) kontrolu bu yuzden
            # HER ZAMAN False donuyordu ve REBA yuk skoru asla uygulanmiyordu.
            "tasima_devam_ediyor": self.durum == "EGILDI",
            "mesaj": mesaj,
            "son_teknik": self._son_teknik,
            "ortalama_sure": self.ortalama_sure_hesapla(),
        }

    def ortalama_sure_hesapla(self):
        if not self.gecmis_sureler:
            return 0.0
        return sum(self.gecmis_sureler) / len(self.gecmis_sureler)