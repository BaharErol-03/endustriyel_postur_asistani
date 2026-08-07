import time
from gorsellestirme.bindirme_cizici import BindirmeCizici


class UyariYiginiYoneticisi:
    """
    Aktif risk uyarilarini gecici olarak tutar ve cagiran tarafindan
    belirtilen kosede (x, baslangic_y), otomatik genislikte, kucuk kutular
    halinde gosterir.

    DUZELTME (eski koddaki sorun): Eski versiyon her zaman ekranin SOL
    tarafinda, x=10..500 araliginda SABIT genislikte bir kutu ciziyordu.
    520px genislikte gosterilen bir goruntude bu, ekranin neredeyse
    tamamini kapliyordu ve "ekrani kaplamasin" istegine ters dusuyordu.
    Ayrica REBA/Tasima kutularinin hemen altina sabit y=170 degeriyle
    yaziliyordu; bu deger font/kutu boyu degisirse cakisirdi.

    Simdi:
    - Kutu genisligi metne gore otomatik hesaplanir (BindirmeCizici uzerinden).
    - Konum disaridan (x, baslangic_y) olarak verilir; boylece ana pipeline
      bunu istedigi koseye (sag ust / sol ust) ve mevcut kutularin HEMEN
      altina, gercek yukseklige gore yerlestirebilir.
    - Ayni anda gosterilecek uyari sayisi sinirlandirilir (varsayilan 3),
      boylece cok sayida ihlal ust uste gelse bile ekran kaplanmaz.
    """

    def __init__(self, gosterim_suresi=3.0, maksimum_gosterilecek=3):
        self.gosterim_suresi = gosterim_suresi
        self.maksimum_gosterilecek = maksimum_gosterilecek
        self.aktif_uyarilar = {}  # {mesaj: {"zaman": t, "risk": risk_seviyesi}}

    def uyari_ekle(self, mesaj, risk_seviyesi):
        # Ayni mesaj tekrar gelirse zamanini tazeler (ekranda kalma suresini uzatir)
        self.aktif_uyarilar[mesaj] = {"zaman": time.time(), "risk": risk_seviyesi}

    def uyarilari_ciz(self, kare, baslangic_y, x, sagdan_hizala=True, font_olcegi=0.45):
        """
        baslangic_y: bu kosedeki bir onceki kutunun bittigi Y (dikey istifleme).
        x: kutunun hizalanacagi X (sagdan_hizala=True ise sag kenar, degilse sol baslangic).

        Donen deger: (kare, son_y) - son_y, bu kosede bir sonraki cizim icin kullanilabilir.
        """
        simdiki_zaman = time.time()

        # Suresi dolan uyarilari once temizle
        self.aktif_uyarilar = {
            mesaj: detay for mesaj, detay in self.aktif_uyarilar.items()
            if simdiki_zaman - detay["zaman"] <= self.gosterim_suresi
        }

        # En yeni uyarilar oncelikli; ekran kaplanmasin diye sayi sinirli
        gosterilecekler = sorted(
            self.aktif_uyarilar.items(), key=lambda oge: oge[1]["zaman"], reverse=True
        )[: self.maksimum_gosterilecek]

        y_imleci = baslangic_y
        for mesaj, detay in gosterilecekler:
            renk = BindirmeCizici.risk_rengini_al(detay["risk"])
            y_imleci = BindirmeCizici.kutu_metni_ciz(
                kare, mesaj, x, y_imleci, font_olcegi, renk, sagdan_hizala=sagdan_hizala
            )
            y_imleci += 4

        return kare, y_imleci