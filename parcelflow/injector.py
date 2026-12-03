"""<<injector>> ApplicationInjector — создаёт (<<create>>) БД, репозитории, сервисы и LogisticsUI."""
from __future__ import annotations

import os
import tkinter as tk

from .repositories import Database, ParcelRepository, UserRepository
from .services import NotificationService, ParcelService, TrackingService, UserService
from .ui import LogisticsUI

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "parcelflow.db")


class ApplicationInjector:
    def createApplication(self) -> None:
        database = Database(DB_PATH)
        parcelRepository = ParcelRepository(database)
        userRepository = UserRepository(database)
        notificationService = NotificationService()
        parcelService = ParcelService(parcelRepository)
        trackingService = TrackingService(parcelRepository, notificationService)
        userService = UserService(userRepository)
        root = tk.Tk()
        LogisticsUI(root, parcelService, trackingService, userService)
        root.mainloop()
