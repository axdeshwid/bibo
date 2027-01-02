# Bibo dil yol haritası, v2.12.0 ile v3.0.0

**Karar durumu** | Başlangıç noktası [v2.11.0](https://github.com/axdeshwid/bibo/tree/v2.11.0) · v2.12.0 tamamlandı · diğer sürümler taslak · [English](../language-roadmap.md)

Öncelik, aynı Bibo programının her iki motorda da öngörülebilir sonuç vermesi, hatanın doğru ifadeyi göstermesi ve veri büyüdüğünde süre ile belleğin denetlenebilmesi. İlk iş paketi mevcut programları doğrudan etkiliyor. Daha sonra dil özellikleri, eşzamanlılık ve paket çözümleme geliyor. Editör her adımda dilde kesinleşen davranışı yansıtacak. Sürüm numaraları takvim taahhüdü içermiyor.

## 1. Kaynak kod incelemesi

İnceleme v2.11.0 etiketindeki 38 Python modülünü ve 18 Bibo kütüphanesini envantere alır. Aşağıdaki bulgular ilgili uygulama yollarına, belgelere ve seçili programların iki motorla çalıştırılmasına dayanır. Her satırın doğruluğunun kanıtlandığı veya her platformun yeniden sınandığı anlamına gelmez.

| Alan | Mevcut uygulama ve kanıt | Kullanıcıya etkisi ve karar |
|---|---|---|
| Sözcükler ve dilbilgisi | [Lexer](../../bibo/lexer.py), [ayrıştırıcı](../../bibo/parser.py) ve [gramer](../grammar.md) farklı işleç listeleri taşıyordu. Dosya sonundaki tek F harfi iç hataya yol açıyordu. | P0. Uç durumları kalıcı teste ekle. Belgede geçen üs atamasını uygula. Tek isimli döngü hedefini ve dilimlerin salt okunur oluşunu açıkla. |
| Değerler | [Çalışma zamanı](../../bibo/runtime.py) boolean ve sayı eşitliğini ayırır. Liste ve map eşitliği iç içe değerlere iner. range değişebilir liste, lazy_range tekrar kullanılabilir aralık verir. | P1. Döngüsel koleksiyonlar, çok derin yapı, büyük sayı, NaN ve taşma için açık davranış tablosu çıkar. Varsayılan liste davranışını koru. |
| Kapsam | [AST](../../bibo/ast_nodes.py) ve ayrıştırıcı ortak. Fonksiyon içindeki atama tüm gövde için yerel bağ üretir. Varsayılan parametreler tanım anında hesaplanır. | P0. Ölü kod temizliği, gölgeleme ve kapanışlar aynı bağlama sonucunu kullanmalı. Varsayılanlar sessizce değişmeyecek. |
| Derleme | [VM derleyicisi](../../bibo/compiler.py) için sabit katlama, ulaşılamayan komutların elenmesi ve komut birleştirme var. [Bibo’nun varsayılan motoru](../../bibo/pybackend.py) AST üzerinden ayrı kod üretiyor. İki tarafta ayrı isim taramaları var. | P0. Önce kapsam ve kaynak konumu analizi paylaşılacak. Yeni ara gösterim ancak mevcut iki yolun sonuçlarını korursa kullanılacak. |
| Yürütme | [VM](../../bibo/vm.py) yığın, yerel yuva ve özel çağrı yolları kullanıyor. Bibo’nun varsayılan motoru tip çıkarımı, tamsayı uzmanlaştırması ve önbellek içeriyor. REPL ve debugger VM kullanıyor. | P0. Birleştirilmiş komutlar yükleme konumunu kaybediyordu. Hataları, izlemeyi ve sıcak döngüleri birlikte test et. |
| Tanılama | [Fuzz aracı](../../tools/fuzz.py) v2.11.0'da sütunu kaydedip kıyaslamadan çıkarıyordu. Python önerileri henüz çalışmamış atamaları görebiliyordu. | P0. Karşılaştırmayı sıkılaştır, hatayı yakalayan programın gördüğü sütunu da denetle. |
| Koleksiyonlar | [lists.bibo](../../bibo/lib/lists.bibo) sıralamada eklemeli sıralama, tekilleştirmede büyüyen listeyi tarama kullanıyordu. İkisi de en kötü durumda karesel. | P1. Önce sıralama. Ardından tekilleştirmede skaler anahtarlar için hızlı yol ve iç içe değerler için mevcut eşitlik kuralı. |
| Veri ve G/Ç | [Dosyalar](../../bibo/lib/files.bibo) satır akışı, [SQLite](../../bibo/sqlitemodule.py) kayıt noktasıyla toplu yazma, [numeric](../../bibo/numericmodule.py) açık kaynak bırakma sağlıyor. | P1. Büyük sonuç kümeleri için sınırlı parçalar, iptal ve kaynak sahipliği. Toplu yazmayı tekli çağrı hızından ayrı ölç. |
| Bellek ve eşzamanlılık | [Ağ](../../bibo/netmodule.py), [süreç](../../bibo/processmodule.py), [native](../../bibo/nativemodule.py) ve numeric modüllerinde süreç düzeyinde kaynak tabloları var. [Web](../../bibo/lib/web.bibo) TLS, paralel istekler ve işçi süreçleri destekliyor. | P0 önkoşulu. Kilitler tek başına oturum sahipliğini tanımlamaz. Dil düzeyinde iptal ve görevler için sahiplik kuralları gerekiyor. |
| Modül ve dağıtım | İki motorda benzer find_module uygulamaları, ayrıca [LSP](../../bibo/lsp.py) çözümlemesi var. Noktalı import, proje şablonları ve Python paketleri var. Bibo bağımlılık kilidi ve sürüm çözücüsü yok. | P1. Önce çözümleme sırası ve çakışma kuralları, sonra çevrimdışı kurulabilen paketler. |
| Araçlar | [Lint](../../bibo/linter.py), [biçimlendirici](../../bibo/formatter.py), [test çalıştırıcı](../../bibo/testrunner.py), profiler ve dil sunucusu var. Bibo test dosyaları doğrudan Bibo’nun varsayılan motorunu kullanıyor. | P1. İki motor seçeneği, ortak tanılama ve sözdizimi testleri. IDE yenilemesi bu planın dışında. |
| Platform sınırı | [Python köprüsü](../../bibo/pymodule.py), C çağrıları, GUI, oyun ve medya modülleri mevcut. İki yürütme yolu da Python sürecine dayanıyor. | P2. Native derleme için önce sınırlı bir hesaplama alt kümesi denenecek. Harici kütüphaneyi çağırmak bağımsız bir çalışma zamanı sağlamıyor. |

P0 doğruluk veya sıradaki aşamayı engelleyen işi, P1 ölçülebilir kullanıcı kazanımını, P2 fizibilite araştırmasını gösterir. [Önceki platform planı](platform-yol-haritasi.md) tarihsel kayıttır. [Performans planı](performans-plani.md) önceki ölçümler için geçerlidir.

## 2. v2.12.0 | Çekirdek, doğruluk ve ölçek

| İş | Durum | Teslim ve doğrulama |
|---|---|---|
| 12A Hata konumları | Yerel aday | Eksik isimde değişkeni, tür hatasında işleci, geçersiz çağrıda çağrı noktasını kullan. İç içe çağrı, yakalanmış hata, öneri ve iz testleri. Modül önbelleğini yeni kaynak haritasıyla yenile. |
| 12B Döngüler | Yerel aday | VM aynı satırdaki iterasyon ve hedefe yazmayı birleştirir. Bibo’nun varsayılan motoru basit değişkenlerde toplama, çıkarma ve çarpma atamalarını mevcut tür kontrolleriyle hızlandırır. Ortasına atlama varsa veya satır değişiyorsa VM komutları ayrı kalır. Boş dizi, break, continue, finally, iç içe döngü, debugger ve değiştirilen range testleri. |
| 12C Sıralama | Yerel aday | Sıralı parçaları bulup kararlı biçimde birleştir. En kötü süre O(n log n), sıralı veri O(n), ek alan O(n). Boş, tekli, eşit sayılar, Unicode, karışık tür ve değişmeyen girdi testleri. |
| 12D Dilbilgisi | Yerel aday | Üs ataması, dosya sonu f/F, kayan nokta taşması, biçimlendirme, REPL devamı, sözdizimi renklendirme. Geçersiz üs hedefe yazmamalı. |
| 12E Ortak analiz | Yerel aday | İki eski kapsam çözümleyicisi ile yeni bildirim sırası karşılaştırıldı. Derleyiciler ve lint ortak bağlama bilgisini kullanıyor. |
| 12F Büyük veri | Yerel aday | Tekilleştirme, SQLite ve UTF-8 dosya okuma 1.000, 10.000 ve 100.000 öğede ölçüldü. Süre, izlenen tahsis ve süreç tepe belleği ayrı raporlandı. |
| 12G Performans | Yerel aday | v2.10.0 ile aynı çağrılarda Fibonacci süresi %45,3 ve tekil SQLite yazma ile sayfa okuma süresi %24,7 azaldı. Üç karşılaştırmanın tümünde %30 ve %20 hedefleri geçildi. |
| 12H Sürüm adayı | Windows | Windows kurulumu, wheel ve kaynak paketi temiz klasörlerde sınandı. İki motor, çevrimdışı kılavuz, iki dilde geçiş notları ve çalışan örnekler doğrulandı. |

**Ölçüm kararı.** v2.11.0 ile aynı makinede her iki VM döngüsünde en az %10 ve 384 öğelik ters ve karışık sıralamada her iki motorda en az %30 süre azalması ilk hedef. Başlangıç, while, çağrı, web p95 ve bellek kontrolleri ayrı tutulur. İki bağımsız karşılaştırmada %5 üzeri gerileme varsa gürültü, dağılım ve maliyet araştırılır. Tek bir hızlı çalıştırma yeterli değildir. Eski CI sınırları gevşetilmez. Açık hedefler ancak yeni ölçüm ve gerekçeli kapsam kararıyla ertelenir.

**12E sonucu.** [Kapsam denetimi](../../tools/check_bindings.py) 20 elle yazılmış örneği, REPL yeniden tanımını ve 81 dosyadaki 445 fonksiyonu kontrol eder. Kapanışın kaç üst kapsamdan okuduğu, ilk okumanın satır ve sütun aralığı, ilk atama ve parametreler ortak tabloda tutulur. Lint gölgelenmiş okumaları ayırır. Derleyiciler yalnızca bildirim akışını kullanır. Her birinde `USE_SHARED_BINDINGS` ayrı kapatılabilir. Bibo’nun varsayılan motoru kaçış analizini liste sabiti atanabilecek adlarla sınırlar. 400 isimde kod üretim süresi iki ölçümde de %90'dan fazla azaldı.

**12F–H sonucu.** [Ölçümler ve sınırlar](../core-212.md) · [Geçiş](../github/release-v2.12.0-tr.md) · [Satır örneği](../../examples/stream_rows.bibo). `lists.unique` temel değerler için karma tablosu kullanır. `sqlite.each_row` okunan grubu sınırlar. Tekli SQLite ve Fibonacci ölçümlerinde v2.10.0 tabanı korunur. Yerel doğrulama Windows içindir. Diğer platformların CI sonuçları ve yayın ayrıca izlenir.

```sh
python tools/check_bindings.py
python -m unittest tests.test_v212 tests.test_v212_core
python tools/benchmarks/bench_scale.py
python tools/fuzz.py --iterations 2000 --seed 212
```

## 3. v2.13.0 | Dil tasarımı ve statik analiz

12E'nin isim ve konum tablosu önkoşuldur. Önce dil davranışı için çalıştırılabilir örnekler ve karşı örnekler yazılır.

1. Fonksiyon çağrılarında adlandırılmış argümanlar için değerlendirme sırası, çifte değer, eksik parametre, varsayılan değer ve bilinmeyen ad kuralını tanımla. Büyük arayüz değişikliklerinden önce bu dil özelliğini iki motorda bitir.
2. İsteğe bağlı tür açıklamaları ve çalıştırmadan denetleyen bir komut tasarla. İlk kapsam sayı, metin, boolean, null, liste, map ve fonksiyon imzası. Açıklamasız kod dinamik kalır. Çıkarılan tür tek başına çalışma zamanı kontrolünü kaldırmaz.
3. Desen eşleme için ayrı tasarım hazırla. İlk deneme sabit, liste ve map desenleri, bağ kapsamı, başarısız eşleşme ve koruyucu ifadeleri kapsar. Yeni sözcükler eski isimleri bozmamalı. Generics ve kayıt tipleri için gerçek kütüphane örnekleri ve tür çıkarımı maliyeti incelenmeden sözdizimi dondurulmaz.

**Çıkış koşulu.** Her kabul edilen özellik için pozitif ve negatif gramer örnekleri, iki motor, biçimlendiricide ikinci geçişte değişmeyen çıktı, REPL, LSP ve Türkçe/İngilizce rehber. Eski örnekler düzenleme gerektirmeden çalışır. Tasarım denemeleri varsayılan dil dışında kalır.

## 4. v2.14.0 | Görevler, iptal ve kaynak sahipliği

1. Ağ, süreç ve sayısal kaynaklar için açan oturum, sonlandırma ve tekrar kapatma sözleşmesi yaz. Normal dönüş, hata ve iptal yollarında açık kaynak sayısı ölç.
2. Önce zamanlayıcı, bekleme, süre aşımı ve sınırlı görev grubu. Tek görevdeki hatanın kardeşlere nasıl iletildiğini ve finally bloklarını tanımla. Bloklayan G/Ç için sınırlı işçi kuyruğu kullan. CPU paralelliği için ayrı süreç seçeneğini ölç.
3. Bu davranış doğrulandıktan sonra async ve await için bağlama duyarlı sözdizimi dene. VM askıya alınan çerçeveleri, Bibo’nun varsayılan motoru aynı iptal ve iz sözleşmesini taşımalı. SQLite işlem ortasında iptal ve bağlantı kapatma örnekleri zorunlu.

**Çıkış koşulu.** Sahte saatli deterministik testler, yerel ağda yavaş istemci ve 1.000 oluştur/iptal çevrimi. Bekleyen görev, açık tanıtıcı ve yaşayan işçi sayıları başlangıca döner. Tek iş ve eşzamanlı yükte gecikme, kuyruk ve tepe bellek raporlanır.

## 5. v2.15.0 | Paketler ve standart kütüphane

1. Çalışma zamanı, komut satırı ve LSP için tek modül çözümleyici. Mevcut standart kütüphane önceliği, paket başlangıç dosyası, noktalı adlar ve döngü raporları korunur.
2. Yerel bağımlılıklar ile proje bildirimi ve sürüm kısıtlarını dene. Kilit dosyası doğrudan ve dolaylı sürümleri, kaynağı ve bütünlük bilgisini tutar. Çakışmada bağımlılık zincirini göster. Önce çevrimdışı önbellek ve atomik kurulum, daha sonra uzak kayıt hizmeti için ayrı karar.
3. Kütüphane kapsamını dosya yolları, akışlı CSV/JSON, tarih ve saat dilimleri ile genişlet. Kodlama ve boş değer davranışını örnekle. Ağdan indirme ve kurulum sırasında kullanıcı kodu çalıştırma varsayılan olarak kapalı kalır.

**Çıkış koşulu.** Aynı proje iki temiz dizinde aynı bağımlılık ağacını üretir. Çevrimdışı tekrar kurulum, bozuk arşiv, çakışma, kesilen kurulum, geri dönüş ve Windows yol testleri geçer. Eski tek dosyalı komut için proje dosyası gerekmez.

## 6. v2.16.0 | Derleyici ve native fizibilitesi

12E ve dil davranışı testleri temel alınır. Bu iş paket yöneticisinden bağımsız prototiplenebilir.

- Temel bloklar, dallanma, değer türü, yan etki, hata kenarı ve kaynak aralığı içeren küçük bir ara gösterim tasarla. İlk hedef saf tamsayı fonksiyonları ve döngüler.
- Doğrulayıcı ile geçersiz hedef, tanımsız değer ve bozuk kaynak haritasını reddet. Sabit katlama, ölü kod ve küçük fonksiyonu çağrı yerine açma geçişlerini ayrı ayrı ölç. Debug ve profil kiplerinde iz doğruluğunu koru.
- Önceden derleme prototipini varsayılan kurulumdan ayır. Taşma veya desteklenmeyen türde yan etki başlamadan mevcut motora dön. Çağrı sınırı, derleme süresi, ikili boyutu, soğuk açılış ve bellek dahil toplam maliyeti ölç. JIT ancak çalışma profili maliyeti karşılıyorsa ayrı deney olur.

**Karar koşulu.** En az üç farklı hesaplama yükünde Bibo’nun varsayılan motoruyla karşılaştır. Isınmış sürelerin geometrik ortalamasında en az 1,5 kat hız, aynı sonuçlar ve açıklanmış başa baş çağrı sayısı olmadan varsayılan yapma. Başarısız deney de ölçümleriyle kapatılabilir. Tamamen bağımsız Bibo için bellek yönetimi, modül yükleme, hata modeli ve FFI ayrıca tasarlanmalıdır.

## 7. v3.0.0 | Uyumluluk ve geçiş

Büyük sürüm yalnızca [sürüm politikasına](surumlendirme.md) göre gerekli bir uyumsuzluk kabul edilirse açılır. Şu anda kabul edilmiş kırıcı değişiklik yok. Adaylar paylaşılan değişebilir varsayılanlar, kaynak sahipliği ve belirsiz dönüştürme kurallarıdır. Her biri için kullanıcı yararı, bozulan örnek, uyumlu seçenek ve geri dönüş planı yazılır.

| Aşama | Zorunlu kanıt |
|---|---|
| Son 2.x | Kullanımdan kalkacak davranışlar için uyarı, dosya ve satır veren tarayıcı, eski/yeni çalıştırma örnekleri. |
| Alfa | Geçiş aracı önce yalnızca fark üretir. Belirsiz düzenlemeleri işaretler. Otomatik düzenleme ayrı seçilir ve ikinci çalıştırmada yeni fark üretmez. |
| Beta | Dilbilgisi, standart kütüphane yüzeyi ve gerekliyse ABI dondurulur. Eski ve taşınmış örnekler iki motorla karşılaştırılır. |
| Sürüm adayı | Temiz kurulum ve yükseltme, kullanıcı verisini koruyan geri dönüş, 2.x destek kararı, bilinen uyumsuzluklar, iki dilde geçiş rehberi. |
| Karar | Açıklanmayan davranış farkı veya veri kaybı riski varsa çıkış durur. Kırıcı karar yoksa uyumlu 2.x yayınları sürer. |

## 8. Her sürüm için doğrulama

- Her dil değişikliğine bir küçük Bibo programı, beklenen sonuç, hata örneği ve motor karşılaştırması ekle. Ortak hatalara karşı beklenen sonuçları ayrıca sınamak gerekir.
- Çıktı, çıkış kodu, hata türü, mesaj, satır, sütun ve çağrı izi karşılaştırılır. Rastgele testteki her hata küçültülüp kalıcı örneğe çevrilir.
- Windows, Linux ve macOS üzerinde desteklenen Python sürümleriyle mevcut CI matrisini koru. Yerel Windows sonucu tüm platformları temsil etmez.
- Her ölçümde git tabanı, Python sürümü, aynı makine, ısınma, tekrarlar, ham örnekler ve çıktı doğrulaması bulunmalı. Süre ölçümü ile bellek izlemesini ayır. [İlk karşılaştırma](../core-212.md) ve [testler](../../tests/test_v212.py) izlenebilir kayıtları sağlar.
- Sürüm öncesi kaynak, paket, kurulum, örnekler ve çevrimdışı kılavuz aynı özellikleri sunmalı. Yayın ve sosyal paylaşım ayrı karardır.
