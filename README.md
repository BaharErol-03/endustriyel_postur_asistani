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

## Aşama 5:

Bu aşamada, kullanıcının ayakta dururken yerden bir nesneyi alıp masaya koyma döngüsünü sayan ve bu işlemlerin ortalama süresini hesaplayan bir performans takip modülü geliştirilmeye başlanmıştır. Geliştirme sürecinde anatomik referans olarak omuz ve kalça arasındaki bel bükülme açısı kullanılmış, dik duruş ve eğilme hareketleri için çeşitli açı barajları ve durum makineleri kodlanmıştır.

Ancak canlı web kamerası ile yapılan testlerde donanımsal ve fiziksel kısıtlamalardan kaynaklanan çeşitli sorunlar yaşanmış, bu durum sistemin stabil çalışmasını engellemiştir. Karşılaşılan en temel problem, 2 boyutlu web kameralarının derinlik algısı olmamasıdır. Kameraya cepheden bakılarak yapılan testlerde sistem bükülmeyi algılayamamış, bu da ancak profil, yani yan açıdan ölçüm yapılma zorunluluğunu ortaya çıkarmıştır.

Bunun yanı sıra, web kamerasındaki anlık titremeler ve vücut referans noktalarının anlık kaybı yüzünden açı değerleri sürekli dalgalanmıştır. Bu dalgalanmalar sistemin hafıza kaybı yaşamasına, sayacın kendi kendine artmasına ve eğilip kalkarken hareketi çift sayması gibi mantıksal hatalara yol açmıştır.

Sistemi bu donanımsal hatalardan korumak için algoritmaya hareketli ortalama filtresi, minimum işlem süresi ve bekleme (cooldown) barajları gibi yazılımsal koruma kalkanları eklenmiştir. Yapılan iyileştirmelere rağmen, canlı web kamerasının açı, ışık ve stabilite yetersizlikleri nedeniyle sistem istenen kusursuzlukta çalışmamıştır.

## Aşama 6:
Canlı web kamerası testlerinde yaşanan 2B derinlik algısı eksikliği ve donanımsal titremeleri aşmak amacıyla, test süreci sabit profil videoları üzerinden yürütülecek şekilde güncellenmiştir:

**Koordinat Kırpma:** Videodaki analiz kalitesini düşüren logo, yazı ve dikkat dağıtıcı harici unsurlar, tespit edilen [370:1224, 171:611] (Y-X ekseni) sınırlarıyla arka planda dinamik olarak kırpılmış ve sistemin sadece temiz iskelet yapısına odaklanması sağlanmıştır.

**Dinamik Kesim ve Döngü Yönetimi:** Videonun son 3 saniyesinde yaşanan denge kaybı kaynaklı false-positive sayımları engellemek için, OpenCV ile videonun FPS ve toplam kare sayısı hesaplanmış; sistem son 3 saniyeyi analizden çıkararak videoyu döngüye sokacak şekilde yapılandırılmıştır.

2. **Durum Makinesi ve İnsan Anatomisi Kalibrasyonu**
Kullanıcının yerden yük alıp kalkma işlemini otonom sayan ve süresini ölçen modül, gerçek insan anatomi verilerine göre yeniden kalibre edilmiştir:

**Sinyal Temizliği:** Açı geçmişi dizisine yanlışlıkla dahil olan boyun ve kambur verileri temizlenerek, filtrenin sadece "Bel Bükülme" açısını hatasız işlemesi sağlanmıştır.

**Yüklü Doğrulma Eşik Değerleri:** İnsanın elinde yük varken tamamen dik duramayacağı gerçeği göz önüne alınarak, Durum Makinesi barajları güncellenmiştir. Sistemin tetiklenmesi için eğilme barajı 70 derece, yüklü doğrulma/tamamlama barajı ise 39 derece olarak belirlenmiştir.

**Zaman Kontrolü:** Hatalı çift saymaları önlemek için her işlem arasına minimum 1.0 saniyelik fiziksel gerçekleşme süresi şartı koşulmuştur.

3. **Zamansal Filtreleme ve Kalıcı Veri Kaydı**
Sistemin saniyede 30 kez aynı postür ihlalini veritabanına yazarak sistemi tıkamasını önlemek için yeni bir servis mimarisi kurulmuştur:

**Olay Bekleme Yöneticisi:** Aynı ihlal türü (örn. riskli boyun eğimi) için 2 saniyelik bir filtreleme mekanizması eklenmiştir. Sistem bu süre zarfında gelen aynı tipteki tekrarlı verileri bastırır.

**Veritabanı Soyutlaması:** Gelecekte MySQL veya PostgreSQL'e geçişi kolaylaştırmak adına veritabanı bağlantı işlemleri izole edilmiş ve prototip testleri için hızlı/lokal SQLite entegrasyonu tamamlanmıştır.

**Temiz Veri Çıktısı (CSV & DB):** Filtreden geçen ergonomik ihlaller; zaman damgası, mod, bölge, risk seviyesi, açı değeri ve RULA/REBA skorları ile birlikte anlık olarak "ergonomi_olaylari.csv" dosyasına ve veritabanına işlenmektedir.

## Aşama 7:

Bu aşamada sistemin görüntü işleme ve matematiksel hesaplama yükü, kullanıcıya gösterilecek olan arayüz mantığından ayrılarak Tek Sorumluluk Prensibi doğrultusunda modüler hale getirilmiştir. main.py içerisindeki karmaşık çizim kodları temizlenmiş ve dinamik bir uyarı sistemi inşa edilmiştir.

1. Bindirme Çizici ile Renk ve Çizim Standardizasyonu
Ekrana basılan açı değerleri, iskelet bağlantıları ve risk metinleri BindirmeCizici sınıfına devredilmiştir.

Dinamik Renk Kodlaması: RULA/REBA standartlarına göre hesaplanan risk seviyelerine otomatik renk ataması yapılmıştır:

0° - 15° (Güvenli): Yeşil

16° - 30° (Orta Risk): Sarı

30°+ (Yüksek Risk): Kırmızı

Hatalı girinti ve mantık hataları giderilerek, kişinin postürü güvenliyken ekranda gereksiz yere uyarı kutusu çıkması engellenmiştir.

2. Uyarı Yığını Yöneticisi
Kullanıcı aynı anda birden fazla ergonomik kuralı ihlal ettiğinde (örneğin hem beli bükük hem de boynu eğik olduğunda) ekrandaki metinlerin üst üste binerek okunmaz hale gelmesini çözen bir yığın yöneticisi kodlanmıştır.

Dinamik Y-Ekseni Kaydırma: Aktif uyarılar bir listede tutulur ve ekrana basılırken her yeni uyarı için Y koordinatı belirli bir piksel (30px) aşağı kaydırılır. Böylece uyarılar alt alta, okunabilir bir liste halinde sunulur.

Zamanlayıcı ve Otomatik Temizlik: Her uyarının ekranda kalma süresi vardır. Süresi dolan uyarılar yığından otomatik olarak silinir ve alttaki uyarılar yukarı kayarak ekranın temiz kalmasını sağlar.

3. Spam ve Sonsuz Döngü Kontrolü
Açı değerlerinin her milisaniye değişmesi (örn: 75°, 76°, 77°) sebebiyle sistemin her kareyi yeni bir uyarı sanıp ekranı saniyeler içinde sonsuz bir uyarı döngüsüne sokması problemi çözülmüştür.

Uyarı metinlerindeki değişken açı değerleri statik referans metinleriyle (Örn: "DİKKAT! Boyun 30 Dereceden Fazla Eğik!") değiştirilmiş, böylece sistemin aynı risk durumunu tek bir uyarı kutusunda birleştirerek sadece süresini uzatması sağlanmıştır.

## Aşama 8:

Bu aşamada, projenin tüm bağımsız modülleri (Görüntü İşleme, Matematik Motoru, Analizciler, Servisler ve Görselleştirme) tek bir merkezde toplanarak, SOLID Prensipleri ve modüler yazılım standartları doğrultusunda yeniden organize edilmiştir.

Bilinçli olarak en son adımda gerçekleştirilen bu mimari revizyon ile, sistemin gereksiz işlemci tüketmesi engellenmiş ve sadece ihtiyaç duyulan modüllerin çalıştırıldığı kurumsal bir yapı elde edilmiştir.

1. Komut Satırı Arayüzü Entegrasyonu
Eski monolitik main.py dosyası tamamen silinerek yerine argparse tabanlı yeni bir giriş noktası yazılmıştır. Kullanıcılar artık projeyi direkt çalıştırmak yerine, amaca yönelik bayraklar kullanarak sistemi başlatmaktadır.

Kullanım: python main.py --mod ofis veya python main.py --mod fabrika

2. Ofis Modu Hattı
Masa başı çalışanların ergonomik takibi için özel olarak izole edilmiş iş akışıdır.

Yalnızca RULA skorlama sistemini kullanır.

Sadece "Boyun Eğimi" ve "Kambur Postür" analizörlerini çalıştırır.

Ayakta durma, asimetri veya nesne taşıma gibi gereksiz hesaplamaları devre dışı bırakarak FPS optimizasyonu sağlar.

3. Fabrika Modu Hattı
Sahada, ayakta veya ağır yük altında çalışan personellerin takibi için kurgulanmış iş akışıdır.

Yalnızca REBA skorlama sistemini kullanır.

"Omuz Asimetrisi", "Kol Yükü" ve "Ayakta Bel Bükülmesi" analizörlerini çalıştırır.

Endüstriyel iş sağlığı için kritik olan Nesne Taşıma Takipçisi bu hatta aktiftir.

Proje, MVP aşamasını tamamlamış; farklı sektörler (Ofis vs. Endüstri) için anında ölçeklenebilir, eklenti yazılabilir ve bakımı kolay bilgisayarlı görü uygulamasına dönüşmüştür.

## Aşama 9:

Mevcut postür analizi altyapımızın üzerine, operatörlerin çalışma sırasındaki risklerini gerçek zamanlı yönetebilmek için aşağıdaki 4 temel modül sisteme entegre edilmiştir:

1. Kolların Panele Aşırı Uzanması Analizi
Operatörün çalışma panellerine uzanırken kollarını ne kadar gerdiği analiz edilir. MediaPipe üzerinden alınan Omuz, Dirsek ve Bilek koordinatları (x, y) kullanılarak dirsek açısı hesaplanır. Açı 150 derecenin üzerine çıktığında (kol tamamen düzleştiğinde) sistem "Aşırı Uzanma" durumunu tespit eder ve RULA skorunu dinamik olarak artırır.

2. Tehlikeli Gövde Dönüşü Analizi
Operatörün belinden tehlikeli bir şekilde yan dönüp dönmediği otonom olarak denetlenir. Sağ-sol omuzlar arasındaki piksel genişliği ile omuz-kalça arasındaki gövde yüksekliği birbirine oranlanır. Bu oranın 0.45'in altına düşmesi, kişinin kameraya/çalışma alanına göre yan döndüğünü kanıtlar ve anında yüksek risk uyarısı tetiklenir.

3. Asenkron Gerçek Zamanlı Sesli Uyarı Sistemi
Teknoloji: Google TTS (gTTS), Pygame, Threading
Kural ihlali (uzanma veya gövde dönüşü) tespit edildiği an, sistem operatörü pürüzsüz bir Türkçe ile sesli olarak uyarır. Görüntü işleme ardışık düzeninin (pipeline) yavaşlamaması ve kameradaki FPS değerinin düşmemesi için ses motoru, ana programdan tamamen izole bir iş parçacığında (thread) asenkron olarak çalıştırılır.

4. Otomatik Veri Loglama ve CSV Raporlama
Teknoloji: Python csv ve datetime
Sistem sadece ekranda uyarı vermekle kalmaz, yakaladığı her tehlikeli anı kalıcı bir log dosyasına (ergonomi_raporu.csv) yazar. Olayın gerçekleştiği tam tarih, saat, ihlal yapılan vücut bölgesi, hesaplanan açı değeri ve anlık RULA skoru satır satır kaydedilerek gün sonunda İSG uzmanlarına temiz bir denetim raporu sunulur. Bekleme yöneticisi sayesinde aynı risk durumu için üst üste gereksiz veri yazılması engellenmiştir.

## Aşama 10: Mimari Revizyon ve Kanıt Motoru Entegrasyonu 

Projenin terminal tabanlı prototip aşamasından, gerçek sahada kullanılabilecek ticari bir ürün altyapısına geçişi için kapsamlı bir revizyon yapılmıştır.

Sistemin farklı çalışma ortamlarında çakışma yaratmadan çalışabilmesi için **SOLID** prensiplerine uygun bir yönlendirici mekanizması kuruldu.
* Proje artık `--mod fabrika` ve `--mod ofis` argümanlarıyla birbirlerinden tamamen izole edilmiş iki ayrı yapay zeka hattı üzerinden çalışmaktadır.

Önceki aşamalarda ayrı ayrı geliştirilen Operatör özellikleri (derin öğrenme, sesli uyarı, uzanma ve dönüş analizleri), doğrudan **`fabrika_modu_hatti.py`** içerisine entegre edildi. Bu sayede üretim bandı için tüm vücut analizini ve uzuv açılarını aynı anda hesaplayan tek bir birleşik motor elde edildi.

İSG uzmanlarına geriye dönük inceleme imkanı sunmak amacıyla loglama mimarisi baştan yazıldı.
* Sistem bir ihlal (örneğin; 150 derece üzeri kol uzanması) algıladığında, OpenCV üzerinden o anki video karesini (`kare`) alır ve `kanitlar` isimli klasöre kaydeder.
* Mevcut `ergonomi_raporu.csv` yapısı genişletilerek `Kanit_Gorseli` adında 8. bir sütun eklendi. Çekilen fotoğrafın dosya adı tehlikenin türü ve RULA/REBA skorlarıyla aynı satıra mühürlenerek veri bütünlüğü sağlandı.

## Aşama 11:
Bu aşamada projenin ana motorunu oluşturan arka plan mimarisi tamamlanmış ve modüller arası geçişi sağlayan arayüz iskeleti kurulmuştur.

## 2. Endüstriyel Veri ve Kanıt Yönetimi
İhlal durumlarında verilerin kaybolmaması ve raporlanabilmesi için veri kayıt mekanizması "Çift Katmanlı" hale getirildi:
* **Görsel Kanıt Sistemi:** İhlal anlarında 3 saniyelik zamanlayıcı (cooldown) devreye girer ve o anın fotoğrafını zaman damgasıyla birlikte `.jpg` olarak ilgili klasörlere (`ofis_kanitlari/`, `fabrika_kanitlari/`) mühürler.
* **SQLite Entegrasyonu:** Kayıtlar sadece `.csv` dosyasına değil, aynı anda eşzamanlı olarak Python'un yerel `sqlite3` kütüphanesiyle kurulan `isg_veritabani.db` dosyasına da işlenir. Bu sayede veriler SQL sorgularıyla anlık olarak analiz edilebilir.

## 3. Python Tabanlı Arayüz İskeleti (`arayuz.py`)
Motorların birbirine bağlanması ve sistemin tek bir merkezden kontrol edilebilmesi için CustomTkinter kullanılarak `.py` uzantılı bir arayüz modülü oluşturuldu:
* **SPA (Single Page Application) Mimarisi:** `arayuz.py` dosyası, sistemin modüller arası geçişini (Fabrika Modu, Ofis Modu, Ana Menü) arka planda yönetmek için tasarlandı. Butonlara tıklandığında yeni pencereler açmak yerine, ana pencere içindeki çerçeve (frame) bellekten silinip hedeflenen modül aynı ekranda yeniden çizilecek şekilde yapılandırıldı.

## Aşama 12:
## Güncelleme Notları
Bu aşamada projenin arka plan motorları, son kullanıcıya hitap edecek modern bir arayüz ile birleştirilmiş ve sistemin kullanılabilirliği üst seviyeye taşınmıştır.

* Terminal tabanlı kontrol yapısı terk edilerek, `CustomTkinter` kütüphanesi ile karanlık tema destekli, modern bir kontrol paneli `arayuz.py` kodlanmıştır.
* Ekran yönetimi ızgara sistemiyle tasarlanmış; sol tarafa kontrol menüsü, sağ tarafa ise canlı kamera akışı ve sistem bildirimlerinin düşeceği "Canlı Log Kutusu" entegre edilmiştir.
* Görüntü işleme projelerindeki en büyük sorunlardan biri olan OpenCV `while True` ve Arayüz `mainloop` döngü çakışmaları engellenmiştir.
* Sistem, arayüzü kilitlememesi için "Zamanlayıcı Döngü" mantığına geçirilmiş ve kamera okuma işlemleri Tkinter'ın milisaniyelik `.after()` metoduyla asenkron hale getirilmiştir.
* Arka planda çalışan İSG analiz motorları `ofis_modu_hatti.py`, kendi döngülerinden kurtarılarak dışarıdan gelen tek bir fotoğraf karesini analiz edip geri döndüren `kare_isle` "İşçi-Patron" mimarisine geçirilmiştir.
* Kambur duruş analiz motoru arayüze başarıyla bağlanmış; iskelet çizimleri ve hesaplanan açılar canlı olarak arayüz ekranına yansıtılmıştır.
* İhlal durumlarında tetiklenen tehlike uyarıları, arayüzdeki log kutusuna anlık metin olarak düşecek şekilde yapılandırılmıştır.
* Sistemde yaşanabilecek olası kamera sürücüsü gecikmeleri veya matris hesaplama hatalarının arayüzü sessizce çökertmesini engellemek amacıyla `try-except` blokları kurulmuştur. 
* Olası hatalar sistem durdurulmadan doğrudan arayüzdeki log kutusuna yazdırılarak hata ayıklama süreci kolaylaştırılmıştır.  

## Aşama 13:

Projenin Fabrika Modülü, endüstriyel sahalarda ve üretim hatlarında gerçek zamanlı risk analizi yapabilecek dayanıklı bir yapıya kavuşturulmuştur.

1. Fabrika Modu ve Ergonomi Analiz Entegrasyonu:
Sistem, endüstriyel operatörlerin duruş bozukluklarını tespit etmek için REBA ve RULA tabanlı yapay zeka ergonomi motoruyla tam entegre edildi.
Operatörün kol, bacak ve omurga açıları anlık olarak hesaplanarak risk seviyeleri milisaniyeler içinde sınıflandırıldı.

2. Fabrika Modeline Özel Otonom Klasör ve Loglama Hiyerarşisi:
Veri karmaşasını önlemek adına geliştirilen merkezi VeriKaydedici sınıfı, fabrika moduna özel olarak yapılandırıldı.
Sistem çalıştırıldığında ana kanitlar/ dizini altında otomatik olarak fabrika/ alt klasörü inşa edilir. Fabrika modunda tespit edilen tüm ihlal görselleri tarih ve saat damgasıyla (örn: ihlal_Kol_Uzanma_20260806.jpg) bu dizine güvenle arşivlenir.
Tespit edilen her anomali, detaylı açı değerleri ve risk skorlarıyla birlikte isg_rapor.csv dosyasına otomatik olarak loglanır.

3. Mod Bazlı Akıllı Raporlama ve Dashboard Filtreleme:
İSG uzmanlarının geçmiş kayıtları daha temiz inceleyebilmesi için arayüze dinamik filtreleme özelliği kazandırıldı.
İSG uzmanı Fabrika Modu aktifken Kayıtlar ve Raporlar paneline giriş yaptığında, arayüz otomatik olarak filtreleme yapar ve yalnızca fabrika sahasında gerçekleşen ihlal kayıtlarını ile ilgili kanıt görsellerini listeler.

4. Fabrika Arayüz Optimizasyonu ve Görsel Çıktılar:
Kamera akışı üzerine binen uyarı metinleri ve risk sınırlayıcı kutular operatörün hareket alanını kapatmayacak şekilde köşelere ve optimize edilmiş koordinatlara sabitlendi.
Acil müdahale gerektiren yüksek riskli durumlarda anlık sesli/görsel log bildirim mekanizmaları kararlı hale getirildi.

## Aşama 14:

Proje, görsel bir takip aracı olmaktan çıkarak dinamik tepkiler verebilen **Akıllı bir İSG  Asistanına** dönüştürülmüştür.

 *   Sisteme `gTTS` ve `pygame` kütüphaneleri entegre edilerek, tespit edilen ihlal türüne özel dinamik sesli uyarı altyapısı kurulmuştur.
 *   Uyarı sesleri `io.BytesIO` kullanılarak anlık olarak **RAM (bellek) üzerinde** üretilip çalınmaktadır.
 *   Sesli bildirimlerin ana döngüyü kilitlenmesini önlemek için, ses çalma işlemleri `threading` mimarisiyle arka plana alınmıştır. Bu sayede OpenCV görüntü işleme döngüsü ve arayüz akıcılığı kesintisiz devam etmektedir.

 *   Ofis modülü, sadece bel ve sırt açısını denetlemekle kalmayıp, kullanıcının monitöre olan mesafesini de analiz edecek şekilde geliştirilmiştir.
 *   MediaPipe referans noktaları (sol ve sağ kulak arasındaki piksel mesafesi) kullanılarak geliştirilen algoritmik eşik sistemiyle, operatör ekrana fazla yaklaştığında sesli ve görsel **"Ekrana Çok Yaklaştınız"** uyarıları üretilmektedir.

 *   Yapay zeka motorlarının sadece canlı web kamerası (`cv2.VideoCapture(0)`) ile değil, harici stok `.mp4` video dosyaları üzerinden de kare-kare çalışabilmesi sağlanmıştır. 
 *   Bu entegrasyon sayesinde fabrika sahası ve ofis ortamı simüle edilerek sistemin ihlal yakalama, tekrar sayma ve risk skorlama (REBA/RULA) mekanizmaları uçtan uca test edilmiştir.

 ## Aşama 15:

 Görüntü işleme esnasında kamera akışı üzerine basılan yorucu ve karmaşık metinler tamamen temizlendi. Bunun yerine, arayüzün sağ alt köşesine 4 adet modern veri kartı 2x2 ızgara düzeninde eklendi.

Arayüz kütüphanesinin dinamik metin değişikliklerinde kartları esneterek ekranı kaydırması/titretmesi sorunu çözüldü. Kartlara sabit boyutlar atanarak metin uzunluğundan bağımsız, sarsılmaz ve endüstriyel standartlarda profesyonel bir panel görünümü elde edildi.

Kamera çerçevesinin arayüzdeki hiyerarşisi artırıldı. Sol taraf boylu boyunca canlı akışa ayrılırken, sağ taraf dinamik grafik ve anlık veri kartlarını barındıran özel bir analiz bloğu olarak yeniden dizayn edildi.

Hem Ofis hem de Fabrika yapay zeka motorlarındaki tüm ekrana yazı yazdırma ve şekil çizdirme işlemleri sistemden söküldü. İşlemci gücü sadece poz kestirimi ve skorlama için kullanılarak kare hızı optimizasyonu sağlandı.

Motorların hesapladığı tüm veriler (Açı, Mesafe, REBA/RULA skorları, ihlal durumları), doğrudan ekrana basılmak yerine temiz bir yapıya paketlendi. Backend ile Frontend arasındaki veri iletimi tam modüler bir mimariye kavuşturuldu.

Motorların güncellenmesi sırasında oluşan bağlama hataları ve arayüz eksiklikleri tespit edilip sistemin çökmesini engelleyecek şekilde onarıldı.

Matplotlib tabanlı canlı postür grafiğinin Y ekseni tavan değeri ve kırmızı tehlike eşik çizgisi, seçilen çalışma moduna göre (Ofis için 130, Fabrika için 45) otomatik olarak kendini yeni sınırlara kalibre edecek şekilde akıllandırıldı.

Sesli uyarı sistemi, her ufak postür sapmasında arka arkaya tetiklenip spam yaratması engellenerek doğrudan ana arayüzdeki akıllı grafiğe bağlandı. Artık sesli asistan, yalnızca operatörün risk verisi belirlenen kırmızı tehlike eşiğini aştığı zaman devreye girerek gerçek bir iş güvenliği asistanı gibi çalışıyor.

Ses işleme mekanizmaları yapay zeka motorlarının temel yapılarına tam entegre edildi ve soğuma süreleri optimize edildi.

## Aşama 16:
Bu güncelleme ile İSG Asistanı, sabit bir analiz programı olmaktan çıkarak çoklu durumları yönetebilen modüler ve dinamik bir yapıya kavuşturulmuştur. Yapay zeka motorunun ve arayüzün birbiriyle senkronize çalışması optimize edilmiş, fabrika ve ofis ortamları için senaryolar arası anlık geçiş altyapısı tamamlanmıştır.

Kontrol paneli menüsü, kullanıcı karmaşasını önlemek adına hiyerarşik bir düzene sokulmuştur. "Fabrika Senaryoları" ve "Ofis Senaryoları" olmak üzere iki belirgin kategori oluşturulmuştur.
Fabrika kategorisi altına "Lojistik / Taşıma" ve "Yüksekte Çalışma" senaryoları entegre edilmiş, bu modlar butonlar aracılığıyla tek tıkla seçilebilir hale getirilmiştir.
Faz 3'te geliştirilecek olan "Forklift Hız Takibi" modülü için tasarımsal alan rezerve edilmiş ve sisteme pasif buton olarak eklenerek arayüz bütünlüğü sağlanmıştır.
Menü öğelerinin boyut, renk ve konumlandırmaları, endüstriyel bir kontrol paneli standartlarına uygun olarak simetrik şekilde hizalanmıştır.

Sistemin başlatma motoru (fabrika_modunu_baslat), tetiklenen butona göre özel parametreler (aktif senaryo adı ve spesifik video kaynağı) alacak şekilde yeniden programlanmıştır.
"Lojistik / Taşıma" durumu için test_video.mp4 kaynağı, "Yüksekte Çalışma" durumu için ise test_video3.mp4 kaynağı dinamik olarak sisteme bağlanmıştır.
Modlar arası geçiş yapıldığında, arka planda çalışan eski donanım ve video kaynaklarının serbest bırakılması sağlanmıştır. Bu sayede yeni senaryoya geçildiğinde eski videonun ekranda takılı kalması sorunu kalıcı olarak çözülmüş ve performans artırılmıştır.

Kullanıcı arayüzden yeni bir senaryo seçtiğinde, sistem önceki durumu güvenli bir şekilde sonlandırır. Ardından sadece o senaryoya ait spesifik kuralları yükleyerek kaynak tüketimini minimuma indirir. 

## Aşama 17:

Bu güncelleme ile İSG Asistanı, yalnızca postür analizine odaklanan statik bir program olmaktan çıkarak, dinamik araç ve hız takibi de yapabilen çok yönlü bir endüstriyel güvenlik merkezine dönüştürülmüştür. Sistem mimarisine eklenen yeni modüller sayesinde görüntü işleme algoritmaları ve kullanıcı arayüzü tam senkronize hale getirilmiş, böylece farklı risk senaryolarının tek bir kontrol paneli üzerinden kesintisiz yönetilebilmesi sağlanmıştır.

Daha önce arayüzde pasif olarak rezerve edilen "Forklift Hızı" modülü aktif hale getirilerek sisteme entegre edilmiştir. Bu modül kapsamında, kamera açısından kaynaklanan perspektif yanılgılarını gidermek amacıyla kuş bakışı matris dönüşümü algoritmaları projeye dahil edilmiştir. Belirlenen referans noktaları üzerinden zemin düzleştirilmiş ve OpenCV'nin yüksek hassasiyetli TrackerCSRT algoritması ile hedeflenen aracın merkez koordinatları bu düzleme yansıtılmıştır. Elde edilen pikseller arası mesafe, piksel-metre oranına ve videonun kare hızına bölünerek aracın gerçek anlık hızı kilometre/saat cinsinden hesaplanabilir hale getirilmiştir. Sistem için güvenli hız sınırı 7 km/s olarak belirlenmiş olup, bu değerin aşılması durumunda ihlal sayacını ve görsel uyarı mekanizmalarını anında tetikleyecek arka plan mantığı kurulmuştur.

Kullanıcı deneyimini kesintiye uğratan ve pencerelerin arka planda kalarak kilitlenmelere yol açmasına neden olan harici nesne seçim pencereleri sistemden tamamen arındırılmıştır. Bunun yerine, hedef aracın doğrudan kontrol paneli içindeki canlı video ekranı üzerinden seçilebilmesini sağlayan dinamik fare dinleme olayları sisteme entegre edilmiştir. Kullanıcının arayüzde yaptığı tıklama ve sürükleme işlemlerinin orijinal video boyutlarına milimetrik olarak eşleşebilmesi için, arayüzdeki video oynatıcı çerçevenin anlık genişlik ve yükseklik değerleri üzerinden dinamik bir oranlama formülü geliştirilmiştir. Bu sayede ekran çözünürlüğü veya pencere boyutu değişse dahi, farenin çizdiği takip kutucuğunun hedef üzerinde sıfır kayma ile kusursuz bir şekilde konumlandırılması garanti altına alınmıştır.

Kontrol panelinde yer alan alt bilgi gösterge kartları, seçilen senaryonun bağlamına göre anlık olarak şekil değiştirecek dinamik bir yapıya kavuşturulmuştur. Ofis, taşıma, yüksekte çalışma ve forklift senaryolarının analiz ettiği parametreler birbirinden tamamen farklı olduğundan, modlar arası geçiş yapıldığında arayüzdeki başlıklar da kendini bu yeni duruma adapte etmektedir. Ofis modunda ergonomi skoru ve kambur açısı gösterilirken, taşıma modunda REBA skoru ve bel/diz açısı öne çıkarılmaktadır. Forklift modu aktif edildiğinde ise bu kartlar yerini anlık hız, hız sınırı ve sürüş durumu gibi tamamen araca özel metriklere bırakmaktadır. Aynı zamanda sistem durdurulduğunda tüm bu veri alanlarının bekleme durumuna geçmesi sağlanarak önceki senaryoya ait verilerin ekranda yanıltıcı biçimde kalması engellenmiştir.

Yapay zeka motorunun ürettiği verilerin arayüze yansıtılması aşamasına özel bir filtreleme katmanı eklenerek yanlış veya bağlamsız uyarıların önüne geçilmiştir. Özellikle "Yüksekte Çalışma" senaryosu sırasında motorun genel postür analizinden kaynaklı ürettiği "bel bükülmesi" gibi alakasız uyarılar arayüz katmanında tamamen maskelenmiştir. Bu senaryoda uygulamanın odağı, personelin hareketlerinden ziyade donanımına ve emniyet kemerine kaydırılarak, sadece kemer takılı olup olmadığına göre kritik uyarı üretmesi sağlanmıştır. Tüm bu geliştirmelerle sistem, ortamın gereksinimlerine göre en doğru veriyi en temiz arayüzle sunan profesyonel bir yapıya ulaşmıştır.

## Aşama 18:

Bu güncelleme ile İSG Asistanı, salt temel görüntü işleme tabanlı bir analiz aracı olmaktan çıkarak, derin öğrenme destekli çevresel farkındalık yeteneklerine sahip tam kapsamlı bir otonom güvenlik merkezine dönüştürülmüştür. Sistemin mevcut takip ve analiz iskeletine entegre edilen YOLOv8 nesne tanıma modeli sayesinde, uygulamanın kameradaki pikselleri anlamlandırma kapasitesi artırılmış ve statik senaryoların ötesine geçilerek sahada hareket halindeki çoklu aktörlerin birbiriyle olan etkileşimleri eş zamanlı olarak denetlenebilir hale getirilmiştir.

Endüstriyel sahaların en kritik kurallarından olan Kişisel Koruyucu Donanım tespiti, yenilikçi bir hibrit yaklaşımla sisteme kazandırılmıştır. Uygulama, ağır yapay zeka modelleriyle bilgisayarı yormak yerine; YOLOv8 modelini yalnızca sahada bulunan "insan" sınıfını yüksek isabetle tespit etmek için kullanmakta, tespit edilen kişilerin donanım analizini ise hafif ve hızlı olan OpenCV renk uzayı algoritmalarıyla gerçekleştirmektedir. Yapay zekanın belirlediği kişi sınırlayıcı kutusunun en üst %20'lik dilimi baret (sarı/beyaz), %20 ile %60 arasındaki gövde bölgesi ise reflektörlü yelek (fosforlu renkler) tespiti için dinamik olarak taranmaktadır. Bu sayede ortamdaki diğer cansız nesnelerin (sarı koliler veya araçlar) hatalı alarm üretmesinin önüne geçilmiş, yüksek performanslı ve hatasız bir donanım denetim mekanizması oluşturulmuştur.

Fabrika içi lojistik operasyonlarında en büyük kaza riskini oluşturan insan-araç etkileşimleri için dinamik bir "Çarpışma Risk ve İhlal Sistemi" geliştirilmiştir. Bu modülde, TrackerCSRT algoritması ile takip edilen forkliftin konum verileri ile YOLOv8 modelinin tespit ettiği yaya konum verileri tek bir potada eritilmiştir. İki farklı veri kaynağı arasındaki uzaklığın, iki boyutlu kamera ekranındaki pikseller üzerinden hesaplanmasının yaratacağı perspektif yanılgılarını ve sahte alarmları önlemek amacıyla matematiksel bir düzeltme uygulanmıştır. Hem hedeflenen aracın hem de yayanın zemin temas noktaları, sistemin kuş bakışı perspektif matrisine tabi tutulmuş ve pikseller gerçek dünya zeminine yansıtılmıştır. Bu sayede ekran üzerindeki yanıltıcı mesafeler yerine, nesneler arasındaki gerçek metrik mesafe hesaplanabilir hale getirilmiştir. Mesafe 2.5 metrenin altına düştüğünde sistemin anında ihlal üretmesi, taraflar arasına kırmızı bir vektör çizgisi çekmesi ve kritik uyarı mekanizmalarını devreye sokması sağlanmıştır.

Geliştirilen bu yeni yapay zeka ve mekansal analiz modüllerinin arayüz ile olan etkileşimi, görüntü kirliliği yaratmayacak profesyonel bir sadelikte yeniden dizayn edilmiştir. "Yüksekte Çalışma" ve "Taşıma" senaryolarında bilgi kartları güncellenerek, donanım kontrol kartına emniyet kemerinin yanı sıra baret ve yelek durumları da dinamik metinler halinde entegre edilmiştir. Ayrıca, ekrandaki kişi üzerine basılan uyarı etiketleri, önceki postür motorunun ürettiği görsel bileşenlerle üst üste binmeyecek ve birbirini ezmeyecek şekilde y koordinatlarında kaydırma değerleriyle optimize edilmiştir. Tüm bu optimizasyonlar sonucunda proje; çok katmanlı, akıllı ve her türlü endüstriyel senaryoya anında adapte olabilen pürüzsüz bir arayüze kavuşmuştur.