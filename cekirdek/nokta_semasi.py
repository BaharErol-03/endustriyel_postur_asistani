from enum import Enum

class Nokta(Enum):
    BURUN = 0
    SOL_GOZ = 2
    SAG_GOZ = 5
    SOL_KULAK = 7
    SAG_KULAK = 8
    SOL_OMUZ = 11
    SAG_OMUZ = 12
    SOL_DIRSEK = 13
    SAG_DIRSEK = 14
    SOL_EL_BILEGI = 15
    SAG_EL_BILEGI = 16
    SOL_KALCA = 23
    SAG_KALCA = 24
    SOL_DIZ = 25
    SAG_DIZ = 26
    SOL_AYAK_BILEGI = 27
    SAG_AYAK_BILEGI = 28

def guvenilir_mi(landmark, min_gorunurluk=0.5):
    """
    Landmark'ın visibility (görünürlük) skoru belirlenen eşiğin üzerindeyse True döner.
    """
    return landmark.visibility > min_gorunurluk