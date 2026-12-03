import unittest
from datetime import date
from unittest import mock

from parcelflow import ui as ui_module
from parcelflow.entities import (ROLE_ADMIN, ROLE_CLIENT, ROLE_COURIER, ROLE_OPERATOR,
                                 Parcel, ParcelStatus as S)
from parcelflow.ui import (BG, BLUE, HEAD, NAV, NAVY, FlatButton, LogisticsUI, PlaceholderEntry,
                           parseDate)
from tests import fake_tk
from tests.support import Env, click, find, find_all, texts, walk

messagebox = fake_tk.messagebox


class UiTestCase(unittest.TestCase):
    def setUp(self):
        self.env = Env()
        self.addCleanup(self.env.close)
        self.ui = self.env.ui
        self.root = self.env.root

    def login(self, login):
        return self.env.login(login)

    def errors(self):
        return [m for _, m in messagebox.errors]


class ParseDateTest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(parseDate("05.06.2026"), date(2026, 6, 5))

    def test_strips_spaces(self):
        self.assertEqual(parseDate("  05.06.2026 "), date(2026, 6, 5))

    def test_invalid(self):
        for bad in ("2026-06-05", "32.01.2026", "abc", ""):
            with self.assertRaises(ValueError):
                parseDate(bad)


class WidgetsTest(unittest.TestCase):
    def setUp(self):
        self.parent = fake_tk.Frame(None)

    def test_flat_button_runs_command_on_click(self):
        command = mock.Mock()
        button = FlatButton(self.parent, "Нажми", command)
        self.assertEqual(button.options["text"], "Нажми")
        click(button)
        command.assert_called_once_with()

    def test_placeholder_shown_initially(self):
        entry = PlaceholderEntry(self.parent, "подсказка")
        self.assertTrue(entry.showing)
        self.assertEqual(entry.get(), "подсказка")
        self.assertEqual(entry.value(), "")

    def test_focus_in_clears_placeholder(self):
        entry = PlaceholderEntry(self.parent, "подсказка")
        entry.bindings["<FocusIn>"](None)
        self.assertFalse(entry.showing)
        self.assertEqual(entry.get(), "")
        self.assertEqual(entry.options["show"], "")

    def test_focus_in_secret_masks_input(self):
        entry = PlaceholderEntry(self.parent, "пароль", secret=True)
        entry.bindings["<FocusIn>"](None)
        self.assertEqual(entry.options["show"], "*")

    def test_focus_in_without_placeholder_keeps_text(self):
        entry = PlaceholderEntry(self.parent, "p")
        entry.setValue("abc")
        entry.bindings["<FocusIn>"](None)
        self.assertEqual(entry.get(), "abc")

    def test_focus_out_restores_placeholder_when_empty(self):
        entry = PlaceholderEntry(self.parent, "подсказка")
        entry.bindings["<FocusIn>"](None)
        entry.bindings["<FocusOut>"](None)
        self.assertTrue(entry.showing)
        self.assertEqual(entry.get(), "подсказка")

    def test_focus_out_keeps_typed_text(self):
        entry = PlaceholderEntry(self.parent, "подсказка")
        entry.bindings["<FocusIn>"](None)
        entry.insert(0, "  текст  ")
        entry.bindings["<FocusOut>"](None)
        self.assertFalse(entry.showing)
        self.assertEqual(entry.value(), "текст")

    def test_focus_out_twice_does_not_duplicate_placeholder(self):
        entry = PlaceholderEntry(self.parent, "п")
        entry.bindings["<FocusOut>"](None)
        self.assertEqual(entry.get(), "п")

    def test_set_value(self):
        entry = PlaceholderEntry(self.parent, "п", secret=True)
        entry.setValue("значение")
        self.assertEqual(entry.value(), "значение")
        self.assertFalse(entry.showing)
        entry.setValue("другое")
        self.assertEqual(entry.value(), "другое")


class CellTest(unittest.TestCase):
    def setUp(self):
        self.parent = fake_tk.Frame(None)

    def label(self, spec):
        frame = LogisticsUI._cell(self.parent, spec)
        return frame, frame.children[0]

    def test_plain_string(self):
        _, lab = self.label("текст")
        self.assertEqual(lab.options["text"], "текст")
        self.assertEqual(lab.options["fg"], NAVY)
        self.assertEqual(lab.options["font"], ui_module.FONT)

    def test_bold(self):
        _, lab = self.label(("b", "жирный"))
        self.assertEqual(lab.options["font"], ui_module.FONT_B)
        self.assertEqual(lab.options["fg"], NAVY)

    def test_number_is_blue_bold(self):
        _, lab = self.label(("num", "5"))
        self.assertEqual(lab.options["fg"], BLUE)
        self.assertEqual(lab.options["font"], ui_module.FONT_B)

    def test_known_chip_colors(self):
        _, lab = self.label(("chip", "В пути"))
        self.assertEqual((lab.options["bg"], lab.options["fg"]), ui_module.CHIPS["В пути"])

    def test_unknown_chip_uses_default_colors(self):
        _, lab = self.label(("chip", "Что-то новое"))
        self.assertEqual((lab.options["bg"], lab.options["fg"]), (HEAD, NAVY))

    def test_link_calls_command(self):
        command = mock.Mock()
        _, lab = self.label(("link", "Ссылка", command))
        click(lab)
        command.assert_called_once_with()

    def test_button_calls_command(self):
        command = mock.Mock()
        _, lab = self.label(("btn", "Кнопка", command))
        self.assertIsInstance(lab, FlatButton)
        click(lab)
        command.assert_called_once_with()


class LoginTest(UiTestCase):
    def test_window_setup(self):
        self.assertEqual(self.root.window_title, "ParcelFlow")
        self.assertEqual(self.root.window_geometry, "1180x720")
        self.assertEqual(self.root.window_minsize, (1000, 640))
        self.assertEqual(self.root.options["bg"], BG)
        self.assertEqual(self.root.protocols["WM_DELETE_WINDOW"], self.ui.exitApplication)

    def test_login_screen_content(self):
        content = texts(self.root)
        self.assertIn("Вход в систему", content)
        self.assertIn("Войти", content)
        self.assertIsNone(self.ui.currentUser)

    def test_empty_credentials_rejected(self):
        self.ui.enterSystem()
        self.assertEqual(len(messagebox.errors), 1)
        self.assertIn("Неверные данные", self.errors()[0])
        self.assertIsNone(self.ui.currentUser)

    def test_missing_password_rejected(self):
        self.ui.loginEntry.setValue("admin")
        self.ui.enterSystem()
        self.assertEqual(len(messagebox.errors), 1)
        self.assertIsNone(self.ui.currentUser)

    def test_missing_login_rejected(self):
        self.ui.passwordEntry.setValue("secret")
        self.ui.enterSystem()
        self.assertEqual(len(messagebox.errors), 1)

    def test_unknown_login_rejected(self):
        self.login("ghost")
        self.assertEqual(len(messagebox.errors), 1)
        self.assertIsNone(self.ui.currentUser)

    def test_login_button_triggers_enter_system(self):
        self.ui.loginEntry.setValue("operator1")
        self.ui.passwordEntry.setValue("x")
        click(find(self.root, "Войти"))
        self.assertEqual(self.ui.role, ROLE_OPERATOR)

    def test_roles_and_initial_screens(self):
        cases = [("admin", ROLE_ADMIN, "Настройки"), ("operator1", ROLE_OPERATOR, "Главная"),
                 ("courier1", ROLE_COURIER, "Мои посылки"), ("client1", ROLE_CLIENT, "Мои посылки")]
        for login, role, title in cases:
            with self.subTest(login=login):
                env = Env()
                self.addCleanup(env.close)
                env.login(login)
                self.assertEqual(env.ui.role, role)
                self.assertEqual(env.ui.titleLabel.options["text"], title)
                self.assertEqual(env.ui.currentUser.name, env.userRepository.findByLogin(login).name)
                self.assertEqual(messagebox.errors, [])

    def test_logout_returns_to_login(self):
        self.login("client1")
        click(self.ui.navButtons["logout"])
        self.assertIsNone(self.ui.currentUser)
        self.assertIn("Вход в систему", texts(self.root))

    def test_relogin_as_other_role(self):
        self.login("client1")
        self.ui.logout()
        self.login("admin")
        self.assertEqual(self.ui.role, ROLE_ADMIN)

    def test_exit_application_destroys_window(self):
        self.root.protocols["WM_DELETE_WINDOW"]()
        self.assertTrue(self.root.destroyed)

    def test_show_error(self):
        self.ui.showError("беда")
        self.assertEqual(messagebox.errors, [("Ошибка", "беда")])


class NavigationTest(UiTestCase):
    def test_every_role_menu_opens_every_screen(self):
        for login, role in (("admin", ROLE_ADMIN), ("operator1", ROLE_OPERATOR),
                            ("courier1", ROLE_COURIER), ("client1", ROLE_CLIENT)):
            env = Env()
            self.addCleanup(env.close)
            env.login(login)
            top, bottom = NAV[role]
            self.assertEqual(set(env.ui.navButtons), {m for _, m in top + bottom})
            for text, method in top:
                with self.subTest(role=role, screen=method):
                    click(env.ui.navButtons[method])
                    self.assertTrue(env.ui.titleLabel.options["text"])
                    self.assertEqual(env.ui.navButtons[method].options["bg"], BLUE)
                    others = [b for m, b in env.ui.navButtons.items() if m != method]
                    self.assertTrue(all(b.options["bg"] == NAVY for b in others))
                    self.assertEqual(messagebox.errors, [])

    def test_shell_shows_role(self):
        self.login("courier1")
        self.assertIn(ROLE_COURIER, texts(self.root))
        self.assertIn("История доставок", texts(self.root))

    def test_open_screens_titles(self):
        self.login("operator1")
        self.ui.openNewParcel()
        self.assertEqual(self.ui.titleLabel.options["text"], "Новая посылка")
        self.assertEqual(self.ui.navButtons["openParcels"].options["bg"], BLUE)
        self.ui.openCouriers()
        self.assertEqual(self.ui.titleLabel.options["text"], "Курьеры")
        self.ui.openReports()
        self.assertEqual(self.ui.titleLabel.options["text"], "Отчёты")

    def test_my_parcels_depends_on_role(self):
        self.login("courier1")
        self.assertIn("Посылки для доставки", texts(self.ui.body))
        self.ui.logout()
        self.login("client1")
        self.assertIn("Мои отправления", texts(self.ui.body))


class OperatorScreensTest(UiTestCase):
    def setUp(self):
        super().setUp()
        self.login("operator1")

    def test_main_screen(self):
        content = texts(self.ui.body)
        for expected in ("Обзор отправлений", "1 284", "326", "842", "16", "Последние отправления",
                         "BY123456789", "Показано 5 из 5"):
            self.assertIn(expected, content)

    def test_main_add_parcel_button(self):
        click(find(self.ui.body, "Добавить посылку"))
        self.assertEqual(self.ui.titleLabel.options["text"], "Новая посылка")

    def test_main_details_link_opens_tracking(self):
        click(find_all(self.ui.body, "Подробнее →")[0])
        self.assertEqual(self.ui.titleLabel.options["text"], "Отслеживание")
        self.assertIn("Информация о посылке", texts(self.ui.trackArea))
        self.assertIn("BY123456789", texts(self.ui.trackArea))

    def test_parcels_screen_lists_all_rows(self):
        self.ui.openParcels()
        content = texts(self.ui.body)
        for row in self.ui.parcelRows:
            self.assertIn(row[0], content)
        self.assertEqual(len(find_all(self.ui.body, "Подробнее →")), len(self.ui.parcelRows))

    def test_parcels_add_button(self):
        self.ui.openParcels()
        click(find(self.ui.body, "Добавить посылку"))
        self.assertEqual(self.ui.titleLabel.options["text"], "Новая посылка")

    def test_parcels_details_link(self):
        self.ui.openParcels()
        click(find_all(self.ui.body, "Подробнее →")[1])
        self.assertIn("BY987654321", texts(self.ui.trackArea))

    def test_couriers_screen(self):
        self.ui.openCouriers()
        content = texts(self.ui.body)
        for expected in ("Всего курьеров", "12", "Смирнов П.Л.", "Новик А.С.", "Свободен", "На маршруте"):
            self.assertIn(expected, content)

    def test_couriers_placeholder_buttons_do_nothing(self):
        self.ui.openCouriers()
        click(find(self.ui.body, "Добавить курьера"))
        click(find_all(self.ui.body, "Подробнее →")[0])
        click(find(self.ui.body, "Смирнов П.Л."))
        self.assertEqual(self.ui.titleLabel.options["text"], "Курьеры")

    def test_reports_screen(self):
        self.ui.openReports()
        content = texts(self.ui.body)
        for expected in ("Доставлено за период", "2,4 дня", "Экспорт"):
            self.assertIn(expected, content)
        click(find(self.ui.body, "Экспорт"))

    def test_reports_chart_drawing(self):
        self.ui.openReports()
        canvas = next(w for w in walk(self.ui.body) if isinstance(w, fake_tk.Canvas))
        self.assertEqual(canvas.items, [])

        canvas.width = 900
        canvas.bindings["<Configure>"](None)
        rects = [i for i in canvas.items if i[0] == "rectangle"]
        labels = [i for i in canvas.items if i[0] == "text"]
        self.assertEqual(len(rects), 6)
        self.assertEqual([i[2]["text"] for i in labels], ["Янв", "Фев", "Мар", "Апр", "Май", "Июн"])
        self.assertAlmostEqual(rects[0][1][0], 15.0)
        self.assertAlmostEqual(rects[0][1][1], 140 - 130 * 0.55)
        self.assertAlmostEqual(rects[5][1][1], 10.0)

        canvas.width = 0   # слишком узкий холст -> минимальная ширина 300
        canvas.bindings["<Configure>"](None)
        self.assertEqual(len(canvas.items), 12)
        self.assertAlmostEqual(canvas.items[0][1][0], 5.0)


class RegisterParcelTest(UiTestCase):
    FORM = dict(sender="Сидоров С.С.", senderPhone="+375 29 111-11-11", recipient="Орлов О.О.",
                recipientPhone="+375 29 222-22-22", address="г. Гомель, ул. Советская, 1",
                departure="01.06.2026", estimated="03.06.2026")

    def setUp(self):
        super().setUp()
        self.login("operator1")
        self.ui.openNewParcel()

    def fill(self, **overrides):
        data = dict(self.FORM)
        data.update(overrides)
        for key, value in data.items():
            if value is not None:
                self.ui.form[key].setValue(value)

    def test_form_has_all_fields(self):
        self.assertEqual(set(self.ui.form), set(self.FORM))
        self.assertIn("Регистрация отправления", texts(self.ui.body))

    def test_empty_form_rejected(self):
        click(find(self.ui.body, "Сохранить"))
        self.assertEqual(self.errors(), ["Заполните все поля формы."])

    def test_partially_filled_form_rejected(self):
        self.fill(address=None)
        self.ui.registerParcel()
        self.assertEqual(self.errors(), ["Заполните все поля формы."])

    def test_bad_date_format_rejected(self):
        self.fill(departure="2026-06-01")
        self.ui.registerParcel()
        self.assertEqual(self.errors(), ["Дата должна быть в формате дд.мм.гггг."])

    def test_bad_estimated_date_rejected(self):
        self.fill(estimated="не дата")
        self.ui.registerParcel()
        self.assertEqual(self.errors(), ["Дата должна быть в формате дд.мм.гггг."])

    def test_estimated_before_departure_rejected(self):
        self.fill(departure="10.06.2026", estimated="09.06.2026")
        self.ui.registerParcel()
        self.assertEqual(self.errors(), ["Предполагаемая дата доставки раньше даты отправления."])

    def test_same_day_delivery_allowed(self):
        self.fill(departure="10.06.2026", estimated="10.06.2026")
        self.ui.registerParcel()
        self.assertEqual(messagebox.errors, [])
        self.assertEqual(len(messagebox.infos), 1)

    def test_access_denied(self):
        self.ui.currentUser.id = 9999
        self.fill()
        self.ui.registerParcel()
        self.assertEqual(self.errors(), ["Недостаточно прав для выполнения операции."])
        self.assertEqual(len(self.ui.parcelRows), 5)

    def test_successful_registration(self):
        self.fill()
        with mock.patch("parcelflow.services.random.randint", return_value=424242424):
            click(find(self.ui.body, "Сохранить"))

        self.assertEqual(messagebox.errors, [])
        self.assertEqual(len(messagebox.infos), 1)
        title, message = messagebox.infos[0]
        self.assertEqual(title, "Регистрация окончена успешно")
        self.assertIn("BY424242424", message)

        parcel = self.env.parcelService.findParcel("BY424242424")
        self.assertEqual(parcel.sender, "Сидоров С.С., +375 29 111-11-11")
        self.assertEqual(parcel.recipient, "Орлов О.О., +375 29 222-22-22")
        self.assertEqual(parcel.deliveryAddress, "г. Гомель, ул. Советская, 1")
        self.assertEqual(parcel.departureDate, date(2026, 6, 1))
        self.assertEqual(parcel.estimatedDeliveryDate, date(2026, 6, 3))
        self.assertEqual(parcel.status, S.REGISTERED)
        self.assertEqual([r.description for r in parcel.records], ["Посылка зарегистрирована"])

        self.assertEqual(self.ui.parcelRows[0],
                         ["BY424242424", "Орлов О.О.", "г. Гомель, ул. Советская, 1", "Зарегистрирована"])
        self.assertEqual(self.ui.titleLabel.options["text"], "Посылки")
        self.assertIn("BY424242424", texts(self.ui.body))

    def test_registered_parcel_visible_on_main_screen(self):
        self.fill()
        self.ui.registerParcel()
        self.ui.openMain()
        self.assertIn("Показано 5 из 6", texts(self.ui.body))

    def test_cancel_returns_to_parcels(self):
        click(find(self.ui.body, "Отмена"))
        self.assertEqual(self.ui.titleLabel.options["text"], "Посылки")


class TrackingTest(UiTestCase):
    def setUp(self):
        super().setUp()
        self.login("operator1")
        self.ui.openTracking()

    def search(self, number):
        entry = next(w for w in walk(self.ui.body) if isinstance(w, PlaceholderEntry))
        entry.setValue(number)
        click(find(self.ui.body, "Найти"))

    def test_empty_search_area_initially(self):
        self.assertEqual(self.ui.trackArea.children, [])

    def test_empty_number_rejected(self):
        self.ui.trackParcel("   ")
        self.assertEqual(self.errors(), ["Введите номер отправления."])

    def test_unknown_number_clears_area_and_reports(self):
        self.search("BY123456789")
        self.assertTrue(self.ui.trackArea.children)
        self.search("BY000000000")
        self.assertEqual(self.errors(), ["Посылка не найдена."])
        self.assertEqual(self.ui.trackArea.children, [])

    def test_search_button_shows_parcel_info(self):
        self.search("BY123456789")
        content = texts(self.ui.trackArea)
        for expected in ("Информация о посылке", "История перемещения", "BY123456789", "Козлов Д.Н.",
                         "Иванов И.А.", "Минск-Брест", "г. Брест, ул. Московская, 12",
                         "21.05.2026", "23.05.2026", "В пути"):
            self.assertIn(expected, content)
        self.assertEqual(messagebox.errors, [])

    def test_search_strips_spaces(self):
        self.ui.trackParcel("  BY123456789  ")
        self.assertIn("BY123456789", texts(self.ui.trackArea))

    def test_timeline_of_in_transit_parcel(self):
        self.ui.trackParcel("BY123456789")
        content = texts(self.ui.trackArea)
        self.assertEqual(len([t for t in content if t == "●"]), 6)
        self.assertIn("20.05.2026, 09:14", content)
        self.assertIn("21.05.2026, 11:30", content)
        self.assertEqual(content.count("—"), 2)   # этапы, которых ещё не было

    def test_delivered_parcel_chip_text(self):
        self.ui.trackParcel("BY123987654")
        content = texts(self.ui.trackArea)
        self.assertIn("Доставлена", content)
        self.assertEqual(content.count("—"), 1)   # только прочерк в поле «Отправитель»: все этапы пройдены

    def test_arrived_parcel_uses_status_value(self):
        self.ui.trackParcel("BY987654321")
        self.assertIn(S.ARRIVED.value, texts(self.ui.trackArea))

    def test_delayed_parcel_has_extra_timeline_stage(self):
        self.ui.trackParcel("BY321987654")
        content = texts(self.ui.trackArea)
        self.assertEqual(len([t for t in content if t == "●"]), 7)
        self.assertIn(S.DELAYED.value, content)
        chip_bg, chip_fg = ui_module.CHIPS["Задержана"]
        chips = [w for w in walk(self.ui.trackArea)
                 if w.options.get("text") == "Задержана" and w.options.get("bg") == chip_bg]
        self.assertEqual(len(chips), 1)
        self.assertEqual(chips[0].options["fg"], chip_fg)

    @unittest.expectedFailure
    def test_route_from_client_rows(self):
        """ИЗВЕСТНЫЙ БАГ ui.showParcelInfo: для строк clientRows берётся r[2] (дата),
        а маршрут лежит в r[1]. Когда баг исправят, тест станет «unexpected success» —
        тогда уберите декоратор @expectedFailure."""
        self.ui.trackParcel("BY555120930")
        self.assertIn("Гомель-Минск", texts(self.ui.trackArea))

    def test_route_unknown_shows_dash(self):
        self.env.parcelService.registerParcel(
            Parcel(number="BY000000001", sender="s", recipient="r", deliveryAddress="addr"))
        self.ui.trackParcel("BY000000001")
        self.assertIn("—", texts(self.ui.trackArea))

    def test_open_tracking_with_number_prefills_and_searches(self):
        self.ui.openTracking("BY123987654")
        entry = next(w for w in walk(self.ui.body) if isinstance(w, PlaceholderEntry))
        self.assertEqual(entry.value(), "BY123987654")
        self.assertIn("Информация о посылке", texts(self.ui.trackArea))

    def test_show_parcel_info_without_current_status(self):
        parcel = self.env.parcelService.findParcel("BY123456789")
        with mock.patch.object(self.ui.trackingService, "getCurrentStatus", return_value=None):
            self.ui.showParcelInfo(parcel)
        self.assertIn("Информация о посылке", texts(self.ui.trackArea))


class ChangeStatusTest(UiTestCase):
    def setUp(self):
        super().setUp()
        self.login("operator1")

    def test_change_status(self):
        self.ui.changeParcelStatus("BY421985673", S.ACCEPTED)
        parcel = self.env.parcelService.findParcel("BY421985673")
        self.assertEqual(parcel.status, S.ACCEPTED)
        self.assertEqual(len(parcel.records), 2)
        self.assertEqual(parcel.records[-1].description, "Статус изменён: Принята на склад")
        self.assertEqual(messagebox.errors, [])

    def test_access_denied(self):
        self.ui.currentUser.id = 9999
        self.ui.changeParcelStatus("BY421985673", S.ACCEPTED)
        self.assertEqual(self.errors(), ["Недостаточно прав для выполнения операции."])
        self.assertEqual(self.env.parcelService.findParcel("BY421985673").status, S.REGISTERED)

    def test_unknown_parcel(self):
        self.ui.changeParcelStatus("BY000000000", S.ACCEPTED)
        self.assertEqual(self.errors(), ["Посылка не найдена."])


class CourierScreensTest(UiTestCase):
    def setUp(self):
        super().setUp()
        self.login("courier1")

    def test_courier_parcels_screen(self):
        content = texts(self.ui.body)
        for expected in ("К доставке", "4", "Доставлено сегодня", "7", "Посылки для доставки",
                         "BY555120930", "Козлов Д.Н."):
            self.assertIn(expected, content)
        self.assertEqual(len(find_all(self.ui.body, "Вручена получателю")), 4)

    def test_deliver_parcel(self):
        click(find_all(self.ui.body, "Вручена получателю")[0])
        self.assertEqual(self.env.parcelService.findParcel("BY123456789").status, S.DELIVERED)
        self.assertEqual(len(self.ui.courierRows), 3)
        self.assertEqual(self.ui.deliveredRows,
                         [["BY123456789", "Иванов И.А.", "г. Брест, ул. Московская, 12", "Доставлена"]])
        self.assertEqual(self.ui.titleLabel.options["text"], "Мои посылки")
        content = texts(self.ui.body)
        self.assertIn("8", content)
        self.assertNotIn("BY123456789", content)

    def test_deliver_updates_history_screen(self):
        self.ui._deliver("BY555120930")
        click(self.ui.navButtons["openDeliveryHistory"])
        content = texts(self.ui.body)
        self.assertIn("Завершённые доставки", content)
        self.assertIn("BY555120930", content)
        self.assertIn("Доставлена", content)

    def test_history_initially_empty(self):
        self.ui.openDeliveryHistory()
        self.assertIn("Завершённые доставки", texts(self.ui.body))
        self.assertNotIn("BY123456789", texts(self.ui.body))


class ClientScreensTest(UiTestCase):
    def setUp(self):
        super().setUp()
        self.login("client1")

    def test_client_parcels_screen(self):
        content = texts(self.ui.body)
        for expected in ("Всего посылок", "5", "В пути", "2", "Доставлено", "3", "Мои отправления",
                         "BY123456789", "23.05.2026", "Гомель-Минск"):
            self.assertIn(expected, content)
        self.assertEqual(len(find_all(self.ui.body, "Подробнее →")), 4)

    def test_details_link_opens_tracking(self):
        click(find_all(self.ui.body, "Подробнее →")[2])
        self.assertEqual(self.ui.titleLabel.options["text"], "Отслеживание")
        self.assertIn("BY987654321", texts(self.ui.trackArea))

    def test_notifications_screen(self):
        self.ui.openNotifications()
        content = texts(self.ui.body)
        for expected in ("Изменения статусов", "Новых: 2", "Посылка BY123456789 отправлена",
                         "20 мин назад", "Отметить все прочитанными"):
            self.assertIn(expected, content)
        dots = [w for w in walk(self.ui.body) if w.options.get("text") == "●"]
        self.assertEqual([d.options["fg"] for d in dots], [BLUE, BLUE, "#c5d0e8", "#c5d0e8"])

    def test_mark_all_read(self):
        self.ui.openNotifications()
        click(find(self.ui.body, "Отметить все прочитанными"))
        self.assertTrue(all(n[2] for n in self.ui.notifications))
        self.assertIn("Новых: 0", texts(self.ui.body))

    def test_notification_link_opens_tracking(self):
        self.ui.openNotifications()
        click(find_all(self.ui.body, "Открыть →")[1])
        self.assertEqual(self.ui.titleLabel.options["text"], "Отслеживание")
        self.assertIn("BY987654321", texts(self.ui.trackArea))


class SettingsTest(UiTestCase):
    NAMES = ("Кузьмич Д.С.", "Глёза Е.Д.", "Смирнов П.Л.", "Иванов И.А.")

    def setUp(self):
        super().setUp()
        self.login("admin")
        self.search_var = next(w for w in walk(self.ui.body)
                               if type(w) is fake_tk.Entry).options["textvariable"]
        self.role_var = next(w for w in walk(self.ui.body)
                             if isinstance(w, fake_tk.Combobox)).options["textvariable"]

    def visible_names(self):
        content = texts(self.ui.body)
        return [n for n in self.NAMES if n in content]

    def test_all_users_listed_initially(self):
        self.assertEqual(self.visible_names(), list(self.NAMES))
        self.assertEqual(self.role_var.get(), "Все роли")
        for login in ("admin", "operator1", "courier1", "client1"):
            self.assertIn(login, texts(self.ui.body))

    def test_combobox_options(self):
        combo = next(w for w in walk(self.ui.body) if isinstance(w, fake_tk.Combobox))
        self.assertEqual(combo.options["values"],
                         ["Все роли", ROLE_ADMIN, ROLE_OPERATOR, ROLE_COURIER, ROLE_CLIENT])
        self.assertEqual(combo.options["state"], "readonly")

    def test_search_by_name_case_insensitive(self):
        self.search_var.set("КУЗЬМИЧ")
        self.assertEqual(self.visible_names(), ["Кузьмич Д.С."])

    def test_search_by_login(self):
        self.search_var.set("courier")
        self.assertEqual(self.visible_names(), ["Смирнов П.Л."])

    def test_search_with_no_matches(self):
        self.search_var.set("нет такого")
        self.assertEqual(self.visible_names(), [])

    def test_search_ignores_surrounding_spaces(self):
        self.search_var.set("  глёза ")
        self.assertEqual(self.visible_names(), ["Глёза Е.Д."])

    def test_role_filter(self):
        self.role_var.set(ROLE_COURIER)
        self.assertEqual(self.visible_names(), ["Смирнов П.Л."])
        self.role_var.set("Все роли")
        self.assertEqual(self.visible_names(), list(self.NAMES))

    def test_role_and_search_combined(self):
        self.role_var.set(ROLE_ADMIN)
        self.search_var.set("глёза")
        self.assertEqual(self.visible_names(), [])

    def test_change_rights_link(self):
        self.ui.userService.manageUser = mock.Mock()
        click(find_all(self.ui.body, "Изменить права →")[2])
        self.ui.userService.manageUser.assert_called_once_with(3, "rights")

    def test_add_user_button(self):
        self.ui.userService.manageUser = mock.Mock()
        click(find(self.ui.body, "Добавить пользователя"))
        self.ui.userService.manageUser.assert_called_once_with(0, "add")


if __name__ == "__main__":
    unittest.main()
