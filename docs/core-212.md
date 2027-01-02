# Bibo v2.12.0 geliştirme ölçümleri / Development measurements

[TR yol haritası](tr/dil-yol-haritasi.md) · [EN roadmap](language-roadmap.md) · [Ham veriler / Raw samples](../tools/benchmarks/results/core-212-windows.json) · [Araç / Harness](../tools/benchmarks/bench_core.py)

## 12A–H | v2.12.0 kütüphane öncesi / Pre-library snapshot

[Ham veriler ve kaynak özetleri / Samples and source hashes](../tools/benchmarks/results/v2.12.0-windows.json) · [Geçiş notları](github/release-v2.12.0-tr.md) · [Migration](github/release-v2.12.0.md)

**TR** Windows x64, CPython 3.11.6, aynı makine. Satırdaki her sayı ayrı koşunun ortancasıdır. Son sütun eşleştirilmiş yüzdelerin ortancasıdır. Negatif değişim daha az süre veya bellek demektir. Taban v2.11.0 (`f5a8b93`). 2.10 işaretli iki satırda v2.10.0 (`a9a7ca6`) kullanıldı. Birim aksi belirtilmedikçe ms.

**EN** Windows x64, CPython 3.11.6, same host. Each value is a run median. The final column is the median paired percentage change. Negative means less time or memory. Reference v2.11.0 (`f5a8b93`), except rows marked 2.10 which use v2.10.0 (`a9a7ca6`). Times in ms unless indicated.

| İş / Work | Taban / Reference | 2.12.0 | Δ | Ortanca / Median Δ |
|---|---:|---:|---:|---:|
| vm_global | 159.74/161.90/173.62 | 131.61/132.51/126.68 | -17.6%/-18.2%/-27.0% | -18.2% |
| vm_local | 157.82/158.10/174.54 | 149.26/126.03/129.85 | -5.4%/-20.3%/-25.6% | -20.3% |
| vm_while | 169.32/170.25/174.87 | 176.03/165.45/174.54 | +4.0%/-2.8%/-0.2% | -0.2% |
| vm_sort_ordered | 9.94/10.35/10.93 | 3.94/3.72/3.75 | -60.4%/-64.0%/-65.7% | -64.0% |
| vm_sort_reverse | 1115.66/1090.86/1110.64 | 101.54/100.74/106.41 | -90.9%/-90.8%/-90.4% | -90.8% |
| vm_sort_shuffled | 555.62/579.55/572.16 | 95.02/96.85/101.62 | -82.9%/-83.3%/-82.2% | -82.9% |
| python_global | 13.32/13.45/16.81 | 4.27/4.39/4.99 | -68.0%/-67.4%/-70.3% | -68.0% |
| python_local | 13.83/13.72/14.81 | 8.07/8.25/9.22 | -41.6%/-39.8%/-37.8% | -39.8% |
| python_while | 29.74/29.40/31.76 | 7.16/7.16/8.33 | -75.9%/-75.6%/-73.8% | -75.6% |
| python_sort_ordered | 0.47/0.48/0.49 | 0.28/0.28/0.30 | -39.5%/-42.3%/-37.6% | -39.5% |
| python_sort_reverse | 69.33/62.36/67.39 | 7.56/7.67/8.32 | -89.1%/-87.7%/-87.6% | -87.7% |
| python_sort_shuffled | 36.24/30.34/32.79 | 7.06/7.10/7.96 | -80.5%/-76.6%/-75.7% | -76.6% |
| vm_leaf | 142.06/127.28/157.14 | 126.35/104.99/107.42 | -11.1%/-17.5%/-31.6% | -17.5% |
| vm_fib (2.10) | 577.62/547.74/565.15 | 315.93/312.03/300.56 | -45.3%/-43.0%/-46.8% | -45.3% |
| vm_fib | 428.71/407.22/406.86 | 315.93/312.03/300.56 | -26.3%/-23.4%/-26.1% | -26.1% |
| vm_closure | 372.06/363.92/387.52 | 330.12/332.53/321.47 | -11.3%/-8.6%/-17.0% | -11.3% |
| sqlite_pages (2.10) | 35.02/36.13/35.77 | 26.24/28.14/26.92 | -25.1%/-22.1%/-24.7% | -24.7% |
| sqlite_pages | 29.40/32.05/32.18 | 26.24/28.14/26.92 | -10.7%/-12.2%/-16.3% | -12.2% |
| inline_300 | 16.69/17.33/19.87 | 17.29/17.22/16.68 | +3.6%/-0.6%/-16.1% | -0.6% |
| file_300 | 133.70/132.50/157.97 | 136.77/135.11/129.22 | +2.3%/+2.0%/-18.2% | +2.0% |
| python_main_200 | 36.04/37.35/41.82 | 48.94/37.16/38.15 | +35.8%/-0.5%/-8.8% | -0.5% |
| launcher | 58.45/56.43 | 57.93/59.59 | -0.9%/+5.6% | +2.4% |
| web JSON p95 | 26.38/25.03 | 17.68/16.99 | -33.0%/-32.1% | -32.6% |
| list RSS MiB | 22.26/22.04 | 21.96/22.21 | -1.4%/+0.8% | -0.3% |
| python -m | 93.83/92.20 | 95.83/94.55 | +2.1%/+2.6% | +2.3% |
| web HTML p95 | 16.68/25.61 | 16.51/16.45 | -1.0%/-35.8% | -18.4% |
| map RSS MiB | 21.74/21.63 | 21.84/21.13 | +0.5%/-2.3% | -0.9% |
| generate_python 400 | 37.15/33.88 | 2.63/2.64 | -92.9%/-92.2% | -92.6% |

### Büyük veri / Scaling

| İş / Work | N | ms | Python tepe / peak B | RSS KiB |
|---|---:|---:|---:|---:|
| unique | 1000 | 0.258 | 44080 | 21524 |
| unique | 10000 | 2.098 | 697840 | 22192 |
| unique | 100000 | 20.426 | 6924880 | 31576 |
| query | 1000 | 1.849 | 273088 | 22988 |
| query | 10000 | 16.975 | 2294832 | 25696 |
| query | 100000 | 177.708 | 22446896 | 46140 |
| each_row | 1000 | 2.382 | 85912 | 22796 |
| each_row | 10000 | 21.689 | 85912 | 22752 |
| each_row | 100000 | 230.223 | 85916 | 23968 |
| each_line | 1000 | 3.506 | 25086 | 21652 |
| each_line | 10000 | 31.149 | 35400 | 21808 |
| each_line | 100000 | 318.519 | 35457 | 21776 |

**TR** VM döngüleri için %10 eşiği üç eşleştirmenin ortancasında aşıldı. İlk yerel döngüde kazanç %5,4 oldu. Sıralama eşikleri her üç turda geçildi. `fib(25)` ve SQLite eski hedeflerini her turda geçti. SQLite aynı 2.000 tekil yazma ve 200 sayfa okumasını kapsıyor. `execute_many` ayrı ölçüldü. Başlangıç, şablonlar, HTTP ve ana program için genel hızlanma iddiası yok. `python_main_200` ilk turda %35,8 daha uzun sürdü. İki tekrarda bu artış görülmedi. Aynı kontrol iki kez %5 üzerinde gerilemedi. Mevcut 34 performans sınırı değişmeden geçti.

`each_row` 100 bin satırda izlenen bellek tepesini yaklaşık %99,6 azalttı. Süre yaklaşık %30 arttı. Bellek kısıtlıysa ve sonuçlar saklanmayacaksa akışı kullan. Satırları bir listede toplamak bu avantajı kaybettirir. İzlenen bellek çalışma sırasında ayrılan Python nesnelerini kapsar. RSS tüm sürecin tepesidir ve girdileri de içerir.

**EN** Both VM loops met the 10% target by median paired change. The first local loop improved by 5.4%. All three comparisons cleared the reverse and shuffled sort targets, Fibonacci and SQLite thresholds. SQLite used 2,000 individual writes plus 200 page reads. `execute_many` was timed separately. No general startup, template, HTTP or main-program speedup is claimed. The first `python_main_200` slowdown of 35.8% did not recur. No control regressed by over 5% twice. The existing 34 performance checks passed unchanged.

At 100k rows, `each_row` reduced peak traced allocations by about 99.6% and took about 30% longer. Retaining all rows in the callback loses the memory benefit. Python tracing covers allocations during work. Peak RSS includes the interpreter and fixtures.

### Yöntem / Protocol

- `bench_core.py`, `bench_hot_paths.py` — one warm-up, 7/7/9 repeats, reference first in rounds 1 and 3, candidate first in round 2. All core samples are retained. Hot paths retain medians in rounds 1–2 and individual samples in round 3. Use `--legacy` on v2.10.0. For v2.11.0 the first two runs omit the separate batch test. Core scripts clear the embedded source plan before timing. Hot paths reuse it, so repeated SQLite timings include this benefit. They cannot predict a fresh command-line process.
- `cProfile` — a separate warmed run of `fib.bibo` on VM showed 242,785 calls to the old conditional helper. Guards now live in bytecode metadata. SQLite previously entered the import helper 2,207 times. Lazy builtins retain the module. The candidate profile still shows 2,202 parameter checks, 2,203 connection executions, 201 fetches and 200 narrow page conversions. Profiling is off for timings.
- `bench_scale.py` — default Bibo engine, one fresh process per case and size, three timed calls, no warm-up, one additional traced process. Setup excluded from timings. Distinct integers check length and last element. File and SQLite consumers verify count and arithmetic sum. SQL reads the same table with the same per-row addition. Streaming uses 256 rows per page.
- `run_benchmarks.py --filter startup --warmups 2 --repeats 9`, `run_runtime_benchmarks.py --groups web,memory --web-requests 300 --web-warmups 30 --repeats 3 --warmups 1` — two comparisons in opposite order. Localhost latency varies with scheduling. RSS is a peak. The standard gate uses its own baseline and 200 requests. The 400-name probe below reuses a parsed tree, warms once and takes five timings. Its raw columns are name count, VM compilation and Python generation.
- `a` = v2.10.0, `b` = v2.11.0, `c` = v2.12.0. The suffix is the round number. File hashes normalize source line endings to LF.

## 12A–D | İlk ölçüm / Earlier snapshot

Windows, CPython 3.11.6, 2027-01-01. Baseline v2.11.0 (`f5a8b93`). Candidate 12A to 12D, unreleased. The runtime version string remains 2.11.0 on both sides. The raw file identifies the candidate by source hashes after normalizing line endings.

| Test | v2.11.0 ms | 12A-D ms | Δ | Δ 1 | Δ 2 |
|---|---:|---:|---:|---:|---:|
| `vm_global` | 161.635 | 122.262 | -24.4% | -22.7% | -25.7% |
| `vm_local` | 157.965 | 122.206 | -22.6% | -23.0% | -22.5% |
| `vm_while` | 169.364 | 162.744 | -3.9% | -3.6% | -4.1% |
| `vm_sort_ordered` | 10.078 | 3.599 | -64.3% | -62.7% | -64.4% |
| `vm_sort_reverse` | 1095.737 | 100.779 | -90.8% | -90.9% | -90.8% |
| `vm_sort_shuffled` | 537.176 | 95.311 | -82.3% | -82.2% | -82.1% |
| `python_global` | 12.992 | 4.181 | -67.8% | -69.6% | -67.1% |
| `python_local` | 13.373 | 8.247 | -38.3% | -40.2% | -37.1% |
| `python_while` | 30.026 | 7.034 | -76.6% | -77.4% | -75.0% |
| `python_sort_ordered` | 0.459 | 0.283 | -38.3% | -40.5% | -35.1% |
| `python_sort_reverse` | 62.190 | 8.074 | -87.0% | -87.8% | -86.2% |
| `python_sort_shuffled` | 30.602 | 7.221 | -76.4% | -78.3% | -74.9% |

## Bulgular / Findings

İki turda da VM döngüleri ve ters veya karışık veri sıralama için belirlenen ilk hedefler karşılandı. Python tarafındaki büyük döngü kazanımı, bu örneklerde sık kullanılan `+=` işleminin güvenli tamsayı yolunu kullanmasından geliyor. Genel bir Python hızlanması veya Fibonacci ve SQLite hedeflerinin tamamlandığı anlamına gelmiyor. Bibo VM ve varsayılan Bibo motoru farklı kod yolları kullandığı için kendi tabanlarıyla karşılaştırıldı.

Both runs met the initial targets for VM iteration and reverse and shuffled sorting. Python loop results reflect the guarded integer path for the repeated `+=` operation in these examples. Other Python workloads, Fibonacci and SQLite need their own measurements. Each engine is compared against its own baseline.

## Yöntem

Aynı bilgisayarda önce geliştirme sürümü, sonra v2.11.0 çalıştırıldı. İkinci turda sıra tersine çevrildi. Her iş yükü için bir ısınma ve yedi ölçüm yapıldı. İlk iki süre sütunu 14 örneğin ortancasıdır. Δ, geliştirme süresinin taban süreye oranından bir çıkarılarak hesaplanan yüzde değişimidir. Eksi değer daha kısa süreyi gösterir. Son iki sütun turları ayrı gösterir.

Döngüler 80.000 sayıyı toplar. Global kapsamda range, yerel kapsamda lazy_range kullanılır. Ayrıştırma ve derleme dahildir. Sürecin açılışı hariçtir. Sıralama ölçümünde kütüphane önceden yüklenir ve 384 sayının tamamı ile girdinin korunması her çağrıda kontrol edilir. Karışık veri için rastgelelik tohumu 212'dir. Karşılaştırma belirli örneklere aittir. Bellek, uygulama açılışı ve bütün programların hızı hakkında sonuç çıkarılamaz.

## Method

The first round ran the candidate first, the second ran the baseline first. Each workload has one warm-up and seven samples per round. The time columns pool 14 samples per side and report the median. Δ is the percentage change in elapsed time. Negative values indicate less time. The last two columns compare the medians within each round.

Loops sum 80,000 integers with a global range or local lazy_range. Timings include parsing and compilation and exclude process startup. Sorting calls use an already imported module, check all 384 integers and verify the input after each call. Shuffling uses seed 212. These workloads do not measure memory or overall application speed.

## Tekrarlama / Reproduction

Run from the development checkout with a separate unmodified v2.11.0 checkout available in the sibling directory `bibo-211`.

```sh
python tools/benchmarks/bench_core.py --repeats 7 --json candidate-1.json
python tools/benchmarks/bench_core.py --checkout ../bibo-211 --repeats 7 --json baseline-1.json
python tools/benchmarks/bench_core.py --checkout ../bibo-211 --repeats 7 --json baseline-2.json
python tools/benchmarks/bench_core.py --repeats 7 --json candidate-2.json
```

## 12E ön incelemesi / Scaling probe

Aynı geliştirme ağacında artan sayıda farklı değişkene tamsayı atayan programların yalnızca kod üretimi ölçüldü. Ayrıştırılmış ağaç hazırlandıktan sonra her üretici bir kez ısıtıldı. Beş çalışmanın ortancası aşağıda. Başka testlerin de çalıştığı bu keşif ölçümü sürüm kıyasına dahil edilmedi.

This exploratory probe times code generation from a prepared AST on the development tree. Other tests were running. The numbers describe scaling within each generator and are excluded from release comparisons. Python source generation excludes subsequent CPython compilation and execution.

| İsim / Names | VM bytecode ms | Python source ms |
|---:|---:|---:|
| 25 | 0.450 | 0.374 |
| 50 | 0.916 | 0.880 |
| 100 | 1.746 | 2.609 |
| 200 | 3.425 | 8.578 |
| 400 | 6.979 | 33.589 |

```python
from statistics import median
from time import perf_counter_ns
from bibo.compiler import compile_program
from bibo.lexer import Lexer
from bibo.parser import Parser
from bibo.pybackend import generate_python

for n in (25, 50, 100, 200, 400):
    source = "".join(f"x{i} = {i}\n" for i in range(n))
    program = Parser(Lexer(source).tokenize()).parse()
    for action in (compile_program, generate_python):
        action(program)
        samples = []
        for _ in range(5):
            start = perf_counter_ns()
            result = action(program)
            samples.append((perf_counter_ns() - start) / 1_000_000)
        print(n, action.__name__, median(samples))
```
