#!/usr/bin/env python3
"""Запуск тестов и измерение покрытия строк без внешних зависимостей.

    python run_tests.py                 # тесты + отчёт о покрытии, порог 90 %
    python run_tests.py --fail-under 95
    python run_tests.py -v              # подробный вывод тестов

Покрытие считается по main.py и пакету parcelflow/ (только стандартная библиотека:
sys.settrace + dis). Код возврата != 0, если тесты упали или покрытие ниже порога.
"""
from __future__ import annotations

import argparse
import dis
import glob
import os
import sys
import threading
import types
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
TARGETS = [os.path.join(ROOT, "main.py")] + sorted(glob.glob(os.path.join(ROOT, "parcelflow", "*.py")))


def executableLines(path: str) -> set:
    with open(path, encoding="utf-8") as f:
        code = compile(f.read(), path, "exec")
    lines, stack = set(), [code]
    while stack:
        current = stack.pop()
        lines.update(line for _, line in dis.findlinestarts(current) if line)
        stack.extend(c for c in current.co_consts if isinstance(c, types.CodeType))
    return lines


def compress(numbers) -> str:
    out, numbers = [], sorted(numbers)
    i = 0
    while i < len(numbers):
        j = i
        while j + 1 < len(numbers) and numbers[j + 1] == numbers[j] + 1:
            j += 1
        out.append(str(numbers[i]) if i == j else f"{numbers[i]}-{numbers[j]}")
        i = j + 1
    return ", ".join(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fail-under", type=float, default=90.0)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()

    sys.path.insert(0, ROOT)
    executed = {os.path.realpath(p): set() for p in TARGETS}
    known = {}

    def resolve(filename):
        if filename not in known:
            real = os.path.realpath(filename)
            known[filename] = real if real in executed else None
        return known[filename]

    def local(frame, event, arg):
        if event == "line":
            executed[resolve(frame.f_code.co_filename)].add(frame.f_lineno)
        return local

    def tracer(frame, event, arg):
        if resolve(frame.f_code.co_filename) is None:
            return None
        executed[resolve(frame.f_code.co_filename)].add(frame.f_lineno)
        return local

    sys.settrace(tracer)
    threading.settrace(tracer)
    try:
        suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"), top_level_dir=ROOT)
        result = unittest.TextTestRunner(verbosity=2 if args.verbose else 1).run(suite)
    finally:
        sys.settrace(None)
        threading.settrace(None)

    print("\nПокрытие строк:")
    print(f"{'Файл':32}{'Строк':>7}{'Пропущено':>11}{'Покрытие':>10}  Не покрыты")
    total = covered = 0
    for path in TARGETS:
        wanted = executableLines(path)
        hit = wanted & executed[os.path.realpath(path)]
        missing = wanted - hit
        total += len(wanted)
        covered += len(hit)
        percent = 100.0 * len(hit) / len(wanted) if wanted else 100.0
        print(f"{os.path.relpath(path, ROOT):32}{len(wanted):>7}{len(missing):>11}{percent:>9.1f}%  {compress(missing)}")
    overall = 100.0 * covered / total if total else 100.0
    print(f"{'ИТОГО':32}{total:>7}{total - covered:>11}{overall:>9.1f}%")

    if not result.wasSuccessful():
        print("\nТесты НЕ прошли.")
        return 1
    if overall < args.fail_under:
        print(f"\nПокрытие {overall:.1f}% ниже порога {args.fail_under:.0f}%.")
        return 2
    print(f"\nОК: все тесты прошли, покрытие {overall:.1f}% (порог {args.fail_under:.0f}%).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
