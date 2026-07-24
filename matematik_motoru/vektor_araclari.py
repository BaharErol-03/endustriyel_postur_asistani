import numpy as np

def vektor_olustur(nokta1, nokta2):
    """
    İki nokta (x, y) arasındaki yönlü vektörü oluşturur.
    Matematiksel olarak: v = P_2 - P_1
    """
    # Gelen noktaları (x, y) tuple veya liste formatında bekliyoruz
    return np.array([nokta2[0] - nokta1[0], nokta2[1] - nokta1[1]])

def vektor_buyuklugu(vektor):
    """
    Bir vektörün uzunluğunu (büyüklüğünü) hesaplar.
    Matematiksel formülü: ||v|| = \sqrt{x^2 + y^2}
    """
    # np.linalg.norm fonksiyonu, Pisagor teoremi mantığıyla vektörün uzunluğunu bulur
    return np.linalg.norm(vektor)