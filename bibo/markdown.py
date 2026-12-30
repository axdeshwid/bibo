"""Small, dependency-free Markdown renderer for the Bibo manual.

It covers the subset of GitHub-flavoured Markdown used by the Bibo docs:
headings, paragraphs, fenced code blocks, tables, ordered and unordered lists
(including nested lists and task checkboxes), blockquotes, horizontal rules,
inline code, emphasis, links, images and raw HTML lines such as <details>.
The renderer is intentionally local and deterministic so the offline manual
works on every Python 3.10+ installation with only the standard library.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from typing import Callable, Optional

LinkResolver = Callable[[str], str]

_FENCE_RE = re.compile(r"^( {0,3})(`{3,}|~{3,})[ \t]*(.*)$")
_HEADING_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*#*[ \t]*$")
_HR_RE = re.compile(r"^ {0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$")
_UL_RE = re.compile(r"^([ \t]*)([-*+])([ \t]+)(.*)$")
_OL_RE = re.compile(r"^([ \t]*)(\d{1,9})([.)])([ \t]+)(.*)$")
_HTML_LINE_RE = re.compile(r"^ {0,3}</?[A-Za-z][A-Za-z0-9-]*(?:\s|/?>|$)")
_HTML_COMMENT_RE = re.compile(r"^ {0,3}<!--")
_QUOTE_RE = re.compile(r"^ {0,3}>[ \t]?(.*)$")
_TABLE_DELIM_RE = re.compile(r"^:?-+:?$")
_TASK_RE = re.compile(r"^\[([ xX])\][ \t]+(.*)$")
_BARE_URL_RE = re.compile(r"(https?://[^\s<>\"']+)")
_AUTOLINK_RE = re.compile(r"<(https?://[^>\s]+|mailto:[^>\s]+)>")
_PLACEHOLDER_RE = re.compile(r"\x00(\d+)\x00")
_ESCAPABLE = "\\`*_{}[]()#+-.!|~<>"


@dataclass
class Heading:
    """One heading in a rendered Markdown document."""

    level: int
    text: str
    anchor: str


@dataclass
class RenderResult:
    """HTML and extracted metadata for a Markdown document."""

    html: str
    title: str
    headings: list[Heading] = field(default_factory=list)
    plain_text: str = ""


def slugify(text: str) -> str:
    """Turn a heading into a stable HTML anchor id."""
    text = html_to_text(text).strip()
    replacements = str.maketrans(
        {
            "İ": "i",
            "I": "i",
            "Ç": "c",
            "ç": "c",
            "Ğ": "g",
            "ğ": "g",
            "ı": "i",
            "Ö": "o",
            "ö": "o",
            "Ş": "s",
            "ş": "s",
            "Ü": "u",
            "ü": "u",
            "â": "a",
            "î": "i",
            "û": "u",
        }
    )
    text = text.translate(replacements).lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "section"


def html_to_text(markup: str) -> str:
    """Strip tags and unescape entities, used for search and heading text."""
    text = re.sub(r"<[^>]*>", " ", markup)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _indent_width(line: str) -> int:
    width = 0
    for char in line:
        if char == " ":
            width += 1
        elif char == "\t":
            width += 4 - (width % 4)
        else:
            break
    return width


def _dedent_line(line: str, amount: int) -> str:
    width = 0
    index = 0
    while index < len(line) and width < amount:
        char = line[index]
        if char == " ":
            width += 1
            index += 1
        elif char == "\t":
            step = 4 - (width % 4)
            width += step
            index += 1
        else:
            break
    return line[index:]


class _Renderer:
    def __init__(self, link_resolver: Optional[LinkResolver] = None) -> None:
        self.link_resolver = link_resolver
        self.used_ids: dict[str, int] = {}
        self.headings: list[Heading] = []
        self.title = ""

    # --- inline -------------------------------------------------------------
    def _unique_id(self, text: str) -> str:
        base = slugify(text)
        count = self.used_ids.get(base, 0) + 1
        self.used_ids[base] = count
        return base if count == 1 else f"{base}-{count}"

    def inline(self, text: str, tokens: Optional[list[str]] = None) -> str:
        tokens = [] if tokens is None else tokens

        def stash(markup: str) -> str:
            token = f"\x00{len(tokens)}\x00"
            tokens.append(markup)
            return token

        # Backslash escapes first, so an escaped '*' or '`' is never syntax.
        text = re.sub(
            r"\\([" + re.escape(_ESCAPABLE) + r"])",
            lambda match: stash(html.escape(match.group(1))),
            text,
        )
        # Hard line breaks: two trailing spaces or a trailing backslash.
        text = re.sub(r" {2,}\n", lambda _m: stash("<br>\n"), text)
        text = re.sub(r"\\\n", lambda _m: stash("<br>\n"), text)
        # Autolinks <https://...> and <mailto:...> before raw HTML handling.
        text = _AUTOLINK_RE.sub(
            lambda match: stash(self._anchor(match.group(1), html.escape(match.group(1)))),
            text,
        )
        # Code spans: match equal-length backtick runs.
        text, tokens = self._replace_code_spans(text, tokens)
        # Images and links on the remaining text.
        text = self._replace_links(text, tokens)
        # Bare URLs become clickable.
        pieces: list[str] = []
        last = 0
        for match in _BARE_URL_RE.finditer(text):
            pieces.append(self._escape_text(text[last:match.start()]))
            url = match.group(1)
            trailing = ""
            while url and url[-1] in ".,;:!?":
                trailing = url[-1] + trailing
                url = url[:-1]
            while url.endswith(")") and url.count("(") < url.count(")"):
                trailing = ")" + trailing
                url = url[:-1]
            pieces.append(self._anchor(url, html.escape(url)))
            pieces.append(self._escape_text(trailing))
            last = match.end()
        pieces.append(self._escape_text(text[last:]))
        text = "".join(pieces)
        # Emphasis and strikethrough. Placeholders contain no markdown chars.
        text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"__(?=\S)(.+?)(?<=\S)__", r"<strong>\1</strong>", text, flags=re.S)
        text = re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", r"<del>\1</del>", text, flags=re.S)
        text = re.sub(r"(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])", r"<em>\1</em>", text, flags=re.S)
        text = re.sub(r"(?<![\w_])_(?=\S)(.+?)(?<=\S)_(?![\w_])", r"<em>\1</em>", text, flags=re.S)
        # Restore placeholders; link text may have produced nested tokens.
        for _ in range(10):
            if "\x00" not in text:
                break
            text = _PLACEHOLDER_RE.sub(lambda match: tokens[int(match.group(1))], text)
        return text

    @staticmethod
    def _escape_text(text: str) -> str:
        return html.escape(text, quote=False)

    def _anchor(self, url: str, label_html: str) -> str:
        resolved = self.resolve_url(url)
        return f'<a href="{html.escape(resolved, quote=True)}">{label_html}</a>'

    def _replace_code_spans(self, text: str, tokens: list[str]) -> tuple[str, list[str]]:
        out: list[str] = []
        index = 0
        length = len(text)
        while index < length:
            if text[index] != "`":
                out.append(text[index])
                index += 1
                continue
            end_run = index
            while end_run < length and text[end_run] == "`":
                end_run += 1
            run = end_run - index
            search = end_run
            found = -1
            while search < length:
                next_tick = text.find("`", search)
                if next_tick == -1:
                    break
                closing = next_tick
                while closing < length and text[closing] == "`":
                    closing += 1
                if closing - next_tick == run:
                    found = next_tick
                    break
                search = closing
            if found == -1:
                out.append(text[index:end_run])
                index = end_run
                continue
            content = text[end_run:found]
            if len(content) >= 2 and content.startswith(" ") and content.endswith(" ") and content.strip():
                content = content[1:-1]
            markup = "<code>" + html.escape(content) + "</code>"
            out.append(f"\x00{len(tokens)}\x00")
            tokens.append(markup)
            index = found + run
        return "".join(out), tokens

    def _replace_links(self, text: str, tokens: list[str]) -> str:
        out: list[str] = []
        index = 0
        length = len(text)
        while index < length:
            is_image = text.startswith("![", index)
            if not is_image and text[index] != "[":
                out.append(text[index])
                index += 1
                continue
            start = index + (2 if is_image else 1)
            depth = 1
            cursor = start
            while cursor < length and depth:
                if text[cursor] == "\\" and cursor + 1 < length:
                    cursor += 2
                    continue
                if text[cursor] == "[":
                    depth += 1
                elif text[cursor] == "]":
                    depth -= 1
                    if depth == 0:
                        break
                cursor += 1
            if depth != 0 or cursor + 1 >= length or text[cursor + 1] != "(":
                out.append(text[index])
                index += 1
                continue
            label = text[start:cursor]
            target_start = cursor + 2
            pos = target_start
            paren_depth = 1
            while pos < length and paren_depth:
                if text[pos] == "\\" and pos + 1 < length:
                    pos += 2
                    continue
                if text[pos] == "(":
                    paren_depth += 1
                elif text[pos] == ")":
                    paren_depth -= 1
                    if paren_depth == 0:
                        break
                pos += 1
            if paren_depth != 0:
                out.append(text[index])
                index += 1
                continue
            raw_target = text[target_start:pos].strip()
            url, title = self._split_target(raw_target)
            if is_image:
                markup = (
                    f'<img src="{html.escape(self.resolve_url(url), quote=True)}" '
                    f'alt="{html.escape(html_to_text(self.inline(label, tokens)), quote=True)}"'
                )
                if title:
                    markup += f' title="{html.escape(title, quote=True)}"'
                markup += " loading=\"lazy\">"
            else:
                label_html = self.inline(label, tokens)
                markup = f'<a href="{html.escape(self.resolve_url(url), quote=True)}"'
                if title:
                    markup += f' title="{html.escape(title, quote=True)}"'
                markup += f">{label_html}</a>"
            out.append(f"\x00{len(tokens)}\x00")
            tokens.append(markup)
            index = pos + 1
        return "".join(out)

    @staticmethod
    def _split_target(raw: str) -> tuple[str, str]:
        if raw.startswith("<") and ">" in raw:
            end = raw.index(">")
            return raw[1:end], raw[end + 1 :].strip().strip("\"'")
        title = ""
        match = re.search(r'\s+"([^"]*)"\s*$', raw)
        if match:
            title = match.group(1)
            raw = raw[: match.start()].strip()
        return raw, title

    def resolve_url(self, url: str) -> str:
        if self.link_resolver is not None:
            return self.link_resolver(url)
        return url

    # --- blocks -------------------------------------------------------------
    def render_blocks(self, lines: list[str]) -> str:
        blocks: list[str] = []
        index = 0
        total = len(lines)
        while index < total:
            line = lines[index]
            if not line.strip():
                index += 1
                continue
            fence = _FENCE_RE.match(line)
            if fence:
                html_block, index = self._fenced_code(lines, index)
                blocks.append(html_block)
                continue
            heading = _HEADING_RE.match(line)
            if heading:
                blocks.append(self._heading(len(heading.group(1)), heading.group(2) or ""))
                index += 1
                continue
            if _HR_RE.match(line):
                blocks.append("<hr>")
                index += 1
                continue
            stripped = line.lstrip()
            if _HTML_LINE_RE.match(line) or _HTML_COMMENT_RE.match(line):
                blocks.append(stripped.rstrip())
                index += 1
                continue
            if _QUOTE_RE.match(line):
                inner: list[str] = []
                while index < total and (not lines[index].strip() or _QUOTE_RE.match(lines[index])):
                    if not lines[index].strip():
                        inner.append("")
                        index += 1
                        continue
                    match = _QUOTE_RE.match(lines[index])
                    assert match is not None
                    inner.append(match.group(1))
                    index += 1
                while inner and not inner[-1].strip():
                    inner.pop()
                blocks.append("<blockquote>\n" + self.render_blocks(inner) + "\n</blockquote>")
                continue
            table = self._table(lines, index)
            if table is not None:
                html_table, index = table
                blocks.append(html_table)
                continue
            if _UL_RE.match(line) or _OL_RE.match(line):
                html_list, index = self._list(lines, index)
                blocks.append(html_list)
                continue
            paragraph: list[str] = []
            while index < total:
                current = lines[index]
                if not current.strip():
                    break
                if paragraph and self._starts_block(lines, index):
                    break
                paragraph.append(current.strip() if not paragraph else current)
                index += 1
            text = "\n".join(paragraph)
            blocks.append("<p>" + self.inline(text) + "</p>")
        return "\n".join(blocks)

    def _starts_block(self, lines: list[str], index: int) -> bool:
        line = lines[index]
        if _FENCE_RE.match(line) or _HEADING_RE.match(line) or _HR_RE.match(line):
            return True
        if _HTML_LINE_RE.match(line) or _HTML_COMMENT_RE.match(line) or _QUOTE_RE.match(line):
            return True
        if _UL_RE.match(line) or _OL_RE.match(line):
            return True
        return self._table(lines, index) is not None

    def _heading(self, level: int, text: str) -> str:
        inner = self.inline(text.strip())
        plain = html_to_text(inner)
        anchor = self._unique_id(plain)
        self.headings.append(Heading(level=level, text=plain, anchor=anchor))
        if not self.title and plain:
            self.title = plain
        return f'<h{level} id="{anchor}">{inner}</h{level}>'

    def _fenced_code(self, lines: list[str], index: int) -> tuple[str, int]:
        match = _FENCE_RE.match(lines[index])
        assert match is not None
        fence = match.group(2)
        marker = fence[0]
        info = match.group(3).strip()
        language = info.split()[0] if info else ""
        language = re.sub(r"[^A-Za-z0-9_+.#-]", "", language)
        content: list[str] = []
        index += 1
        while index < len(lines):
            candidate = lines[index]
            stripped = candidate.lstrip(" ")
            if (
                len(candidate) - len(stripped) <= 3
                and stripped.startswith(marker * len(fence))
                and set(stripped.strip()) <= {marker}
            ):
                index += 1
                break
            content.append(candidate)
            index += 1
        code = "\n".join(content)
        class_attr = f' class="language-{html.escape(language, quote=True)}"' if language else ""
        return f"<pre><code{class_attr}>{html.escape(code)}</code></pre>", index

    def _table(self, lines: list[str], index: int) -> Optional[tuple[str, int]]:
        if index + 1 >= len(lines):
            return None
        header_line = lines[index]
        delimiter_line = lines[index + 1]
        if "|" not in header_line or "|" not in delimiter_line:
            return None
        header = _split_table_row(header_line)
        delimiter = _split_table_row(delimiter_line)
        if not header or len(delimiter) != len(header):
            return None
        if not all(_TABLE_DELIM_RE.match(cell.replace(" ", "")) for cell in delimiter):
            return None
        aligns: list[str] = []
        for cell in delimiter:
            compact = cell.replace(" ", "")
            if compact.startswith(":") and compact.endswith(":"):
                aligns.append(' style="text-align: center"')
            elif compact.endswith(":"):
                aligns.append(' style="text-align: right"')
            elif compact.startswith(":"):
                aligns.append(' style="text-align: left"')
            else:
                aligns.append("")
        head_cells = []
        for position in range(len(header)):
            align = aligns[position]
            head_cells.append(f"<th{align}>{self.inline(header[position].strip())}</th>")
        body_rows: list[str] = []
        index += 2
        while index < len(lines):
            row_line = lines[index]
            if not row_line.strip() or "|" not in row_line:
                break
            row = _split_table_row(row_line)
            if not row:
                break
            cells = []
            for position in range(len(header)):
                value = row[position].strip() if position < len(row) else ""
                cells.append(f"<td{aligns[position]}>{self.inline(value)}</td>")
            body_rows.append("<tr>" + "".join(cells) + "</tr>")
            index += 1
        table = [
            "<table>",
            "<thead><tr>" + "".join(head_cells) + "</tr></thead>",
            "<tbody>",
            *body_rows,
            "</tbody>",
            "</table>",
        ]
        return "\n".join(table), index

    def _list(self, lines: list[str], index: int) -> tuple[str, int]:
        first = _UL_RE.match(lines[index]) or _OL_RE.match(lines[index])
        assert first is not None
        base_indent = _indent_width(first.group(1))
        ordered = _OL_RE.match(lines[index]) is not None
        items: list[tuple[list[str], bool]] = []
        start_number = 1
        if ordered:
            ordered_match = _OL_RE.match(lines[index])
            assert ordered_match is not None
            start_number = int(ordered_match.group(2))
        total = len(lines)
        loose = False
        while index < total:
            line = lines[index]
            marker = _OL_RE.match(line) if ordered else _UL_RE.match(line)
            if marker is None or _indent_width(marker.group(1)) != base_indent:
                break
            if ordered:
                content_indent = base_indent + len(marker.group(2)) + len(marker.group(3)) + len(marker.group(4))
                first_text = marker.group(5)
            else:
                content_indent = base_indent + len(marker.group(2)) + len(marker.group(3))
                first_text = marker.group(4)
            item_lines = [first_text]
            item_blank = False
            index += 1
            while index < total:
                current = lines[index]
                width = _indent_width(current)
                if not current.strip():
                    look = index + 1
                    while look < total and not lines[look].strip():
                        look += 1
                    if look >= total:
                        break
                    next_width = _indent_width(lines[look])
                    next_is_item = (
                        (_OL_RE.match(lines[look]) if ordered else _UL_RE.match(lines[look])) is not None
                        and next_width == base_indent
                    )
                    if next_width > base_indent or next_is_item:
                        item_lines.append("")
                        item_blank = True
                        index += 1
                        continue
                    break
                if width > base_indent:
                    item_lines.append(_dedent_line(current, min(width, content_indent)))
                    index += 1
                    continue
                break
            if item_blank:
                loose = True
            items.append((item_lines, item_blank))
            # A blank line between items makes a loose list.
            if index < total and not lines[index].strip():
                look = index
                while look < total and not lines[look].strip():
                    look += 1
                if look < total:
                    next_marker = _OL_RE.match(lines[look]) if ordered else _UL_RE.match(lines[look])
                    if next_marker is not None and _indent_width(next_marker.group(1)) == base_indent:
                        loose = True
                        index = look
                        continue
                break
        rendered_items: list[str] = []
        for item_lines, _item_blank in items:
            content_lines = list(item_lines)
            checkbox = ""
            if content_lines:
                task = _TASK_RE.match(content_lines[0])
                if task:
                    checked = " checked" if task.group(1).lower() == "x" else ""
                    checkbox = f'<input type="checkbox" disabled{checked}> '
                    content_lines[0] = task.group(2)
            html_item = self.render_blocks(content_lines)
            if not loose and html_item.startswith("<p>"):
                end_paragraph = html_item.find("</p>")
                if end_paragraph != -1 and html_item.count("<p>") == 1:
                    html_item = html_item[3:end_paragraph] + html_item[end_paragraph + 4 :]
            rendered_items.append("<li>" + checkbox + html_item.strip() + "</li>")
        if ordered:
            start_attr = f' start="{start_number}"' if start_number != 1 else ""
            return "<ol" + start_attr + ">\n" + "\n".join(rendered_items) + "\n</ol>", index
        return "<ul>\n" + "\n".join(rendered_items) + "\n</ul>", index


def _split_table_row(line: str) -> list[str]:
    stripped = line.strip()
    cells: list[str] = []
    buffer: list[str] = []
    index = 0
    tick_run = 0
    while index < len(stripped):
        char = stripped[index]
        if char == "\\" and index + 1 < len(stripped) and stripped[index + 1] == "|":
            buffer.append("|")
            index += 2
            continue
        if char == "`":
            run_end = index
            while run_end < len(stripped) and stripped[run_end] == "`":
                run_end += 1
            run = run_end - index
            if tick_run == 0:
                tick_run = run
            elif tick_run == run:
                tick_run = 0
            buffer.append(stripped[index:run_end])
            index = run_end
            continue
        if char == "|" and tick_run == 0:
            cells.append("".join(buffer))
            buffer = []
            index += 1
            continue
        buffer.append(char)
        index += 1
    cells.append("".join(buffer))
    if stripped.startswith("|"):
        cells = cells[1:]
    if stripped.endswith("|") and not stripped.endswith("\\|") and cells:
        cells = cells[:-1]
    return [cell.strip() for cell in cells]


def render_markdown(text: str, link_resolver: Optional[LinkResolver] = None) -> RenderResult:
    """Render Markdown to an HTML fragment plus title, headings and plain text."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("\ufeff"):
        text = text[1:]
    renderer = _Renderer(link_resolver)
    body = renderer.render_blocks(text.split("\n"))
    plain = html_to_text(body)
    return RenderResult(html=body, title=renderer.title, headings=renderer.headings, plain_text=plain)
