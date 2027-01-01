"""Theme, assets and reusable Tk widgets for the Bibo IDE.

This module does not import tkinter at import time. The GUI entry points pass
the tkinter modules in, so ``bibo.ide`` and ``bibo.ide_ui`` can be imported on
headless machines and on Python installations without Tkinter.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
ICONS_DIR = ASSETS_DIR / "icons"

# Visual Studio / VS Code inspired dark palette.
COLORS = {
    "bg_editor": "#1c1e22",
    "bg_sidebar": "#17191d",
    "bg_activity": "#14161a",
    "bg_tabs": "#16181c",
    "bg_panel": "#1c1e22",
    "bg_topbar": "#17191d",
    "bg_toolbar": "#2d2d30",
    "bg_status": "#15171b",
    "bg_title": "#3c3c3c",
    "bg_input": "#272b31",
    "bg_hover": "#30343b",
    "bg_active": "#17483f",
    "bg_selected": "#214741",
    "bg_menu": "#22252a",
    "bg_dialog": "#202328",
    "bg_debug_bar": "#2a2e35",
    "border": "#30333a",
    "border_light": "#454a54",
    "fg": "#d2d6de",
    "fg_bright": "#f1f4f8",
    "fg_muted": "#a4aab6",
    "fg_dim": "#808796",
    "accent": "#0d796e",
    "accent_hover": "#108478",
    "accent_bright": "#56d6c2",
    "green": "#89d185",
    "red": "#f48771",
    "yellow": "#cca700",
    "orange": "#e8a33d",
    "teal": "#14a399",
}

SYNTAX_COLORS = {
    "var": "#9cd8fa",
    "fn": "#f2d398",
    "kw": "#c89bf5",
    "bi": "#f2d398",
    "str": "#e9a47e",
    "num": "#abd39b",
    "com": "#81a879",
    "op": "#d4d4d4",
    "br": "#e6ce85",
}

UI_FONT_CANDIDATES = ("Segoe UI", "Inter", "SF Pro Text", "Helvetica", "DejaVu Sans", "Arial")
MONO_FONT_CANDIDATES = ("Cascadia Code", "Cascadia Mono", "Consolas", "JetBrains Mono", "DejaVu Sans Mono", "Menlo", "Courier New")


def asset_path(name: str) -> Path:
    return ASSETS_DIR / name


def icon_path(name: str) -> Path:
    return ICONS_DIR / f"{name}.png"


def choose_font_family(tkfont_module: Any, candidates: tuple[str, ...], fallback: str) -> str:
    try:
        available = {family.lower(): family for family in tkfont_module.families()}
    except Exception:  # noqa: BLE001
        available = {}
    for candidate in candidates:
        found = available.get(candidate.lower())
        if found:
            return found
    return fallback


class Assets:
    """Loads and caches the logo and icons as Tk images."""

    def __init__(self, master: Any, tk: Any) -> None:
        self.master = master
        self.tk = tk
        self._images: dict[str, Any] = {}

    def _load(self, key: str, path: Path) -> Any:
        if key in self._images:
            return self._images[key]
        if not path.is_file():
            return None
        try:
            image = self.tk.PhotoImage(master=self.master, file=str(path))
        except Exception:  # noqa: BLE001
            return None
        self._images[key] = image
        return image

    def icon(self, name: str) -> Any:
        return self._load(f"icon:{name}", icon_path(name))

    def logo(self, size: int = 48) -> Any:
        return self._load(f"logo:{size}", asset_path(f"logo-{size}.png"))

    def icon_path(self, name: str) -> Path:
        return icon_path(name)


class Tooltip:
    """Small dark hover tooltip for toolbar buttons and tabs."""

    def __init__(self, widget: Any, tk: Any, text: str, *, font: Any = None, delay: int = 550) -> None:
        self.widget = widget
        self.tk = tk
        self.text = text
        self.font = font
        self.delay = delay
        self._after_id: Optional[str] = None
        self._window: Any = None
        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")
        widget.bind("<Destroy>", self._hide, add="+")

    def _schedule(self, _event: Any = None) -> None:
        self._hide()
        if not self.text:
            return
        try:
            self._after_id = self.widget.after(self.delay, self._show)
        except Exception:  # noqa: BLE001
            self._after_id = None

    def _show(self) -> None:
        self._after_id = None
        try:
            x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        except Exception:  # noqa: BLE001
            return
        window = self.tk.Toplevel(self.widget)
        window.overrideredirect(True)
        window.attributes("-topmost", True)
        frame = self.tk.Frame(window, bg=COLORS["bg_menu"], highlightbackground=COLORS["border_light"], highlightthickness=1)
        frame.pack()
        label = self.tk.Label(
            frame,
            text=self.text,
            bg=COLORS["bg_menu"],
            fg=COLORS["fg"],
            font=self.font,
            padx=8,
            pady=4,
            justify="left",
        )
        label.pack()
        window.update_idletasks()
        width = window.winfo_reqwidth()
        screen_width = window.winfo_screenwidth()
        x = max(4, min(x - width // 2, screen_width - width - 4))
        window.geometry(f"+{x}+{y}")
        self._window = window

    def _hide(self, _event: Any = None) -> None:
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:  # noqa: BLE001
                pass
            self._after_id = None
        if self._window is not None:
            try:
                self._window.destroy()
            except Exception:  # noqa: BLE001
                pass
            self._window = None


class FlatButton:
    """Flat clickable label used for toolbar, sidebar and dialog buttons."""

    def __init__(
        self,
        master: Any,
        tk: Any,
        text: str = "",
        command: Optional[Callable[[], None]] = None,
        *,
        bg: str = COLORS["bg_hover"],
        fg: str = COLORS["fg_bright"],
        hover_bg: str = COLORS["accent"],
        hover_fg: Optional[str] = None,
        font: Any = None,
        padx: int = 10,
        pady: int = 4,
        image: Any = None,
        tooltip: str = "",
        compound: str = "left",
        border: Optional[str] = None,
        width: Optional[int] = None,
        anchor: Optional[str] = None,
    ) -> None:
        self.tk = tk
        self.command = command
        self.bg = bg
        self.fg = fg
        self.hover_bg = hover_bg
        self.hover_fg = hover_fg
        self.enabled = True
        self._active = False
        self._tooltip = tooltip
        self.widget = tk.Label(
            master,
            text=text,
            image=image,
            compound=compound if image is not None else "none",
            bg=bg,
            fg=fg,
            font=font,
            padx=padx,
            pady=pady,
            cursor="hand2",
            bd=0,
            highlightthickness=1 if border else 0,
            highlightbackground=border or bg,
            highlightcolor=border or bg,
            width=width,
            anchor=anchor or ("w" if text and image is None else "center"),
        )
        self.widget.configure(takefocus=True, highlightcolor=COLORS["accent_bright"])
        self.widget.bind("<Return>", lambda _e: self._on_click())
        self.widget.bind("<space>", lambda _e: self._on_click())
        self.widget.bind("<FocusIn>", lambda _e: self._on_enter())
        self.widget.bind("<FocusOut>", lambda _e: self._on_leave())
        self.widget.bind("<Enter>", self._on_enter, add="+")
        self.widget.bind("<Leave>", self._on_leave, add="+")
        self.widget.bind("<ButtonRelease-1>", self._on_click, add="+")
        if tooltip:
            Tooltip(self.widget, tk, tooltip, font=font)

    def _on_enter(self, _event: Any = None) -> None:
        if self.enabled:
            self.widget.configure(bg=self.hover_bg, fg=self.hover_fg or self.fg)

    def _on_leave(self, _event: Any = None) -> None:
        self._paint()

    def _on_click(self, event: Any = None) -> None:
        if not self.enabled:
            return
        if event is not None:
            try:
                if not (0 <= event.x <= self.widget.winfo_width() and 0 <= event.y <= self.widget.winfo_height()):
                    return
            except Exception:  # noqa: BLE001
                pass
        if self.command is not None:
            self.command()

    def _paint(self) -> None:
        if not self.enabled:
            self.widget.configure(bg=self.bg, fg=COLORS["fg_dim"], cursor="arrow")
            return
        if self._active:
            self.widget.configure(bg=self.hover_bg, fg=self.hover_fg or self.fg, cursor="hand2")
        else:
            self.widget.configure(bg=self.bg, fg=self.fg, cursor="hand2")

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self._paint()

    def set_active(self, active: bool) -> None:
        self._active = active
        self._paint()

    def set_text(self, text: str) -> None:
        self.widget.configure(text=text)

    def set_bg(self, bg: str) -> None:
        self.bg = bg
        self._paint()

    def pack(self, **kwargs: Any) -> "FlatButton":
        self.widget.pack(**kwargs)
        return self

    def grid(self, **kwargs: Any) -> "FlatButton":
        self.widget.grid(**kwargs)
        return self

    def place(self, **kwargs: Any) -> "FlatButton":
        self.widget.place(**kwargs)
        return self


@dataclass
class TabItem:
    id: str
    label: str
    icon: Any = None
    dirty: bool = False
    closable: bool = True


class TabStrip:
    """Canvas-based tab strip with close buttons, dirty dots, tooltips and wheel scrolling."""

    def __init__(
        self,
        master: Any,
        tk: Any,
        font: Any,
        *,
        height: int = 35,
        bg: str = COLORS["bg_tabs"],
        active_bg: str = COLORS["bg_editor"],
        inactive_bg: str = COLORS["bg_tabs"],
        hover_bg: str = "#2a2d2e",
        fg: str = "#9da3a9",
        active_fg: str = COLORS["fg_bright"],
        accent: str = COLORS["accent_bright"],
        indicator: str = "top",
        closable: bool = True,
        on_select: Optional[Callable[[str], None]] = None,
        on_close: Optional[Callable[[str], None]] = None,
        on_context: Optional[Callable[[str, int, int], None]] = None,
        on_move: Optional[Callable[[str, str], None]] = None,
        border: str = COLORS["border"],
    ) -> None:
        self.tk = tk
        self.font = font
        self.height = height
        self.bg = bg
        self.active_bg = active_bg
        self.inactive_bg = inactive_bg
        self.hover_bg = hover_bg
        self.fg = fg
        self.active_fg = active_fg
        self.accent = accent
        self.indicator = indicator
        self.closable = closable
        self.on_select = on_select
        self.on_close = on_close
        self.on_context = on_context
        self.on_move = on_move
        self._drag: Optional[str] = None
        self.border = border
        self.items: list[TabItem] = []
        self.active_id: Optional[str] = None
        self.canvas = tk.Canvas(
            master,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
            takefocus=0,
            cursor="arrow",
        )
        self._layout: list[tuple[float, float, TabItem, tuple[float, float, float, float]]] = []
        self._offset = 0.0
        self._reveal = True
        self._hover_id: Optional[str] = None
        self._hover_close: Optional[str] = None
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Button-2>", self._on_middle)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_drop)
        self.canvas.bind("<Button-3>", self._on_right)
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", self._on_leave)
        self.canvas.bind("<MouseWheel>", self._on_wheel)
        self.canvas.bind("<Button-4>", lambda _e: self._scroll(-1))
        self.canvas.bind("<Button-5>", lambda _e: self._scroll(1))
        self.canvas.bind("<Configure>", lambda _e: self.set_active(self.active_id))

    def pack(self, **kwargs: Any) -> None:
        self.canvas.pack(**kwargs)

    def place(self, **kwargs: Any) -> None:
        self.canvas.place(**kwargs)

    def set_tabs(self, items: list[TabItem], active_id: Optional[str]) -> None:
        self._drag = None
        self.items = items
        self.active_id = active_id
        self._reveal = True
        self._layout = []
        if active_id not in [item.id for item in items]:
            self.active_id = items[0].id if items else None
        self._draw()

    def set_active(self, active_id: Optional[str]) -> None:
        self.active_id = active_id
        self._reveal = True
        self._draw()

    def update_item(self, item_id: str, *, label: Optional[str] = None, dirty: Optional[bool] = None, icon: Any = None, set_icon: bool = False) -> None:
        for item in self.items:
            if item.id == item_id:
                if label is not None:
                    item.label = label
                if dirty is not None:
                    item.dirty = dirty
                if set_icon:
                    item.icon = icon
                break
        self._draw()

    def _tab_width(self, item: TabItem) -> float:
        label = item.label
        limit = 190
        while label and self.font.measure(label) > limit:
            label = label[:-2].rstrip() + "…"
        width = 12 + (26 if item.icon is not None else 0) + self.font.measure(label)
        width += 26 if (self.closable and item.closable) else 12
        return float(max(84, int(width)))

    def _display_label(self, item: TabItem) -> str:
        label = item.label
        while label and self.font.measure(label) > 190:
            label = label[:-2].rstrip() + "…"
        return label

    def _draw(self) -> None:
        canvas = self.canvas
        canvas.delete("all")
        try:
            width = max(1, canvas.winfo_width())
        except Exception:  # noqa: BLE001
            width = 1
        if not self.items:
            self._layout = []
            canvas.create_line(0, self.height - 1, width, self.height - 1, fill=self.border)
            return
        widths = [self._tab_width(item) for item in self.items]
        total = sum(widths)
        active_index = next((index for index, item in enumerate(self.items) if item.id == self.active_id), 0)
        active_start = sum(widths[:active_index])
        active_end = active_start + widths[active_index]
        if self._reveal and active_start - self._offset < 0:
            self._offset = max(0.0, active_start)
        elif self._reveal and active_end - self._offset > width:
            self._offset = min(max(0.0, total - width), active_end - width)
        self._offset = max(0.0, min(self._offset, max(0.0, total - width)))
        self._reveal = width <= 1
        x = -self._offset
        layout: list[tuple[float, float, TabItem, tuple[float, float, float, float]]] = []
        for item, tab_width in zip(self.items, widths):
            x1, x2 = x, x + tab_width
            x = x2
            is_active = item.id == self.active_id
            is_hover = item.id == self._hover_id and not is_active
            fill = self.active_bg if is_active else (self.hover_bg if is_hover else self.inactive_bg)
            canvas.create_rectangle(x1, 0, x2, self.height, fill=fill, outline="")
            if is_active:
                if self.indicator == "top":
                    canvas.create_rectangle(x1, 0, x2, 2, fill=self.accent, outline="")
                else:
                    canvas.create_rectangle(x1, self.height - 2, x2, self.height, fill=self.accent, outline="")
            if self.closable:
                canvas.create_line(x2 - 1, 0, x2 - 1, self.height, fill=self.border)
            text_x = x1 + 12
            if item.icon is not None:
                canvas.create_image(text_x, self.height / 2, image=item.icon, anchor="w")
                text_x += 26
            canvas.create_text(
                text_x,
                self.height / 2,
                text=self._display_label(item),
                anchor="w",
                fill=self.active_fg if is_active else self.fg,
                font=self.font,
            )
            close_rect = (0.0, 0.0, 0.0, 0.0)
            if self.closable and item.closable:
                cx = x2 - 15
                cy = self.height / 2
                close_rect = (cx - 11, 0.0, cx + 11, float(self.height))
                show_close = is_active or item.id == self._hover_id
                if item.dirty and not (self._hover_id == item.id):
                    color = self.active_fg if is_active else self.fg
                    canvas.create_oval(cx - 3.5, cy - 3.5, cx + 3.5, cy + 3.5, fill=color, outline="")
                elif show_close:
                    color = self.active_fg if (is_active or self._hover_close == item.id) else self.fg
                    canvas.create_line(cx - 4, cy - 4, cx + 4, cy + 4, fill=color, width=1.4)
                    canvas.create_line(cx + 4, cy - 4, cx - 4, cy + 4, fill=color, width=1.4)
            layout.append((x1, x2, item, close_rect))
        self._layout = layout
        canvas.create_line(0, self.height - 1, width, self.height - 1, fill=self.border)

    def _item_at(self, x: float) -> Optional[tuple[TabItem, tuple[float, float, float, float]]]:
        for x1, x2, item, close_rect in self._layout:
            if x1 <= x <= x2:
                return item, close_rect
        return None

    def _on_drag(self, event: Any) -> None:
        if self._drag:
            self.canvas.delete("drop")
            for x1, x2, item, _ in self._layout:
                if x1 <= event.x < x2 and item.id != self._drag:
                    edge = x1 if event.x < next(x for x, _, i, _ in self._layout if i.id == self._drag) else x2
                    self.canvas.create_line(edge, 0, edge, self.height, width=3, fill=self.accent, tags="drop")

    def _on_drop(self, event: Any) -> None:
        self.canvas.delete("drop")
        target = self._item_at(event.x)
        if self._drag and self.on_move and target:
            self.on_move(self._drag, target[0].id)
        self._drag = None

    def _on_click(self, event: Any) -> None:
        self._drag = None
        found = self._item_at(event.x)
        if found is None:
            return
        item, close_rect = found
        if self.closable and item.closable and close_rect[0] <= event.x <= close_rect[2] and close_rect[1] <= event.y <= close_rect[3]:
            if self.on_close is not None:
                self.on_close(item.id)
            return
        if self.on_move and item.closable:
            self._drag = item.id
        if self.on_select is not None:
            self.on_select(item.id)

    def _on_middle(self, event: Any) -> None:
        found = self._item_at(event.x)
        if found is not None and found[0].closable and self.closable and self.on_close is not None:
            self.on_close(found[0].id)

    def _on_right(self, event: Any) -> None:
        found = self._item_at(event.x)
        if found is not None and self.on_context is not None:
            self.on_context(found[0].id, event.x_root, event.y_root)

    def _on_motion(self, event: Any) -> None:
        found = self._item_at(event.x)
        hover_id = found[0].id if found is not None else None
        hover_close = None
        if found is not None and self.closable and found[0].closable:
            close_rect = found[1]
            if close_rect[0] <= event.x <= close_rect[2] and close_rect[1] <= event.y <= close_rect[3]:
                hover_close = found[0].id
        if hover_id != self._hover_id or hover_close != self._hover_close:
            self._hover_id = hover_id
            self._hover_close = hover_close
            self._draw()

    def _on_leave(self, _event: Any = None) -> None:
        if self._hover_id is not None or self._hover_close is not None:
            self._hover_id = None
            self._hover_close = None
            self._draw()

    def _on_wheel(self, event: Any) -> None:
        self._scroll(-1 if event.delta > 0 else 1)

    def _scroll(self, direction: int) -> None:
        try:
            width = max(1, self.canvas.winfo_width())
        except Exception:  # noqa: BLE001
            width = 1
        total = sum(self._tab_width(item) for item in self.items)
        if total <= width:
            return
        self._offset = max(0.0, min(total - width, self._offset + direction * 80))
        self._draw()


@dataclass
class PopupItem:
    label: str = ""
    command: Optional[Callable[[], None]] = None
    accelerator: str = ""
    enabled: bool = True
    separator: bool = False
    check: Optional[bool] = None


def _dismiss_popup(window: Any) -> None:
    """Return keyboard focus only when the popup itself still owns it."""
    focused = window.focus_get()
    restore = focused is not None and focused.winfo_toplevel() == window
    previous = window.master.focus_lastfor()
    window.destroy()
    if restore and previous.winfo_exists() and previous.winfo_ismapped():
        previous.focus_force()


class PopupMenu:
    """Dark dropdown menu posted below a menu bar button."""

    def __init__(self, root: Any, tk: Any, font: Any, *, mono_font: Any = None) -> None:
        self.root = root
        self.tk = tk
        self.font = font
        self.mono_font = mono_font or font
        self.window: Any = None
        self._grabbed = False
        self._focus_job: Optional[str] = None

    def close(self) -> None:
        if self._focus_job is not None:
            try:
                self.root.after_cancel(self._focus_job)
            except Exception:  # noqa: BLE001
                pass
            self._focus_job = None
        if self.window is not None:
            try:
                self.window.grab_release()
            except Exception:  # noqa: BLE001
                pass
            try:
                _dismiss_popup(self.window)
            except Exception:  # noqa: BLE001
                pass
            self.window = None

    def show(self, anchor: Any, items: list[PopupItem]) -> None:
        x = anchor.winfo_rootx()
        y = anchor.winfo_rooty() + anchor.winfo_height() + 1
        self.show_at(x, y, items, flip_x=x + 260 > anchor.winfo_screenwidth(), anchor_y=anchor.winfo_rooty())

    def show_at(self, x: int, y: int, items: list[PopupItem], *, flip_x: bool = False, anchor_y: Optional[int] = None) -> None:
        self.close()
        tk = self.tk
        window = tk.Toplevel(self.root)
        window.overrideredirect(True)
        window.configure(bg=COLORS["border_light"])
        outer = tk.Frame(window, bg=COLORS["bg_menu"], padx=3, pady=3)
        outer.pack(padx=1, pady=1)
        label_width = max((self.font.measure(item.label) for item in items if not item.separator), default=100)
        accel_width = max((self.mono_font.measure(item.accelerator) for item in items if item.accelerator), default=0)
        menu_width = max(180, label_width + accel_width + 58)
        tk.Frame(outer, width=menu_width, height=0, bg=COLORS["bg_menu"]).pack()
        row_widgets: list[tuple[Any, PopupItem, str, str]] = []
        for item in items:
            if item.separator:
                tk.Frame(outer, height=1, bg=COLORS["border"]).pack(fill="x", pady=3)
                continue
            row = tk.Frame(outer, bg=COLORS["bg_menu"])
            row.pack(fill="x")
            marker = "✓" if item.check else (" " if item.check is not None else "")
            label = tk.Label(
                row,
                text=(marker + "  " if item.check is not None else "") + item.label,
                bg=COLORS["bg_menu"],
                fg=COLORS["fg"] if item.enabled else COLORS["fg_dim"],
                font=self.font,
                anchor="w",
                padx=10,
                pady=5,
            )
            label.pack(side="left", fill="x", expand=True)
            if item.accelerator:
                accel = tk.Label(
                    row,
                    text=item.accelerator,
                    bg=COLORS["bg_menu"],
                    fg=COLORS["fg_muted"] if item.enabled else COLORS["fg_dim"],
                    font=self.mono_font,
                    anchor="e",
                    padx=12,
                    pady=5,
                )
                accel.pack(side="right")
            else:
                accel = None
            row_widgets.append((row, item, label, accel))

        def paint(row: Any, item: PopupItem, label: Any, accel: Any, hover: bool) -> None:
            if not item.enabled:
                return
            bg = COLORS["bg_active"] if hover else COLORS["bg_menu"]
            fg = COLORS["fg_bright"] if hover else COLORS["fg"]
            row.configure(bg=bg)
            label.configure(bg=bg, fg=fg)
            if accel is not None:
                accel.configure(bg=bg)

        def choose(item: PopupItem) -> None:
            if not item.enabled:
                return
            self.close()
            if item.command is not None:
                item.command()

        for row, item, label, accel in row_widgets:
            targets = [row, label] + ([accel] if accel is not None else [])
            for widget in targets:
                widget.bind("<Enter>", lambda _e, r=row, it=item, lb=label, ac=accel: paint(r, it, lb, ac, True))
                widget.bind("<Leave>", lambda _e, r=row, it=item, lb=label, ac=accel: paint(r, it, lb, ac, False))
                widget.bind("<ButtonRelease-1>", lambda _e, it=item: choose(it))
            if item.enabled:
                row.configure(cursor="hand2")
                label.configure(cursor="hand2")

        enabled_rows = [row for row in row_widgets if row[1].enabled]
        current = -1

        def navigate(step: int) -> str:
            nonlocal current
            if enabled_rows:
                if current >= 0:
                    paint(*enabled_rows[current], False)
                current = (current + step) % len(enabled_rows) if current >= 0 else (0 if step > 0 else len(enabled_rows)-1)
                paint(*enabled_rows[current], True)
            return "break"

        window.bind("<Up>", lambda _e: navigate(-1))
        window.bind("<Down>", lambda _e: navigate(1))
        window.bind("<Return>", lambda _e: choose(enabled_rows[current][1]) if current >= 0 else None)
        window.update_idletasks()
        screen_width = window.winfo_screenwidth()
        screen_height = window.winfo_screenheight()
        width = window.winfo_reqwidth()
        height = window.winfo_reqheight()
        if flip_x:
            x = max(4, x - width)
        if x + width > screen_width - 6:
            x = max(4, screen_width - width - 6)
        if y + height > screen_height - 6:
            y = max(4, (anchor_y if anchor_y is not None else y) - height - 2)
        window.geometry(f"+{x}+{y}")
        window.bind("<Escape>", lambda _e: self.close())
        window.bind("<ButtonPress-1>", lambda e: self.close() if e.widget is window else None)
        window.focus_force()
        try:
            window.grab_set()
            self._grabbed = True
        except Exception:  # noqa: BLE001
            self._grabbed = False
        window.bind("<FocusOut>", self._on_focus_out)
        self.window = window

    def _on_focus_out(self, _event: Any = None) -> None:
        if self.window is not None:
            try:
                if self._focus_job is not None:
                    self.root.after_cancel(self._focus_job)
                self._focus_job = self.root.after(20, self._check_focus)
            except Exception:  # noqa: BLE001
                pass

    def _check_focus(self) -> None:
        self._focus_job = None
        if self.window is None:
            return
        try:
            focused = self.root.focus_get()
        except Exception:  # noqa: BLE001
            focused = None
        if focused is not None and not str(focused).startswith(str(self.window)):
            # Menu item clicks keep focus inside the popup; clicks elsewhere close it.
            self.close()


class FindBar:
    """Dark in-editor find/replace overlay."""

    def __init__(
        self,
        master: Any,
        tk: Any,
        ui_font: Any,
        mono_font: Any,
        on_find: Callable[[str, bool, bool], None],
        on_replace_all: Callable[[str, str, bool], None],
        on_close: Callable[[], None],
    ) -> None:
        self.master = master
        self.tk = tk
        self.ui_font = ui_font
        self.mono_font = mono_font
        self.on_find = on_find
        self.on_replace_all = on_replace_all
        self.on_close = on_close
        self.frame = tk.Frame(master, bg=COLORS["bg_menu"], highlightbackground=COLORS["border_light"], highlightthickness=1, bd=0)
        self.find_var = tk.StringVar()
        self.replace_var = tk.StringVar()
        self.case_var = tk.BooleanVar(value=False)
        self.find_entry = tk.Entry(
            self.frame,
            textvariable=self.find_var,
            width=28,
            bg=COLORS["bg_input"],
            fg=COLORS["fg_bright"],
            insertbackground=COLORS["fg_bright"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border_light"],
            highlightcolor=COLORS["accent"],
            font=self.mono_font,
        )
        self.find_entry.grid(row=0, column=0, padx=(8, 4), pady=(7, 3), sticky="ew")
        self.case_label = tk.Label(self.frame, text="Aa", bg=COLORS["bg_menu"], fg=COLORS["fg_muted"], font=self.ui_font, padx=5, pady=3, cursor="hand2")
        self.case_label.grid(row=0, column=1, padx=2, pady=(7, 3))
        self.case_label.bind("<Button-1>", self._toggle_case)
        self.prev_button = FlatButton(self.frame, tk, "↑", lambda: self._find(False), bg=COLORS["bg_menu"], fg=COLORS["fg"], hover_bg=COLORS["bg_hover"], hover_fg=COLORS["fg_bright"], font=self.ui_font, padx=7, pady=3, tooltip="Previous match (Shift+Enter)")
        self.prev_button.grid(row=0, column=2, padx=1, pady=(7, 3))
        self.next_button = FlatButton(self.frame, tk, "↓", lambda: self._find(True), bg=COLORS["bg_menu"], fg=COLORS["fg"], hover_bg=COLORS["bg_hover"], hover_fg=COLORS["fg_bright"], font=self.ui_font, padx=7, pady=3, tooltip="Next match (Enter)")
        self.next_button.grid(row=0, column=3, padx=1, pady=(7, 3))
        close_button = FlatButton(self.frame, tk, "✕", self.on_close, bg=COLORS["bg_menu"], fg=COLORS["fg_muted"], hover_bg=COLORS["bg_hover"], hover_fg=COLORS["fg_bright"], font=self.ui_font, padx=8, pady=3, tooltip="Close (Escape)")
        close_button.grid(row=0, column=4, padx=(1, 6), pady=(7, 3))
        self.replace_entry = tk.Entry(
            self.frame,
            textvariable=self.replace_var,
            width=28,
            bg=COLORS["bg_input"],
            fg=COLORS["fg_bright"],
            insertbackground=COLORS["fg_bright"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=COLORS["border_light"],
            highlightcolor=COLORS["accent"],
            font=self.mono_font,
        )
        self.replace_entry.grid(row=1, column=0, padx=(8, 4), pady=(3, 4), sticky="ew")
        self.replace_entry.bind("<Return>", lambda _e: self._replace_all())
        replace_button = FlatButton(self.frame, tk, "Replace All", self._replace_all, bg=COLORS["bg_input"], fg=COLORS["fg"], hover_bg=COLORS["accent"], hover_fg=COLORS["fg_bright"], font=self.ui_font, padx=8, pady=3, tooltip="Replace every match in the active file")
        replace_button.grid(row=1, column=1, columnspan=4, padx=(2, 6), pady=(3, 4), sticky="ew")
        self.frame.columnconfigure(0, weight=1)
        self.replace_entry.bind("<Escape>", lambda _e: self.on_close())
        self.find_entry.bind("<Escape>", lambda _e: self.on_close())
        self.find_entry.bind("<Return>", lambda _e: self._find(True))
        self.find_entry.bind("<Shift-Return>", lambda _e: self._find(False))
        self.find_entry.bind("<KeyRelease>", self._on_key, add="+")
        self._visible = False
        self._last_query = ""

    def _toggle_case(self, _event: Any = None) -> None:
        self.case_var.set(not self.case_var.get())
        self.case_label.configure(fg=COLORS["accent_bright"] if self.case_var.get() else COLORS["fg_muted"])

    def _on_key(self, event: Any = None) -> None:
        if event is not None and getattr(event, "keysym", "") in ("Return", "Escape", "Shift_L", "Shift_R", "Up", "Down"):
            return
        if self.find_var.get() != self._last_query:
            self._last_query = self.find_var.get()
            self._find(True)

    def _find(self, forward: bool) -> None:
        query = self.find_var.get()
        if query:
            self.on_find(query, forward, bool(self.case_var.get()))

    def _replace_all(self) -> None:
        query = self.find_var.get()
        if query:
            self.on_replace_all(query, self.replace_var.get(), bool(self.case_var.get()))

    def show(self, initial: str = "", focus_replace: bool = False) -> None:
        if initial:
            self.find_var.set(initial)
            self._last_query = initial
        self.frame.place(relx=1.0, x=-18, y=10, anchor="ne")
        self.frame.lift()
        self._visible = True
        if focus_replace:
            self.replace_entry.focus_set()
        else:
            self.find_entry.focus_set()
            self.find_entry.selection_range(0, "end")

    def hide(self) -> None:
        self.frame.place_forget()
        self._visible = False

    @property
    def visible(self) -> bool:
        return self._visible


def _subsequence(term: str, text: str) -> bool:
    letters = iter(text)
    return all(letter in letters for letter in term)


class QuickOpenPalette:
    """Ctrl+P style quick open field for project files."""

    def __init__(
        self,
        root: Any,
        tk: Any,
        ui_font: Any,
        mono_font: Any,
        items_provider: Callable[[str], list[tuple[str, str]]],
        on_choose: Callable[[str], None],
    ) -> None:
        self.root = root
        self.tk = tk
        self.ui_font = ui_font
        self.mono_font = mono_font
        self.items_provider = items_provider
        self.on_choose = on_choose
        self.window: Any = None
        self.entry: Any = None
        self.listbox: Any = None
        self._mode: Optional[str] = None
        self._items: list[tuple[str, str]] = []
        self._filtered: list[tuple[str, str]] = []
        self._focus_job: Optional[str] = None

    @property
    def is_open(self) -> bool:
        return self.window is not None

    def show(self, prefix: str = "") -> None:
        if self.window is not None:
            self.close()
        tk = self.tk
        window = tk.Toplevel(self.root)
        window.overrideredirect(True)
        window.configure(bg=COLORS["border_light"])
        outer = tk.Frame(window, bg=COLORS["bg_menu"], padx=0, pady=0)
        outer.pack(fill="both", expand=True, padx=1, pady=1)
        entry = tk.Entry(
            outer,
            bg=COLORS["bg_input"],
            fg=COLORS["fg_bright"],
            insertbackground=COLORS["fg_bright"],
            relief="flat",
            font=self.ui_font,
            highlightthickness=0,
        )
        entry.configure(highlightthickness=1, highlightbackground=COLORS["accent_bright"],
                        highlightcolor=COLORS["accent_bright"])
        entry.pack(fill="x", ipady=6, padx=7, pady=7)
        entry.insert(0, prefix)
        self.hint = tk.Label(outer, font=self.ui_font, anchor="w", bg=COLORS["bg_menu"], fg=COLORS["fg_muted"])
        self.hint.pack(side="bottom", fill="x", padx=10, pady=(2, 7))
        listbox = tk.Listbox(
            outer,
            bg=COLORS["bg_menu"],
            fg=COLORS["fg"],
            selectbackground=COLORS["bg_selected"],
            selectforeground=COLORS["fg_bright"],
            activestyle="none",
            highlightthickness=0,
            bd=0,
            font=self.ui_font,
            exportselection=False,
            height=12,
        )
        listbox.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.entry = entry
        self.listbox = listbox
        self._mode = None
        self._filtered = []
        entry.bind("<KeyRelease>", self._on_key)
        entry.bind("<Down>", lambda _e: self._move(1))
        entry.bind("<Up>", lambda _e: self._move(-1))
        entry.bind("<Return>", lambda _e: self._choose())
        entry.bind("<Escape>", lambda _e: self.close())
        listbox.bind("<ButtonRelease-1>", lambda _e: self._choose())
        listbox.bind("<Return>", lambda _e: self._choose())
        window.bind("<Escape>", lambda _e: self.close())
        window.bind("<FocusOut>", self._on_focus_out)
        self._filter(prefix)
        window.update_idletasks()
        width = min(640, max(420, self.root.winfo_width()-60))
        height = min(340, listbox.winfo_reqheight() + 82)
        root_x = self.root.winfo_rootx()
        root_y = self.root.winfo_rooty()
        root_w = max(self.root.winfo_width(), width)
        x = root_x + (root_w - width) // 2
        y = root_y + 40
        window.attributes("-topmost", True)
        window.geometry(f"{width}x{height}+{x}+{y}")
        window.lift()
        window.update_idletasks()
        entry.focus_force()
        window.geometry(f"{width}x{height}+{x}+{y}")
        self.window = window

    def close(self) -> None:
        if self._focus_job is not None:
            try:
                self.root.after_cancel(self._focus_job)
            except Exception:  # noqa: BLE001
                pass
            self._focus_job = None
        if self.window is not None:
            try:
                _dismiss_popup(self.window)
            except Exception:  # noqa: BLE001
                pass
            self.window = None
            self.entry = None
            self.listbox = None

    def _on_focus_out(self, _event: Any = None) -> None:
        if self.window is not None:
            try:
                if self._focus_job is not None:
                    self.root.after_cancel(self._focus_job)
                self._focus_job = self.root.after(25, self._check_focus)
            except Exception:  # noqa: BLE001
                pass

    def _check_focus(self) -> None:
        self._focus_job = None
        if self.window is None:
            return
        try:
            focused = self.root.focus_get()
        except Exception:  # noqa: BLE001
            focused = None
        if focused is None or not str(focused).startswith(str(self.window)):
            self.close()

    def _on_key(self, event: Any) -> None:
        if event.keysym in ("Down", "Up", "Return", "Escape"):
            return
        self._filter(self.entry.get() if self.entry is not None else "")

    def _filter(self, query: str) -> None:
        mode = query[:1] if query[:1] in (">", "@") else ""
        if mode != self._mode:
            self._items = self.items_provider(mode)
            self._mode = mode
        terms = query[len(mode):].casefold().split()
        scored: list[tuple[int, str, str]] = []
        for display, value in self._items:
            folded = display.casefold()
            if not all(term in folded or _subsequence(term, folded) for term in terms):
                continue
            base = display.rsplit("/", 1)[-1].casefold()
            score = 0
            for term in terms:
                if base.startswith(term):
                    score += 8
                elif term in base:
                    score += 4
                if term in folded:
                    score += 1
            scored.append((score, display, value))
        scored.sort(key=lambda item: (-item[0], item[1].casefold()))
        self._filtered = [(display, value) for _score, display, value in scored[:200]]
        if self.listbox is not None:
            self.listbox.delete(0, "end")
            for display, _value in self._filtered:
                self.listbox.insert("end", display)
            hint = "Files    /    > Commands    /    @ Symbols" if self._filtered else "No matching results"
            self.hint.configure(text=hint)
            if self._filtered:
                self.listbox.selection_set(0)
                self.listbox.activate(0)

    def _move(self, delta: int) -> str:
        if self.listbox is None or not self._filtered:
            return "break"
        current = self.listbox.curselection()
        index = current[0] if current else 0
        index = max(0, min(len(self._filtered) - 1, index + delta))
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(index)
        self.listbox.activate(index)
        self.listbox.see(index)
        return "break"

    def _choose(self) -> str:
        if self.listbox is not None and self._filtered:
            selection = self.listbox.curselection()
            index = selection[0] if selection else 0
            if 0 <= index < len(self._filtered):
                value = self._filtered[index][1]
                self.close()
                self.on_choose(value)
        return "break"


def _center_dialog(window: Any, root: Any, tk: Any) -> None:
    window.update_idletasks()
    width = max(window.winfo_reqwidth(), 320)
    height = window.winfo_reqheight()
    try:
        root_x, root_y = root.winfo_rootx(), root.winfo_rooty()
        root_w, root_h = root.winfo_width(), root.winfo_height()
        if root_w <= 1 or root_h <= 1:
            raise ValueError
        x = root_x + max(0, (root_w - width) // 2)
        y = root_y + max(0, (root_h - height) // 3)
    except Exception:  # noqa: BLE001
        x = max(0, (window.winfo_screenwidth() - width) // 2)
        y = max(0, (window.winfo_screenheight() - height) // 3)
    window.geometry(f"+{x}+{y}")


def show_dialog(
    root: Any,
    tk: Any,
    title: str,
    message: str,
    *,
    buttons: list[tuple[str, str, bool]],
    font: Any = None,
    mono_font: Any = None,
    image: Any = None,
    default_key: Optional[str] = None,
    cancel_key: Optional[str] = None,
    width: int = 460,
) -> Optional[str]:
    """Show a modal dark dialog and return the key of the pressed button."""
    dialog = tk.Toplevel(root)
    dialog.title(title)
    dialog.configure(bg=COLORS["bg_dialog"])
    dialog.transient(root)
    dialog.resizable(False, False)
    result: dict[str, Optional[str]] = {"key": cancel_key}
    outer = tk.Frame(dialog, bg=COLORS["bg_dialog"], padx=18, pady=16)
    outer.pack(fill="both", expand=True)
    content = tk.Frame(outer, bg=COLORS["bg_dialog"])
    content.pack(fill="both", expand=True)
    if image is not None:
        tk.Label(content, image=image, bg=COLORS["bg_dialog"]).pack(side="left", anchor="n", padx=(0, 14))
    text_frame = tk.Frame(content, bg=COLORS["bg_dialog"])
    text_frame.pack(side="left", fill="both", expand=True)
    tk.Label(
        text_frame,
        text=title,
        bg=COLORS["bg_dialog"],
        fg=COLORS["fg_bright"],
        font=font,
        anchor="w",
        justify="left",
    ).pack(fill="x")
    tk.Label(
        text_frame,
        text=message,
        bg=COLORS["bg_dialog"],
        fg=COLORS["fg"],
        font=font,
        anchor="w",
        justify="left",
        wraplength=width,
    ).pack(fill="x", pady=(8, 14))

    def choose(key: str) -> None:
        result["key"] = key
        dialog.destroy()

    button_row = tk.Frame(outer, bg=COLORS["bg_dialog"])
    button_row.pack(fill="x", pady=(10, 0))
    button_widgets: list[tuple[str, FlatButton]] = []
    for label, key, primary in buttons:
        button = FlatButton(
            button_row,
            tk,
            label,
            lambda k=key: choose(k),
            bg=COLORS["accent"] if primary else COLORS["bg_input"],
            fg=COLORS["fg_bright"],
            hover_bg=COLORS["accent_hover"] if primary else COLORS["bg_hover"],
            hover_fg=COLORS["fg_bright"],
            font=font,
            padx=16,
            pady=6,
        )
        button.pack(side="right", padx=(6, 0))
        button_widgets.append((key, button))
    dialog.bind("<Escape>", lambda _e: choose(cancel_key or (buttons[-1][1] if buttons else "cancel")))
    if default_key is not None:
        dialog.bind("<Return>", lambda _e: choose(default_key))
    _center_dialog(dialog, root, tk)
    try:
        dialog.grab_set()
    except Exception:  # noqa: BLE001
        pass
    dialog.focus_force()
    root.wait_window(dialog)
    return result["key"]


def ask_text_dialog(
    root: Any,
    tk: Any,
    title: str,
    prompt: str,
    *,
    initial: str = "",
    font: Any = None,
    mono_font: Any = None,
    validator: Optional[Callable[[str], Optional[str]]] = None,
    ok_label: str = "OK",
) -> Optional[str]:
    """Modal dark text prompt. Returns None on cancel."""
    dialog = tk.Toplevel(root)
    dialog.title(title)
    dialog.configure(bg=COLORS["bg_dialog"])
    dialog.transient(root)
    dialog.resizable(False, False)
    result: dict[str, Optional[str]] = {"value": None}
    outer = tk.Frame(dialog, bg=COLORS["bg_dialog"], padx=18, pady=16)
    outer.pack(fill="both", expand=True)
    tk.Label(outer, text=prompt, bg=COLORS["bg_dialog"], fg=COLORS["fg"], font=font, anchor="w", justify="left").pack(fill="x")
    variable = tk.StringVar(value=initial)
    entry = tk.Entry(
        outer,
        textvariable=variable,
        bg=COLORS["bg_input"],
        fg=COLORS["fg_bright"],
        insertbackground=COLORS["fg_bright"],
        relief="flat",
        highlightthickness=1,
        highlightbackground=COLORS["border_light"],
        highlightcolor=COLORS["accent"],
        font=mono_font or font,
        width=36,
    )
    entry.pack(fill="x", pady=(10, 4), ipady=4)
    error_var = tk.StringVar(value="")
    tk.Label(outer, textvariable=error_var, bg=COLORS["bg_dialog"], fg=COLORS["red"], font=font, anchor="w").pack(fill="x")

    def accept(_event: Any = None) -> None:
        value = variable.get().strip()
        if validator is not None:
            message = validator(value)
            if message:
                error_var.set(message)
                return
        result["value"] = value
        dialog.destroy()

    button_row = tk.Frame(outer, bg=COLORS["bg_dialog"])
    button_row.pack(fill="x", pady=(10, 0))
    FlatButton(button_row, tk, ok_label, accept, bg=COLORS["accent"], fg=COLORS["fg_bright"], hover_bg=COLORS["accent_hover"], font=font, padx=16, pady=6).pack(side="right")
    FlatButton(button_row, tk, "Cancel", dialog.destroy, bg=COLORS["bg_input"], fg=COLORS["fg_bright"], hover_bg=COLORS["bg_hover"], font=font, padx=14, pady=6).pack(side="right", padx=(0, 6))
    dialog.bind("<Escape>", lambda _e: dialog.destroy())
    dialog.bind("<Return>", accept)
    _center_dialog(dialog, root, tk)
    try:
        dialog.grab_set()
    except Exception:  # noqa: BLE001
        pass
    entry.focus_set()
    entry.selection_range(0, "end")
    root.wait_window(dialog)
    return result["value"]


def line_button(parent: Any, tk: Any, icon: str, action: Callable, tip: str, bg: str, size: int) -> Any:
    """Small, keyboard accessible workbench controls on a 24-unit grid."""
    canvas = tk.Canvas(parent, width=size, height=size, bg=bg, bd=0, highlightthickness=0,
                       takefocus=True, cursor="hand2")
    offset = (size - 24) / 2
    thin = 1.55 if size > 32 else 1.35

    def line(*points: float) -> None:
        canvas.create_line(*(value + offset for value in points), width=thin, fill=COLORS["fg_muted"],
                           capstyle="round", joinstyle="round", tags="line")

    def circle(x: int, y: int, radius: float) -> None:
        from math import cos, sin, pi
        line(*(p for i in range(41) for p in (x + radius*cos(i*pi/20), y + radius*sin(i*pi/20))))

    if icon == "explorer":
        line(7, 6, 15, 6, 20, 11, 20, 22, 7, 22, 7, 6)
        line(15, 6, 15, 11, 20, 11)
        line(4, 18, 3, 18, 3, 2, 14, 2, 14, 3)
    elif icon == "search":
        circle(14, 9, 7)
        line(9, 14, 2, 21)
    elif icon == "run":
        line(3, 3, 3, 21, 10, 17)
        line(3, 3, 14, 10)
        line(13, 14, 20, 14, 20, 19, 18, 21, 15, 21, 13, 19, 13, 14)
        for y in (15, 18):
            line(11, y, 13, y)
            line(20, y, 22, y)
        line(14, 11, 16, 13, 17, 13, 19, 11)
    elif icon == "docs":
        line(12, 6, 9, 4, 2, 4, 2, 19, 9, 19, 12, 21, 15, 19, 22, 19, 22, 4, 15, 4, 12, 6, 12, 21)
        for y in (8, 12):
            line(5, y, 8, y)
            line(16, y, 19, y)
    elif icon == "settings":
        for y, x in ((5, 8), (12, 16), (19, 10)):
            line(3, y, x - 2, y)
            line(x + 2, y, 21, y)
            circle(x, y, 2.2)
    elif icon == "command":
        line(5, 7, 10, 12, 5, 17)
        line(12, 17, 19, 17)
    else:
        line(4, 5, 20, 5, 20, 19, 4, 19, 4, 5)
        if icon == "panel":
            line(4, 14, 20, 14)
        elif icon == "terminal":
            line(7, 9, 10, 12, 7, 15)
            line(12, 15, 16, 15)
        else:
            x = 9 if icon == "sidebar" else 12
            line(x, 5, x, 19)
    for event in ("<Button-1>", "<Return>", "<space>"):
        canvas.bind(event, lambda _e: action())
    for event in ("<Enter>", "<FocusIn>"):
        canvas.bind(event, lambda _e: canvas.configure(bg=COLORS["bg_hover"]))
    for event in ("<Leave>", "<FocusOut>"):
        canvas.bind(event, lambda _e: canvas.configure(bg=bg))
    Tooltip(canvas, tk, tip)
    return canvas


class CodeHelp:
    """Completion or hover overlay. The Text widget retains keyboard focus."""

    def __init__(self, parent: Any, tk: Any, font: Any, mono: Any, accept: Callable) -> None:
        self.parent = parent
        self.items: list[dict] = []
        self.prefix = ""
        self.index = ""
        bg = COLORS["bg_menu"]
        self.frame = tk.Frame(parent, bg=bg, highlightbackground=COLORS["border_light"], highlightthickness=1)
        self.listbox = tk.Listbox(self.frame, bg=bg, fg=COLORS["fg"], font=mono, exportselection=False,
                                  highlightthickness=0, bd=0, activestyle="none", takefocus=False,
                                  selectbackground=COLORS["bg_selected"], selectforeground=COLORS["fg_bright"])
        self.detail = tk.Label(self.frame, font=font, bg=COLORS["bg_input"], fg=COLORS["fg"], anchor="w",
                               justify="left", padx=9, pady=6)
        self.detail.pack(side="bottom", fill="x")
        self.listbox.bind("<ButtonRelease-1>", lambda _e: accept())
        self.listbox.bind("<<ListboxSelect>>", lambda _e: self._describe())

    def hide(self) -> None:
        self.items = []
        self.frame.place_forget()

    def show(self, doc: Any, index: str, message: str, items: Optional[list[dict]] = None, prefix: str = "") -> None:
        text = doc.text
        box = text.bbox(index)
        if not box:
            return
        self.items = items or []
        self.prefix, self.index = prefix, text.index(index)
        x, y, _, height = box
        x += text.winfo_rootx() - self.parent.winfo_rootx()
        y += text.winfo_rooty() - self.parent.winfo_rooty()
        width = min(410, self.parent.winfo_width() - 12)
        self.detail.configure(wraplength=max(80, width - 22))
        self.listbox.pack_forget()
        if items:
            self.listbox.pack(fill="x", padx=3, pady=3)
            self.listbox.delete(0, "end")
            kinds = {3: "ƒ", 6: "x", 9: "M", 14: "K"}
            for item in items:
                self.listbox.insert("end", f" {kinds.get(item['kind'], '·')}   {item['label']}")
            self.listbox.configure(height=min(6, len(items)))
            self.listbox.selection_set(0)
            self.listbox.see(0)
            self._describe()
        else:
            self.detail.configure(text=message[:340])
        self.frame.update_idletasks()
        available = self.parent.winfo_height()
        x = max(4, min(x, self.parent.winfo_width() - width - 5))
        if y + height + self.frame.winfo_reqheight() > available or (not items and y > self.frame.winfo_reqheight()):
            y = max(0, y - self.frame.winfo_reqheight() - 2)
        else:
            y += height + 1
        self.frame.place(x=x, y=y, width=width)
        self.frame.lift()

    def selected(self) -> dict:
        return self.items[(self.listbox.curselection() or (0,))[0]]

    def _describe(self) -> None:
        if self.items:
            current = self.selected()
            text = current["detail"]
            if current.get("documentation") and current["documentation"] != text:
                text += "\n" + current["documentation"][:145]
            self.detail.configure(text=text)

    def move(self, delta: int) -> Optional[str]:
        if not self.items:
            return None
        current = (self.listbox.curselection() or (0,))[0]
        index = (current + delta) % len(self.items)
        self.listbox.selection_clear(0, "end")
        self.listbox.selection_set(index)
        self.listbox.see(index)
        self._describe()
        return "break"
