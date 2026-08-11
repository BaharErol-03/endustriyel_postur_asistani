import threading
import io
from gtts import gTTS
import pygame

class SesliUyari:
    def __init__(self):
        self.mesgul = False
        pygame.mixer.init()

    def _konus(self, metin):
        self.mesgul = True
        try:
            ses = gTTS(text=metin, lang='tr')
            
            ses_dosyasi = io.BytesIO()
            ses.write_to_fp(ses_dosyasi)
            ses_dosyasi.seek(0)
            
            pygame.mixer.music.load(ses_dosyasi)
            pygame.mixer.music.play()
            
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