import unittest
from datetime import date, datetime
from unittest import mock

from parcelflow.entities import (Administrator, Client, Notification, Parcel, ParcelStatus as S,
                                 TrackingRecord)
from parcelflow.repositories import Database, ParcelRepository, UserRepository
from parcelflow.services import NotificationService, ParcelService, TrackingService, UserService


class NotificationServiceTest(unittest.TestCase):
    def test_create_notification(self):
        before = datetime.now()
        n = NotificationService().createNotification("BY1", "привет")
        self.assertIsInstance(n, Notification)
        self.assertEqual((n.id, n.message), (0, "привет"))
        self.assertGreaterEqual(n.sentAt, before)

    def test_send_notification_returns_none(self):
        self.assertIsNone(NotificationService().sendNotification(Notification()))


class ParcelServiceTest(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.addCleanup(self.db.connection.close)
        self.repo = ParcelRepository(self.db)
        self.service = ParcelService(self.repo)

    def test_register_generates_number(self):
        parcel = Parcel(sender="s", recipient="r", deliveryAddress="a")
        with mock.patch("parcelflow.services.random.randint", return_value=424242424) as rnd:
            self.service.registerParcel(parcel)
        rnd.assert_called_once_with(10 ** 8, 10 ** 9 - 1)
        self.assertEqual(parcel.number, "BY424242424")
        self.assertIsNotNone(self.repo.findByNumber("BY424242424"))

    def test_generated_number_format(self):
        parcel = Parcel(sender="s", recipient="r", deliveryAddress="a")
        self.service.registerParcel(parcel)
        self.assertRegex(parcel.number, r"^BY\d{9}$")

    def test_register_keeps_given_number(self):
        parcel = Parcel(number="BY777", sender="s", recipient="r", deliveryAddress="a")
        self.service.registerParcel(parcel)
        self.assertEqual(parcel.number, "BY777")
        self.assertEqual(self.service.findParcel("BY777").sender, "s")

    def test_register_resets_status_to_registered(self):
        parcel = Parcel(number="BY778", sender="s", recipient="r", deliveryAddress="a",
                        status=S.DELIVERED)
        self.service.registerParcel(parcel)
        self.assertEqual(self.service.findParcel("BY778").status, S.REGISTERED)

    def test_find_parcel(self):
        self.assertEqual(self.service.findParcel("BY123456789").recipient, "Иванов И.А.")
        self.assertIsNone(self.service.findParcel("missing"))

    def test_update_status(self):
        self.service.updateParcelStatus("BY421985673", S.SENT)
        self.assertEqual(self.service.findParcel("BY421985673").status, S.SENT)

    def test_update_status_of_missing_parcel_is_noop(self):
        repo = mock.Mock()
        repo.findByNumber.return_value = None
        ParcelService(repo).updateParcelStatus("missing", S.SENT)
        repo.update.assert_not_called()

    def test_update_status_calls_repository_update(self):
        parcel = Parcel(number="X")
        repo = mock.Mock()
        repo.findByNumber.return_value = parcel
        ParcelService(repo).updateParcelStatus("X", S.ARRIVED)
        self.assertEqual(parcel.status, S.ARRIVED)
        repo.update.assert_called_once_with(parcel)


class TrackingServiceTest(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.addCleanup(self.db.connection.close)
        self.repo = ParcelRepository(self.db)
        self.notifications = mock.Mock(spec=NotificationService)
        self.service = TrackingService(self.repo, self.notifications)

    def test_current_status(self):
        self.assertEqual(self.service.getCurrentStatus("BY123456789"), S.IN_TRANSIT)
        self.assertEqual(self.service.getCurrentStatus("BY123987654"), S.DELIVERED)

    def test_current_status_missing(self):
        self.assertIsNone(self.service.getCurrentStatus("missing"))

    def test_movement_history(self):
        history = self.service.getMovementHistory("BY123456789")
        self.assertEqual([r.status for r in history],
                         [S.REGISTERED, S.ACCEPTED, S.SENT, S.IN_TRANSIT])
        self.assertTrue(all(isinstance(r, TrackingRecord) for r in history))

    def test_movement_history_missing(self):
        self.assertEqual(self.service.getMovementHistory("missing"), [])

    def test_add_record_persists_and_notifies(self):
        sentinel = object()
        self.notifications.createNotification.return_value = sentinel
        self.service.addTrackingRecord("BY421985673", S.ACCEPTED, "принята")

        history = self.service.getMovementHistory("BY421985673")
        self.assertEqual(len(history), 2)
        self.assertEqual(history[-1].status, S.ACCEPTED)
        self.assertEqual(history[-1].description, "принята")
        self.notifications.createNotification.assert_called_once_with(
            "BY421985673", "Посылка BY421985673: Принята на склад")
        self.notifications.sendNotification.assert_called_once_with(sentinel)

    def test_add_record_to_missing_parcel_does_nothing(self):
        self.service.addTrackingRecord("missing", S.SENT, "x")
        self.notifications.createNotification.assert_not_called()
        self.notifications.sendNotification.assert_not_called()


class UserServiceTest(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.addCleanup(self.db.connection.close)
        self.repo = UserRepository(self.db)
        self.service = UserService(self.repo)

    def test_authenticate_known_login(self):
        user = self.service.authenticate("admin", "pwd")
        self.assertIsInstance(user, Administrator)

    def test_authenticate_client(self):
        self.assertIsInstance(self.service.authenticate("client1", "pwd"), Client)

    def test_authenticate_unknown_login(self):
        self.assertIsNone(self.service.authenticate("ghost", "pwd"))

    def test_check_access(self):
        admin = self.repo.findByLogin("admin")
        self.assertTrue(self.service.checkAccess(admin.id, "anything"))
        self.assertFalse(self.service.checkAccess(9999, "anything"))

    def test_manage_user_returns_none(self):
        self.assertIsNone(self.service.manageUser(1, "rights"))


if __name__ == "__main__":
    unittest.main()
