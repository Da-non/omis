import os
import runpy
import tempfile
import unittest
from unittest import mock

from parcelflow import injector
from parcelflow.injector import ApplicationInjector
from parcelflow.services import ParcelService, TrackingService, UserService
from tests import fake_tk
from tests.support import texts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class InjectorTest(unittest.TestCase):
    def setUp(self):
        fake_tk.messagebox.reset()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dbPath = os.path.join(tmp.name, "test.db")

    def test_default_db_path_is_in_project_root(self):
        self.assertEqual(os.path.basename(injector.DB_PATH), "parcelflow.db")
        self.assertEqual(os.path.dirname(injector.DB_PATH), ROOT)

    def test_wires_services_and_starts_ui(self):
        roots = []

        class CapturingTk(fake_tk.Tk):
            def __init__(self):
                super().__init__()
                roots.append(self)

        with mock.patch.object(injector, "DB_PATH", self.dbPath), \
                mock.patch.object(injector.tk, "Tk", CapturingTk), \
                mock.patch.object(injector, "LogisticsUI") as ui_cls:
            ApplicationInjector().createApplication()

        ui_cls.assert_called_once()
        root, parcelService, trackingService, userService = ui_cls.call_args.args
        self.addCleanup(parcelService.parcelRepository.db.close)
        self.assertIs(root, roots[0])
        self.assertIsInstance(parcelService, ParcelService)
        self.assertIsInstance(trackingService, TrackingService)
        self.assertIsInstance(userService, UserService)
        self.assertIs(parcelService.parcelRepository, trackingService.parcelRepository)
        self.assertTrue(root.mainloop_called)
        self.assertTrue(os.path.exists(self.dbPath))

    def test_full_startup_shows_login_screen(self):
        roots = []

        class CapturingTk(fake_tk.Tk):
            def __init__(self):
                super().__init__()
                roots.append(self)

        real_database = injector.Database
        databases = []

        def database_factory(path):
            db = real_database(path)
            databases.append(db)
            return db

        with mock.patch.object(injector, "DB_PATH", self.dbPath), \
                mock.patch.object(injector, "Database", database_factory), \
                mock.patch.object(injector.tk, "Tk", CapturingTk):
            ApplicationInjector().createApplication()
        self.addCleanup(databases[0].connection.close)

        root = roots[0]
        self.assertEqual(root.window_title, "ParcelFlow")
        self.assertTrue(root.mainloop_called)
        self.assertIn("Вход в систему", texts(root))


class MainTest(unittest.TestCase):
    def test_main_creates_application(self):
        import main
        with mock.patch.object(ApplicationInjector, "createApplication") as create:
            main.Main.main()
        create.assert_called_once_with()

    def test_script_entry_point(self):
        with mock.patch.object(ApplicationInjector, "createApplication") as create:
            runpy.run_path(os.path.join(ROOT, "main.py"), run_name="__main__")
        create.assert_called_once_with()

    def test_import_has_no_side_effects(self):
        with mock.patch.object(ApplicationInjector, "createApplication") as create:
            runpy.run_path(os.path.join(ROOT, "main.py"), run_name="not_main")
        create.assert_not_called()

    def test_package_docstring(self):
        import parcelflow
        self.assertIn("ParcelFlow", parcelflow.__doc__)


if __name__ == "__main__":
    unittest.main()
