# Yazım rehberi: GitHub paylaşımların AI yazımı gibi durmasın

Bu rehber, Wikipedia'nın [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) sayfasındaki işaretlerden GitHub paylaşımları için uyarlanmıştır: README, sürüm notları, commit mesajları, issue/PR açıklamaları, tartışma gönderileri ve yorumlar.

İki not:

- Sayfa Wikipedia'ya özgü bir gözlem listesidir; README'lerdeki başlıklar, tablolar ve listeler tek başına sorun değildir. Sayfa da bu işaretlerin tek başına kesin kanıt olmadığını, insanların da aynı kalıpları kullanabildiğini söyler.
- Amaç bir AI dedektörünü kandırmak değil. Amaç yazının somut, doğru, doğrulanabilir ve sana ait olması.

## 1. İçerikle ilgili işaretler

| İşaret | Nasıl görünür | Bunun yerine |
|---|---|---|
| Önem şişirme | "stands as a testament", "pivotal moment", "marks a shift", "underscores the importance", "part of a wider..." | Ne yaptığını ve ölçülen sonucu yaz: "v0.2 adds functions and closures. 212 tests pass." |
| İçi boş otorite | "experts say", "many developers", "industry reports" | Kaynağı adıyla söyle ya da iddiayı çıkar. |
| Yüzeysel "-ing" analizi | "...highlighting the importance of...", "...showcasing how...", "...reflecting the..." | Sil ya da somut bir sonuca çevir. |
| Belirsiz ilişki | "is associated with", "in connection with" | Kim ne yaptı, doğrudan yaz. |
| Medya / görünürlük listesi | "featured in X, Y and Z", "maintains an active social media presence" | Gerekmiyorsa yazma. |
| Kalıp kapanış bölümleri | "Challenges and Future Prospects", "Conclusion", "In summary", "Overall" | Bitince bitir. Her yazının sonunda özet paragrafı olmak zorunda değil. |

## 2. Dil ve gramer

| İşaret | Nasıl görünür | Bunun yerine |
|---|---|---|
| AI kelime dağarcığı | crucial, pivotal, robust, seamless, vibrant, comprehensive, meticulous, delve, deep dive, showcase, underscore, highlight, foster, enhance, leverage, empower, elevate, journey, landscape, tapestry, testament, intricate, interplay, garner, bolster, boasts, align with | Sade kelimeler kullan. "showcase" yerine "show" ya da doğrudan ne yaptığını yaz. "crucial" yerine neden önemli olduğunu söyle. |
| Bağlaçla başlayan paragraflar | "Additionally, ...", "Moreover, ...", "Furthermore, ..." | Yeni cümleye doğrudan konuyla başla. |
| "is/are/has" kaçınma | "serves as", "stands as", "features", "offers", "represents" | "is", "has" kullan. |
| Olumsuz paralellik | "not just X, but Y", "not X, it's Y", "Y rather than X" | Y'yi doğrudan söyle. Karşıtlık gerçekten önemliyse tek sade cümle yeter. |
| Her yerde üçlü sıralama | "hızlı, güvenilir ve okunaklı", "adjective, adjective, adjective" | Gerçek sayıda öğe yaz; iki ya da dört öğe de olabilir. |
| Aşırı kalın yazı | "**Özellik:** açıklama" maddeleri, cümlenin içinde kalın kelimeler | Düz maddeler yaz. Kalını yalnızca gerçekten önemli terimler için kullan. |

## 3. Biçim

- Başlıklarda emoji kullanma.
- Başlıkları cümle düzeniyle yaz: "Quick start", "Language guide".
- Düz tırnak kullan (`"` ve `'`); kıvrık tırnak (“ ” ’) kullanma.
- Em dash'i (—) abartma; virgül, iki nokta, nokta, parantez ya da normal tire kullan.
- Paragraf sonunda "In summary / Overall / In conclusion" diye toparlama yapma.
- Chatbot artıklarını sil: "Certainly!", "Great question!", "I hope this helps", "Let me know if you need anything else".
- Yer tutucuları doldur: `<your-username>`, `TODO`, `[link]`, tarih yer tutucuları.

## 4. İnsan yazımına benzeyen şeyler

Wikipedia sayfası insan yazımının işaretleri olarak şunları listeliyor; bunlar GitHub'da da işe yarar:

- Kısa "is/has" cümleleri: "Bibo has 212 tests."
- Sade kelimeler: wrote, used, tried, fixed, moved.
- Somut sayılar ve ölçümler: "Windows'ta Python 3.11.6 ile 3.125 saniye."
- Ölçülü ifadeler: "about", "roughly", "on my machine".
- Birinci tekil şahıs ve kendi gözlemin: "I ran this on Windows and got..."
- Dürüst sınırlar: "henüz liste yok", "CPython'dan 19-41 kat yavaş".
- Yorumlarını açıklayabilmek: "Bunu neden böyle yazdın?" sorusuna cevabın varsa yaz.

## 5. GitHub'a özel kısa kurallar

- **README:** ne olduğu, nasıl çalıştırılacağı, gerçek örnekler, sınırlar, ölçülen performans. Slogan yok.
- **Sürüm notları (Releases):** başlık düz olsun: "Bibo v0.2.0 - functions, closures and recursion". Added / Changed / Fixed başlıkları, test sayısı, benchmark tablosu ve yükseltme notu yeterli. "We are thrilled to announce" yok.
- **Commit mesajı:** ne değişti + neden. 72 karakterlik özet, gerekirse gövde.
  - İyi: `Add break and continue to while loops`
  - Kötü: `Comprehensive implementation of advanced loop control functionality`
- **Issue / PR:** sorunu ya da değişikliği kendi cümlelerinle anlat. Yeniden üretme adımlarını, beklenen ve gerçek sonucu, nasıl test ettiğini yaz. Terminal çıktısını olduğu gibi yapıştır.
- **Discussions ve yorumlar:** doğrudan konuya gir. Somut soru sor.
- **AI'dan yardım aldıysan (bu sohbet gibi):** taslak ve fikir için kullan. Yayınlamadan önce kendi cümlelerinle yeniden yaz, sayıları ve komutları kendin çalıştırıp doğrula, açıklayamadığın cümleyi yayınlama. Bir de kendi detayını ekle: nerede takıldığını, neyi ölçtüğünü.

## 6. Öncesi / sonrası

| AI kokan hâli | Daha iyisi |
|---|---|
| "Bibo is not just a language — it's a vibrant, meticulously crafted ecosystem that stands as a testament to open source." | "Bibo is a small programming language written in Python. It has 212 tests and runs on Python 3.10+." |
| "We're thrilled to announce v0.2.0, featuring robust function support and seamless closures!" | "v0.2.0 adds functions (`fn`), `return`, closures and `break`/`continue`." |
| "This release underscores our commitment to enhancing the developer experience." | "The benchmark table now includes process startup time." |
| "Additionally, the parser now handles..." | "The parser now handles..." |
| Commit: "Comprehensive implementation of advanced function definition capabilities" | Commit: "Add functions, return, closures and break/continue" |

## 7. Yayınlamadan önce kontrol listesi

- [ ] Her cümleyi kendim yazdım ya da kendi kelimelerimle yeniden yazdım.
- [ ] İçindeki komutları, sayıları ve dosya adlarını kendim çalıştırıp doğruladım.
- [ ] "crucial, seamless, robust, showcase, testament, delve..." gibi şişirme kelimeler yok.
- [ ] "not just X, but Y" ya da "not X, it's Y" kalıbı yok.
- [ ] Gereksiz em dash yok; virgül, iki nokta, nokta kullanılmış.
- [ ] Her listede üç öğe olması alışkanlığı yok.
- [ ] "In summary / Overall / In conclusion" gibi toparlama paragrafları yok.
- [ ] Emoji'li başlık, aşırı kalın yazı, kıvrık tırnak yok.
- [ ] Yer tutucular (`<your-username>`, `TODO`) doldurulmuş.
- [ ] "Neden böyle yazdım?" sorusuna cevap verebiliyorum.

## Kaynak

- Wikipedia, "Wikipedia:Signs of AI writing": https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing
- Sayfa Türkçe dışındaki Vikipedilerde de var; Türkçe sürümü için sol menüdeki diller bölümüne bakabilirsin.
