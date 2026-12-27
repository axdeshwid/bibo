"""Template benchmark baseline: build the same 50-row HTML document directly."""

import html

items = [{"name": "item" + str(i), "active": i % 2 == 0} for i in range(50)]


def render():
    parts = ["<h1>", "BIBO", "</h1>\n<ul>"]
    for item in items:
        parts.append("<li>")
        parts.append(html.escape(item["name"], quote=True))
        if item["active"]:
            parts.append(" *")
        parts.append("</li>")
    parts.append("</ul>")
    return "".join(parts)


total = 0
text = ""
for _ in range(300):
    text = render()
    total += len(text)
print(len(text), total)
