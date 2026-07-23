# Endüstriyel Postür Asistanı

Bu proje, üretim bandındaki operatörlerin duruş bozukluklarını ve hatalı hareketlerini gerçek zamanlı olarak tespit etmeyi amaçlayan bir iş sağlığı ve güvenliği (İSG) sistemidir.

## Gün 1 - Kurulum ve Çerçeve Testleri
* Python 3.11 sanal ortamı (venv) başarıyla oluşturuldu.
* MediaPipe ve OpenCV kütüphaneleri yalıtılmış ortama entegre edildi.
* Windows üzerindeki derleyici ve versiyon uyumsuzlukları giderilerek (MediaPipe 0.10.5) stabilizesi sağlandı.
* Kameradan görüntü alma ve MediaPipe Pose modülü ile temel iskelet çizimi (omuz, dirsek, bilek kilit noktaları) test edildi.

## Gün 2 - Aşama1 itibarıyla kameradan alınan görüntü üzerinde iskelet tespiti ve çizimi izole olarak başarıyla test edilmiştir.
**kamera_akisi.py:** Kamera bağlantısını yönetir ve sisteme sürekli görüntü karesi akışı sağlar. Gelecekteki farklı kamera entegrasyonları için altyapı oluşturur.  
**poz_tahminci.py:** Görüntüyü işleyerek MediaPipe Pose modeli üzerinden iskelet noktalarının koordinatlarını çıkarır.  **nokta_semasi.py:** Karmaşık nokta numaralarını anlamlı isimlere (örn. SOL_OMUZ) dönüştürür ve kamerada net çıkmayan noktaları görünürlük kontrolüyle filtreler.  
**main.py:** Tüm sistemi sonsuz bir döngüde birleştirir, kameradan gelen görüntüye iskelet çizimini uygular ve ekrana yansıtır.