"""Лёгкая подмена tkinter для тестов без дисплея.

Виджеты запоминают параметры, дочерние элементы и привязанные события, поэтому
код интерфейса (parcelflow/ui.py) выполняется целиком и без реального окна.
Подмена ставится вместо настоящего tkinter, поэтому тесты работают и на CI-серверах
без X-сервера и без установленного python3-tk.
"""
from __future__ import annotations

import sys
import types


class Misc:
    """Общее поведение всех виджетов."""

    def __init__(self, parent=None, **kw):
        self.master = parent
        self.options = dict(kw)
        self.children = []
        self.bindings = {}
        self.layout = {}
        self.columns = {}
        self.rows = {}
        self.width = 1
        self.destroyed = False
        if parent is not None:
            parent.children.append(self)

    def pack(self, **kw):
        self.layout = {"manager": "pack", **kw}

    def grid(self, **kw):
        self.layout = {"manager": "grid", **kw}

    def place(self, **kw):
        self.layout = {"manager": "place", **kw}

    def pack_propagate(self, flag):
        self.propagate = flag

    def columnconfigure(self, index, **kw):
        self.columns[index] = kw

    def rowconfigure(self, index, **kw):
        self.rows[index] = kw

    def bind(self, sequence, func):
        self.bindings[sequence] = func

    def config(self, **kw):
        self.options.update(kw)

    configure = config

    def cget(self, key):
        return self.options[key]

    def winfo_children(self):
        return list(self.children)

    def winfo_width(self):
        return self.width

    def destroy(self):
        for child in list(self.children):
            child.destroy()
        if self.master is not None and self in self.master.children:
            self.master.children.remove(self)
        self.destroyed = True


class Tk(Misc):
    def __init__(self):
        super().__init__(None)
        self.window_title = ""
        self.window_geometry = ""
        self.window_minsize = None
        self.protocols = {}
        self.mainloop_called = False

    def title(self, text):
        self.window_title = text

    def geometry(self, spec):
        self.window_geometry = spec

    def minsize(self, width, height):
        self.window_minsize = (width, height)

    def protocol(self, name, func):
        self.protocols[name] = func

    def mainloop(self):
        self.mainloop_called = True


class Frame(Misc):
    pass


class Label(Misc):
    pass


class Entry(Misc):
    def __init__(self, parent=None, **kw):
        super().__init__(parent, **kw)
        self._text = ""

    def get(self):
        return self._text

    def insert(self, index, text):
        pos = len(self._text) if index == "end" else int(index)
        self._text = self._text[:pos] + text + self._text[pos:]

    def delete(self, first, last=None):
        start = len(self._text) if first == "end" else int(first)
        if last is None:
            end = start + 1
        else:
            end = len(self._text) if last == "end" else int(last)
        self._text = self._text[:start] + self._text[end:]


class Canvas(Misc):
    def __init__(self, parent=None, **kw):
        super().__init__(parent, **kw)
        self.items = []

    def delete(self, tag):
        if tag == "all":
            self.items = []

    def create_rectangle(self, *coords, **kw):
        self.items.append(("rectangle", coords, kw))

    def create_text(self, *coords, **kw):
        self.items.append(("text", coords, kw))


class StringVar:
    def __init__(self, master=None, value=""):
        self._value = value
        self._callbacks = []

    def get(self):
        return self._value

    def set(self, value):
        self._value = value
        for callback in list(self._callbacks):
            callback("name", "", "write")

    def trace_add(self, mode, callback):
        self._callbacks.append(callback)
        return str(len(self._callbacks))


class Combobox(Misc):
    pass


# --- tkinter.messagebox ----------------------------------------------------
messagebox = types.ModuleType("tkinter.messagebox")
messagebox.errors = []
messagebox.infos = []


def _showerror(title, message):
    messagebox.errors.append((title, message))


def _showinfo(title, message):
    messagebox.infos.append((title, message))


def _reset():
    messagebox.errors.clear()
    messagebox.infos.clear()


messagebox.showerror = _showerror
messagebox.showinfo = _showinfo
messagebox.reset = _reset

# --- tkinter.ttk -------------------------------------------------------------
ttk = types.ModuleType("tkinter.ttk")
ttk.Combobox = Combobox


def install() -> None:
    """Подставляет подмену вместо tkinter в sys.modules (идемпотентно)."""
    current = sys.modules.get("tkinter")
    if current is not None and getattr(current, "IS_FAKE", False):
        return
    module = types.ModuleType("tkinter")
    module.IS_FAKE = True
    module.Tk = Tk
    module.Frame = Frame
    module.Label = Label
    module.Entry = Entry
    module.Canvas = Canvas
    module.StringVar = StringVar
    module.messagebox = messagebox
    module.ttk = ttk
    sys.modules["tkinter"] = module
    sys.modules["tkinter.messagebox"] = messagebox
    sys.modules["tkinter.ttk"] = ttk
