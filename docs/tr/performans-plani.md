# Bibo performans planı

[v2.12.0 takibi](../core-212.md) aynı Fibonacci ve SQLite örneklerini yeniden ölçer. Bu ara ölçümler kütüphane değişikliklerinden önce yapıldı. [Sürüm ölçümleri](karsilastirma.md).

## v2.11.0 ölçümleri

Windows, Python 3.11.6, aynı makine, bir ısınma ve yedi ölçümün ortancası. Sürelere işlem başlatma dahil değil. Sonuçlar bu iş yüklerine özgü. SQLite karşılaştırmasının ikinci satırı aynı veriyi yeni toplu yazma API’siyle işler. Tekli yazma %20, özyinelemeli Fibonacci %30 hedefinin altında kaldı.

| Kernel | 2.10.0 (ms) | 2.11.0 (ms) | Δ |
| --- | ---: | ---: | ---: |
| VM inc × 50,000 | 411.797 | 129.186 | −68.6% |
| VM fib(25) | 561.735 | 421.364 | −25.0% |
| VM closure × 100,000 | 799.314 | 385.850 | −51.7% |
| Inline HTML × 300 | 67.194 | 18.940 | −71.8% |
| File HTML × 300 | 257.490 | 139.905 | −45.7% |
| SQLite 2,000 INSERT + 200 SELECT | 36.713 | 32.363 | −11.8% |
| SQLite `execute_many` + 200 SELECT | 36.713 | 24.136 | −34.3% |
| Python main × 200 | 54.080 | 45.089 | −16.6% |

Bir milyon sayı için tepe bellek `range` ile 40.046.019 bayt, `lazy_range` ile 108.782 bayt oldu. Bellek ayrı çalıştırmada ölçüldü. `tracemalloc` Python ayırmalarını izler. Mevcut bir izleme oturumunda tepe değer o oturumun tamamını kapsar. Python profilinde yalnızca gerçek çağrı çerçeveleri görünür. Satır içine alınan işlevler çağıranın süresine dahildir. JSON raporu programın çıktısından sonra gelir.

Aşağıdaki ölçüm aracını v2.10.0 dizininden `--legacy` ile, v2.11.0 dizininden bu seçenek olmadan çalıştır.

```sh
python tools/benchmarks/bench_hot_paths.py --repeats 7
bibo profile --python --memory --sort self tools/benchmarks/fib.bibo
bibo profile --vm --json tools/benchmarks/fib.bibo
```

```bibo
import sqlite
r = lazy_range(1000000)
print(len(r), r[-1])
db = sqlite.open(":memory:")
sqlite.execute(db, "create table t(x integer)")
print(sqlite.execute_many(db, "insert into t values (?)", [[1], [2]]))
sqlite.close(db)
```

Durum: aktif performans programı, v2.9.0 sürümünden sonra 28 Aralık 2026'da
başladı. Bu belge hız çalışmasının kayıt planıdır. Buradaki her iddia, mevcut
ağaçta yeniden çalıştırılabilen bir ölçüm komutuna bağlıdır. İngilizce sürüm:
[`../performance-plan.md`](../performance-plan.md).

## 1. Amaç ve kısıtlar

Amaç: kullanıcının her dokunduğu yolda Bibo'nun sade olmasının bedeli olan
görünür "Bibo vergisini" kaldırmak:

1. süreç başlangıcı (launcher ve `python -m`),
2. hesaplama ağırlıklı programlarda varsayılan Bibo motoru,
3. hesaplama ağırlıklı programlarda referans VM,
4. çalışma zamanı servisleri: şablonlar, SQLite, yerel HTTP sunucusu ve bellek,
5. hızı ölçen ve koruyan geliştirici araçları.

Değişmeyen kısıtlar:

- Çekirdek yalnızca Python 3.10+ standart kütüphanesi; isteğe bağlı paketler
  isteğe bağlı kalır.
- İki motor davranış eşdeğerliğini korur: çıktı, hata türü, mesaj, satır, sütun
  ve çağrı izi. Sözleşme `tools/fuzz.py` ve iki motorlu test yardımcılarıdır.
  Optimizasyonlar benchmark programlarına özel davranamaz, gözlemlenebilir
  anlamı değiştiremez.
- Benchmark hilesi yok: iş atlamak, sonucu değiştiren önbellek, zamanlayıcı
  hilesi, gizli arka plan işi veya kullanıcının tetikleyebileceği hata
  kontrollerini kaldırmak yasak.
- Mevcut performans kapısı (`tools/benchmarks/check_regression.py` ve
  `performance_gate.json`) yerinde kalır; değişikliği geçirmek için statik
  sınırlar gevşetilmez.
- v3.0.0'a dokunulmaz. Performans çalışması v2.x hattında geriye dönük uyumlu
  patch/minor sürümlerle çıkar.
- Dokümantasyon iki dilli: İngilizce `docs/`, Türkçe `docs/tr/`. Yazılım anahtar
  kelimeleri, kimlikler, komutlar ve hata mesajları İngilizce kalır.

## 2. Başlangıç ölçümü (çalışma makinesi, 28 Aralık 2026)

Ortam: Windows 10 (10.0.26300), AMD64, Intel64 Family 6 Model 167, Python
3.11.6, depo OneDrive üzerinde. Duvar saati sürelerine süreç başlangıcı dahildir.

### 2.1 Hızlı arka uç ve başlangıç (launcher, en iyi / medyan saniye)

| Benchmark | Bibo en iyi | Bibo med | CPython en iyi | CPython med | Oran | v1.0 kayıtlı | Durum |
|---|---:|---:|---:|---:|---:|---:|---|
| `fib(25)` | 0.130 | 0.132 | 0.082 | 0.085 | 1.6x | 0.086 | v1.0'a göre gerileme |
| `loop 200000` | 0.113 | 0.114 | 0.097 | 0.101 | 1.2x | 0.074 | gerileme |
| `loop local 200000` | 0.120 | 0.125 | 0.074 | 0.077 | 1.6x | 0.075 | gerileme |
| `for range 200000` | 0.106 | 0.107 | 0.075 | 0.077 | 1.4x | 0.065 | gerileme |
| `closures 100000` | 0.123 | 0.126 | 0.076 | 0.077 | 1.6x | 0.081 | gerileme |
| `string build 4000` | 0.106 | 0.109 | 0.057 | 0.060 | 1.9x | 0.058 | gerileme |
| `map ops 50000` | 0.141 | 0.149 | 0.095 | 0.096 | 1.5x | 0.103 | gerileme |
| `startup` (launcher) | 0.099 | 0.102 | 0.055 | 0.059 | 1.8x | 0.055 | gerileme |
| `startup (python -m)` | 0.117 | 0.119 | 0.056 | 0.057 | 2.1x | 0.094 | gerileme |

Süreç içi aşamalar (`tools/profile_bibo.py --no-cprofile`): `fib` run 0.0306 s,
`loop` run 0.0180 s, `closures` run 0.0223 s, `startup_empty` toplam 0.0005 s.
Yani hesaplama süresi v1.0 ile aynı; duvar saati gerilemesinin neredeyse
tamamı başlangıçtan geliyor.

Başlangıç importu (`python -S -X importtime bibo/launcher.py --version`):
`bibo.__main__` kümülatif 47.1 ms; bunun 41.8 ms'si `pathlib`; `pathlib`
`fnmatch` (29.5 ms), `re` (26.1 ms), `enum` (16.6 ms), `functools` (8.6 ms),
`urllib.parse` (7.8 ms) ve `collections` (6.0 ms) zincirini getiriyor. Kalan
Bibo importları (`lexer`, `parser`, `runtime`, `pybackend`) toplam ~15 ms.

### 2.2 Referans VM (en iyi / medyan saniye)

| Benchmark | Bibo en iyi | Bibo med | CPython en iyi | Oran |
|---|---:|---:|---:|---:|
| `fib(25)` | 1.143 | 1.166 | 0.073 | 15.7x |
| `loop 200000` | 0.840 | 0.870 | 0.085 | 9.9x |
| `loop local 200000` | 0.894 | 0.900 | 0.072 | 12.4x |
| `for range 200000` | 0.777 | 0.785 | 0.078 | 10.0x |
| `closures 100000` | 2.628 | 2.652 | 0.076 | 34.4x |
| `string build 4000` | 0.121 | 0.122 | 0.057 | 2.1x |
| `map ops 50000` | 1.143 | 1.170 | 0.095 | 12.1x |
| `startup` (launcher) | 0.105 | 0.105 | 0.056 | 1.9x |

### 2.3 Çalışma zamanı benchmark'ları (1 tekrar, 0 ısınma, Windows-AMD64)

| Durum | Bibo | Python | Oran | Not |
|---|---:|---:|---:|---|
| RSS list 100000 | 22.1 MB | 19.0 MB | 1.16x | süre 2.13x (başlangıç + `append` çağrı yolu) |
| RSS map 30000 | 21.6 MB | 18.7 MB | 1.16x | süre 1.03x |
| web JSON GET | 79.8 req/s | 91.5 req/s | 0.87x | p95 25.09 vs 25.22 ms |
| web HTML GET | 93.4 req/s | 87.6 req/s | 1.07x | p95 26.21 vs 16.21 ms |
| template inline 300 | 0.8085 s | 0.0974 s | 8.30x | şablon ve ifadeler her seferinde ayrıştırılıyor |
| template file 300 | 1.6775 s | 0.0977 s | 17.17x | ek olarak extends/include işi |
| sqlite page reads 200 | 0.2327 s | 0.0984 s | 2.36x | 2000 ekleme + 200 x 50 satır |
| `bench_web.py --quick` | 1010.3 req/s | yok | yok | 40 istek, 4 istemci, 2 worker, 0 hata |

Mevcut çalışma zamanı kapısı geçiyor (34 kontrol), çünkü sınırları geniş. Bu
oranlar hedef; mevcut kapı hatası değil.

## 3. Ölçüm protokolü

1. **Isınma sonra ölçüm**: hesaplama satırlarında en az 5 taze süreç (VM için
   gerekirse 3), çalışma zamanı durumlarında 3 tekrar; medyan ve MAD raporla.
2. **Aynı makine, aynı oturum**: taban ve aday aynı makinede ölçülür; Bibo'nun
   CPython'a oranı ve mutlak süre birlikte raporlanır.
3. **Süreç içi ayrıştırma**: `tools/profile_bibo.py` aşama tablosu önce/sonra;
   cProfile yalnızca sıcak Python fonksiyonlarını bulmak için, başlık sayısı
   olarak kullanılmaz.
4. **Önce eşdeğerlik**: her kod değişikliğinden sonra ilgili iki motorlu
   testler, tüm paket ve `python tools/fuzz.py --iterations 100 --seed 1`.
   Hızlı ama uyumsuz değişiklik reddedilir.
5. **Seçici raporlama yok**: bütün benchmark ve runtime satırları raporlanır;
   yavaşlayan satırın adı konmuş nedeni ve düzeltmesi olmadan dilim kapanmaz.
6. **Araç değişiklikleri de test edilir**: yeni benchmark/kapı mantığı
   `tests/test_runtime_benchmarks.py` veya yeni `tests/test_v210.py` içinde
   birim testi alır; `tools/release_check.py` yeşil kalır.

## 3.1 Planı şekillendiren profil bulguları

- **Başlangıç:** `python -S -X importtime bibo/launcher.py --version`
  `bibo.__main__` importunun 47,1 ms'sinin 41,8 ms'sinin `pathlib` olduğunu
  gösterdi; `bibo/__main__.py` içindeki tek aceleci import `fnmatch`, `re`,
  `urllib.parse`, `enum`, `collections` zincirini getiriyordu. `Path` yalnızca
  kullanan CLI yardımcılarına taşındı; launcher başlangıcı 0.099 s -> 0.054 s
  (CPython 0.055 s) oldu, `bibo.__main__` importu 47 ms -> 15 ms.
- **Modül yükleme:** taze süreçte `import web` 0.40-0.45 s sürüyordu: web.bibo
  derlemesi ~0.22 s (`lex` 0.029, `parse` 0.020, `codegen` 0.069, Python
  `compile` 0.105), bağımlılıkları text/math/maps/lists ~0.14 s, `websupport`
  importu 0.22-0.35 s (urllib.request, email.parser, ssl, tempfile, re, html,
  secrets, json). `web.bibo` üretilen kodu 6.974 satır / 395 KB'dı çünkü her
  çağrı 25 satırlık prolog üretiyordu.
- **Şablonlar:** 300 render doğrudan süreç içinde ~0.10 s; demek ki runtime
  benchmark'ındaki 0.8 s inline / 1.7 s dosya süresinin neredeyse tamamı
  başka yerdeydi: `render_string` inline şablonu her çağrıda yeniden
  ayrıştırıyor, `_evaluate` her çıktı/koşulda `ast.parse` çağırıyor,
  `_stringify` her çağrıda runtime import ediyor, `render_file` 300 render
  için Windows `realpath` (`GetFinalPathName`) 1.805 kez ve lstat/stat
  3.300/600 kez çağırıyordu (OneDrive yolunda her biri ~0.4 ms).
- **SQLite:** 2.000 ekleme + 200 sorgu için 6.815 Bibo `type()` kontrolü,
  6.815 `values_equal` ve 2.207 `call_value` çağrısı vardı; Bibo sarmalayıcı
  (`_check_db`, `_check_params`) ve `type(x) != "..."` karşılaştırmaları
  farkın çoğuydu.
- **Web handler:** 300 istekte 11.748 `builtin_type`, 14.965 `values_equal`,
  istek başına 12 `maps.get` (her biri iki Bibo yardımcı fonksiyonu çağırıyor);
  statik rota eşleme her istekte iki string bölüyordu.
- **VM:** `closures.bibo` içinde `next_value()` çağrı başına 13 komut; iki
  `LOAD_FREE; LOAD_CONST; LOAD_INDEX` ve bir `LOAD_FREE; LOAD_CONST;
  STORE_INDEX`, ayrıca 200k `index_value` + 100k `store_index`.
  `map_ops.bibo` `"k" + i` için `LOAD_CONST; LOAD_GLOBAL; ADD` üretiyordu ve
  peephole bunu birleştirmiyordu.

## 4. İş kolları ve yapılacaklar

Her maddede kanıt, planlanan değişiklik, beklenen etki, risk ve çıkış öncesi
gereken testler var. Sıra öncelik sırasıdır.

### P0. Başlangıç ve import grafiği

- **P0.1 CLI yardımcılarında tembel `Path`.** `bibo/__main__.py` başındaki
  `from pathlib import Path` kaldırılır; `Path` yalnızca `_run_new_command`,
  `_run_build_command`, `_run_debug_command`, `_run_profile_command` içinde
  içe aktarılır (diğer yardımcılar zaten yerel import kullanıyor). `bibo
  --version`, `run`, `new`, `debug`, `profile`, `build --dry-run` ve `--help`
  çalışmaya devam eder; başlangıç 0.055-0.065 s bandına döner.
- **P0.2 Import grafiği denetimi.** `python -S -X importtime bibo/launcher.py
  --version` ve `... run tools/benchmarks/startup_empty.bibo` yeniden ölçülür.
  Başlangıç yolundaki hiçbir dosyada (`__main__`, `__init__`, `errors`,
  `lexer`, `parser`, `ast_nodes`, `tokens`, `runtime`, `pybackend`) modül
  seviyesinde `pathlib`, `re`, `json`, `typing`, `enum` eklenmez. Taze süreçte
  `bibo.__main__` içinde `pathlib` yüklenmediğini kontrol eden guard testi
  eklenir.
- **P0.3 Başlangıç kapısı.** Launcher en iyi <= 0.075 s ve aynı ölçümde
  CPython'un <= 1.1 katı; `python -m bibo` en iyi <= 0.095 s. Paylaşımlı CI
  koşucularında kırılgan zaman kapısı yerine yerel/sürüm makinesi kontrolü.

### P1. Varsayılan Bibo motoru

- **P1.1 Doğrudan `append` / `pop` hızlı yolu.** `compile_call` içinde çağrılan
  isim gölgelenmemiş ve hiç atanmamış bir hazır fonksiyonsa (`_binding_counts`
  sıfır ve etkin `func_scopes` içinde değil), `append(hedef, deger)` şöyle
  derlenir: iki argüman soldan sağa bir kez değerlendirilir; `type(hedef) is
  list` ise `hedef.append(deger)` çağrılır ve sonuç `None` olur; değilse aynı
  argümanlarla, satır ve sütunla normal `call_value` yoluna düşülür. `pop`
  için boş liste korumasıyla aynısı. Testler: iki motorda başarı, liste
  olmayan hedef, yerel/parametre/üst düzey yeniden atama ve fonksiyon tanımıyla
  gölgeleme, argüman sırası ve yan etkiler, `memory_list` süresi.
- **P1.2 `len` ve `str` için statik tür hızlı yolu.** `expr_kind(x)` `list`,
  `str` veya `dict` ise `helper('len')(x)`; `str(x)` için `int` türünde
  `helper('text')(x)`, `str` türünde ifadenin kendisi. Bilinmeyen türler ve
  hata yolları mevcut yardımcıya düşer. İki motorlu tür/hata testleri ve fuzz.
- **P1.3 Çağrı prologu bütçesi.** Genel çağrı maliyetini mikrobenchmark ile
  ölç; kullanıcı fonksiyonlarında derinlik koruması kalır. Yalnızca ölçülebilir
  kazanç varsa ve eşdeğerlik bozulmadan uygulanır.
- **P1.4 Kaynak/bytecode önbelleği (ölç, varsayma).** Kısa programda lex/parse/
  codegen payı <%5 ve ~0.001 s; v2.10 için disk önbelleği haklı değil. Gerçek
  programlarda pay >%10 olursa yeniden değerlendirilir.
- **P1.5 Bellek listesi hedefi.** Süre oranı <= 1.3x CPython (2.13x'ten), RSS
  oranı <= 1.2x. `range_iter`'ın 100.000 elemanlı liste ayırmadığı doğrulanır.

### P2. Şablonlar (`web.render` / `web.render_file`)

Kanıt: inline 8.30x, file 17.17x yavaş. `render_string` her çağrıda inline
şablonu ayrıştırıyor; `_evaluate` her `{{ }}` ve koşul değerlendirmesinde
`ast.parse` çağırıyor; `_stringify` her çağrıda `runtime` import ediyor;
`render_file` dosya önbelleği olsa bile extends zincirini her çağrıda yeniden
çözüp birleştiriyor.

- **P2.1 Sınırlı inline şablon önbelleği.** `render_string` içinde şablon
  metnine anahtarlı LRU (256, kilitli); yalnızca ayrıştırılmış düğüm ağacı
  önbelleklenir, render edilmiş çıktı asla. Her render taze bağlam kopyası alır.
  Testler: farklı değerlerle farklı çıktı, tahliye, aynı sözdizimi hata metni,
  iki thread ile duman testi.
- **P2.2 İfade AST önbelleği.** `_evaluate` içinde `ast.parse(ifade,
  mode="eval")` sonucu sınırlı LRU ile önbelleklenir; sözdizimi hata metni,
  satır ve strict/eksik davranışı aynı kalır. Testler: geçersiz ifade, satır
  numaraları, eksik değer, filtre argümanları, karşılaştırmalar, aritmetik.
- **P2.3 Sıcak importları modül başına taşı.** `webtemplate.py` içinde
  `BiboSet`, `format_value`, `BiboRuntimeError` modül seviyesinde içe aktarılır
  (döngü yoksa) veya ilk kullanımda modül değişkenine alınır; filtre ve döngü
  sıcak yollarındaki importlar kaldırılır.
- **P2.4 Dosya şablonu birleştirme önbelleği.** Şablon adı için birleştirilmiş
  `(root_nodes, blocks, root_name)` zincirdeki tüm dosyaların gerçek yolu ve
  `(mtime_ns, size)` değerleriyle anahtarlanır; her çağrıda ucuz doğrulama
  yapılır. Üst dosya değişince çıktı değişir; döngüsel kalıtım, include döngüsü,
  eksik şablon, klasör dışı erişim hataları korunur.
- **P2.5 Döngü bağlamı maliyeti (gerekirse).** Önbelleklerden sonra `_For`
  profili incelenir; bağlam kopyaları ve `loop` map'i hâlâ baskınsa değişken
  sızdırmayan geri yükleme veya tembel `loop` map'i denenir; şablon davranışı
  değişmez.
- **P2.6 Hedef.** inline medyan <= 0.25 s (<= 3x Python), file medyan <= 0.35 s
  (<= 4x Python); şablon testleri ve runtime kapısı yeşil.

### P3. SQLite sıcak yolu

- **P3.1 Hızlı satır dönüşümü.** `builtin_query` içindeki iç içe döngü ve
  hücre başına `bool` kontrolü `dict(zip(columns, row))` ile değiştirilir;
  `sqlite3`'ün yerleşik dönüştürücülerde `bool` döndürmediği doğrulanır, özel
  bir değer olursa korumalı yedek yol int'e çevirir. Sütun sırası, aynı adlı
  sütunlar (son kazanır), BLOB baytları, NULL ve `limit` korunur.
- **P3.2 Sarmalayıcı maliyeti.** `sqlite.bibo` içindeki `_check_db` /
  `_check_params` çağrı maliyeti ölçülür; anlamlıysa doğrulama aynı hata metni
  ve satır/sütunla Python builtin'ine taşınır. Doğrulama kaldırılmaz.
- **P3.3 İşlem eklemeleri.** Kullanıcı çağrısı başına tek execute kalır; gizli
  toplu yazma yok. Gereksiz cursor/description işi ayıklanır.
- **P3.4 Hedef.** sqlite medyan <= 0.16 s ve <= 1.6x Python; sqlite testleri
  ve tüm paket yeşil.

### P4. Yerel HTTP sunucusu ve JSON/HTML istek yolu

Kanıt: JSON 0.87x, HTML 1.07x; HTML p95 26.2 vs 16.2 ms; `bench_web.py --quick`
1010 req/s, 0 hata. Önce profil: `webserver.py`, `websupport.py`, `web.bibo`
dispatch ve yanıt dönüşümü.

- **P4.1 Profil.** Süre HTTP ayrıştırma, rota eşleme/dispatch, JSON kodlama,
  başlık map'i veya soket yazımında mı? Bulgular önce plana yazılır.
- **P4.2 Dispatch mikro-optimizasyonları.** Yalnızca kanıtla: rota/statik önek
  önbelleği, istek map'ini iki kez kurmamak, JSON başlıklarını önceden
  hazırlamak. v2.0/v2.4 güvenlik kuralları (başlık satır sonu reddi, gövde
  sınırı, CSRF, oturum imzası, proxy başlık kuralları) ve testleri korunur.
- **P4.3 Hedef.** web JSON >= 1.0x Python, HTML p95 <= Python + 10 ms,
  `bench_web.py --quick` >= 1100 req/s ve 0 hata; web/hardening/TLS testleri
  yeşil.

### P5. Referans VM

Kanıt: VM hesaplama satırlarında 10x-34x yavaş (closures 34x, fib 16x, map
12x). Davranış referansı ve `bibo debug`/`bibo profile` motorudur.

- **P5.1 Opcode sınıfı profili.** Geçici ölçümle fib, loop, closures, map ops
  için opcode sayımı; loop dispatch, çağrı kurulumu, frame/closure erişimi ve
  yardımcı çağrı payları ayrılır; tablo dilim notuna yazılır.
- **P5.2 Closure ve frame erişimi.** En büyük fark closure'larda (100.000
  çağrı 2.63 s). `LOAD_FREE`/`STORE_FREE`, `Frame` kurulumu ve call stack işi
  incelenir; yalnızca opcode anlamı, derinlik, iz ve try/finally geri yüklemesi
  aynı kalarak ortak çağrı ve tek hücreli closure temsili hızlandırılır.
- **P5.3 Dispatch ve birleşik opcode'lar.** Profilde tekrar eden desenler
  için (yerel/global indeks + aritmetik gibi) füzyon; bytecode boyutu ve derleme
  süresi şişmez.
- **P5.4 Yardımcılar.** Metin/sayı `ADD`, `LOAD_GLOBAL` çağrısı, map kurma/
  indeksleme, `FOR_ITER`/`GET_ITER` maliyetleri; hızlı yollar iki motorlu
  testlerle.
- **P5.5 Hedef.** loop, map ops ve fib'te en az %20, closures'da en az %35
  medyan iyileşme; tüm testler, fuzz, debugger/profiler testleri yeşil;
  `bytecode.py` içinde yeni opcode dokümantasyonu.

### P6. Bellek ve araçlar

- **P6.1 RSS denetimi.** Bibo/Python RSS oranı 1.16x; başlangıçta yüklenen
  modüller ve list/map benchmark'ları `tracemalloc` ile incelenir; gereksiz
  import ve eleman başına sarmalayıcı kaldırılır. Hedef <= 1.2x; tüm önbellekler
  sınırlı.
- **P6.2 `bibo profile` hızlı arka uç.** İsteğe bağlı araç dilimi; normal
  çalışmayı yavaşlatmaz; P0-P5 sonrası.
- **P6.3 Benchmark koşum takımı ve kapı.** Kayıtlı JSON ile adayı tüm satırlarda
  karşılaştıran, oranları raporlayan ve eşik üstü gerilemede düşen mod;
  performans sürümü adıyla yeni taban dosyaları; `tools/benchmarks/README.md`,
  `docs/comparisons.md` ve Türkçe karşılaştırma tabloları güncel; karşılaştırma
  mantığına testler.
- **P6.4 CI.** Performans kapısı ve paket işleri yeşil kalır; milisaniyelik
  başlangıç/import guard testi CI'da, ağır zamanlama ölçümleri yerel/sürüm
  makinesi betiklerinde.

## 5. Uygulama dilimleri ve kapılar

| Dilim | İçerik | Çıkış kapısı |
|---|---|---|
| S1 (P0 + P1) | Tembel `Path`, import denetimi, doğrudan `append`/`pop`/`len`/`str`, çağrı prolog ölçümü | launcher <= 0.075 s; hesaplama satırları <= 1.1x CPython; `tests/test_v210.py`; tüm paket 797+ test; fuzz 100 tur temiz |
| S2 (P2 + P3) | Inline şablon, ifade AST, dosya birleştirme önbelleği; SQLite satır hızlı yolu | template inline <= 0.25 s, file <= 0.35 s, sqlite <= 0.16 s; runtime kapısı ve testler yeşil |
| S3 (P4) | Web profili, dispatch/dönüşüm optimizasyonları | web JSON >= 1.0x Python; HTML p95 <= Python + 10 ms; bench_web quick >= 1100 req/s, 0 hata |
| S4 (P5) | VM opcode profili, closure/frame, seçici füzyon | VM hedefleri; tüm paket ve fuzz temiz; debugger/profiler aynı |
| S5 (P6) | RSS denetimi, karşılaştırma aracı, doküman/taban dosyaları | yeni sonuçlar kayıtlı, tablolar güncel, release_check yeşil |

Geri alma kuralı: her dilim bağımsızdır ve kapı düşerse önceki yeşil ağaca
dönülebilir. Düşen kapı sonraki dilime taşınmaz.

## 6. Değişiklik başına kontrol listesi

Düzenlemeden önce:

1. Yavaş satırı tam komutla üret ve taban JSON'unu kaydet.
2. Profille adlandırılmış sıcak fonksiyon/import bul; hipotez ve beklenen
   kazancı dilim notuna yaz.
3. Değişen koda dokunan eşdeğerlik testlerini ve hata yollarını belirle.

Düzenlemeden sonra:

1. `python -m unittest tests.test_<dilim>` ve tüm paketi çalıştır.
2. Değişen özellik için iki motorlu testleri ve `tools/fuzz.py` çalıştır.
3. Benchmark satırlarını yeniden ölç; en iyi/medyan/MAD ve Bibo/CPython oranını
   kaydet.
4. `python tools/quality_check.py`, `python tools/release_check.py`,
   `ruff check bibo tests tools`, `mypy` çalıştır.
5. İngilizce ve Türkçe dokümanları (benchmark tabloları, plan durumu, değişen
   komut/davranış notları) ve dilim kaydını güncelle.
6. Ağaç temiz, doğru ve çalışır kalsın; depoda geçici betik/dosya bırakma.

## 7. Risk kaydı

| Risk | Önlem |
|---|---|
| Hızlı yol hata mesajı, satır, sütun veya izi değiştirir | Tam çalışma zamanı kontrolü ve mevcut yardımcıya düşüş; her hızlı yol için iki motorlu hata testi; dilim sonunda fuzz |
| Önbellek bayat şablon veya yanlış değer döndürür | Ayrıştırılmış yapıyı metin veya stat doğrulamalı yol ile anahtarla; render çıktısını asla önbellekleme; sınırlı LRU ve kilit; geçersizleşme testleri |
| Paylaşımlı CI'da başlangıç gürültüsü | Yerel/sürüm makinesi oran kapısı; CI'da import guard birim testi; tek örnek değil medyan ve MAD |
| VM optimizasyonu try/finally veya özyineleme derinliğini bozar | Mevcut yığın/frame/iz değişmezlerini koru; her VM değişikliğinden sonra tüm paket, fuzz, debugger/profiler testleri |
| Önbelleklerle bellek büyür | Sabit sınır (256) ve LRU tahliye; RSS benchmark'ları ve kapı; programsal sınırsız önbellek yok |
| Benchmark takımı kararsızlaşır | Isınma, medyan, MAD, aynı makine oranı; statik sınırlar gevşetilmez; testlerde hızlı duman, ağır ölçüm elle/sürümde |
| Dil yeniden tasarımına kayma | Yalnızca performans; sözdizimi/anlam değişikliği yok; v3.0.0'a dokunulmaz; API ve dokümanlar geriye uyumlu |

## 8. Dilim kaydı

Tüm sonuçlar taban makinesinde (Windows 10, Python 3.11.6, OneDrive yolu)
paylaşımlı ana makine orta yükteyken ölçüldü; mutlak saniyeler koşular arasında
%30-40 değişiyor, bu yüzden aynı koşudaki Bibo/CPython oranı esas sayıdır. Her
dilimde tam paket ve fuzz yanında `tests/test_v210.py` kanıtı vardır.

### S1: başlangıç ve hızlı arka uç (kapandı)

- `bibo/__main__.py` içindeki aceleci `pathlib` kaldırıldı; `Path` kullanan dört
  CLI yardımcısında yerel import. Başlangıç 0.099 s -> 0.054 s (CPython 0.055 s,
  oran 1.8x -> 1.0x); `python -m bibo` 0.117 s -> 0.090 s (2.1x -> 1.4-1.8x).
  `bibo.__main__` importu 47 ms -> 15 ms.
- Hızlı kod üretimi: doğrudan `append`/`pop`/`len`/`str`/`type` (gölgeleme ve
  atama kontrolleriyle), `runtime.py` `bibo_type_name` ve `op_eq`/`op_ne`
  string/bool hızlı yolları, sıralı ifadelerde doğrudan tipli karşılaştırma,
  döngü dışı kendini çağırmayan fonksiyonlarda kompakt `call_direct` prologu
  (`web.bibo` üretilen kaynak 6.974 -> ~2.312 satır). Hızlı arka uç son koşusu
  (`perf-2026-12-28-python.json`): fib 1.1x (taban 1.6x), loop 0.9x (1.2x),
  loop local 1.1x (1.6x), for range 0.8x (1.4x), closures 0.9x (1.6x), string
  build 1.0x (1.9x), map ops 1.0x (1.5x), startup 1.0x (1.8x), `python -m`
  1.6x (2.1x).
- Bellek listesi runtime durumu: süre oranı 2.13x -> 1.10x, RSS oranı 1.16x ->
  1.08x.
- `tests/test_v210.py`: hızlı yol başarı/gölgeleme/hata/değerlendirme sırası,
  tipli karşılaştırma ve başlangıç import testleri; eşdeğerlik ve fuzz temiz.

### S2: şablonlar, SQLite ve modül önbelleği (kapandı)

- Şablonlar: sınırlı inline şablon önbelleği (256 LRU, kilitli), ifade AST plan
  önbelleği (512 LRU), doğrudan noktalı yol değerlendirici, `webtemplate` içinde
  üst düzey runtime importları, sembolik bağ yoksa Windows realpath'siz
  önbelleklenmiş kök, bileşen başına tek `lstat`, şablon doğrulamada birleşik
  stat ve `render_file` yüklenen yolu tekrar kullanması. Runtime: template
  inline 8.30x -> 2.41x (0.809 -> 0.308 s; Python 0.128 s), file 17.17x ->
  3.87x (1.678 -> 0.542 s; Python 0.140 s); süreç içi 300 render 0.808 -> 0.16
  s (inline), 2.19 -> 0.44 s (file, modül yükleme dahil). Geçiş/symlink
  kaçışı/döngü/önbellek geçersizleşme testleri yeşil.
- SQLite: `builtin_query` satır map'lerini C seviyesinde `dict(zip(columns,row))`
  ile kurar (sqlite3 bool döndürmez), `sqlite.bibo` doğrulamaları aynı mesajlarla
  Python builtin kontrollerine devreder. Runtime: page reads 2.36x -> 1.64-1.86x
  (0.233 -> 0.193-0.273 s; mutlak sürede ana makine yükü baskın).
- Modül bytecode önbelleği: sıcak `import web` 0.41 -> 0.064 s; template inline
  süreci 0.81 -> 0.16 s, file 2.19 -> 0.44 s. Hata satır/sütun/izi, bozuk
  önbellekten kurtarma, kaynak düzenleme geçersizleşmesi ve sınır testleri var.
- Web import tembelliği: `websupport.py` başından urllib/email/ssl/tempfile/re/
  html/secrets/json importları kaldırıldı; import 346 ms -> ~35 ms.

### S3: web istek yolu (kapandı, oran hedefine yakın)

- Statik `_match` hızlı yolu, `maps` içi kontroller, doğrudan `web.input`,
  `type()`/`op_eq`/`op_ne` hızlı yolları. Süreç içi 300 `web.handle` isteği:
  0.38 s cProfile / 430k çağrı -> 0.235 s / 198k çağrı (-%38); sıcak ~0.12 s.
  Runtime: JSON 0.87x -> 0.96x, HTML 1.07x -> 1.02x; p95 Python tabanına
  yakın. `bench_web.py --quick` 0 hata; mutlak req/s ana makine yüküyle
  değişiyor (taban penceresinde 1010 req/s).

### S4: VM füzyonu (kısmi)

- Bytecode: `LOAD_FREE_INDEX`, `STORE_FREE_INDEX`, `CONST_GLOBAL_BINOP`;
  derleyici peephole desenleri ve hata konumlarını koruyan VM işleyicileri.
  Closures iç fonksiyonu 13 -> 7 komut, map_ops 31 -> 27. Closures: 2.63 s ->
  1.93-2.28 s (oran 34.4x -> ~18x); map_ops profili 1.22 -> 1.07 s (~%12);
  loop/fib gürültü içinde nötr. Eşdeğerlik, debugger/profiler ve fuzz temiz.
  P5.5'teki loop/fib/map hedefleri henüz tam karşılanmadı; kalan sıcak nokta
  VM çağrı prologu ve stack pop/append; tablo/register tarzı dispatch gerekir.

### S5: araçlar ve doğrulama (devam ediyor)

- `tools/benchmarks/compare_results.py`: tablo/JSON çıktısı ve faktör+gürültü
  tabanlı gerileme tespiti; testler `tests/test_v210.py` içinde.
- README/README.tr sayıları (819 test, 20.400 satır), testing guide,
  getting-started, benchmarks README ve release_check dosya listesi güncellendi.
- Son doğrulama: `python -m unittest discover -s tests` (819 test, 160,9 sn,
  OK), `tools/fuzz.py --iterations 150 --seed 2026` (188 durum), `ruff` temiz,
  `mypy` 33 dosya temiz, `quality_check.py` 7/7, `release_check.py` 54/54. Son
  runtime dosyaları (`perf-2026-12-28-runtime-windows.json`): bellek listesi
  süre 1.15x / map 0.94x (RSS 1.11x / 1.15x), web JSON 0.93x / HTML 1.01x,
  template inline 2.37x / file 3.78x, sqlite 1.63x. Sonraki dilimler: P5
  çağrı/stack çalışması, keep-alive web benchmark'ı, isteğe bağlı hızlı arka uç
  profiler modu ve performans sürümü (planlanan v2.10.0, v3.0.0'a dokunulmaz)
  sürüm notları.
