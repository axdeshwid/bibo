"""Template file benchmark baseline: build the same inherited-page HTML directly."""

import html

items = [{"name": "item" + str(i), "active": i % 2 == 0} for i in range(50)]


def render():
    rows = []
    for item in items:
        rows.append("<li>" + html.escape(item["name"], quote=True) + (" *" if item["active"] else "") + "</li>")
    return (
        "<!doctype html><html><head><title>BIBO</title></head><body>"
        "<header>BIBO</header><main><ul>"
        + "".join(rows)
        + "</ul></main></body></html>"
    )


total = 0
text = ""
for _ in range(300):
    text = render()
    total += len(text)
print(len(text), total)
