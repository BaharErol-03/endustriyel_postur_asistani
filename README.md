# Endüstriyel Postür Asistanı

Bu proje, üretim bandındaki operatörlerin duruş bozukluklarını ve hatalı hareketlerini gerçek zamanlı olarak tespit etmeyi amaçlayan bir iş sağlığı ve güvenliği (İSG) sistemidir.

## Gün 1 - Kurulum ve Çerçeve Testleri
* Python 3.11 sanal ortamı (venv) başarıyla oluşturuldu.
* MediaPipe ve OpenCV kütüphaneleri yalıtılmış ortama entegre edildi.
* Windows üzerindeki derleyici ve versiyon uyumsuzlukları giderilerek (MediaPipe 0.10.5) stabilizesi sağlandı.
* Kameradan görüntü alma ve MediaPipe Pose modülü ile temel iskelet çizimi (omuz, dirsek, bilek kilit noktaları) test edildi.