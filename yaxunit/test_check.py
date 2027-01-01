from pathlib import Path
import unittest
from check import check

TASK = Path(__file__).with_name("task.txt").read_text(encoding="utf-8")
FIXED = TASK.replace("10000.01", "10000", 1)


class MatrixTest(unittest.TestCase):
    def test_duplicate_hides_threshold(self):
        self.assertEqual(check(TASK), ["Строка 6. Сумма 10000,01 повторяется",
                                       "Нет проверки 10000,00 ₽ со ставкой 10%"])

    def test_six_points(self):
        self.assertEqual(check(FIXED), [])
        self.assertEqual(check(FIXED.replace("5000,", "5000.00,") + "// конец"), [])

    def test_wrong_rate(self):
        self.assertEqual(len(check(FIXED.replace("5000, 5", "5000, 0"))), 1)

    def test_no_rounding_or_code_execution(self):
        for bad in ("5000.001", "5000,00", "5000 + 0", "А", "-5"):
            self.assertEqual(len(check(FIXED.replace("5000, 5", bad + ", 5"))), 2)
        self.assertEqual(len(check("")), 6)
