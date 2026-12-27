# GitHub dil tanınması (Linguist başvurusu)

GitHub'ın dil çubuğu
[github-linguist/linguist](https://github.com/github-linguist/linguist)
tarafından üretilir. Bir dosya uzantısı, Linguist'in `languages.yml` dosyasında
kayıtlı değilse repo dil istatistiklerine hiç girmez.

## Güncel durum

`.bibo` henüz Linguist'te kayıtlı olmadığı için GitHub bu repodaki tüm `.bibo`
dosyalarını yok sayıyor. GitHub dil API'si şu an yalnızca şunları döndürüyor:

```text
Python, C#, JavaScript, Batchfile, HTML
```

Repoda 53 `.bibo` dosyası ve yaklaşık 4.853 satır (yaklaşık 156 KB) Bibo kodu
var; karşılığında 68 `.py` dosyası ve yaklaşık 27.603 satır (yaklaşık 1,16 MB)
Python kodu bulunuyor. Bibo kayıtlı hale geldiğinde çubukta Python'un yanında
bir Bibo dilimi görünür; yorumlayıcı Python ile yazıldığı için Python yine en
büyük dil olarak kalır.

Hazırlananlar:

- [x] `.gitattributes` içinde `*.bibo linguist-detectable=true` (Linguist kaydı
  sonrası etkilidir; tek başına yeni dil oluşturamaz).
- [x] Ayrı TextMate grameri deposu:
  [axdeshwid/bibo-grammar](https://github.com/axdeshwid/bibo-grammar) (MIT,
  `scopeName: source.bibo`, uzantı `.bibo`). Aynı gramer VS Code eklentisinde
  `tools/vscode/syntaxes/bibo.tmLanguage.json` olarak da bulunur.
- [x] Taslak `languages.yml` girdisi:
  [`linguist/languages-entry.yml`](../linguist/languages-entry.yml).
- [x] MIT lisanslı temsili örnekler: [`linguist/samples/`](../linguist/samples).
- [x] Doldurulmuş pull request gövdesi:
  [`linguist/pr-body.md`](../linguist/pr-body.md).
- [x] Repo konularında `bibo` var ve About açıklaması "Bibo is a small
  programming language..." ile başlıyor.
- [x] README rozeti Bibo sürümünü gösteriyor; `.bibo` dosyaları yanlış bir dile
  etiketlenmedi.

## Pull request neden henüz açılmadı?

Linguist yeni dilleri yalnızca yeterli gerçek kullanım varsa kabul eder.
[Linguist katkı rehberine](https://github.com/github-linguist/linguist/blob/main/CONTRIBUTING.md)
göre:

- bir repoda birden çok kez görülen uzantılar için son bir yılda GitHub Code
  Search'te indekslenmiş, fork olmayan en az **2.000 dosya** gerekir (`.bibo`
  böyle bir uzantıdır);
- dosyaların farklı kullanıcı ve repolara makul biçimde dağılması gerekir; tek
  bir kullanıcının dosyaları incelemede `-user:<ad>` ile filtrelenir;
- çok yeni veya hobi dilleri için açılan PR'lar reddedilir.

Güncel kullanımı şu komutla kontrol edebilirsin:

```bash
python tools/check_linguist_usage.py
python tools/check_linguist_usage.py --json
```

Script GitHub code search API'sinde `extension:bibo NOT is:fork` sorgusunu
çalıştırır; sayıyı, eşiği ve örneklenen kullanıcı/repoları raporlar. Web
karşılığı:

https://github.com/search?q=extension%3Abibo+NOT+is%3Afork&type=code

Son kontrolde (27 Aralık 2026) sayı **57 / 2000 (%2,9)** ve örneklenen
sonuçlarda 3 kullanıcı var. Sonuçlara tek bir kullanıcı hâkim ve eşleşen bazı
projeler yalnızca `.bibo` uzantısını kullanan ilgisiz kod olabilir; kanıt olarak
kullanmadan önce anlamsal alakayı kontrol et. Bu sayı hâlâ eşiğin çok altında;
başvuru şimdi açılırsa reddedilir. Yapay dosyalar, üretilmiş kopyalar veya
yinelenen repolarla sayıyı şişirme.

## Gerçek kullanımı büyütmek

1. Ayrı repolarda küçük, gerçek Bibo projeleri ve başlangıç şablonları yayınla:
   web uygulamaları, CLI script'leri, algoritma alıştırmaları, eğitimler ve ders
   materyalleri.
2. Bağımsız kullanıcıları kendi `.bibo` projelerini yayınlamaya teşvik et ve
   `.bibo` uzantısını tutarlı tut.
3. Dil paketini ve dokümantasyonu yayınla ki yeni kullanıcılar `bibo` kurulumunu
   hızlıca yapabilsin; örnek projeleri sitede ve Bluesky'da paylaş.
4. Her sürümden sonra `python tools/check_linguist_usage.py` çalıştırıp sayıyı ve
   farklı kullanıcı sayısını izle. Hedef, tek bir hesapta değil birden çok
   kullanıcıda dağılmış 2.000 indeksli dosyadır.

## Eşik dolunca hazır Linguist kontrol listesi

Bu adımları `github-linguist/linguist` deposunun bir fork'unda çalıştır:

```bash
git clone https://github.com/<kullanici>/linguist.git
cd linguist
script/bootstrap

# 1. Grameri vendor altına alt modül olarak ekle.
script/add-grammar https://github.com/axdeshwid/bibo-grammar

# 2. Bibo girdisini lib/linguist/languages.yml dosyasına alfabetik sırayla ekle.
#    language_id alanını şimdilik ekleme; sonraki komut atar.
#    Girdiyi linguist/languages-entry.yml dosyasından kopyala.

# 3. Örnekleri kopyala (MIT lisanslı, axdeshwid/bibo deposundan).
mkdir -p samples/Bibo
cp <bibo-checkout>/linguist/samples/todo_list.bibo samples/Bibo/
cp <bibo-checkout>/linguist/samples/guestbook.bibo samples/Bibo/

# 4. language_id ata ve üretilen gramer meta verilerini güncelle.
script/update-ids

# 5. Test paketini çalıştır (ya da PR'da GitHub Actions'ın çalıştırmasına izin ver).
bundle exec rake test
```

Sonra pull request şablonuyla PR aç. [`linguist/pr-body.md`](../linguist/pr-body.md)
dosyasındaki doldurulmuş taslak doğru bölümü, arama kanıtı bağlantısını, örnek
lisansını, gramer URL'sini ve renk gerekçesini içerir. `<SEARCH_URL>` ve
`<COUNT>` yer tutucularını güncel sonuçlarla değiştir.

PR birleştikten sonra GitHub değişikliği ancak yeni bir Linguist sürümü
GitHub.com'a dağıtıldığında görür (genelde birkaç ayda bir); repo istatistikleri
yeni bir commit push edildiğinde güncellenir. Code search yeni dilleri birkaç
hafta ile birkaç ay daha geç alır. Ayrıntılı süreç Linguist'in
`docs/troubleshooting.md` dosyasındadır.

## Önemli kurallar

- `*.bibo linguist-language=Python` (ya da başka bir dil) yazma; bu kodu yanlış
  etiketler ve yine "Bibo" göstermez. `linguist-language` yalnızca Linguist'te
  zaten bulunan bir dili seçebilir.
- Bibo daha büyük görünsün diye Python uygulamasını istatistiklerden gizleme ya
  da kaldırma. Dürüst sonuç Python + Bibo çubuğudur.
- `.bibo` dosyalarını gerçek, çalıştırılabilir Bibo kodu olarak tut; Linguist
  incelemesi farklı kullanıcılarda gerçek kullanımı kontrol eder.
