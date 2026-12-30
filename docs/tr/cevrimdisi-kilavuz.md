# Çevrimdışı kılavuz ve Python API belgeleri (`bibo docs`)

Bibo'nun kendi belgeleri `docs/` (İngilizce) ve `docs/tr/` (Türkçe) altındaki
Markdown dosyaları ile `README.md` / `README.tr.md` dosyalarıdır. `bibo docs`
bu dosyaları yerel ve aranabilir bir kılavuza dönüştürür; `bibo docs api` ise
`bibo` paketinin Python API'sini gösterir. İki komut da yalnız Python 3.10+ ve
standart kütüphaneyle çalışır: Sphinx yok, üçüncü taraf Markdown paketi yok,
internet bağlantısı gerekmez.

## Hızlı başlangıç

```bash
bibo docs                      # kılavuzu 127.0.0.1 üzerinde sunar ve tarayıcıyı açar
bibo docs --lang tr            # Türkçe ana sayfayla başlar
bibo docs --no-browser         # adresi yazdırır; tarayıcıyı sen açarsın
bibo docs --search debugger    # terminalden arar
bibo docs api                  # bibo paketinin Python modüllerini gösterir
bibo docs api runtime          # doğrudan bir modülü açar
bibo docs --build manual-site  # sunucusuz, statik çevrimdışı kılavuz üretir
```

Depodan kurulum yapmadan kullanırken `bibo docs` yerine `python -m bibo docs`
yaz.

## `bibo docs`: çevrimdışı kılavuz

`bibo docs` açılışta rehberleri yükler ve `127.0.0.1` adresine bağlı küçük bir
HTTP sunucusuyla sunar. Adresi yazar (örneğin `http://127.0.0.1:54321/`) ve
`--no-browser` verilmediyse varsayılan tarayıcıyı açar. Durdurmak için terminalde
`Ctrl+C` bas.

Sayfalar ve gezinme:

- `/` adresi `/en/` sayfasına yönlendirir. İngilizce sayfalar `/en/<slug>`,
  Türkçe sayfalar `/tr/<slug>` altındadır.
- Her dilin ana sayfası README dosyasıdır. Diğer sayfalar `docs/*.md` ve
  `docs/tr/*.md` dosyalarından gelir; başlık, ilk Markdown başlığıdır (başlık
  yoksa dosya adı kullanılır).
- Kenar çubuğu o dildeki bütün rehberleri listeler; sayfada en az iki adet
  2. veya 3. seviye başlık varsa "Bu sayfada" içindekiler kutusu eklenir.
  Sayfaların altında önceki/sonraki bağlantıları bulunur.
- Rehberler arasındaki göreli bağlantılar (`language.md`,
  `tr/getting-started.md`, `README.tr.md`, `language.md#operators` gibi
  çapalar) kılavuz adreslerine çevrilir. Depodaki diğer dosyalara verilen
  bağlantılar (`examples/`, `tools/`, `CHANGELOG.md`, ...) ilgili GitHub
  sayfasını açar. Dış bağlantılar değiştirilmez.
- Dil düğmeleri İngilizce ile Türkçe arasında geçer. Aynı slug diğer dilde de
  varsa o sayfa açılır; yoksa diğer dilin ana sayfası açılır.
- Arama kutusu sunucu tarafında arama yapar. Türkçe arama katlaması `I`, `İ`
  ve `ı` harflerini aynı sayar; `ç`, `ğ`, `ö`, `ş`, `ü` harflerini ASCII
  karşılıklarıyla eşleştirir. Böylece `hata ayiklama` yazınca `hata ayıklama`
  bulunur.

`Ctrl+C` ile durdurulunca sunucu soketi kapatır. Yeniden başlatıldığında
varsayılan `0` portu yeni ve boş bir port seçer.

### Markdown desteği

Kılavuz, `bibo/markdown.py` içindeki Bibo'ya ait oluşturucuyu kullanır ve Bibo
belgelerinde geçen Markdown özelliklerini destekler:

- `#` ile `######` arası başlıklar (kararlı çapa kimlikleriyle), paragraflar,
  zorunlu satır sonları (satır sonunda iki boşluk veya ters bölü) ve yatay
  çizgiler;
- dil sınıfı isteğe bağlı kod blokları (```` ```bibo ````); içerik HTML olarak
  kaçışlanır;
- hizalama destekli çizelgeler (`:---`, `---:`, `---:`) ve satır içi kodun
  içindeki `|` karakteri (`` `|` `` gibi);
- sıralı ve sırasız listeler, iç içe listeler, devam satırları ve görev
  onay kutuları (`- [ ]`, `- [x]`);
- içinde Markdown bulunan alıntılar; satır içi kod, kalın, italik, üstü çizili,
  bağlantılar, görseller, otomatik bağlantılar (`<https://...>`) ve çıplak
  adresler;
- `<details>`, `<summary>`, `</details>` gibi ham HTML satırları. Türkçe test
  rehberi çözümleri katlanır kutularda gösterir; bu satırların arasındaki
  Markdown yine normal işlenir.

Kod blokları, satır içi kodlar, başlıklar ve arama parçacıklarındaki HTML kaçışlanır.
Belge dosyaları yerel ve güvenilir dosyalar olduğu için ham HTML satırları
değiştirilmeden geçirilir.

### Terminalden arama

```bash
bibo docs --search "native ffi"
bibo docs --search "hata ayıklama" --lang tr
```

- Bütün terimler sayfa başlığında, bir başlıkta veya gövdede geçmelidir
  (büyük/küçük harf duyarsız, Türkçe uyumlu). Başlık eşleşmeleri başlık
  satırlarından, başlık satırları da gövdeden daha yüksek puan alır.
- Her sonuç dil/slug, sayfa başlığı, depo yolu ve eşleşen metni gösteren kısa
  bir parçacık yazar.
- Sonuç varsa çıkış kodu `0`, yoksa `1` olur; komut betiklerde kullanılabilir.
  Bilinmeyen seçenek veya eksik sorgu `2` döndürür.
- `--lang en` ya da `--lang tr` aramayı tek dile sınırlar; verilmezse iki dilde
  aranır.

### Statik dışa aktarma

```bash
bibo docs --build site
bibo docs --build site --force
```

`--build DIR` sunucu başlatmadan eksiksiz bir statik kılavuz yazar.

- `DIR` yoksa veya boşsa kullanılabilir. `--force` ile var olan dosyaların
  üzerine yazılır.
- Çıktı düzeni: `index.html` (`en/index.html` sayfasına yönlendirir),
  `en/*.html`, `tr/*.html`, `style.css`, `search.html`, `search-index.js`.
- `search.html` sunucusuz ve internetsiz çalışır: `search-index.js` dosyasını
  `<script>` etiketiyle yükler (yani `file://` yeterlidir) ve aramayı tarayıcıda
  yapar. Dil seçici ve terminal aramasıyla aynı çok terimli eşleştirme vardır.
- Dışa aktarılan sayfalar arasındaki bağlantılar görelidir. Belge olmayan depo
  dosyalarına verilen bağlantılar yine GitHub'a gider.

### Seçenekler

| Seçenek | Anlamı |
|---|---|
| `--lang en\|tr` | Sunucunun başlangıç dili (varsayılan `en`); `--search` için dil filtresi |
| `--port N` | Yerel sunucu portu, `0` ile `65535` arası (varsayılan `0`: boş port) |
| `--no-browser` | Varsayılan tarayıcıyı açma |
| `--docs-dir DIR` | Paketle gelen belgeler yerine `*.md` (ve isteğe bağlı `tr/`) içeren başka bir klasör kullan |
| `--build DIR` | Sunmak yerine `DIR` klasörüne statik kılavuz yaz |
| `--force` | `--build` işleminin dolu klasöre yazmasına izin ver |
| `--search QUERY` | Terminalden ara; `--build` ile birleştirilemez |
| `-h`, `--help` | Komut yardımını göster |

Sunucu ve derleme, kurulu `bibo` paketinin yanındaki (ya da kaynak depodaki)
`docs` klasörünü kullanır. Klasör yoksa `--docs-dir` ver.

## `bibo docs api`: Python API başvurusu

`bibo docs api`, Python'un Module Docs aracının Bibo karşılığıdır: `bibo`
paketinin kendi Python kaynak modülleri için yerel bir tarayıcıdır. Bibo'nun
kendi standart kütüphanesinin (`math`, `web`, `text`, ...) başvurusu değildir;
onlar için [çevrimdışı kılavuza](#bibo-docs-cevrimdisi-kilavuz) ve
[`dil-rehberi.md`](dil-rehberi.md) dosyasına bak.

```bash
bibo docs api              # modül dizini
bibo docs api runtime      # doğrudan bibo.runtime sayfası
bibo docs api --port 8123 --no-browser
```

Neleri gösterir:

- Dizin, `bibo` paketindeki her modülü docstring'inin ilk satırıyla listeler.
- Modül sayfası docstring'i, genel fonksiyonları ve genel sınıfları imzaları ve
  docstring'leriyle gösterir; GitHub'daki kaynak dosya bağlantısını verir.
  Sınıflarda tanımlı metotlar da imza ve docstring'leriyle listelenir. `_` ile
  başlayan özel adlar ve miras alınan metotlar gösterilmez.
- Sayfa adresleri `/api` ve `/api/<modül>` şeklindedir (`.html` de kabul
  edilir). `/style.css` yolu kılavuzla ortaktır.
- API sunucusu çevrimdışı kılavuzu da aynı portta sunar; üst çubuktaki
  **Manual** bağlantısı ikinci bir sunucu başlatmadan kılavuzu açar. Belgeler
  klasörü yoksa API sayfaları yine çalışır, kılavuz adresleri `404` döner.

Güvenlik ve sınırlar:

- Sunucu yalnız `127.0.0.1` adresine bağlanır. Yazma ucu yoktur; rastgele dosya
  erişimi de yoktur: modül adları paketin modül listesinde aranır, bu yüzden
  `/api/../../secret` gibi bir yol `404` döner.
- Sayfalar docstring ve `inspect.signature` bilgisinden üretilir; kurulu
  paketin yerel dosya yolu hiçbir zaman gösterilmez. **Source** bağlantısı
  `github.com/axdeshwid/bibo` adresine gider.
- Dizini oluşturmak için modülleri içe aktarmak küçük `bibo` paketinde hızlıdır.
  Üçüncü taraf paketler içe aktarılmaz; bu nedenle Python'un `pydoc` aracının
  NumPy gibi büyük paketlerde yaşadığı uzun takılmalar burada görülmez.
- API sayfaları yalnız sunucudan kullanılabilir; statik kılavuz dışa aktarımı
  Markdown rehberlerini içerir, API sayfalarını içermez.

## Mimari

- `bibo/markdown.py`: bağımsız Markdown oluşturucu (`render_markdown`,
  `slugify`, `html_to_text`). HTML, sayfa başlığı, başlık çapaları ve arama için
  düz metin döndürür.
- `bibo/manual.py`: `DocCatalog` sayfaları yükler ve arar, bağlantıları
  değiştirir, HTML sayfalarını ve arama sayfasını üretir; `ManualServer` bunları
  ana döngüde ya da arka plan iş parçacığında sunar; `build_static_site` statik
  çıktıyı yazar; `run_docs_command` komut satırı seçeneklerini uygular.
- `bibo/apidocs.py`: API sayfalarını `pkgutil`/`inspect` ile üretir ve kılavuzla
  aynı yerel portta sunar.

Komutlar `bibo/__main__.py` içine bağlanmıştır (`bibo docs`, `bibo docs api`);
böylece hem kaynak depodan (`python -m bibo docs`) hem kurulumdan (`bibo docs`)
aynı şekilde çalışır.

## İlgili araçlar

- `bibo ide`, **Help -> Bibo Manual** menüsünden bu kılavuzu başlatan Tkinter
  editör, kabuk ve debugger penceresini açar; bkz. [ide.md](ide.md).
- `bibo repl` etkileşimli kabuğu başlatır; bkz.
  [`dil-rehberi.md`](dil-rehberi.md).
- `bibo profile` ve `bibo debug` programları inceler; bkz.
  [hata-ayiklama-profiler.md](hata-ayiklama-profiler.md).
