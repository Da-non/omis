"""<<UI>> LogisticsUI — пользовательский интерфейс (макеты ЛР5, переходы — диаграмма состояний).

Вход в систему -> выбор интерфейса по роли -> экраны роли -> logout() -> Вход в систему."""
from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk
from typing import Optional

from .entities import (ROLE_ADMIN, ROLE_CLIENT, ROLE_COURIER, ROLE_OPERATOR, STATUS_FLOW,
                       Parcel, ParcelStatus, User)
from .services import ParcelService, TrackingService, UserService

BG, NAVY, BLUE, WHITE = "#eaf0fb", "#172a52", "#3b7bf5", "#ffffff"
MUTED, BORDER, HEAD = "#6b7a99", "#d5deef", "#edf2fb"
GREEN, ORANGE, RED = "#1f8a3b", "#c2570c", "#c62828"
FONT, FONT_B, FONT_S = ("Arial", 10), ("Arial", 10, "bold"), ("Arial", 9)

# Цвета меток: текст -> (фон, цвет текста)
CHIPS = {
    "В пути": ("#fdf0c8", "#b45309"), "Доставлена": ("#d6f5dd", GREEN),
    "Задержана": ("#fbd9d9", RED), "Зарегистрирована": ("#d7e5fd", "#2a5db0"),
    "Активен": ("#d6f5dd", GREEN), "На маршруте": ("#fdf0c8", "#b45309"),
    "Свободен": ("#d6f5dd", GREEN),
    ROLE_ADMIN: ("#fbd9d9", RED), ROLE_OPERATOR: ("#d7e5fd", "#2a5db0"),
    ROLE_COURIER: ("#fdf0c8", "#b45309"), ROLE_CLIENT: ("#d6f5dd", GREEN),
}

# Меню по ролям: (основные пункты, нижние пункты); имена методов = переходы диаграммы состояний
NAV = {
    ROLE_ADMIN: ([("Главная", "openMain"), ("Посылки", "openParcels"), ("Отчёты", "openReports")],
                 [("Настройки", "openSettings"), ("Выйти", "logout")]),
    ROLE_OPERATOR: ([("Главная", "openMain"), ("Посылки", "openParcels"),
                     ("Отслеживание", "openTracking"), ("Курьеры", "openCouriers"),
                     ("Отчёты", "openReports")], [("Выйти", "logout")]),
    ROLE_COURIER: ([("Мои посылки", "openMyParcels"), ("История доставок", "openDeliveryHistory")],
                   [("Выйти", "logout")]),
    ROLE_CLIENT: ([("Мои посылки", "openMyParcels"), ("Отслеживание", "openTracking"),
                   ("Уведомления", "openNotifications")], [("Выйти", "logout")]),
}
# Начальное состояние внутри каждой роли
INITIAL = {ROLE_ADMIN: "openSettings", ROLE_OPERATOR: "openMain",
           ROLE_COURIER: "openMyParcels", ROLE_CLIENT: "openMyParcels"}


class FlatButton(tk.Label):
    """Кнопка-метка (одинаково выглядит на всех ОС)."""

    def __init__(self, parent, text, command, bg=BLUE, fg=WHITE, padx=14, pady=7):
        super().__init__(parent, text=text, bg=bg, fg=fg, cursor="hand2", padx=padx, pady=pady,
                         font=FONT_B)
        self.bind("<Button-1>", lambda e: command())


class PlaceholderEntry(tk.Entry):
    """Поле ввода с подсказкой (как в макетах)."""

    def __init__(self, parent, placeholder="", secret=False, width=20):
        super().__init__(parent, font=FONT, relief="flat", bg=WHITE, width=width,
                         highlightthickness=1, highlightbackground=BORDER, highlightcolor=BLUE)
        self.placeholder = placeholder
        self.secret = secret
        self.showing = False
        self.bind("<FocusIn>", self._focusIn)
        self.bind("<FocusOut>", self._focusOut)
        self._focusOut(None)

    def _focusIn(self, event):
        if self.showing:
            self.delete(0, "end")
            self.config(fg=NAVY, show="*" if self.secret else "")
            self.showing = False

    def _focusOut(self, event):
        if not self.showing and not self.get():
            self.config(fg=MUTED, show="")
            self.insert(0, self.placeholder)
            self.showing = True

    def value(self) -> str:
        return "" if self.showing else self.get().strip()

    def setValue(self, text: str) -> None:
        self._focusIn(None)
        self.delete(0, "end")
        self.insert(0, text)
        self.config(fg=NAVY)
        self.showing = False


def parseDate(text: str):
    return datetime.strptime(text.strip(), "%d.%m.%Y").date()


class LogisticsUI:
    """Пользовательский интерфейс. Методы диаграммы классов: registerParcel, trackParcel,
    changeParcelStatus, showParcelInfo, showError. Остальные методы — переходы диаграммы состояний."""

    def __init__(self, root: tk.Tk, parcelService: ParcelService,
                 trackingService: TrackingService, userService: UserService):
        self.root = root
        self.parcelService = parcelService
        self.trackingService = trackingService
        self.userService = userService
        self.currentUser: Optional[User] = None
        self.role = ""
        self.navButtons = {}
        # Строки таблиц из макетов ЛР5: номер, получатель, маршрут, статус
        self.parcelRows = [
            ["BY123456789", "Иванов И.А.", "Минск-Брест", "В пути"],
            ["BY987654321", "Петров А.В.", "Витебск-Брест", "Доставлена"],
            ["BY123987654", "Пупкин А.А.", "Минск-Брест", "Доставлена"],
            ["BY321987654", "Алексеев М.С.", "Брест-Минск", "Задержана"],
            ["BY421985673", "Сергеев С.С.", "Брест-Минск", "Зарегистрирована"],
        ]
        # Экран курьера: номер, получатель, адрес, статус
        self.courierRows = [
            ["BY123456789", "Иванов И.А.", "г. Брест, ул. Московская, 12", "В пути"],
            ["BY555120930", "Козлов Д.Н.", "г. Брест, ул. Мясникова, 5", "В пути"],
            ["BY321987654", "Алексеев М.С.", "г. Минск, пр. Независимости, 40", "Задержана"],
            ["BY421985673", "Сергеев С.С.", "г. Минск, ул. Притыцкого, 8", "Зарегистрирована"],
        ]
        self.deliveredRows = []
        # Экран клиента: номер, маршрут, ожидаемая доставка, статус
        self.clientRows = [
            ["BY123456789", "Минск-Брест", "23.05.2026", "В пути"],
            ["BY555120930", "Гомель-Минск", "25.05.2026", "В пути"],
            ["BY987654321", "Витебск-Брест", "20.05.2026", "Доставлена"],
            ["BY123987654", "Минск-Брест", "19.05.2026", "Доставлена"],
        ]
        # Уведомления клиента: текст, время, прочитано
        self.notifications = [
            ["Посылка BY123456789 отправлена", "20 мин назад", False],
            ["Посылка BY987654321 доставлена в пункт назначения", "2 ч назад", False],
            ["Посылка BY123987654 вручена получателю", "вчера, 16:20", True],
            ["Посылка BY421985673 зарегистрирована", "вчера, 09:14", True],
        ]
        root.title("ParcelFlow")
        root.geometry("1180x720")
        root.minsize(1000, 640)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.exitApplication)
        self.showLogin()

    # ------------------------------------------------------------------ помощники
    @staticmethod
    def _clear(widget) -> None:
        for w in widget.winfo_children():
            w.destroy()

    def showError(self, message: str) -> None:
        messagebox.showerror("Ошибка", message)

    def _card(self, parent, title=None, subtitle=None, expand=False):
        """Белая карточка. Возвращает (карточка, строка заголовка)."""
        outer = tk.Frame(parent, bg=WHITE, highlightthickness=1, highlightbackground=BORDER)
        outer.pack(fill="both" if expand else "x", expand=expand, pady=(0, 14))
        card = tk.Frame(outer, bg=WHITE, padx=16, pady=12)
        card.pack(fill="both", expand=True)
        head = tk.Frame(card, bg=WHITE)
        head.pack(fill="x", pady=(0, 8))
        if title:
            box = tk.Frame(head, bg=WHITE)
            box.pack(side="left")
            tk.Label(box, text=title, bg=WHITE, fg=NAVY, font=("Arial", 13, "bold")).pack(anchor="w")
            if subtitle:
                tk.Label(box, text=subtitle, bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
        return card, head

    def _stats(self, parent, items) -> None:
        """Ряд карточек-показателей: (подпись, значение, цвет)."""
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", pady=(0, 14))
        for i, (caption, value, color) in enumerate(items):
            row.columnconfigure(i, weight=1, uniform="stat")
            box = tk.Frame(row, bg=WHITE, highlightthickness=1, highlightbackground=BORDER,
                           padx=14, pady=10)
            box.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 7, 0))
            tk.Label(box, text=caption, bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
            tk.Label(box, text=value, bg=WHITE, fg=color, font=("Arial", 20, "bold")).pack(anchor="w")

    @staticmethod
    def _cell(parent, spec):
        """spec: строка | ('b', текст) | ('chip', текст) | ('link', текст, команда) | ('btn', текст, команда)."""
        f = tk.Frame(parent, bg=WHITE)
        if isinstance(spec, str):
            spec = ("t", spec)
        kind, text = spec[0], spec[1]
        if kind == "chip":
            bg, fg = CHIPS.get(text, (HEAD, NAVY))
            tk.Label(f, text=text, bg=bg, fg=fg, font=FONT_S, padx=8, pady=2).pack(anchor="w", padx=10, pady=6)
        elif kind == "link":
            lab = tk.Label(f, text=text, bg=WHITE, fg=BLUE, font=FONT_S, cursor="hand2")
            lab.pack(anchor="w", padx=10, pady=8)
            lab.bind("<Button-1>", lambda e, c=spec[2]: c())
        elif kind == "btn":
            FlatButton(f, text, spec[2], padx=10, pady=4).pack(anchor="w", padx=10, pady=4)
        else:
            tk.Label(f, text=text, bg=WHITE, fg=BLUE if kind == "num" else NAVY,
                     font=FONT_B if kind in ("b", "num") else FONT).pack(anchor="w", padx=10, pady=8)
        return f

    def _table(self, parent, headers, rows) -> None:
        t = tk.Frame(parent, bg=WHITE)
        t.pack(fill="x")
        for c, h in enumerate(headers):
            t.columnconfigure(c, weight=1)
            tk.Label(t, text=h, bg=HEAD, fg=MUTED, font=FONT_B, anchor="w",
                     padx=10, pady=7).grid(row=0, column=c, sticky="ew")
        r = 1
        for row in rows:
            for c, spec in enumerate(row):
                self._cell(t, spec).grid(row=r, column=c, sticky="nsew")
            tk.Frame(t, bg=BORDER, height=1).grid(row=r + 1, column=0, columnspan=len(headers), sticky="ew")
            r += 2

    # ------------------------------------------------------------------ вход в систему
    def showLogin(self) -> None:
        self.currentUser = None
        self._clear(self.root)
        self.root.columnconfigure(0, weight=1, uniform="half")
        self.root.columnconfigure(1, weight=1, uniform="half")
        self.root.rowconfigure(0, weight=1)
        left = tk.Frame(self.root, bg=NAVY)
        left.grid(row=0, column=0, sticky="nsew")
        right = tk.Frame(self.root, bg=BG)
        right.grid(row=0, column=1, sticky="nsew")

        brand = tk.Frame(left, bg=NAVY)
        brand.place(relx=0.15, rely=0.5, anchor="w")
        tk.Label(brand, text="ParcelFlow", bg=NAVY, fg=WHITE, font=("Arial", 26, "bold")).pack(anchor="w")
        tk.Label(brand, text="Система автоматизации учёта и\nотслеживания посылок в логистической\nкомпании",
                 bg=NAVY, fg="#b8c4e0", font=FONT, justify="left").pack(anchor="w", pady=(10, 0))

        card = tk.Frame(right, bg=WHITE, highlightthickness=1, highlightbackground=BORDER, padx=26, pady=22)
        card.place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(card, text="Вход в систему", bg=WHITE, fg=NAVY, font=("Arial", 17, "bold")).pack(anchor="w")
        tk.Label(card, text="Введите данные учётной записи. Доступные функции\nзависят от вашей роли.",
                 bg=WHITE, fg=MUTED, font=FONT_S, justify="left").pack(anchor="w", pady=(2, 12))
        tk.Label(card, text="Логин", bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
        self.loginEntry = PlaceholderEntry(card, "Введите логин", width=34)
        self.loginEntry.pack(fill="x", ipady=5, pady=(2, 10))
        tk.Label(card, text="Пароль", bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
        self.passwordEntry = PlaceholderEntry(card, "Введите пароль", secret=True, width=34)
        self.passwordEntry.pack(fill="x", ipady=5, pady=(2, 8))
        tk.Label(card, text="Забыли пароль?", bg=WHITE, fg=BLUE, font=FONT_S,
                 cursor="hand2").pack(anchor="w", pady=(0, 12))
        FlatButton(card, "Войти", self.enterSystem, pady=9).pack(fill="x")
        tk.Label(card, text="Нет доступа? Обратитесь к администратору системы", bg=WHITE, fg=MUTED,
                 font=FONT_S).pack(pady=(14, 0))

    def enterSystem(self) -> None:
        """Переход «Вход в систему» -> псевдосостояние выбора по роли."""
        login, password = self.loginEntry.value(), self.passwordEntry.value()
        user = self.userService.authenticate(login, password) if login and password else None
        if user is None:
            self.showError("Неверные данные: проверьте логин и пароль.")
            return
        self.currentUser = user
        self.role = {"Administrator": ROLE_ADMIN, "Operator": ROLE_OPERATOR,
                     "Courier": ROLE_COURIER, "Client": ROLE_CLIENT}[type(user).__name__]
        self._buildShell()
        getattr(self, INITIAL[self.role])()

    def logout(self) -> None:
        self.showLogin()

    def exitApplication(self) -> None:
        self.root.destroy()

    # ------------------------------------------------------------------ каркас (меню + шапка)
    def _buildShell(self) -> None:
        self._clear(self.root)
        self.root.columnconfigure(0, weight=0, uniform="")
        self.root.columnconfigure(1, weight=1, uniform="")
        side = tk.Frame(self.root, bg=NAVY, width=190)
        side.grid(row=0, column=0, sticky="ns")
        side.pack_propagate(False)
        main = tk.Frame(self.root, bg=BG)
        main.grid(row=0, column=1, sticky="nsew")

        tk.Label(side, text="ParcelFlow", bg=NAVY, fg=WHITE, font=("Arial", 15, "bold"),
                 pady=22).pack(fill="x")
        self.navButtons = {}
        top, bottom = NAV[self.role]
        for text, method in top:
            self._navItem(side, text, method, "top")
        for text, method in reversed(bottom):
            self._navItem(side, text, method, "bottom")

        header = tk.Frame(main, bg=WHITE, padx=20, pady=14)
        header.pack(fill="x")
        self.titleLabel = tk.Label(header, text="", bg=WHITE, fg=NAVY, font=("Arial", 15, "bold"))
        self.titleLabel.pack(side="left")
        tk.Label(header, text=self.role, bg=WHITE, fg=NAVY, font=FONT_B).pack(side="right")
        tk.Label(header, text="  ", bg=BORDER).pack(side="right", padx=(0, 8))
        self.body = tk.Frame(main, bg=BG, padx=20, pady=16)
        self.body.pack(fill="both", expand=True)

    def _navItem(self, side, text, method, where) -> None:
        lab = tk.Label(side, text=text, bg=NAVY, fg=WHITE, font=FONT_B, anchor="w",
                       padx=16, pady=8, cursor="hand2")
        lab.pack(side="top" if where == "top" else "bottom", fill="x", padx=8, pady=2)
        lab.bind("<Button-1>", lambda e, m=method: getattr(self, m)())
        self.navButtons[method] = lab

    def _open(self, title, builder, highlight, *args) -> None:
        for method, lab in self.navButtons.items():
            lab.config(bg=BLUE if method == highlight else NAVY)
        self.titleLabel.config(text=title)
        self._clear(self.body)
        builder(self.body, *args)

    # ------------------------------------------------------------------ переходы между экранами
    def openMain(self) -> None:
        self._open("Главная", self._buildMain, "openMain")

    def openParcels(self) -> None:
        self._open("Посылки", self._buildParcels, "openParcels")

    def openNewParcel(self) -> None:
        self._open("Новая посылка", self._buildNewParcel, "openParcels")

    def openTracking(self, parcelNumber: str = "") -> None:
        self._open("Отслеживание", self._buildTracking, "openTracking", parcelNumber)

    def openCouriers(self) -> None:
        self._open("Курьеры", self._buildCouriers, "openCouriers")

    def openReports(self) -> None:
        self._open("Отчёты", self._buildReports, "openReports")

    def openSettings(self) -> None:
        self._open("Настройки", self._buildSettings, "openSettings")

    def openMyParcels(self) -> None:
        builder = self._buildCourierParcels if self.role == ROLE_COURIER else self._buildClientParcels
        self._open("Мои посылки", builder, "openMyParcels")

    def openDeliveryHistory(self) -> None:
        self._open("История доставок", self._buildDeliveryHistory, "openDeliveryHistory")

    def openNotifications(self) -> None:
        self._open("Уведомления", self._buildNotifications, "openNotifications")

    # ------------------------------------------------------------------ операции (диаграмма классов)
    def registerParcel(self) -> None:
        """Регистрация посылки оператором (сценарий ЛР1, BPMN «Регистрация посылки»)."""
        f = {k: e.value() for k, e in self.form.items()}
        if not all(f.values()):
            self.showError("Заполните все поля формы.")
            return
        try:
            departure, estimated = parseDate(f["departure"]), parseDate(f["estimated"])
        except ValueError:
            self.showError("Дата должна быть в формате дд.мм.гггг.")
            return
        if estimated < departure:
            self.showError("Предполагаемая дата доставки раньше даты отправления.")
            return
        if not self.userService.checkAccess(self.currentUser.id, "registerParcel"):
            self.showError("Недостаточно прав для выполнения операции.")
            return
        parcel = Parcel(sender=f"{f['sender']}, {f['senderPhone']}",
                        recipient=f"{f['recipient']}, {f['recipientPhone']}",
                        deliveryAddress=f["address"], departureDate=departure,
                        estimatedDeliveryDate=estimated)
        self.parcelService.registerParcel(parcel)
        self.trackingService.addTrackingRecord(parcel.number, ParcelStatus.REGISTERED,
                                               "Посылка зарегистрирована")
        self.parcelRows.insert(0, [parcel.number, f["recipient"], f["address"], "Зарегистрирована"])
        messagebox.showinfo("Регистрация окончена успешно", f"Посылка зарегистрирована.\nНомер: {parcel.number}")
        self.openParcels()

    def trackParcel(self, parcelNumber: str) -> None:
        """Отслеживание посылки (BPMN «Отслеживание посылки»)."""
        parcelNumber = parcelNumber.strip()
        if not parcelNumber:
            self.showError("Введите номер отправления.")
            return
        parcel = self.parcelService.findParcel(parcelNumber)
        if parcel is None:
            self._clear(self.trackArea)
            self.showError("Посылка не найдена.")
            return
        self.showParcelInfo(parcel)

    def changeParcelStatus(self, parcelNumber: str, status: ParcelStatus) -> None:
        """Изменение статуса (sequence-диаграмма «Изменение статуса посылки»)."""
        if not self.userService.checkAccess(self.currentUser.id, "changeParcelStatus"):
            self.showError("Недостаточно прав для выполнения операции.")
            return
        if self.parcelService.findParcel(parcelNumber) is None:
            self.showError("Посылка не найдена.")
            return
        self.parcelService.updateParcelStatus(parcelNumber, status)
        self.trackingService.addTrackingRecord(parcelNumber, status, f"Статус изменён: {status.value}")

    def showParcelInfo(self, parcel: Parcel) -> None:
        """Карточка посылки и история перемещения (макет «Отслеживание»)."""
        area = self.trackArea
        self._clear(area)
        area.columnconfigure(0, weight=1, uniform="track")
        area.columnconfigure(1, weight=1, uniform="track")
        area.rowconfigure(0, weight=1)
        info = tk.Frame(area, bg=WHITE, highlightthickness=1, highlightbackground=BORDER, padx=16, pady=12)
        info.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
        hist = tk.Frame(area, bg=WHITE, highlightthickness=1, highlightbackground=BORDER, padx=16, pady=12)
        hist.grid(row=0, column=1, sticky="nsew", padx=(7, 0))

        tk.Label(info, text="Информация о посылке", bg=WHITE, fg=NAVY, font=("Arial", 13, "bold")).pack(anchor="w")
        tk.Label(info, text=parcel.number, bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w", pady=(0, 8))
        route = next((r[2] for r in self.parcelRows + self.clientRows if r[0] == parcel.number), "—")
        grid = tk.Frame(info, bg=WHITE)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="info")
        grid.columnconfigure(1, weight=1, uniform="info")
        fields = [("Отправитель", parcel.sender), ("Получатель", parcel.recipient),
                  ("Маршрут", route), ("Адрес доставки", parcel.deliveryAddress),
                  ("Дата отправления", parcel.departureDate.strftime("%d.%m.%Y")),
                  ("Ожидаемая доставка", parcel.estimatedDeliveryDate.strftime("%d.%m.%Y"))]
        for i, (caption, value) in enumerate(fields):
            box = tk.Frame(grid, bg=WHITE)
            box.grid(row=i // 2, column=i % 2, sticky="w", pady=4)
            tk.Label(box, text=caption, bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
            tk.Label(box, text=value, bg=WHITE, fg=NAVY, font=FONT_B, wraplength=200,
                     justify="left").pack(anchor="w")
        status = self.trackingService.getCurrentStatus(parcel.number)
        chipText = {ParcelStatus.DELIVERED: "Доставлена"}.get(status, status.value if status else "")
        bg, fg = CHIPS.get(chipText, ("#d7e5fd", "#2a5db0"))
        tk.Label(info, text=chipText, bg=bg, fg=fg, font=FONT_S, padx=8, pady=2).pack(anchor="w", pady=(8, 0))

        tk.Label(hist, text="История перемещения", bg=WHITE, fg=NAVY,
                 font=("Arial", 13, "bold")).pack(anchor="w", pady=(0, 8))
        records = {r.status: r for r in self.trackingService.getMovementHistory(parcel.number)}
        stages = STATUS_FLOW + [s for s in records if s not in STATUS_FLOW]
        for stage in stages:
            self._timelineRow(hist, stage.value, records.get(stage))

    def _timelineRow(self, parent, title, record) -> None:
        row = tk.Frame(parent, bg=WHITE)
        row.pack(fill="x", pady=4)
        tk.Label(row, text="●", bg=WHITE, fg=BLUE if record else "#c5d0e8").pack(side="left", anchor="n", padx=(0, 8))
        box = tk.Frame(row, bg=WHITE)
        box.pack(side="left")
        tk.Label(box, text=title, bg=WHITE, fg=NAVY if record else MUTED,
                 font=FONT_B).pack(anchor="w")
        when = record.timestamp.strftime("%d.%m.%Y, %H:%M") if record else "—"
        tk.Label(box, text=when, bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")

    # ------------------------------------------------------------------ экраны
    def _buildMain(self, parent) -> None:
        tk.Label(parent, text="Обзор отправлений", bg=BG, fg=NAVY, font=("Arial", 13, "bold")).pack(anchor="w", pady=(0, 8))
        self._stats(parent, [("Всего посылок", "1 284", NAVY), ("В пути", "326", ORANGE),
                             ("Доставлено", "842", GREEN), ("Задержано", "16", RED)])
        card, head = self._card(parent, "Последние отправления", "Недавно зарегистрированные посылки")
        FlatButton(head, "Добавить посылку", self.openNewParcel).pack(side="right")
        rows = [[("b", r[0]), r[1], r[2], ("chip", r[3]),
                 ("link", "Подробнее →", lambda n=r[0]: self.openTracking(n))] for r in self.parcelRows[:5]]
        self._table(card, ["Номер", "Получатель", "Маршрут", "Статус", "Действие"], rows)
        tk.Label(card, text=f"Показано {min(5, len(self.parcelRows))} из {len(self.parcelRows)}",
                 bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w", pady=(8, 0))

    def _buildParcels(self, parent) -> None:
        card, head = self._card(parent, "Список отправлений", "Все зарегистрированные посылки")
        FlatButton(head, "Добавить посылку", self.openNewParcel).pack(side="right")
        rows = [[("b", r[0]), r[1], r[2], ("chip", r[3]),
                 ("link", "Подробнее →", lambda n=r[0]: self.openTracking(n))] for r in self.parcelRows]
        self._table(card, ["Номер", "Получатель", "Маршрут", "Статус", "Действие"], rows)

    def _buildNewParcel(self, parent) -> None:
        card, head = self._card(parent, "Регистрация отправления",
                                "Начальный статус будет установлен автоматически: «Зарегистрирована»")
        grid = tk.Frame(card, bg=WHITE)
        grid.pack(fill="x")
        for c in range(4):
            grid.columnconfigure(c, weight=1, uniform="form")
        self.form = {}

        def field(key, caption, placeholder, row, col, span=1):
            box = tk.Frame(grid, bg=WHITE)
            box.grid(row=row, column=col, columnspan=span, sticky="ew", padx=(0, 8), pady=(0, 8))
            tk.Label(box, text=caption, bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
            entry = PlaceholderEntry(box, placeholder)
            entry.pack(fill="x", ipady=5)
            self.form[key] = entry

        field("sender", "ФИО отправителя", "Иванов Иван Александрович", 0, 0)
        field("senderPhone", "Телефон отправителя", "+375 29 000-00-00", 0, 1)
        field("recipient", "ФИО получателя", "Петров Алексей Викторович", 0, 2)
        field("recipientPhone", "Телефон получателя", "+375 29 000-00-00", 0, 3)
        field("address", "Адрес доставки", "Город, улица, дом, квартира", 1, 0, 4)
        field("departure", "Дата отправления", "дд.мм.гггг", 2, 0)
        field("estimated", "Предполагаемая дата доставки", "дд.мм.гггг", 2, 1)
        buttons = tk.Frame(card, bg=WHITE)
        buttons.pack(fill="x", pady=(6, 0))
        FlatButton(buttons, "Сохранить", self.registerParcel).pack(side="right")
        FlatButton(buttons, "Отмена", self.openParcels, bg=WHITE, fg=BLUE).pack(side="right", padx=6)

    def _buildTracking(self, parent, parcelNumber="") -> None:
        card, head = self._card(parent)
        tk.Label(card, text="Номер отправления", bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
        row = tk.Frame(card, bg=WHITE)
        row.pack(fill="x")
        entry = PlaceholderEntry(row, "BY000000000")
        entry.pack(side="left", fill="x", expand=True, ipady=5)
        FlatButton(row, "Найти", lambda: self.trackParcel(entry.value())).pack(side="left", padx=(8, 0))
        self.trackArea = tk.Frame(parent, bg=BG)
        self.trackArea.pack(fill="both", expand=True)
        if parcelNumber:
            entry.setValue(parcelNumber)
            self.trackParcel(parcelNumber)

    def _buildCouriers(self, parent) -> None:
        self._stats(parent, [("Всего курьеров", "12", BLUE), ("На маршруте", "9", ORANGE),
                             ("Свободны", "3", GREEN)])
        card, head = self._card(parent, "Список курьеров", "Назначение посылок и контроль доставки")
        FlatButton(head, "Добавить курьера", lambda: None).pack(side="right")
        data = [("Смирнов П.Л.", "+375 29 111-22-33", "4", "На маршруте"),
                ("Новик А.С.", "+375 33 222-33-44", "0", "Свободен"),
                ("Лис Е.В.", "+375 44 333-44-55", "3", "На маршруте"),
                ("Громов Т.И.", "+375 29 444-55-66", "1", "На маршруте")]
        rows = [[("link", n, lambda: None), ph, ("num", cnt), ("chip", st),
                 ("link", "Подробнее →", lambda: None)] for n, ph, cnt, st in data]
        self._table(card, ["ФИО", "Телефон", "Активных посылок", "Статус", "Действие"], rows)

    def _buildReports(self, parent) -> None:
        self._stats(parent, [("Доставлено за период", "842", GREEN),
                             ("Средний срок доставки", "2,4 дня", NAVY), ("Задержано", "16", RED)])
        card, head = self._card(parent, "Доставленные посылки по месяцам", "Динамика работы компании")
        FlatButton(head, "Экспорт", lambda: None, bg=WHITE, fg=BLUE).pack(side="right")
        months = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн"]
        values = [0.55, 0.65, 0.73, 0.62, 0.9, 1.0]
        canvas = tk.Canvas(card, height=170, bg=WHITE, highlightthickness=0)
        canvas.pack(fill="x")

        def draw(event=None):
            canvas.delete("all")
            w = max(canvas.winfo_width(), 300)
            slot = w / len(months)
            for i, (m, v) in enumerate(zip(months, values)):
                x0, x1 = i * slot + slot * 0.1, (i + 1) * slot - slot * 0.1
                canvas.create_rectangle(x0, 140 - 130 * v, x1, 140, fill=BLUE, outline=BLUE)
                canvas.create_text((x0 + x1) / 2, 156, text=m, fill=MUTED, font=FONT_S)

        canvas.bind("<Configure>", draw)

    def _buildSettings(self, parent) -> None:
        card, head = self._card(parent, "Пользователи и права доступа", "Управление учётными записями и ролями")
        FlatButton(head, "Добавить пользователя", lambda: self.userService.manageUser(0, "add")).pack(side="right")
        users = [("Кузьмич Д.С.", "admin", ROLE_ADMIN, 1), ("Глёза Е.Д.", "operator1", ROLE_OPERATOR, 2),
                 ("Смирнов П.Л.", "courier1", ROLE_COURIER, 3), ("Иванов И.А.", "client1", ROLE_CLIENT, 4)]
        filters = tk.Frame(card, bg=WHITE)
        filters.pack(fill="x", pady=(0, 8))
        search = tk.StringVar()
        role = tk.StringVar(value="Все роли")
        left = tk.Frame(filters, bg=WHITE)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text="Поиск", bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
        tk.Entry(left, textvariable=search, font=FONT, relief="flat", highlightthickness=1,
                 highlightbackground=BORDER, highlightcolor=BLUE).pack(fill="x", ipady=5)
        right = tk.Frame(filters, bg=WHITE)
        right.pack(side="left", padx=(8, 0))
        tk.Label(right, text="Роль", bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
        ttk.Combobox(right, textvariable=role, state="readonly", width=18,
                     values=["Все роли", ROLE_ADMIN, ROLE_OPERATOR, ROLE_COURIER, ROLE_CLIENT]).pack()
        tableBox = tk.Frame(card, bg=WHITE)
        tableBox.pack(fill="x")

        def fill(*_):
            self._clear(tableBox)
            text = search.get().strip().lower()
            rows = [[("b", n), lg, ("chip", rl), ("chip", "Активен"),
                     ("link", "Изменить права →", lambda i=i: self.userService.manageUser(i, "rights"))]
                    for n, lg, rl, i in users
                    if (role.get() in ("Все роли", rl)) and (text in n.lower() or text in lg.lower())]
            self._table(tableBox, ["ФИО", "Логин", "Роль", "Статус", "Действие"], rows)

        search.trace_add("write", fill)
        role.trace_add("write", fill)
        fill()

    def _buildCourierParcels(self, parent) -> None:
        self._stats(parent, [("К доставке", str(len(self.courierRows)), ORANGE),
                             ("Доставлено сегодня", str(7 + len(self.deliveredRows)), GREEN)])
        card, head = self._card(parent, "Посылки для доставки", "Отметьте вручение после доставки получателю")
        rows = [[("b", r[0]), r[1], r[2], ("chip", r[3]),
                 ("btn", "Вручена получателю", lambda n=r[0]: self._deliver(n))] for r in self.courierRows]
        self._table(card, ["Номер", "Получатель", "Адрес доставки", "Статус", "Действие"], rows)

    def _deliver(self, number: str) -> None:
        self.changeParcelStatus(number, ParcelStatus.DELIVERED)
        for row in list(self.courierRows):
            if row[0] == number:
                self.courierRows.remove(row)
                self.deliveredRows.append(row[:3] + ["Доставлена"])
        self.openMyParcels()

    def _buildDeliveryHistory(self, parent) -> None:
        card, head = self._card(parent, "Завершённые доставки", "Посылки, врученные получателям")
        rows = [[("b", r[0]), r[1], r[2], ("chip", r[3])] for r in self.deliveredRows]
        self._table(card, ["Номер", "Получатель", "Адрес доставки", "Статус"], rows)

    def _buildClientParcels(self, parent) -> None:
        self._stats(parent, [("Всего посылок", "5", NAVY), ("В пути", "2", ORANGE), ("Доставлено", "3", GREEN)])
        card, head = self._card(parent, "Мои отправления", "Нажмите «Подробнее», чтобы увидеть историю перемещения")
        rows = [[("b", r[0]), r[1], r[2], ("chip", r[3]),
                 ("link", "Подробнее →", lambda n=r[0]: self.openTracking(n))] for r in self.clientRows]
        self._table(card, ["Номер", "Маршрут", "Ожидаемая доставка", "Статус", "Действие"], rows)

    def _buildNotifications(self, parent) -> None:
        unread = sum(1 for n in self.notifications if not n[2])
        card, head = self._card(parent, "Изменения статусов", f"Новых: {unread}")

        def markAll():
            for n in self.notifications:
                n[2] = True
            self.openNotifications()

        FlatButton(head, "Отметить все прочитанными", markAll, bg=WHITE, fg=BLUE).pack(side="right")
        for text, when, isRead in self.notifications:
            row = tk.Frame(card, bg=WHITE)
            row.pack(fill="x", pady=5)
            tk.Label(row, text="●", bg=WHITE, fg="#c5d0e8" if isRead else BLUE).pack(side="left", padx=(0, 8))
            box = tk.Frame(row, bg=WHITE)
            box.pack(side="left")
            tk.Label(box, text=text, bg=WHITE, fg=NAVY, font=FONT_B).pack(anchor="w")
            tk.Label(box, text=when, bg=WHITE, fg=MUTED, font=FONT_S).pack(anchor="w")
            number = text.split()[1]
            link = tk.Label(row, text="Открыть →", bg=WHITE, fg=BLUE, font=FONT_S, cursor="hand2")
            link.pack(side="right")
            link.bind("<Button-1>", lambda e, n=number: self.openTracking(n))
