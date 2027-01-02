# Bibo standart kütüphanesi

[English](../stdlib.md)

Bibo v2.12.2 sürümünde 20 modül ve 364 açık işlev var. `bibo run examples/libraries/records.bibo` komutunu çalıştır. CSV ikinci sütunu metin olarak okur. Çıktı `{"Ankara": "4"}` olur.

```bibo
import csv, maps, json
rows = csv.parse("city,count\nİzmir,2\nAnkara,4")
counts = maps.from_items([rows[1], rows[2]])
print(json.stringify(maps.pick(counts, ["Ankara"])))
```

`csv.each_row` ve `json.each_line` okumasını durdurmak için kaydı işleyen işlevden `false` döndür. Son kayıt sayıya dahildir.

| Modül | İşlev | Yenilikler ve sınırlar |
|---|---:|---|
| [`csv`](#csv) | 3 | Tırnaklı alanları parse ile oku, stringify ile yaz. each_row, BOM ve alan içi satır sonları dahil UTF-8 kayıtları tek tek okur. Alanlar metindir. null boş yazılır. |
| [`paths`](#paths) | 7 | İşletim sisteminin kurallarıyla yolları birleştir ve sadeleştir. Mutlak alt yol tabanı değiştirebilir. Diske erişmez, dizin sınırı uygulamaz. |
| [`files`](#files) | 16 | size normal dosyanın bayt sayısını verir. read_lines tüm satırları belleğe alır. Büyük dosyada each_line kullan. |
| [`json`](#json) | 6 | read ve write ile belge oku ve yaz. each_line her satırda bir JSON değeri bekler. Boş satırlar ve sonlu olmayan sayılar hata verir. |
| [`text`](#text) | 23 | normalize varsayılan olarak NFC kullanır. casefold dilden bağımsız karşılaştırma içindir. upper ve lower mevcut ASCII kurallarını korur. |
| [`lists`](#lists) | 19 | find, any ve all sonuç belli olunca durur. partition eşleşenleri ilk listeye koyar. İki grupta da sıra korunur. |
| [`maps`](#maps) | 8 | from_items yinelenen anahtarın son değerini alır. pick eksik anahtarları atlar. merge üst düzeyi kopyalar. |
| [`math`](#math) | 23 | idiv tam sayıları hassasiyet kaybı olmadan aşağı yuvarlayarak böler. Uzunluk için hypot, sıfıra yakın sayılar için mutlak toleransla is_close kullan. |
| [`time`](#time) | 7 | utc_iso Unix saniyesi alır. parse_iso saniye içeren tarih ve saat ile Z veya işaretli SS:DD farkı bekler. |
| [`random`](#random) | 7 | sample aynı konumu iki kez seçmez. uniform bir aralıktan sayı seçer. Yalnızca simülasyonda kullan. |
| [`game`](#game) | 40 | intersection kesişim dikdörtgenini verir. Sadece kenarlar değiyorsa null döner. vec2_rotate derece alır. |
| [`gui`](#gui) | 47 | Listeyi set_items ve select_item ile güncelle. set_coords var olan şeklin koordinatlarını değiştirir. Tk ve ekran gerekir. |
| [`media`](#media) | 13 | wav_channel sıfırdan başlayan kanal numarasını alır. Eksik PCM verisi hata verir. |
| [`numeric`](#numeric) | 23 | squared_distance ile vektör uzaklıklarını karekök almadan karşılaştır. |
| [`web`](#web) | 47 | problem HTTP hataları için JSON yanıtı üretir. JSON işlevleri sonlu olmayan sayıları reddeder. |
| [`sqlite`](#sqlite) | 13 | query_one ilk satırı veya null döndürür. Değerleri yer tutucularla ayrı geçir. |
| [`net`](#net) | 17 | recv_exact istenen baytları okur. Bağlantı veri gelmeden kapanırsa null döner, okuma sırasında kapanırsa hata verir. |
| [`process`](#process) | 9 | checked başarısız süreçte hata verir. Argümanları liste olarak geçir. |
| [`native`](#native) | 22 | with_buffer verilen işlev hata verse de tamponu serbest bırakır. Gereken baytları dönmeden kopyala. |
| [`py`](#py) | 14 | call_module tek çağrıdan sonra modül tanıtıcısını bırakır. Yalnızca güvendiğin kodu çalıştır. |

`python tools/check_stdlib.py` yinelenen adları, editör önerilerini ve iki dildeki dizini denetler. `python -m unittest tests.test_stdlib_2122` iki motorda tüm işlevlerin erişilebilirliğini ve seçili davranışlarla hata durumlarını sınar.

## İşlev imzaları

### csv

```bibo
csv.parse(source, delimiter = ",")
csv.stringify(rows, delimiter = ",")
csv.each_row(path, callback, delimiter = ",")
```

### files

```bibo
files.read(path)
files.write(path, text)
files.append(path, text)
files.read_bytes(path)
files.write_bytes(path, data)
files.append_bytes(path, data)
files.exists(path)
files.is_file(path)
files.is_dir(path)
files.make_dir(path)
files.list_dir(path)
files.copy(source, target)
files.remove(path)
files.each_line(path, callback)
files.size(path)
files.read_lines(path)
```

### game

```bibo
game.clamp(value, low, high)
game.lerp(a, b, t)
game.vec2(x, y)
game.vec2_add(a, b)
game.vec2_sub(a, b)
game.vec2_scale(v, factor)
game.vec2_dot(a, b)
game.vec2_length(v)
game.vec2_normalize(v)
game.vec2_lerp(a, b, t)
game.vec2_distance(a, b)
game.vec3(x, y, z)
game.vec3_add(a, b)
game.vec3_sub(a, b)
game.vec3_scale(v, factor)
game.vec3_dot(a, b)
game.vec3_cross(a, b)
game.vec3_length(v)
game.vec3_normalize(v)
game.vec3_lerp(a, b, t)
game.vec3_distance(a, b)
game.mat4_identity()
game.mat4_multiply(a, b)
game.mat4_translate(x, y, z)
game.mat4_scale(x, y, z)
game.mat4_rotate_x(degrees)
game.mat4_rotate_y(degrees)
game.mat4_rotate_z(degrees)
game.mat4_perspective(fov_degrees, aspect, near, far)
game.mat4_transform_vec3(matrix, vector)
game.accumulate(accumulator, frame_delta, fixed_step, max_delta = 0.25)
game.loop(update, render, options = {})
game.rect(x, y, width, height)
game.overlaps(a, b)
game.contains_point(box, point)
game.circles_touch(a, radius_a, b, radius_b)
game.move_towards(position, target, distance)
game.reflect(velocity, normal)
game.intersection(a, b)
game.vec2_rotate(point, degrees)
```

### gui

```bibo
gui.available()
gui.window(title = "Bibo", width = null, height = null)
gui.hide(widget)
gui.show(widget)
gui.set_title(window_handle, title)
gui.set_size(window_handle, width, height)
gui.label(parent, text = "")
gui.button(parent, text, command)
gui.entry(parent, value = "", on_change = null)
gui.text(parent, content = "", height = 5, width = 40)
gui.listbox(parent, items = [], height = null)
gui.canvas(parent, width, height)
gui.frame(parent)
gui.pack(widget, padx = 0, pady = 0, side = "top", fill = "none", expand = false)
gui.grid(widget, row, column, padx = 0, pady = 0, sticky = "")
gui.get_text(widget)
gui.set_text(widget, value)
gui.on_click(widget, command)
gui.invoke(widget)
gui.after(widget, milliseconds, callback)
gui.update(widget)
gui.destroy(widget)
gui.run(window_handle)
gui.info(title, message)
gui.alert(title, message)
gui.error_box(title, message)
gui.confirm(title, message)
gui.configure(widget, options)
gui.grid_weights(parent, row, column, row_weight = 1, column_weight = 1)
gui.enabled(widget, active)
gui.dropdown(parent, items, selected = 0)
gui.progress(parent, maximum = 100, value = 0)
gui.append_items(widget, items)
gui.selected_items(widget)
gui.bind(widget, event, callback)
gui.unbind(widget, event, binding_id)
gui.cancel_after(widget, timer_id)
gui.rectangle(canvas_handle, x, y, width, height, options = {})
gui.circle(canvas_handle, x, y, radius, options = {})
gui.line(canvas_handle, x1, y1, x2, y2, options = {})
gui.move(canvas_handle, item, dx, dy)
gui.coords(canvas_handle, item)
gui.style(canvas_handle, item, options)
gui.clear(canvas_handle, item = "all")
gui.set_items(widget, items)
gui.select_item(widget, index)
gui.set_coords(canvas_handle, item, coordinates)
```

### json

```bibo
json.parse(source)
json.stringify(value, pretty = false)
json.pretty(value)
json.each_line(path, callback)
json.read(path)
json.write(path, value, pretty = false)
```

### lists

```bibo
lists.sum(items)
lists.min(items)
lists.max(items)
lists.contains(items, value)
lists.index_of(items, value)
lists.reverse(items)
lists.slice(items, start, end)
lists.sort(items)
lists.unique(items)
lists.map(items, func)
lists.filter(items, func)
lists.reduce(items, func, start)
lists.zip(a, b)
lists.chunks(items, size)
lists.group_by(items, key_fn)
lists.find(items, predicate, default = null)
lists.any(items, predicate)
lists.all(items, predicate)
lists.partition(items, predicate)
```

### maps

```bibo
maps.keys(m)
maps.values(m)
maps.items(m)
maps.get(m, key, default)
maps.remove(m, key)
maps.merge(base, overrides)
maps.from_items(pairs)
maps.pick(m, names)
```

### math

```bibo
math.abs(x)
math.min(a, b)
math.max(a, b)
math.floor(x)
math.ceil(x)
math.round(x)
math.sqrt(x)
math.power(base, exp)
math.gcd(a, b)
math.factorial(n)
math.clamp(x, low, high)
math.idiv(a, b)
math.sin(x)
math.cos(x)
math.tan(x)
math.asin(x)
math.acos(x)
math.atan(x)
math.atan2(y, x)
math.degrees(radians)
math.radians(degrees)
math.hypot(x, y)
math.is_close(a, b, rel_tol = 0.000000001, abs_tol = 0)
```

### media

```bibo
media.ffmpeg_path()
media.available()
media.wav_write(path, samples, options = {})
media.wav_info(path)
media.wav_read(path)
media.wav_tone(path, frequency = 440, seconds = 0.5, options = {})
media.parse_probe(text)
media.ffmpeg_run(args, options = {})
media.probe(input_path, options = {})
media.transcode(input_path, output_path, options = {})
media.thumbnail(input_path, output_path, at_seconds = 0, options = {})
media.extract_audio(input_path, output_path, options = {})
media.wav_channel(path, index = 0)
```

### native

```bibo
native.load(path = null)
native.function(library, symbol, restype = "int", argtypes = [])
native.call(function_handle, args = [])
native.struct(fields)
native.pointer(type_spec)
native.array(type_spec, count)
native.new(type_handle)
native.get(object_handle, field)
native.set(object_handle, field, value)
native.item(array_handle, index)
native.set_item(array_handle, index, value)
native.address(object_handle)
native.buffer(data)
native.bytes(buffer_handle, length = null)
native.write(buffer_handle, offset, data)
native.read_value(type_spec, pointer_address)
native.write_value(type_spec, pointer_address, value)
native.callback(restype, argtypes, function_value)
native.errno()
native.set_errno(value)
native.release(handle)
native.with_buffer(data, callback_fn)
```

### net

```bibo
net.tcp_listen(host, port, backlog = 128)
net.tcp_accept(listener, timeout = null)
net.tcp_connect(host, port, timeout = null)
net.local_port(handle)
net.send(connection, data)
net.recv(connection, max_bytes = 65536)
net.recv_text(connection, max_bytes = 65536)
net.set_timeout(connection, seconds)
net.close(handle)
net.tls_context(options = {})
net.tls_wrap(context, connection, server_side = false, server_hostname = null)
net.tls_accept(listener, context, timeout = null)
net.tls_connect(host, port, context, server_hostname = null, timeout = null)
net.udp_socket(host = "127.0.0.1", port = 0)
net.udp_send(handle, host, port, data)
net.udp_recv(handle, max_bytes = 65536)
net.recv_exact(connection, count)
```

### numeric

```bibo
numeric.backend()
numeric.backends()
numeric.available(backend_name)
numeric.array(data, options = {})
numeric.zeros(shape, options = {})
numeric.ones(shape, options = {})
numeric.shape(value)
numeric.dtype(value)
numeric.tolist(value)
numeric.item(value)
numeric.matmul(left, right)
numeric.dot(left, right)
numeric.add(left, right)
numeric.subtract(left, right)
numeric.multiply(left, right)
numeric.scale(value, factor)
numeric.transpose(value)
numeric.sum(value, axis = null)
numeric.mean(value, axis = null)
numeric.softmax(value, axis = null)
numeric.gradient_step(parameters, gradients, learning_rate)
numeric.release(handle)
numeric.squared_distance(left, right)
```

### paths

```bibo
paths.join(base, child)
paths.normalize(path)
paths.name(path)
paths.parent(path)
paths.extension(path)
paths.stem(path)
paths.is_absolute(path)
```

### process

```bibo
process.run(argv, options = {})
process.start(argv, options = {})
process.wait(handle, timeout = null)
process.poll(handle)
process.kill(handle)
process.pid(handle)
process.release(handle)
process.which(program)
process.checked(argv, options = {})
```

### py

```bibo
py.load(module_name)
py.available(module_name)
py.attr(target, attribute)
py.set_attr(target, attribute, value)
py.call(target, method_name, args = [], kwargs = {})
py.invoke(callable_value, args = [], kwargs = {})
py.item(target, key)
py.set_item(target, key, value)
py.callback(function_value)
py.release(handle)
py.describe(handle)
py.bytes(byte_list)
py.tuple(items)
py.call_module(module_name, method, args = [], kwargs = {})
```

### random

```bibo
random.seed(number)
random.random()
random.randint(low, high)
random.choice(items)
random.shuffle(items)
random.sample(items, count)
random.uniform(low, high)
```

### sqlite

```bibo
sqlite.open(path, timeout = 5.0)
sqlite.execute(db, sql, params = [])
sqlite.execute_many(db, sql, rows)
sqlite.query(db, sql, params = [], limit = 0)
sqlite.begin(db)
sqlite.commit(db)
sqlite.rollback(db)
sqlite.transaction(db, callback)
sqlite.busy_timeout(db, milliseconds)
sqlite.last_id(db)
sqlite.close(db)
sqlite.each_row(db, sql, callback, params = [], batch_size = 256)
sqlite.query_one(db, sql, params = [])
```

### text

```bibo
text.upper(s)
text.lower(s)
text.capitalize(s)
text.trim_left(s)
text.trim_right(s)
text.trim(s)
text.starts_with(s, prefix)
text.ends_with(s, suffix)
text.contains(s, part)
text.index_of(s, part)
text.replace(s, old, new)
text.split(s, sep)
text.words(s)
text.join(items, sep)
text.reverse(s)
text.slice(s, start, end)
text.count(s, part)
text.title(s)
text.pad_left(s, width, fill)
text.pad_right(s, width, fill)
text.lines(s)
text.casefold(s)
text.normalize(s, form = "NFC")
```

### time

```bibo
time.timestamp()
time.today()
time.now()
time.clock()
time.sleep(seconds)
time.utc_iso(seconds = null)
time.parse_iso(value)
```

### web

```bibo
web.html(body, status = 200)
web.text(body, status = 200)
web.json(value, status = 200)
web.json_parse(source)
web.today()
web.escape(value)
web.redirect(url, status = 302)
web.page(title, body)
web.set_templates(folder)
web.render(template, values)
web.render_file(filename, values = {})
web.app(routes = null)
web.route(application, method, path, handler)
web.mount(application, prefix, routes)
web.static(application, prefix, folder)
web.before(application, handler)
web.after(application, handler)
web.on_error(application, status, handler)
web.sessions(application, folder = "sessions", secret = null, cookie_name = "bibo_session", secure = false, max_age = 604800)
web.random_secret()
web.regenerate_session(req)
web.log_requests(application, enabled = true)
web.max_body_size(application, limit = 2097152)
web.input(req, key, default = "")
web.upload(req, name)
web.save_upload(file, path)
web.upload_text(file)
web.cookie(response, name, value, max_age = null, path = "/", http_only = true, same_site = "Lax", secure = false)
web.delete_cookie(response, name, path = "/", secure = false)
web.flash(req, message)
web.csrf_token(req)
web.csrf_field(req)
web.check_csrf(req)
web.password_hash(password, iterations = 200000)
web.verify_password(password, stored)
web.flashes(req)
web.query_string(values)
web.resolve(application, method, path)
web.no_content()
web.dispatch(application, req)
web.handle(application, method, path, body = "", headers = {})
web.serve(application, port = 8000, host = "127.0.0.1", threaded = false, options = {})
web.wsgi(application)
web.fetch(url, method = "GET", body = "", headers = {}, max_bytes = 1048576)
web.get(url, headers = {}, max_bytes = 1048576)
web.post(url, body = "", headers = {}, max_bytes = 1048576)
web.problem(status, title, detail = "")
```
