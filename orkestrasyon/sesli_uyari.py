import threading
import io
from gtts import gTTS
import pygame

class SesliUyari:
    def __init__(self):
        self.mesgul = False
        # Pygame'in ses karıştırıcısını başlatıyoruz
        pygame.mixer.init()

    def _konus(self, metin):
        self.mesgul = True
        try:
            # 1. Metni Google TTS ile sese çevir (lang='tr' ile Türkçe)
            ses = gTTS(text=metin, lang='tr')
            
            # 2. Sesi bilgisayara kaydetmek yerine bellekte (RAM) tut
            ses_dosyasi = io.BytesIO()
            ses.write_to_fp(ses_dosyasi)
            ses_dosyasi.seek(0)
            
            # 3. Bellekteki sesi Pygame ile çal
            pygame.mixer.music.load(ses_dosyasi)
            pygame.mixer.music.play()
            
            # 4. Sesin bitmesini bekle (Video akışını dondurmaz çünkü Thread içinde çalışıyor)
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
                
        except Exception as e:
            print(f"Google Ses Sistemi Hatası: {e}")
        finally:
            self.mesgul = False

    def uyar(self, metin):
        if not self.mesgul:
            t = threading.Thread(target=self._konus, args=(metin,))
            t.start()