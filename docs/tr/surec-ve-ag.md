# Süreçler ve ağ (`process`, `net`)

`process` harici programları çalıştırır, `net` TCP, UDP ve TLS bağlantıları
açar. İkisi de v2.4.0 için eklenen standart kütüphane modülleridir; Bibo ile
yazılmıştır ve tembel Python yardımcılarını (`bibo/processmodule.py`,
`bibo/netmodule.py`) kullanır. İki motorda da çalışır ve yalnızca Python
standart kütüphanesini kullanır.

İki modül de geçerli kullanıcının izinleriyle çalışır. Güvenilen programlar
içindir, kum havuzu yoktur.

## `process`

| Fonksiyon | Anlamı |
|---|---|
| `process.run(argv, options = {})` | Bir programı bitene kadar çalıştırır; `status`, `ok`, `timed_out`, `stdout`, `stderr` döndürür. |
| `process.start(argv, options = {})` | Arka planda program başlatır ve süreç tanıtıcısı döndürür. |
| `process.wait(handle, timeout = null)` | Başlatılan süreci bekler ve sonuç map'ini döndürür. |
| `process.poll(handle)` | Çıkış durumu; süreç çalışıyorsa `null`. |
| `process.kill(handle)` | Çalışan süreci öldürür. |
| `process.pid(handle)` | İşletim sistemi süreç kimliği. |
| `process.release(handle)` | Süreç bittikten sonra tanıtıcıyı bırakır. |
| `process.which(program)` | Program `PATH` üzerindeyse tam yolu, değilse `null`. |

`argv`, boş olmayan bir metin argüman listesidir. `shell: true` verilmedikçe
program kabuk olmadan başlatılır; bu kipte komut metni de kabul edilir.

`process.run` seçenekleri:

| Seçenek | Anlamı |
|---|---|
| `cwd` | Alt süreç için klasör yolu. |
| `env` | Ortam değişkeni geçersiz kılmaları map'i; `null` değişkeni kaldırır. |
| `input` | Standart girişe UTF-8 olarak gönderilen metin. |
| `shell` | Komut metnini sistem kabuğuyla çalıştırmak için `true`. |
| `text` | `stdout` ve `stderr` bayt listesi olsun diye `false` (varsayılan `true`). |
| `timeout` | Alt süreç öldürülmeden önce saniye; sonuçta `timed_out: true` olur. |

`process.start` `cwd`, `env` ve `shell` seçeneklerini alır. `process.wait`
saniye cinsinden zaman aşımı ya da `null` alır; zaman aşımı `timed_out: true`
döndürür ve süreci çalışır bırakır; çağıran `kill` veya tekrar `wait`
kullanabilir.

```bibo
import process

result = process.run(["python", "--version"])
if result["ok"] {
    print(result["stdout"])
}

ffmpeg = process.which("ffmpeg")
if ffmpeg == null {
    print("FFmpeg kurulu değil")
} else {
    info = process.run([ffmpeg, "-version"])
    print(info["stdout"])
}
```

Hatalar: eksik çalıştırılabilir dosya kurulum ipuçlu çalışma zamanı hatası
verir (`process.run could not start 'ffmpeg': executable not found`); geçersiz
seçenekler ve argüman türleri net hatalar verir. `process.run` sıfır dışı çıkış
durumunda hata vermez; `r["ok"]` ve `r["status"]` kontrol edilir.

`process`, FFmpeg, Buildozer, Briefcase, PyInstaller ve derleyiciler gibi
isteğe bağlı araçların temelidir. v2.6.0 `media` yardımcıları ve v2.8.0
paketleme komutları bu modül üzerinden çağıracak.

## `net`

| Fonksiyon | Anlamı |
|---|---|
| `net.tcp_listen(host, port, backlog = 128)` | TCP bağlantılarını dinler; `0` portu boş bir port seçer. |
| `net.local_port(handle)` | Dinleyici veya soketin bağlı yerel portu. |
| `net.tcp_accept(listener, timeout = null)` | Bir bağlantı kabul eder; zaman aşımında `null` döner. |
| `net.tcp_connect(host, port, timeout = null)` | TCP sunucusuna bağlanır. |
| `net.send(connection, data)` | Metin (UTF-8) veya bayt listesi gönderir; bayt sayısını döndürür. |
| `net.recv(connection, max_bytes = 65536)` | Bayt listesi alır; akış sonunda `null`. |
| `net.recv_text(connection, max_bytes = 65536)` | UTF-8 metin alır; akış sonunda `null`. |
| `net.set_timeout(handle, seconds)` | Soket zaman aşımı saniye ya da engelleyici için `null`. |
| `net.close(handle)` | Bağlantı, dinleyici, UDP soketi veya TLS bağlamını kapatır. |
| `net.tls_context(options = {})` | TLS bağlamı oluşturur. |
| `net.tls_accept(listener, context, timeout = null)` | Bağlantı kabul eder ve sunucu tarafı TLS el sıkışmasını tamamlar. |
| `net.tls_connect(host, port, context, server_hostname = null, timeout = null)` | Bağlanır ve istemci tarafı TLS el sıkışmasını tamamlar. |
| `net.tls_wrap(context, connection, server_side = false, server_hostname = null)` | Açık TCP bağlantısını TLS ile sarar. |
| `net.udp_socket(host = "127.0.0.1", port = 0)` | UDP soketi bağlar. |
| `net.udp_send(handle, host, port, data)` | Datagram gönderir. |
| `net.udp_recv(handle, max_bytes = 65536)` | Datagramı `data`, `host`, `port` map'i olarak alır. |

### TCP istemcisi

```bibo
import net

connection = net.tcp_connect("127.0.0.1", 8080, 5)
net.set_timeout(connection, 5)
net.send(connection, "GET /status\r\n")
reply = net.recv_text(connection, 65536)
if reply != null {
    print(reply)
}
net.close(connection)
```

### TCP yankı sunucusu

```bibo
import net

listener = net.tcp_listen("127.0.0.1", 0)
print("dinleniyor:", net.local_port(listener))
connection = net.tcp_accept(listener, 30)
if connection != null {
    net.set_timeout(connection, 10)
    data = net.recv_text(connection, 4096)
    if data != null {
        net.send(connection, data)
    }
    net.close(connection)
}
net.close(listener)
```

### TLS

Sunucu bağlamı seçenekleri: `cert` ve `key` dosya yolları. İstemci bağlamı
seçenekleri: `cafile` (güvenilen sertifikaların PEM dosyası) ve `verify`
(varsayılan `true`; yalnızca yerel testler için `false`). `cafile` verilmezse
istemci bağlamı sistem güven deposunu kullanır.

```bibo
# Sunucu
import net
context = net.tls_context({"cert": "cert.pem", "key": "key.pem"})
listener = net.tcp_listen("127.0.0.1", 8443)
connection = net.tls_accept(listener, context, 30)
if connection != null {
    print(net.recv_text(connection, 4096))
    net.send(connection, "pong")
    net.close(connection)
}
net.close(listener)
net.close(context)

# İstemci
client_context = net.tls_context({"cafile": "cert.pem"})
c = net.tls_connect("localhost", 8443, client_context, "localhost", 5)
net.send(c, "ping")
print(net.recv_text(c, 32))
net.close(c)
net.close(client_context)
```

### UDP

```bibo
import net

socket_handle = net.udp_socket("127.0.0.1", 0)
net.set_timeout(socket_handle, 5)
net.udp_send(socket_handle, "127.0.0.1", 9000, "ping")
reply = net.udp_recv(socket_handle, 2048)
print(reply["host"], reply["port"], reply["data"])
net.close(socket_handle)
```

### Veri ve hatalar

Metin UTF-8 kodlanır. İkili veri bayt listeleriyle (`0` - `255`) taşınır.
`recv` ve `recv_text` akış sonunda `null` döndürür. Alma zaman aşımı
`TimeoutError` içeren çalışma zamanı hatası verir; `tcp_accept` ise zaman
aşımında `null` döndürür, böylece sunucu döngüleri devam eder. Kapatılan
tanıtıcılar tekrar kullanıldığında hata verir.

### Sınırlar

- API zaman aşımlı engelleyici soketlerdir. Henüz selector, olay döngüsü veya async API yoktur.
- TLS, Python `ssl` modülünü ve sistemin OpenSSL derlemesini kullanır; protokol sürümleri ve şifreler platform varsayılanlarını izler.
- `tcp_listen`, adı `getaddrinfo` sonucunun ilk adresine çözer; açık olmak için `127.0.0.1`, `0.0.0.0`, `::1` veya `::` verin.
- Ağ erişimi kum havuzunda değildir. Herkese açık sunucu aldığı tüm girdileri doğrulamalıdır.

## Üretim web sunucuları

Dahili üretim web modu aynı standart kütüphane yapı taşlarıyla HTTP keep-alive,
TLS, zaman aşımları ve düzgün kapanma kullanır. `web.serve` seçenekleri için
[`docs/tr/web.md`](web.md#üretim-modu) dosyasına bakın. Harici WSGI sunucuları
ve çok süreçli worker denetimi, v2.4.0'ın kalan işleri olarak planlandı.
