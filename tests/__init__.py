"""Тесты ParcelFlow. Подмена tkinter ставится до импорта parcelflow.ui."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tests import fake_tk  # noqa: E402

fake_tk.install()
