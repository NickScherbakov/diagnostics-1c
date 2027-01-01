"""Проверка учебной матрицы YAxUnit из двух числовых параметров, без запуска 1С."""
import re
import sys
from pathlib import Path

CASES = {499999: 0, 500000: 5, 500001: 5, 999999: 5, 1000000: 10, 1000001: 10}
PAIR = re.compile(r"\.СПараметрами\s*\(\s*([0-9]{1,9})(?:\.([0-9]{1,2}))?\s*,\s*([0-9]{1,3})\s*\);?", re.I)


def check(text):
    seen = set()
    errors = []
    for number, line in enumerate(text.splitlines(), 1):
        code = line.split("//", 1)[0].strip()
        if not code:
            continue
        pair = PAIR.fullmatch(code)
        if not pair:
            errors.append(f"Строка {number}. Ожидалась одна пара .СПараметрами(сумма, ставка)")
            continue
        rub, kop, rate = pair.groups()
        amount = int(rub) * 100 + int((kop or "").ljust(2, "0"))
        label = f"{amount // 100},{amount % 100:02d}"
        if amount in seen:
            errors.append(f"Строка {number}. Сумма {label} повторяется")
        seen.add(amount)
        if amount not in CASES:
            errors.append(f"Строка {number}. Сумма {label} вне шести контрольных точек")
        elif CASES[amount] != int(rate):
            errors.append(f"Строка {number}. Для {label} ожидается ставка {CASES[amount]}%")
    for amount in sorted(CASES.keys() - seen):
        errors.append(f"Нет проверки {amount // 100},{amount % 100:02d} ₽ со ставкой {CASES[amount]}%")
    return errors


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Укажите файл фрагмента .СПараметрами в UTF-8")
    try:
        problems = check(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError):
        sys.exit("Не удалось прочитать файл UTF-8")
    print("\n".join(problems) if problems else "Шесть пар совпали с условием задачи. Исполнение кода в 1С не проверялось.")
    sys.exit(int(bool(problems)))
