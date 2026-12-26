# Bibo comparison programs

Runnable side-by-side programs used by [`../comparisons.md`](../comparisons.md)
and [`ease.md`](ease.md).

| Folder | What it contains |
|---|---|
| [`bibo/hello_web.bibo`](bibo/hello_web.bibo) | The Bibo web app: HTML page, JSON greeting, JSON echo |
| [`python/hello_web.py`](python/hello_web.py) | The same app with Python's standard library only |

Run the Bibo app:

```bash
bibo serve docs/comparisons/bibo/hello_web.bibo 8000
```

Run the Python app in another terminal:

```bash
python docs/comparisons/python/hello_web.py 8001
```

Both serve `/`, `/api/greet?name=Ada` and `POST /api/echo`. The tests in
`tests/test_v08.py` check that they answer requests correctly.

For the full explanation and speed tables, start at
[`../comparisons.md`](../comparisons.md).
