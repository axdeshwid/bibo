# Hata ayıklama, profiler ve fuzzing

Bibo etkileşimli bir hata ayıklayıcı (`bibo debug`), fonksiyon profiler'ı
(`bibo profile`) ve diferansiyel fuzzer (`tools/fuzz.py`) içerir. Hata
ayıklayıcı ve profiler, satır ve çağrı olayları kesin olsun diye programları
referans yığın sanal makinesinde çalıştırır; varsayılan Bibo motoru etkilenmez
ve normal çalıştırmalarda varsayılan olarak kalır. İki komut da yalnızca Python
standart kütüphanesine ihtiyaç duyar. [Bibo IDE](ide.md) (`bibo ide`) bu
debugger'ı Debugger sekmesinde kenar kesme noktaları ve hızlı komut
düğmeleriyle çalıştırır.

## Hata ayıklayıcı: `bibo debug`

```bash
bibo debug examples/hello.bibo
bibo debug --break 7 programim.bibo arg1 arg2
bibo debug --help
```

Program duraklamış başlar ve `(bibo) ` istemi yazdırır. `--break SATIR` (veya
`-b SATIR`) ilk istemden önce kesme noktası koyar; dosya adından sonraki
argümanlar programın `args` listesi olur.

| Komut | İşlev |
|---|---|
| `break <satır>` / `b <satır>` | Ana dosyanın bir satırına kesme noktası koyar. |
| `clear <satır>` | Kesme noktasını kaldırır. |
| `breakpoints` | Kesme noktalarını listeler. |
| `run` / `r` | Programı başlatır. `run` öncesinde diğer çalıştırma komutları programın başlamadığını bildirir. |
| `continue` / `c` | Bir sonraki kesme noktasına kadar devam eder. |
| `step` / `s` | Fonksiyon çağrılarına ve içe aktarılan modüllere girerek sonraki çalışan satırda durur. |
| `next` / `n` | Geçerli çerçevede veya dış çerçevede sonraki çalışan satırda durur (çağrıların üzerinden geçer). |
| `print <ad>` / `p` | Yerel veya genel değişkeni `format_repr` ile yazdırır (metinler tırnaklı). |
| `locals`, `globals` | Tanımlı yerel değişkenleri ya da kullanıcı genel değişkenlerini listeler. |
| `bt` / `where` | Çağrı yığınını gösterir: önce geçerli fonksiyon ve satır, sonra çağıranlar. |
| `list` / `l` | Geçerli satırın çevresindeki iki kaynak satırını `>` işaretiyle gösterir. |
| `help` / `h` / `?` | Komut listesini gösterir. |
| `quit` / `q` | Hata ayıklayıcıdan çıkar. |

Çalışma durduğunda istem dosyayı, satırı, nedeni ve kaynak satırını gösterir:

```text
Bibo debugger (VM). Type help for commands.
(bibo) break 7
Breakpoint at line 7.
(bibo) run

Stopped at demo.bibo:7 [breakpoint]
  7: y = add(x, 5)
(bibo) print x
x = 1
(bibo) next

Stopped at demo.bibo:8 [next]
  8: print("sum:", y)
(bibo) print y
y = 6
(bibo) continue

sum: 6
done 3
Program finished.
```

Ayrıntılar:

- Kesme noktaları ana dosyanın satır numaraları için geçerlidir. Adımlama içe
  aktarılan modül fonksiyonlarına girer ve onların dosya adı ile kaynak
  satırını gösterir; döngü gövdesindeki bir satıra konan kesme noktası
  temizlenene kadar her yinelemede durur.
- `next` verildiği andaki çağrı derinliğini hatırlar. Çağrılan fonksiyonun
  içindeki satırlar çalışmayı durdurmaz; çağıranın sonraki satırına dönünce
  durur.
- Hata ayıklayıcı, kaynak satırının ilk komutundan önce durur. Durulan satırda
  atanan değişken, o satır çalışmadan önceki değerini taşır. Çağrı satırındaki
  kesme noktası bir kez durur; çağrıdan dönüş aynı satırda yeniden durmaz.
- Çalışma sırasında `quit` programı hemen durdurur; kesilen çerçevelerin
  `finally` blokları çalışmaz. Programdan `exit(kod)` çağrısı
  `Program exited with code <kod>.` yazdırır ve o kodu döndürür. Yakalanmayan
  çalışma zamanı hataları normal biçimlendirilmiş hatayla yazdırılır ve çıkış
  kodu 1 olur.
- `bibo debug`, `sys.stdin` ve `sys.stdout` kullanır; bu yüzden komutlar betik
  oturumları için boruyla verilebilir:

  ```bash
  printf "break 7\nrun\nprint x\ncontinue\n" | bibo debug demo.bibo
  ```

Sınırlar: hata ayıklayıcı terminal tabanlı ve yereldir; henüz DAP/uzaktan
bağlanma, koşullu kesme noktası veya izleme ifadesi yoktur. Durma anında durumu
görmek için `print`, `locals` ve `globals` kullanın ya da programa `raise`/`print`
ekleyin.

## Profiler: `bibo profile`

```bash
bibo profile programim.bibo
bibo profile --sort self --limit 10 programim.bibo
bibo profile --json --sort name programim.bibo > profile.json
```

`bibo profile` programı referans VM'de çalıştırır, normal çıktısını yazdırmasına
izin verir ve ardından Bibo fonksiyonu başına çağrı ve süre tablosunu yazdırır:

```text
answer: 165
Bibo profile (VM): fib.bibo

Function                  Calls    Total ms    Self ms    Avg ms
----------------------------------------------------------------
fib                         531      18.548      3.051     0.035
workload                      1       3.073      0.021     3.073
```

| Seçenek | Anlamı |
|---|---|
| `--sort total` | Toplam süreye göre azalan sıralama (varsayılan). |
| `--sort self` | Kendi süresine göre azalan sıralama. |
| `--sort calls` | Çağrı sayısına göre azalan sıralama. |
| `--sort name` | Fonksiyon adına göre sıralama. |
| `--limit N` | En fazla `N` satır gösterir (varsayılan 20, `0` hepsini gösterir). |
| `--json` | Tablo yerine JSON yazdırır. |

Sütunların anlamı:

- **Calls:** fonksiyona Bibo çağrısıyla kaç kez girildiği.
- **Total ms:** çağırdığı fonksiyonlarda geçen süre dahil, fonksiyonda geçen
  duvar saati süresi; her çağrı için toplanır. Bu yüzden özyinelemeli bir
  fonksiyon, en dış çağrının süresinden büyük olan tüm çağrı sürelerinin
  toplamını bildirir.
- **Self ms:** çağrılan Bibo fonksiyonlarında geçen süre hariç toplam süre.
- **Avg ms:** toplam sürenin çağrı sayısına bölümü.

`--json` ile program çıktısı yine stdout'ta önce gelir; rapor ondan sonra
yazılan bir JSON nesnesidir:

```json
{
  "file": "fib.bibo",
  "functions": [
    {
      "name": "fib",
      "calls": 531,
      "total_ms": 18.548,
      "self_ms": 3.051,
      "average_ms": 0.035
    }
  ]
}
```

Yerleşik fonksiyonlar (`print`, `len`, Python ile yazılmış modül fonksiyonları)
sayılmaz; başka Bibo fonksiyonlarından, içe aktarılan modüllerden ve özyinelemeli
çağrılardan çağrılan Bibo fonksiyonları sayılır. Program yakalanmayan bir hata
fırlatır ya da `exit` çağırırsa profil yine yazdırılır ve komut programın çıkış
kodunu döndürür (çalışma zamanı hatası için 1). Zamanlama `time.perf_counter`
kullanır; sıcak Bibo fonksiyonlarını bulmak içindir, mikrosaniye altı ölçümler
için değildir. Profiler VM'ye çağrı başına zamanlama yükü ekler; mutlak süreleri
değil göreli sayıları karşılaştırın.

## Diferansiyel fuzzing

`tools/fuzz.py`, `tests/fuzz_corpus.json` içindeki her tohumu ve üretilen ile
değiştirilmiş programları iki motorda çalıştırır; çıktı, hata türü, mesaj, satır,
sütun ve çağrı izini karşılaştırır:

```bash
python tools/fuzz.py --iterations 120 --seed 1
python tools/fuzz.py --update-corpus       # başarısız programı corpus'a ekle
```

Corpus 38 tohum içerir: aritmetik, metinler ve kaçışlar, indeksleme ve
dilimler, map'ler ve kümeler, closure'lar, varsayılan parametreler, açma,
zincirleme karşılaştırmalar, artırılmış atama, bit düzeyi işlemler, f-string'ler,
`break`/`continue`/`finally` içeren döngüler, hata değerleri ve izleri, üst
mertebeden fonksiyonlar ve küçük `math` ile `numeric` örnekleri. CI her push'ta
iş akışı çalışma numarasıyla tohumlanan 120 ek üretilmiş ve değiştirilmiş durum
çalıştırır. Uyuşmazlık, çökme veya yakalanmamış Python istisnası işi düşürür.

## Çıkış kodları ve hatalar

| Komut | Durum | Çıkış kodu |
|---|---|---|
| `bibo debug` | program bitti, hata ayıklayıcıdan çıkıldı ya da program `exit(0)` çağırdı | 0 |
| `bibo debug` | program `exit(n)` çağırdı | `n` |
| `bibo debug` | sözdizimi veya yakalanmayan çalışma zamanı hatası | 1 |
| `bibo debug` / `bibo profile` | eksik ya da okunamayan dosya, hatalı seçenek, geçersiz kesme noktası satırı | 2 |
| `bibo profile` | program bitti ya da `exit(0)` çağırdı | 0 |
| `bibo profile` | program `exit(n)` çağırdı | `n` |
| `bibo profile` | sözdizimi veya yakalanmayan çalışma zamanı hatası | 1 |

`bibo --help` iki komutu da listeler. `bibo debug --help` ve
`bibo profile --help` kullanım metinlerini gösterir.
