"""Классы данных (<<data>>) из диаграммы классов: BaseEntity, Parcel, TrackingRecord,
Notification, User и его наследники Client, Operator, Courier, Administrator."""
from __future__ import annotations

from abc import ABC
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import List


class ParcelStatus(Enum):
    REGISTERED = "Зарегистрирована"
    ACCEPTED = "Принята на склад"
    SENT = "Отправлена"
    IN_TRANSIT = "В пути"
    ARRIVED = "Доставлена в пункт назначения"
    DELIVERED = "Вручена получателю"
    DELAYED = "Задержана"
    NOT_DELIVERED = "Не вручена"


# Последовательность этапов доставки (ЛР1)
STATUS_FLOW = [
    ParcelStatus.REGISTERED,
    ParcelStatus.ACCEPTED,
    ParcelStatus.SENT,
    ParcelStatus.IN_TRANSIT,
    ParcelStatus.ARRIVED,
    ParcelStatus.DELIVERED,
]

ROLE_CLIENT = "Клиент"
ROLE_OPERATOR = "Оператор"
ROLE_COURIER = "Курьер"
ROLE_ADMIN = "Администратор"


@dataclass
class BaseEntity(ABC):
    """<<abstract>> BaseEntity — id : Long."""
    id: int = 0


@dataclass
class TrackingRecord:
    """<<data>> TrackingRecord."""
    id: int = 0
    status: ParcelStatus = ParcelStatus.REGISTERED
    timestamp: datetime = field(default_factory=datetime.now)
    description: str = ""


@dataclass
class Notification:
    """<<data>> Notification."""
    id: int = 0
    message: str = ""
    sentAt: datetime = field(default_factory=datetime.now)


@dataclass
class Parcel(BaseEntity):
    """<<data>> Parcel. records — композиция с TrackingRecord (0..*)."""
    number: str = ""
    sender: str = ""
    recipient: str = ""
    deliveryAddress: str = ""
    departureDate: date = field(default_factory=date.today)
    estimatedDeliveryDate: date = field(default_factory=date.today)
    status: ParcelStatus = ParcelStatus.REGISTERED
    records: List[TrackingRecord] = field(default_factory=list)


@dataclass
class User(BaseEntity, ABC):
    """<<abstract>> User. notifications — композиция с Notification (0..*)."""
    name: str = ""
    contactInfo: str = ""
    notifications: List[Notification] = field(default_factory=list)


@dataclass
class Courier(User):
    def markAsDelivered(self) -> None:
        pass


@dataclass
class Client(User):
    def viewMyParcels(self) -> None:
        pass


@dataclass
class Administrator(User):
    def manageUsers(self) -> None:
        pass


@dataclass
class Operator(User):
    def manageUsers(self) -> None:
        pass
