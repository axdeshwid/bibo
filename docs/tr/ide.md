# Bibo IDE (`bibo ide`)

`bibo ide`, Visual Studio Code düzeninden esinlenen, Bibo için geliştirilmiş
bir masaüstü editörüdür. Python ve Tkinter ile çalışır. Kod önerileri, imleç
üzerindeki açıklamalar ve tanıma gitme için aynı süreçte Bibo dil sunucusunu
kullanır. Harici eklenti veya ağ bağlantısı gerekmez.

## IDE'yi başlatma

```bash
bibo ide                         # Karşılama sayfası
bibo ide examples/hello.bibo     # dosyayı aç; klasörü çalışma alanı olur
bibo ide --folder projem         # proje klasörü aç
bibo ide src/main.bibo --folder projem
bibo ide --help
```

Kaynak depodan `python -m bibo ide` kullan. Tkinter ya da grafik ekran
olmayan makinede komut hata yazar ve 2 koduyla çıkar; orada `bibo debug`,
`bibo repl` ya da VS Code eklentisini kullan.

## Çalışma alanı

- Ortadaki arama kutusu dosyalara, komutlara ve fonksiyonlara ulaşır.
  Sağ üstteki düğmeler yan çubuğu, alt paneli, terminali veya komut paletini açar.
- Soldaki simgeler Explorer, Search, Run and Debug ve Bibo Docs görünümlerini
  değiştirir. En alttaki Manage menüsünden kod önerilerini, anlık denetimi ve
  minimap'i yönetebilirsin. `Reset Layout` panel boyutlarını ve düzeni sıfırlar.
- Yan çubuğun sağ kenarını, alt panelin üst kenarını veya iki editörün arasını
  sürükleyebilirsin. Editör sekmelerinin sağındaki üçgen etkin dosyayı çalıştırır.
  Yanındaki ok diğer çalıştırma seçeneklerini açar. Üç nokta menüsünde
  kaydetme, biçimlendirme, denetleme ve arama komutları bulunur.
- En alttaki durum çubuğunda hata ve uyarı sayılarına tıklayarak Problems
  panelini, imleç konumuna tıklayarak satıra gitme kutusunu açabilirsin.

## Karşılama sayfası

Start sayfası yeni proje oluşturur, dosya veya klasör açar ve son kullanılan
öğeleri listeler. Sağdaki bağlantılar çevrimdışı kılavuzu, dil rehberini,
Python API sayfalarını ve sık kullanılan komutları açar. Son sekmeyi kapattığında
bu sayfaya dönersin. `Help -> Welcome` açık sekmeleri kapatmadan önce
kaydedilmemiş değişiklikler için onay ister.

## Projeler ve programlar nereye konur

Bir Bibo programı diskteki bir klasördür. Yeni projeler **projeler klasörüne**,
yani kullanıcının Belgeler klasörü içindeki `Bibo` klasörüne gider:
`Belgeler/Bibo` (`C:\Users\<sen>\Documents\Bibo`; Windows'ta OneDrive'a taşınmış
Belgeler dahil gerçek Documents bilinen klasörü kullanılır, diğer sistemlerde
`~/Documents/Bibo`). Klasör ilk kullanımda oluşturulur.

- `File -> New Project...` (ya da Karşılama sayfasındaki ilk düğme) proje adını
  sorar ve `<projeler klasörü>/<ad>/main.bibo` dosyasını çalıştırılabilir küçük
  bir başlangıç programıyla (`Hello, Bibo!` yazdıran `fn main()`) oluşturur.
  Yeni klasör çalışma alanı olur, dosya sözdizimi renklendirmesiyle sekmede
  açılır ve durum çubuğu projenin nerede oluşturulduğunu söyler. Boş ad,
  geçersiz karakter, Windows'un ayrılmış adları ve zaten var olan adlar koyu
  diyalog içinde reddedilir.
- `File -> Open Projects Folder` projeler klasörünün kendisini çalışma alanı
  olarak açar; böylece her proje Explorer'da bir alt klasör olarak görünür.
- `File -> Open Folder...` diskteki herhangi bir klasörü çalışma alanı yapar;
  programlar diskte her yerde durabilir (örneğin Masaüstü'ndeki bir klasör ya
  da başka bir sürücü). Klasör seçmeden tek dosya açılırsa dosyanın üst
  klasörü çalışma alanı olur.
- `New File` (`Ctrl+N`) adsız bir tampon başlatır. Açık klasör yokken Open
  diyalogları ve `Save As` (`Ctrl+Shift+S`) projeler klasöründen, varsa en son
  kullanılan klasörden başlar. Çalışma alanı dışındayken adsız bir dosya
  kaydedilince dosyanın klasörü çalışma alanı olur ve dosyalar hemen
  Explorer'da görünür.
- Proje içinde Explorer `.bibo` dosyaları ve klasörler oluşturur (boş alana
  çift tıkla, başlık düğmeleri ya da sağ tık menüsü); `Ctrl+P` adla dosya
  bulur, `Ctrl+Shift+F` bütün klasörde arar. `F5` etkin dosyayı kendi
  klasöründen çalıştırır; yerel `import` deyimleri normalde olduğu gibi
  çözülür.

## Explorer ve Outline

- `File -> Open Folder...` (ya da Karşılama düğmesi) bir çalışma
  alanı açar. Klasör seçmeden tek dosya açılırsa dosyanın üst klasörü otomatik
  çalışma alanı olur.
- Explorer ağacı klasör ve dosyaları gösterir; klasörler tıklanınca tembel
  yüklenir, `Enter` veya çift tıkla açılır; dosyalar sekmede açılır. `.git`,
  `__pycache__`, `node_modules`, `_site`, `dist`, `build` ve sanal ortamlar gibi
  derleme/önbellek klasörleri gizlenir. `.bibo` dosyaları Bibo logo ikonunu,
  diğerleri genel dosya ikonunu kullanır.
- Başlık düğmeleri ağacı daraltır ya da yeniler; yeni klasör ve yeni dosya
  başlatır. `File -> New File in Project Folder` (`Ctrl+Shift+N`) ve
  `File -> New Folder in Project Folder` aynı işi menüden yapar.
- **Dosya ve klasör oluşturma:** başlık düğmelerini kullan, Explorer'da boş
  alana çift tıkla ya da bir dosya, klasör veya boş alana sağ tıklayıp
  `New File` / `New Folder` seç. Ağacın içinde koyu bir satır içi metin kutusu
  açılır; adı yazıp `Enter`'a bas. Uzantısız dosya adına `.bibo` eklenir;
  `Escape` ya da boş kutuyla başka yere tıklamak iptal eder. Geçersiz
  karakterler, Windows'un ayrılmış adları ve zaten var olan adlar pencere
  içinde bir diyalogla reddedilir, kutu düzeltme için açık kalır. Yeni dosya
  sekmede açılır ve ağaçta seçilir; yeni klasör açılıp seçilir. Bir klasörün
  altındaki satırlarda oluşturulan öğe o klasörün içine, boş alanda
  oluşturulan öğe proje köküne gider.
- **Yeniden adlandırma ve silme:** bir satıra sağ tıkla (ya da `F2` /
  `Delete`) ve `Rename`, `Delete`, `Copy Path`, `Reveal in File Explorer`
  seçeneklerini kullan. Rename aynı satır içi kutuyu açar; açık belgeler ve son
  dosyalar listesi yeni adı izler, klasör adı değişince içindeki dosyalar da
  taşınır. Delete onay ister, dosyayı ya da klasör ağacını siler ve silinen
  öğenin içindeki temiz sekmeleri kapatır. Çalışma alanı kökü Explorer'dan
  yeniden adlandırılamaz veya silinemez.
- Dosyayı tek tıklamayla açabilirsin. **Open Editors** bölümünü genişleterek
  açık belgeleri ve kaydedilmemiş değişiklikleri gör. **Outline** bölümünde
  bir fonksiyona tıklayarak ilgili satıra git.
- `Ctrl+B` yan çubuğu gizler/gösterir. Etkin etkinlik ikonuna tıklamak da onu
  açar/kapatır.

## Editör

- Sekmeleri sürükleyerek sırala. Açık renkli nokta kaydedilmemiş değişiklikleri
  gösterir. Orta tık sekmeyi kapatır. Sağ tıkla diğer sekmeleri kapatabilir,
  dosya yolunu kopyalayabilir veya dosyayı klasöründe gösterebilirsin.
- `Ctrl+\` iki farklı belgeyi yan yana gösterir. Tek belge varsa ikinci
  bölmede boş bir sekme açılır. Bir bölmeye tıklayıp sekme seçtiğinde yalnız
  o bölme değişir. Aynı kısayol iki bölmeyi birleştirir. Minimap tek bölmeye
  dönünce yeniden görünür.
- **Kod yardımı.** `import math` yaz, sonraki satırda `math.sq` gir.
  `sqrt` önerisini oklarla seçip Tab veya Enter ile tamamla. Escape önerileri
  kapatır. `Ctrl+Space` elle öneri ister. Fonksiyonun üzerine gelerek
  açıklamasını oku. `F12` veya Ctrl+tık ile tanımını aç.
- Sözdizimi renkleri fonksiyon, değişken, yorum ve dizeleri ayırır. Parantez ve
  tırnak yazdığında kapanış karakteri eklenir. Önceden seçtiğin metin bu
  karakterlerin arasına alınır. Anlık denetim, Problems panelini açmadan
  hataları gösterir. Açıklamayı görmek için hatalı satırın üzerinde bekle.
- **Kenar (gutter):** Satır numaraları, geçerli satır (daha parlak), kırmızı
  kesme noktası noktaları, debugger'ın durduğu satırda sarı ok, hata ve uyarı
  satırlarında kırmızı/sarı noktalar. Kenara tıklamak kesme noktasını değiştirir.
- **Minimap:** Sağdaki dar şerit kodun renkli özetini ve görünüm kutusunu
  gösterir. Minimap'e tıklayıp sürükleyerek kaydırılır.
- **Parantez eşleştirme:** İmlecin yanındaki `()`, `[]` veya `{}` eşini
  vurgular; dize ve yorum içindekileri yok sayar.
- **Otomatik girinti:** `{` ile biten satırdan sonra Enter dört boşluk içeriden
  başlatır; `}` önünde Enter girintili boş satır açıp kapanışı dışa alır.
  Kapanış paranteziyle başlayan satırda Enter girintiyi azaltır.
- **Tab / Shift+Tab** seçili satırları girintiler/geri alır (seçim yoksa
  imleçte dört boşluk ekler/siler).
- **Yorumu değiştir** (`Ctrl+/`) seçili satırlara `# ` ekler/kaldırır.
- **Yakınlaştırma:** `Ctrl+=`, `Ctrl+-`, `Ctrl+0` ya da `Ctrl+fare tekerleği`.
  Seçilen boyut, son dosyalar ve klasörler, pencere geometrisi
  `~/.bibo-ide.json` dosyasında saklanır ve sonraki açılışta geri yüklenir.
- **Kaydetme:** `Ctrl+S` etkin dosyayı, `Ctrl+Shift+S` farklı kaydetmeyi,
  `Ctrl+Alt+S` değişen bütün dosyaları kaydeder. Yeni dosyalar `Untitled-N`
  adını alır. Kaydetme UTF-8 ve `\n` satır sonuyla yazar, eksik son satır
  sonunu ekler. Editör veya pencere kapanırken kaydedilmemiş değişiklikler için
  koyu Save / Don't Save / Cancel penceresi açılır.

## Bul ve değiştir

`Ctrl+F` editörün sağ üstünde koyu bir Bul/Değiştir katmanı açar:

- **Find** imleçten başlar ve başa döner; `Enter` sonraki, `Shift+Enter` önceki
  eşleşmeyi bulur; `↑`/`↓` düğmeleri aynısını yapar.
- **Aa** büyük/küçük harf duyarlılığını açar; çubuk açıkken etkin dosyadaki
  bütün eşleşmeler vurgulanır.
- **Replace All** etkin tampondaki bütün eşleşmeleri değiştirir.
- `Escape` veya `×` çubuğu kapatır ve vurguları temizler.

## Hızlı açma

`Ctrl+P` ile ad veya yolun bir kısmını yaz. Örneğin `utlbbo` ile
`util.bibo` dosyasını bulabilirsin. Başına `>` koyarak komutları, `@` koyarak
etkin dosyadaki fonksiyonları ara. Oklarla seçim yap, Enter veya tek tıkla aç.
Escape ile kapat. Klasör açmadıysan son dosyalar ve proje işlemleri görünür.

## Proje araması

**Search** görünümü (`Ctrl+Shift+F`) proje klasöründeki bütün metin
dosyalarında terim arar ve sonuçları dosyaya göre satır numarası ve parçacıkla
gösterir. **Aa** büyük/küçük harf duyarlı aramayı açar. Sonuca çift tıklayınca
dosya açılır ve satır/sütuna gidilir. Derleme/önbellek klasörleri atlanır, çok
büyük dosyalar yok sayılır; sonuç sınırı 200 eşleşmedir.

## Programları çalıştırma

- **F5** etkin dosyayı gerekirse kaydedip hızlı Python arka ucunda alt süreçte
  çalıştırır. Output paneli otomatik açılır: `> bibo --python main.bibo (fast
  Python backend)` başlığı, program çıktısı ve yeşil `[program exited with code
  N]` satırı (sıfır dışı kodda kırmızı).
- **Ctrl+F5** aynı dosyayı referans VM'de (`--vm`) çalıştırır.
- **Shift+F5**, sekme satırındaki Stop veya `Run -> Stop` çalışan programı IDE'yi
  kapatmadan sonlandırır.
- Programlar dosyanın klasörünü çalışma klasörü ve Bibo'nun normal ortamını
  kullanır; yerel `import` komut satırındaki gibi davranır. Output paneli
  terminal değildir: F5 ile çalışan programdaki `input()` etkileşimli değildir.
  Klavyeden girdi için Terminal sekmesini ya da gerçek terminal/VS Code oynat
  düğmesini kullan.
- **Run and Debug** görünümü aynı Run, Debug, Run on VM ve Stop eylemlerini ve
  kesme noktası listesini sunar.

## Denetleme ve biçimlendirme

- **F6 Check (lint)** etkin tamponda linter'ı çalıştırır, Problems tablosunu
  (önem ikonu, açıklama, dosya, satır, kod) doldurur; sayıyı sekme başlığında,
  durum çubuğunda ve panel alt bilgisinde gösterir. Sorunlu satırlar editörde
  renklenir, kenarda kırmızı/sarı nokta çıkar. Satıra çift tıkla soruna gidilir.
  Sözdizimi hataları satır/sütunla `E001` olarak görünür. Uyarılar `bibo lint`
  ile aynı W001-W005 kodlarıdır.
- **F7 Format** kanonik Bibo biçimlendiricisini uygular ve ardından yeniden
  denetler. Sözdizimi hatası varsa Problems açılır, metne dokunulmaz; zaten
  biçimliyse durum çubuğu bunu söyler.

## Terminal (Bibo REPL)

**Terminal** sekmesi (`Ctrl+backtick` veya `View -> Terminal`) normal Bibo REPL'ini alt
süreçte çalıştırır; terminalde `bibo` yazmakla aynı davranır:

- İfadeler değerini yazdırır, deyimler hemen çalışır; değişken ve fonksiyonlar
  satırlar arasında korunur.
- Çok satırlı bloklar `  ... ` devam istemini kullanır; `:help`, `:vars`,
  `:quit` ve `:exit` meta komutları çalışır; `exit()` REPL'i kapatır.
- Yazdığın komutlar dökümde `bibo> ` sonrasında görünür. `Yukarı`/`Aşağı` IDE
  oturumunun geçmişinde gezinir; **Restart** yeni bir REPL süreci başlatır.
- REPL çıkarsa döküm çıkış kodunu gösterir; Restart'a bas.

## Debugger

- **F8 Debug** etkin dosyayı kaydeder ve `bibo debug` komutunu referans VM'de
  alt süreçte başlatır; etkin dosyanın kenardaki kesme noktalarını `--break
  SATIR` olarak geçirir. Visual Studio gibi oturum ilk kesme noktasına kadar
  otomatik koşar; kesme noktası yoksa program sonuna kadar çalışır.
- Debugger durunca editör o satırı sarı arka plan ve kenar okuyla vurgular,
  editörün üst ortasında yüzen debug araç çubuğu belirir (`Paused at
  dosya:satır`), Debug Console sekmesi açılır ve durum çubuğu `Debugging`
  gösterir. Debug komut kutusu ve hızlı düğmeler etkinleşir. Konsolda
  **Locals**, **Globals**, **Stack**, **Quit**; yüzen çubukta **Continue**
  (`F5`), **Step Over** (`F10`), **Step Into** (`F11`) ve **Stop** (fare ya da
  `Shift+F5`) vardır.
- Komut kutusu herhangi bir `bibo debug` komutunu kabul eder: `break 12`,
  `print total`, `list`, `locals` gibi. Kesme noktaları başlamadan önce
  kenardan/`F9` ile ya da Run and Debug yan görünümünden yönetilebilir (tıkla
  git, `Delete` ile kaldır, **Remove All** açık bütün dosyalardaki noktaları
  temizler).
- Debug bitince veya durdurulunca durulan satır vurgusu ve yüzen çubuk
  kaldırılır, `Debugging` yazısı silinir, çıkış kodu Debug Console'a eklenir.

## Bibo Docs görünümü ve Help menüsü

**Bibo Docs** etkinlik ikonu yan çubukta Bibo logosunu, IDE ve Python
sürümlerini ve **Open Offline Manual**, **Python API Docs**, **Language
Guide**, **Website**, **About Bibo IDE** düğmelerini açar. Help menüsü bu
eylemleri, Welcome sayfasını ve Hakkında'yı tekrarlar.

- `Open Offline Manual` `bibo docs` sunucusunu IDE sürecinde boş bir yerel
  portta başlatır ve kılavuzu tarayıcıda açar; `Language Guide` dil sayfasını
  açar. Sunucu IDE kapanınca durur.
- `Python API Docs` `bibo docs api` sunucusunu (kılavuzla ortak) başlatır ve
  `bibo` Python paketinin modül dizinini açar.
- `Website` herkese açık Bibo sitesini açar.

## Klavye kısayolları

| Kısayol | Eylem |
|---|---|
| `F5` | Hızlı arka uçta çalıştır; debug'da duraklamışken devam et |
| `Ctrl+F5` | Referans VM'de çalıştır |
| `Shift+F5` | Çalışan programı ya da debugger'ı durdur |
| `F6` | Etkin dosyayı linter ile denetle |
| `F7` | Belgeyi biçimlendir |
| `F8` | VM'de debug başlat (ilk kesme noktasına kadar koşar) |
| `F9` | Geçerli satırda kesme noktasını aç/kapat |
| `F10` / `F11` | Debug'da adım üstüne geç / içine gir |
| `Ctrl+N` / `Ctrl+O` / `Ctrl+S` | Yeni dosya, dosya aç, kaydet |
| `Ctrl+Shift+N` | Proje klasöründe yeni dosya (Explorer satır içi kutusu) |
| `F2` / `Delete` | Seçili Explorer öğesini yeniden adlandır / sil |
| `Ctrl+Shift+S` / `Ctrl+Alt+S` | Farklı kaydet / tümünü kaydet |
| `Ctrl+W` | Etkin editörü kapat |
| `Ctrl+Shift+P` / `F1` | Komut paleti |
| `Ctrl+Shift+O` / `Ctrl+Alt+O` | Fonksiyona git / klasör aç |
| `Ctrl+Space` / `F12` | Önerileri aç / tanıma git |
| `Ctrl+\` | Editörü böl veya birleştir |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | Sonraki / önceki sekme |
| `Alt+Z` | Uzun satırları kaydır |
| `Alt+↑↓` / `Alt+Shift+↑↓` | Satırları taşı / çoğalt |
| `Ctrl+P` | Proje klasöründe hızlı dosya açma |
| `Ctrl+F` / `Ctrl+G` | Bul/değiştir, satıra git |
| `Ctrl+/` | Seçili satırlarda yorumu aç/kapat |
| `Ctrl+B` / `Ctrl+J` | Yan çubuğu / alt paneli aç/kapat |
| `Ctrl+Shift+E/F/D/M` | Explorer, Search, Run and Debug, Problems |
| `Ctrl+backtick` | Terminal (Bibo REPL) |
| `Ctrl+=` / `Ctrl+-` / `Ctrl+0` | Editör yazısını büyüt, küçült, sıfırla |
| `Ctrl+Q` | Çık (kaydedilmemiş dosyalar için sorar) |

## Nasıl kuruldu

- `bibo/ide.py`: Tkinter olmadan içe aktarılıp test edilebilen saf yardımcılar
  (`highlight_source`, `outline_source`, `lint_diagnostics`, `format_document`,
  `matching_bracket`, `quick_open_files`, `search_project`,
  `normalize_project_entry_name`, `create_project_entry`, `rename_project_entry`,
  `delete_project_entry`, `documents_directory`, `default_projects_root`,
  `create_project`, `PROJECT_STARTER`, `bibo_command`, `bibo_environment`),
  `EditorDocument` sekme modeli, `BiboIDE` penceresi ve `run_ide`.
- `bibo/ide_ui.py`: koyu tema paleti, sözdizimi renkleri, görsel önbelleği,
  ipucu, düz düğme, canvas sekme şeridi, açılır menü, bul/değiştir çubuğu,
  hızlı açma paleti ve koyu diyaloglar. Modül içe aktarılırken Tkinter'ı içe
  aktarmaz; GUI girişi `tkinter` modüllerini geçirir. Böylece `bibo.ide` ve
  `bibo.ide_ui` başsız makinelerde ve `bibo docs api` içinde çalışır.
- `bibo/assets/`: resmi `[B]` logosu (`bibo.ico`, `logo-24.png` ile
  `logo-256.png`) ve araç çubuğu/etkinlik/sekme PNG ikonları. `tk.PhotoImage`
  ile yüklenir; çalışma zamanında Pillow ya da başka paket gerekmez. Varlıklar
  wheel için `pyproject.toml` paket verisine eklenmiştir.

Süreçler:

- Run, Debug ve Terminal `sys.executable -m bibo ...` alt süreçlerini kullanır;
  paket kökü `PYTHONPATH` başına eklenir, G/Ç UTF-8'dir, çalışma klasörü
  dosyanın ya da projenin klasörüdür.
- Okuyucu iş parçacıkları çözümlenmiş metni ve çıkış kodunu `queue.Queue`
  kuyruklarına koyar; Tk ana iş parçacığı bunları `after` ile toplar. Çalışan iş
  parçacığından Tk çağrısı yapılmaz. IDE kapanınca bütün alt süreçler ile
  kılavuz/API sunucuları durdurulur ve akışlar kapatılır.

Testler:

`tests/test_ide.py` saf yardımcıları (renklendirme, outline, linter,
biçimlendirme, parantez, proje dosya yardımcıları, proje araması, proje
oluşturma ve başlangıç programı, logo/ikon varlıkları ve komut satırı) her
platformda kapsar. Ekran varsa gerçek Tk penceresini de sürer: sekmeler, editör
düzenlemeleri, minimap, bul/değiştir, hızlı açma, lint/biçimlendirme, iki arka
uçta çalıştırma, terminal, debugger (kesme noktasına otomatik koşma, adım,
devam, çıkış), Explorer (satır içi oluşturma, yeniden adlandırma, silme), New
Project ve projeler klasörü, proje araması, yan çubuk ve panel açma/kapama,
menüler, yakınlaştırma ve kaydedilmemiş değişiklik akışı. Başsız CI'da GUI
testleri atlanır, yardımcı testleri koşar.

## Sınırlar ve notlar

- Tkinter ve grafik ekran gerekir. Yalnız terminalde `bibo debug`, `bibo lint`,
  `bibo fmt`, `bibo profile` ve `bibo docs` kullanılabilir.
- Tek pencerede iki farklı belge yan yana düzenlenebilir. Aynı dosyayı
  iki ayrı görünümde açma ve eklenti mağazası desteği yoktur.
  Otomatik kod yardımı ve anlık denetim en çok 120.000 karakterlik Bibo
  belgelerinde çalışır. Daha büyük belgelerde `Ctrl+Space` ve `F6` kullan.
- Programlar alt süreçlerde çalışır; Output paneli terminal değildir ve
  etkileşimli `input()` sunmaz. Terminal sekmesi ile gerçek terminal/VS Code
  oynat düğmesi etkileşimli programları karşılar.
- Minimap basitleştirilmiş satır/renk özetidir, piksel piksel metin önizlemesi
  değildir. Bul/değiştir etkin tamponda çalışır ve bütün eşleşmeleri tek geçişte
  değiştirir.
- `bibo ide` durumu kullanıcı başına `~/.bibo-ide.json` dosyasında saklanır (son
  dosyalar ve klasörler, pencere geometrisi, yazı boyutu, panel boyutları, satır kaydırma ve kod yardımı tercihleri).

Ayrıca bkz. çevrimdışı kılavuz ve Python API başvurusu için
[cevrimdisi-kilavuz.md](cevrimdisi-kilavuz.md), komut satırı debugger ve
profiler için [hata-ayiklama-profiler.md](hata-ayiklama-profiler.md), dil için
[dil-rehberi.md](dil-rehberi.md).
