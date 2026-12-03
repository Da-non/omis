"""Общие помощники для тестов интерфейса."""
from __future__ import annotations

from parcelflow.repositories import Database, ParcelRepository, UserRepository
from parcelflow.services import NotificationService, ParcelService, TrackingService, UserService
from parcelflow.ui import LogisticsUI
from tests import fake_tk


def walk(widget):
    """Все потомки виджета (в глубину)."""
    for child in widget.children:
        yield child
        yield from walk(child)


def texts(widget):
    return [w.options["text"] for w in walk(widget) if "text" in w.options]


def find(widget, text):
    """Первый виджет с заданным текстом."""
    for w in walk(widget):
        if w.options.get("text") == text:
            return w
    raise AssertionError(f"Виджет с текстом {text!r} не найден")


def find_all(widget, text):
    return [w for w in walk(widget) if w.options.get("text") == text]


def click(widget):
    widget.bindings["<Button-1>"](None)


class Env:
    """Сервисы на базе SQLite в памяти + интерфейс на поддельном tkinter."""

    def __init__(self):
        fake_tk.messagebox.reset()
        self.db = Database(":memory:")
        self.parcelRepository = ParcelRepository(self.db)
        self.userRepository = UserRepository(self.db)
        self.notificationService = NotificationService()
        self.parcelService = ParcelService(self.parcelRepository)
        self.trackingService = TrackingService(self.parcelRepository, self.notificationService)
        self.userService = UserService(self.userRepository)
        self.root = fake_tk.Tk()
        self.ui = LogisticsUI(self.root, self.parcelService, self.trackingService, self.userService)

    def login(self, login, password="secret"):
        self.ui.loginEntry.setValue(login)
        self.ui.passwordEntry.setValue(password)
        self.ui.enterSystem()
        return self.ui

    def close(self):
        self.db.connection.close()
