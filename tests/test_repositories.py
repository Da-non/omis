import os
import tempfile
import unittest
from datetime import date, datetime

from parcelflow import repositories
from parcelflow.entities import (Administrator, Client, Courier, Operator, Parcel,
                                 ParcelStatus as S, TrackingRecord)
from parcelflow.repositories import Database, ParcelRepository, UserRepository


class DatabaseTest(unittest.TestCase):
    def test_schema_created(self):
        db = Database(":memory:")
        self.addCleanup(db.connection.close)
        names = {r["name"] for r in db.connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"users", "parcels", "tracking_records"} <= names)

    def test_rows_accessible_by_name(self):
        db = Database(":memory:")
        self.addCleanup(db.connection.close)
        row = db.connection.execute("SELECT 1 AS one").fetchone()
        self.assertEqual(row["one"], 1)

    def test_data_persists_in_file(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "t.db")

        db = Database(path)
        repo = ParcelRepository(db)
        repo.save(Parcel(number="BY1", sender="a", recipient="b", deliveryAddress="c"))
        db.connection.close()

        db2 = Database(path)
        self.addCleanup(db2.connection.close)
        found = ParcelRepository(db2).findByNumber("BY1")
        self.assertIsNotNone(found)
        self.assertEqual(found.sender, "a")


class ParcelRepositoryTest(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.addCleanup(self.db.connection.close)
        self.repo = ParcelRepository(self.db)

    def count(self):
        return self.db.connection.execute("SELECT COUNT(*) FROM parcels").fetchone()[0]

    def test_demo_data_seeded(self):
        self.assertEqual(self.count(), 6)
        for number in ("BY123456789", "BY987654321", "BY123987654",
                       "BY321987654", "BY421985673", "BY555120930"):
            self.assertIsNotNone(self.repo.findByNumber(number), number)

    def test_demo_not_reseeded_on_second_repository(self):
        ParcelRepository(self.db)
        self.assertEqual(self.count(), 6)

    def test_demo_in_transit_parcel(self):
        p = self.repo.findByNumber("BY123456789")
        self.assertEqual(p.status, S.IN_TRANSIT)
        self.assertEqual(p.sender, "Козлов Д.Н.")
        self.assertEqual(p.recipient, "Иванов И.А.")
        self.assertEqual(p.departureDate, date(2026, 5, 21))
        self.assertEqual(p.estimatedDeliveryDate, date(2026, 5, 23))
        self.assertEqual([r.status for r in p.records],
                         [S.REGISTERED, S.ACCEPTED, S.SENT, S.IN_TRANSIT])
        self.assertEqual(p.records[0].timestamp, datetime(2026, 5, 20, 9, 14))

    def test_demo_default_sender(self):
        self.assertEqual(self.repo.findByNumber("BY987654321").sender, "—")

    def test_demo_registered_has_single_record(self):
        p = self.repo.findByNumber("BY421985673")
        self.assertEqual([r.status for r in p.records], [S.REGISTERED])

    def test_demo_delivered_has_full_flow(self):
        p = self.repo.findByNumber("BY123987654")
        self.assertEqual(len(p.records), 6)
        self.assertEqual(p.records[-1].status, S.DELIVERED)

    def test_demo_delayed_has_extra_record_outside_flow(self):
        p = self.repo.findByNumber("BY321987654")
        self.assertEqual(p.status, S.DELAYED)
        self.assertEqual([r.status for r in p.records],
                         [S.REGISTERED, S.ACCEPTED, S.SENT, S.IN_TRANSIT, S.DELAYED])
        self.assertEqual(p.records[-1].timestamp, p.records[-2].timestamp)

    def test_find_missing_returns_none(self):
        self.assertIsNone(self.repo.findByNumber("NOPE"))

    def test_save_new_parcel(self):
        parcel = Parcel(number="BY000000001", sender="s", recipient="r", deliveryAddress="addr",
                        departureDate=date(2026, 6, 1), estimatedDeliveryDate=date(2026, 6, 3))
        parcel.records.append(TrackingRecord(0, S.REGISTERED, datetime(2026, 6, 1, 10, 0), "создана"))
        self.repo.save(parcel)
        self.assertGreater(parcel.id, 0)
        self.assertGreater(parcel.records[0].id, 0)
        self.assertEqual(self.count(), 7)

        loaded = self.repo.findByNumber("BY000000001")
        self.assertEqual(loaded.id, parcel.id)
        self.assertEqual((loaded.sender, loaded.recipient, loaded.deliveryAddress), ("s", "r", "addr"))
        self.assertEqual(loaded.departureDate, date(2026, 6, 1))
        self.assertEqual(loaded.estimatedDeliveryDate, date(2026, 6, 3))
        self.assertEqual(loaded.status, S.REGISTERED)
        self.assertEqual(len(loaded.records), 1)
        self.assertEqual(loaded.records[0].description, "создана")
        self.assertEqual(loaded.records[0].timestamp, datetime(2026, 6, 1, 10, 0))

    def test_save_existing_updates_in_place(self):
        parcel = self.repo.findByNumber("BY421985673")
        old_id = parcel.id
        parcel.recipient = "Новый получатель"
        parcel.status = S.ACCEPTED
        parcel.records = [TrackingRecord(0, S.ACCEPTED, datetime(2026, 5, 23, 8, 0), "принята")]
        self.repo.save(parcel)

        self.assertEqual(self.count(), 6)
        loaded = self.repo.findByNumber("BY421985673")
        self.assertEqual(loaded.id, old_id)
        self.assertEqual(loaded.recipient, "Новый получатель")
        self.assertEqual(loaded.status, S.ACCEPTED)
        self.assertEqual([r.description for r in loaded.records], ["принята"])

    def test_update_delegates_to_save(self):
        parcel = self.repo.findByNumber("BY555120930")
        parcel.status = S.DELAYED
        self.repo.update(parcel)
        self.assertEqual(self.repo.findByNumber("BY555120930").status, S.DELAYED)

    def test_records_returned_in_insertion_order(self):
        parcel = Parcel(number="BY2", sender="s", recipient="r", deliveryAddress="a")
        for i, status in enumerate((S.SENT, S.REGISTERED, S.ARRIVED)):
            parcel.records.append(TrackingRecord(0, status, datetime(2026, 1, 1, i), str(i)))
        self.repo.save(parcel)
        self.assertEqual([r.status for r in self.repo.findByNumber("BY2").records],
                         [S.SENT, S.REGISTERED, S.ARRIVED])


class UserRepositoryTest(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.addCleanup(self.db.connection.close)
        self.repo = UserRepository(self.db)

    def count(self):
        return self.db.connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def test_demo_users_seeded_once(self):
        self.assertEqual(self.count(), 4)
        UserRepository(self.db)
        self.assertEqual(self.count(), 4)

    def test_role_classes_mapping(self):
        self.assertEqual(repositories.ROLE_CLASSES,
                         {"Administrator": Administrator, "Operator": Operator,
                          "Courier": Courier, "Client": Client})

    def test_find_by_login_returns_proper_class(self):
        expected = {"admin": Administrator, "operator1": Operator,
                    "courier1": Courier, "client1": Client}
        for login, cls in expected.items():
            user = self.repo.findByLogin(login)
            self.assertIsInstance(user, cls, login)
        courier = self.repo.findByLogin("courier1")
        self.assertEqual(courier.name, "Смирнов П.Л.")
        self.assertEqual(courier.contactInfo, "+375 29 111-22-33")

    def test_find_by_login_missing(self):
        self.assertIsNone(self.repo.findByLogin("nobody"))

    def test_find_by_id(self):
        admin = self.repo.findByLogin("admin")
        same = self.repo.findById(admin.id)
        self.assertIsInstance(same, Administrator)
        self.assertEqual(same.name, "Кузьмич Д.С.")

    def test_find_by_id_missing(self):
        self.assertIsNone(self.repo.findById(9999))

    def test_user_helper_handles_none(self):
        self.assertIsNone(UserRepository._user(None))

    def test_save_assigns_id_and_stores_role(self):
        user = Operator(name="Новый", contactInfo="+375 1")
        self.repo.save(user)
        self.assertGreater(user.id, 0)
        loaded = self.repo.findById(user.id)
        self.assertIsInstance(loaded, Operator)
        self.assertEqual((loaded.name, loaded.contactInfo), ("Новый", "+375 1"))
        self.assertEqual(self.count(), 5)

    def test_update(self):
        user = self.repo.findByLogin("client1")
        user.name = "Другое имя"
        user.contactInfo = "новый контакт"
        self.repo.update(user)
        loaded = self.repo.findById(user.id)
        self.assertEqual((loaded.name, loaded.contactInfo), ("Другое имя", "новый контакт"))


if __name__ == "__main__":
    unittest.main()
