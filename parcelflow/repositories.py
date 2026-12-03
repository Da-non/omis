"""Слой доступа к данным: Database (SQLite), ParcelRepository, UserRepository."""
from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import Optional

from .entities import (STATUS_FLOW, Administrator, Client, Courier, Operator, Parcel,
                       ParcelStatus as S, TrackingRecord, User)

ROLE_CLASSES = {"Administrator": Administrator, "Operator": Operator,
                "Courier": Courier, "Client": Client}

# Время этапов из макета «Отслеживание» (ЛР5)
_STAGE_TIMES = [datetime(2026, 5, 20, 9, 14), datetime(2026, 5, 20, 15, 40),
                datetime(2026, 5, 21, 8, 5), datetime(2026, 5, 21, 11, 30),
                datetime(2026, 5, 22, 14, 0), datetime(2026, 5, 23, 12, 0)]

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    login TEXT UNIQUE,
    name TEXT NOT NULL,
    contact_info TEXT NOT NULL DEFAULT '',
    role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS parcels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    number TEXT NOT NULL UNIQUE,
    sender TEXT NOT NULL,
    recipient TEXT NOT NULL,
    delivery_address TEXT NOT NULL,
    departure_date TEXT NOT NULL,
    estimated_delivery_date TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tracking_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    parcel_number TEXT NOT NULL REFERENCES parcels(number),
    status TEXT NOT NULL,
    timestamp TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT ''
);
"""


class Database:
    """База данных системы (объект «: Database» на sequence-диаграмме)."""

    def __init__(self, path: str):
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(SCHEMA)
        self.connection.commit()


def _demoParcel(number, recipient, address, dep, est, status, sender="—") -> Parcel:
    parcel = Parcel(number=number, sender=sender, recipient=recipient, deliveryAddress=address,
                    departureDate=dep, estimatedDeliveryDate=est, status=status)
    stage = STATUS_FLOW.index(status) if status in STATUS_FLOW else STATUS_FLOW.index(S.IN_TRANSIT)
    for i in range(stage + 1):
        parcel.records.append(TrackingRecord(0, STATUS_FLOW[i], _STAGE_TIMES[i], ""))
    if status not in STATUS_FLOW:
        parcel.records.append(TrackingRecord(0, status, _STAGE_TIMES[stage], ""))
    return parcel


class ParcelRepository:
    def __init__(self, database: Database):
        self.db = database.connection
        if self.db.execute("SELECT COUNT(*) FROM parcels").fetchone()[0] == 0:
            # Посылки, показанные в макетах ЛР5
            for p in (
                _demoParcel("BY123456789", "Иванов И.А.", "г. Брест, ул. Московская, 12",
                            date(2026, 5, 21), date(2026, 5, 23), S.IN_TRANSIT, "Козлов Д.Н."),
                _demoParcel("BY987654321", "Петров А.В.", "г. Брест",
                            date(2026, 5, 18), date(2026, 5, 20), S.ARRIVED),
                _demoParcel("BY123987654", "Пупкин А.А.", "г. Брест",
                            date(2026, 5, 17), date(2026, 5, 19), S.DELIVERED),
                _demoParcel("BY321987654", "Алексеев М.С.", "г. Минск, пр. Независимости, 40",
                            date(2026, 5, 20), date(2026, 5, 22), S.DELAYED),
                _demoParcel("BY421985673", "Сергеев С.С.", "г. Минск, ул. Притыцкого, 8",
                            date(2026, 5, 22), date(2026, 5, 24), S.REGISTERED),
                _demoParcel("BY555120930", "Козлов Д.Н.", "г. Брест, ул. Мясникова, 5",
                            date(2026, 5, 22), date(2026, 5, 25), S.IN_TRANSIT),
            ):
                self.save(p)

    def save(self, parcel: Parcel) -> None:
        values = (parcel.sender, parcel.recipient, parcel.deliveryAddress,
                  parcel.departureDate.isoformat(), parcel.estimatedDeliveryDate.isoformat(),
                  parcel.status.name)
        row = self.db.execute("SELECT id FROM parcels WHERE number = ?", (parcel.number,)).fetchone()
        if row is None:
            cur = self.db.execute(
                "INSERT INTO parcels (number, sender, recipient, delivery_address, departure_date, "
                "estimated_delivery_date, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (parcel.number,) + values)
            parcel.id = cur.lastrowid
        else:
            parcel.id = row["id"]
            self.db.execute(
                "UPDATE parcels SET sender=?, recipient=?, delivery_address=?, departure_date=?, "
                "estimated_delivery_date=?, status=? WHERE number=?", values + (parcel.number,))
        self.db.execute("DELETE FROM tracking_records WHERE parcel_number = ?", (parcel.number,))
        for r in parcel.records:
            cur = self.db.execute(
                "INSERT INTO tracking_records (parcel_number, status, timestamp, description) "
                "VALUES (?, ?, ?, ?)", (parcel.number, r.status.name, r.timestamp.isoformat(), r.description))
            r.id = cur.lastrowid
        self.db.commit()

    def findByNumber(self, parcelNumber: str) -> Optional[Parcel]:
        row = self.db.execute("SELECT * FROM parcels WHERE number = ?", (parcelNumber,)).fetchone()
        if row is None:
            return None
        records = [TrackingRecord(r["id"], S[r["status"]], datetime.fromisoformat(r["timestamp"]),
                                  r["description"])
                   for r in self.db.execute(
                       "SELECT * FROM tracking_records WHERE parcel_number = ? ORDER BY id", (parcelNumber,))]
        return Parcel(id=row["id"], number=row["number"], sender=row["sender"], recipient=row["recipient"],
                      deliveryAddress=row["delivery_address"],
                      departureDate=date.fromisoformat(row["departure_date"]),
                      estimatedDeliveryDate=date.fromisoformat(row["estimated_delivery_date"]),
                      status=S[row["status"]], records=records)

    def update(self, parcel: Parcel) -> None:
        self.save(parcel)


class UserRepository:
    def __init__(self, database: Database):
        self.db = database.connection
        if self.db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            # Учётные записи из макета «Настройки» (ЛР5)
            for login, name, contact, role in (
                ("admin", "Кузьмич Д.С.", "", "Administrator"),
                ("operator1", "Глёза Е.Д.", "", "Operator"),
                ("courier1", "Смирнов П.Л.", "+375 29 111-22-33", "Courier"),
                ("client1", "Иванов И.А.", "", "Client"),
            ):
                self.db.execute("INSERT INTO users (login, name, contact_info, role) VALUES (?, ?, ?, ?)",
                                (login, name, contact, role))
            self.db.commit()

    @staticmethod
    def _user(row) -> Optional[User]:
        if row is None:
            return None
        return ROLE_CLASSES[row["role"]](id=row["id"], name=row["name"], contactInfo=row["contact_info"])

    def save(self, user: User) -> None:
        cur = self.db.execute("INSERT INTO users (name, contact_info, role) VALUES (?, ?, ?)",
                              (user.name, user.contactInfo, type(user).__name__))
        user.id = cur.lastrowid
        self.db.commit()

    def findById(self, userId: int) -> Optional[User]:
        return self._user(self.db.execute("SELECT * FROM users WHERE id = ?", (userId,)).fetchone())

    def findByLogin(self, login: str) -> Optional[User]:
        return self._user(self.db.execute("SELECT * FROM users WHERE login = ?", (login,)).fetchone())

    def update(self, user: User) -> None:
        self.db.execute("UPDATE users SET name = ?, contact_info = ? WHERE id = ?",
                        (user.name, user.contactInfo, user.id))
        self.db.commit()
