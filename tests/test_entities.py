import unittest
from datetime import date, datetime

from parcelflow.entities import (ROLE_ADMIN, ROLE_CLIENT, ROLE_COURIER, ROLE_OPERATOR, STATUS_FLOW,
                                 Administrator, BaseEntity, Client, Courier, Notification, Operator,
                                 Parcel, ParcelStatus, TrackingRecord, User)


class StatusTest(unittest.TestCase):
    def test_status_values(self):
        self.assertEqual(ParcelStatus.REGISTERED.value, "Зарегистрирована")
        self.assertEqual(ParcelStatus.DELIVERED.value, "Вручена получателю")
        self.assertEqual(len(ParcelStatus), 8)

    def test_status_flow_order(self):
        self.assertEqual(STATUS_FLOW, [ParcelStatus.REGISTERED, ParcelStatus.ACCEPTED, ParcelStatus.SENT,
                                       ParcelStatus.IN_TRANSIT, ParcelStatus.ARRIVED, ParcelStatus.DELIVERED])

    def test_exceptional_statuses_not_in_flow(self):
        self.assertNotIn(ParcelStatus.DELAYED, STATUS_FLOW)
        self.assertNotIn(ParcelStatus.NOT_DELIVERED, STATUS_FLOW)

    def test_roles(self):
        self.assertEqual((ROLE_CLIENT, ROLE_OPERATOR, ROLE_COURIER, ROLE_ADMIN),
                         ("Клиент", "Оператор", "Курьер", "Администратор"))


class DataClassesTest(unittest.TestCase):
    def test_base_entity_default_id(self):
        self.assertEqual(BaseEntity().id, 0)
        self.assertEqual(BaseEntity(5).id, 5)

    def test_tracking_record_defaults(self):
        record = TrackingRecord()
        self.assertEqual(record.id, 0)
        self.assertEqual(record.status, ParcelStatus.REGISTERED)
        self.assertIsInstance(record.timestamp, datetime)
        self.assertEqual(record.description, "")

    def test_notification_defaults(self):
        n = Notification(1, "текст")
        self.assertEqual((n.id, n.message), (1, "текст"))
        self.assertIsInstance(n.sentAt, datetime)

    def test_parcel_defaults(self):
        p = Parcel()
        self.assertEqual((p.id, p.number, p.sender, p.recipient, p.deliveryAddress), (0, "", "", "", ""))
        self.assertEqual(p.departureDate, date.today())
        self.assertEqual(p.estimatedDeliveryDate, date.today())
        self.assertEqual(p.status, ParcelStatus.REGISTERED)
        self.assertEqual(p.records, [])

    def test_parcel_records_not_shared_between_instances(self):
        a, b = Parcel(), Parcel()
        a.records.append(TrackingRecord())
        self.assertEqual(b.records, [])

    def test_user_defaults_and_independent_notifications(self):
        u1, u2 = User(), User(name="Имя", contactInfo="тел")
        self.assertEqual((u1.id, u1.name, u1.contactInfo), (0, "", ""))
        u1.notifications.append(Notification())
        self.assertEqual(u2.notifications, [])
        self.assertEqual((u2.name, u2.contactInfo), ("Имя", "тел"))


class UserSubclassesTest(unittest.TestCase):
    def test_inheritance(self):
        for cls in (Courier, Client, Administrator, Operator):
            self.assertTrue(issubclass(cls, User))
            self.assertIsInstance(cls(id=3, name="x"), BaseEntity)

    def test_role_methods_are_noops(self):
        self.assertIsNone(Courier().markAsDelivered())
        self.assertIsNone(Client().viewMyParcels())
        self.assertIsNone(Administrator().manageUsers())
        self.assertIsNone(Operator().manageUsers())


if __name__ == "__main__":
    unittest.main()
