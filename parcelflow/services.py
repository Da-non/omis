"""Слой бизнес-логики: ParcelService, TrackingService, UserService, NotificationService."""
from __future__ import annotations

import random
from datetime import datetime
from typing import List, Optional

from .entities import Notification, Parcel, ParcelStatus, TrackingRecord, User
from .repositories import ParcelRepository, UserRepository


class NotificationService:
    def createNotification(self, parcelNumber: str, message: str) -> Notification:
        return Notification(0, message, datetime.now())

    def sendNotification(self, notification: Notification) -> None:
        pass


class ParcelService:
    def __init__(self, parcelRepository: ParcelRepository):
        self.parcelRepository = parcelRepository

    def registerParcel(self, parcel: Parcel) -> None:
        if not parcel.number:
            parcel.number = "BY" + str(random.randint(10 ** 8, 10 ** 9 - 1))
        parcel.status = ParcelStatus.REGISTERED
        self.parcelRepository.save(parcel)

    def findParcel(self, parcelNumber: str) -> Optional[Parcel]:
        return self.parcelRepository.findByNumber(parcelNumber)

    def updateParcelStatus(self, parcelNumber: str, status: ParcelStatus) -> None:
        parcel = self.parcelRepository.findByNumber(parcelNumber)
        if parcel is not None:
            parcel.status = status
            self.parcelRepository.update(parcel)


class TrackingService:
    def __init__(self, parcelRepository: ParcelRepository, notificationService: NotificationService):
        self.parcelRepository = parcelRepository
        self.notificationService = notificationService

    def getCurrentStatus(self, parcelNumber: str) -> Optional[ParcelStatus]:
        parcel = self.parcelRepository.findByNumber(parcelNumber)
        return parcel.status if parcel else None

    def getMovementHistory(self, parcelNumber: str) -> List[TrackingRecord]:
        parcel = self.parcelRepository.findByNumber(parcelNumber)
        return list(parcel.records) if parcel else []

    def addTrackingRecord(self, parcelNumber: str, status: ParcelStatus, description: str) -> None:
        parcel = self.parcelRepository.findByNumber(parcelNumber)
        if parcel is None:
            return
        parcel.records.append(TrackingRecord(len(parcel.records) + 1, status, datetime.now(), description))
        self.parcelRepository.update(parcel)
        notification = self.notificationService.createNotification(
            parcelNumber, f"Посылка {parcelNumber}: {status.value}")
        self.notificationService.sendNotification(notification)


class UserService:
    def __init__(self, userRepository: UserRepository):
        self.userRepository = userRepository

    def authenticate(self, login: str, password: str) -> Optional[User]:
        # Проверка пароля не реализована (внутренняя логика отсутствует)
        return self.userRepository.findByLogin(login)

    def checkAccess(self, userId: int, operation: str) -> bool:
        return self.userRepository.findById(userId) is not None

    def manageUser(self, userId: int, operation: str) -> None:
        pass
