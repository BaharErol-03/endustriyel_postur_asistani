# Endüstriyel Postür Asistanı

Bu proje, üretim bandındaki operatörlerin duruş bozukluklarını ve hatalı hareketlerini gerçek zamanlı olarak tespit etmeyi amaçlayan bir iş sağlığı ve güvenliği (İSG) sistemidir.

## Gün 1 - Kurulum ve Çerçeve Testleri
* Python 3.11 sanal ortamı (venv) başarıyla oluşturuldu.
* MediaPipe ve OpenCV kütüphaneleri yalıtılmış ortama entegre edildi.
* Windows üzerindeki derleyici ve versiyon uyumsuzlukları giderilerek (MediaPipe 0.10.5) stabilizesi sağlandı.
* Kameradan görüntü alma ve MediaPipe Pose modülü ile temel iskelet çizimi (omuz, dirsek, bilek kilit noktaları) test edildi.

## Gün 2 - Aşama_1 itibarıyla kameradan alınan görüntü üzerinde iskelet tespiti ve çizimi izole olarak başarıyla test edilmiştir.
**kamera_akisi.py:** Kamera bağlantısını yönetir ve sisteme sürekli görüntü karesi akışı sağlar. Gelecekteki farklı kamera entegrasyonları için altyapı oluşturur.  
**poz_tahminci.py:** Görüntüyü işleyerek MediaPipe Pose modeli üzerinden iskelet noktalarının koordinatlarını çıkarır.  **nokta_semasi.py:** Karmaşık nokta numaralarını anlamlı isimlere (örn. SOL_OMUZ) dönüştürür ve kamerada net çıkmayan noktaları görünürlük kontrolüyle filtreler.  
**main.py:** Tüm sistemi sonsuz bir döngüde birleştirir, kameradan gelen görüntüye iskelet çizimini uygular ve ekrana yansıtır.

## Gün 3 - AŞAMA_2 - Matematik Motoru

Aşama 1'den elde edilen ham iskelet koordinatlarını anlamlı vücut açılarına dönüştürüldü. Bu katman tamamen saf matematikten oluşur; içinde kamera, MediaPipe veya herhangi bir iş kuralı barındırmaz. Bu izolasyon, matematik motorunun test edilebilirliğini ve projeden bağımsız olarak yeniden kullanılabilirliğini sağlar.

**1. `vektor_araclari.py` (Geometrik Altyapı)**
İki nokta arasındaki matematiksel yönü ve uzunluğu hesaplar.
`numpy` kütüphanesini kullanarak (X, Y) koordinatlarından vektör oluşturmak ve vektör büyüklüğü hesaplar.
İskelet noktalarını (örneğin omuz ve dirsek) birbirine bağlayan doğruları matematiksel olarak tanımlar.

**2. `aci_hesaplayici.py` (Trigonometrik Çekirdek)**
Projenin açı hesaplayan merkezidir.
Verilen üç nokta (örn: omuz-dirsek-bilek) arasındaki açıyı `math.atan2` fonksiyonunu kullanarak derece cinsinden hesaplar.
İnsan anatomisine uygun hesaplamalar yaparak, matematiksel olarak 180 dereceden büyük çıkabilecek dış açıları otomatik olarak iç açıya (anatomik bükülme açısına) çevirir.

**3. `main.py` (Dinamik Açı Entegrasyonu)**
Matematik motorunun canlı sisteme bağlandığı kısımdır.
Spagetti kodu engellemek amacıyla hesaplanacak eklemler bir listeye (`hesaplanacak_acilar`) alınmış ve dinamik bir döngü mimarisi kurulmuştur.
Hesaplanan açılar, ekranda sabit bir köşe yerine doğrudan ilgili uzvun (merkez noktanın) gerçek piksel koordinatlarına dönüştürülerek iskeletin üzerine entegre edilmiştir.

## AŞAMA 3 - Bölgesel Analizörler (`analizciler/`)

Bu aşamanın amacı, Aşama 2'deki Matematik Motoru'ndan gelen ham açı değerlerini iş kurallarıyla (ergonomi literatürüne göre) yorumlamaktır. "Tek Sorumluluk Prensibi" gereği her analizör yalnızca belirli bir vücut bölgesinden sorumludur. Tüm analizörler, `TemelAnalizci` soyut sınıfından miras alarak standart bir veri yapısı (`AnalizSonucu`) döndürür.

Bu mimari sayesinde `main.py` dosyası iş kurallarından tamamen arındırılmış ve yeni kuralların ana kodu bozmadan eklenebilmesi sağlanmıştır.

### Fabrika Modu Analizörleri
Endüstriyel bant sistemleri ve saha çalışmaları için geliştirilen modüller:

*   **`govde_analizcisi.py`:** İnsan omurgasının dikey eksenden sapmasını (yerçekimi çizgisine göre) ölçerek bel bükülme risklerini hesaplar.
*   **`omuz_asimetri_analizcisi.py`:** İki omuz arasındaki eğimi sanal bir yatay eksene göre ölçerek, tek taraflı ağır yük taşıma kaynaklı asimetrik duruşları tespit eder.
*   **`kol_yuku_analizcisi.py`:** Dirsek bükülme açılarını RULA standartlarına göre değerlendirerek uzanma ve yorulma risklerini kontrol eder.
*   **`tekrarli_hareket_takipcisi.py`:** Anlık durumların ötesine geçerek bir Durum Makinesi mantığıyla çalışır. Sisteme hafıza kazandırır ve belirli bir eşik açısının aşılma durumlarını takip ederek tekrarlı iş (rep) sayısını hesaplar.

## AŞAMA 4 - Standart Skorlama Katmanı (`analizciler/skorlama/`)

Bu aşamada, önceki aşamalarda bölgesel analizörlerden elde edilen ham açı ve postür verileri, ergonomi literatüründe evrensel olarak kabul görmüş resmi RULA ve REBA standart matrislerine dönüştürülmüştür. 

### Mimari Kararlar ve Tasarım Felsefesi
* **Tablo Tabanlı Eşleştirme:** Kod içerisinde karmaşık ve okunması zor `if-else` blokları yerine, resmi standart matrisleri Python sözlük yapılarına `tuple` anahtarlarla aktarılmıştır. Bu sayede hesaplamalar O(1 karmaşıklığıyla) anlık olarak yapılmaktadır.
* **Tek Sorumluluk Prensibi:** RULA ve REBA'nın kendi içindeki "toplama mantığı" (kol skoru + gövde skoru + yük skoru vb.) bölgesel analizörlerden tamamen izole edilmiş, bağımsız sınıflar olarak tasarlanmıştır.
* **Kullanıcı Dostu İletişim:** Akademik ve kafa karıştırıcı İSG terimleri ("daha fazla araştırılmalı" vb.), son kullanıcıyı doğrudan eyleme geçiren net ve yönlendirici uyarı etiketlerine dönüştürülmüştür.

### Eklenen Modüller ve Görevleri:
1. **`analizciler/skorlama/rula_skorlayici.py`**
   * Üst kol, alt kol, bilek ve gövde verilerini RULA'nın resmi A/B tablo mantığına göre birleştirir.
   * 1 ile 7 arasında değişen nihai risk skoru üretir.
   * Skor seviyelerine göre "Güvenli", "Düşük Risk", "Orta Risk" ve "Yüksek Risk" etiketlerini döner.

2. **`analizciler/skorlama/reba_skorlayici.py`**
   * Gövde, boyun, bacak (Tablo A) ve kol, bilek (Tablo B) kombinasyonlarını işler.
   * Tablo C ve aktivite skorlarıyla birleştirerek tüm vücut için 1 ile 15 arasında değişen REBA risk skorunu hesaplar.

3. **`orkestrasyon/ana.py` (Masa Başı & Geometrik Kalibrasyon Güncellemesi)**
   * 2D web kameralarının kısıtlı görüş açısı nedeniyle masa başında yaşanan veri kayıplarını önlemek için **burun merkezli omuz üçgeni** ve dikey referans açıları sisteme entegre edilmiştir.
   * Sağ ve sol tarafların en kötü (en yüksek riskli) skorunu baz alan `max()` mantığı kurulmuştur.

### Bu Aşamanın Çıktısı:
Kamera akışı sırasında anlık iskelet takibine ve açı ölçümlerine ek olarak; ekranın sol üst köşesinde sistemin anlık olarak hesapladığı **RULA ve REBA risk skorları, risk seviyeleri ve yönlendirici uyarı metinleri** dinamik olarak görüntülenmektedir.