import sqlite3

class Veritabani:
    def __init__(self, db_yolu="ergonomi_verileri.db"):
        self.db_yolu = db_yolu
        self.baglanti_olustur()

    def baglanti_olustur(self):
        # Veritabanına bağlan ve tabloyu (şemayı) hazırla
        self.baglanti = sqlite3.connect(self.db_yolu)
        self.imlec = self.baglanti.cursor()
        self.sema_tanimla()

    def sema_tanimla(self):
        # Görselde istenen olaylar tablosu şeması
        self.imlec.execute('''
            CREATE TABLE IF NOT EXISTS olaylar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                zaman_damgasi TEXT,
                mod TEXT,
                bolge TEXT,
                risk_seviyesi TEXT,
                aci_degeri REAL,
                skor INTEGER
            )
        ''')
        self.baglanti.commit()

    def olay_ekle(self, zaman_damgasi, mod, bolge, risk_seviyesi, aci_degeri, skor):
        self.imlec.execute('''
            INSERT INTO olaylar (zaman_damgasi, mod, bolge, risk_seviyesi, aci_degeri, skor)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (zaman_damgasi, mod, bolge, risk_seviyesi, aci_degeri, skor))
        self.baglanti.commit()

    def kapat(self):
        if self.baglanti:
            self.baglanti.close()