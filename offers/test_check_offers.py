"""Run with python -m unittest discover -s offers."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import check_offers as cli


class OffersTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.left = Path(temp.name, "left.json")
        self.right = Path(temp.name, "right.json")
        self.rows(self.left, ["00042", "Л-17"])
        self.rows(self.right, ["Л-17", "00042"])

    @staticmethod
    def rows(path, ids):
        path.write_text(json.dumps([{"offer_id": code} for code in ids],
                                   ensure_ascii=False), encoding="utf-8-sig")

    def run_check(self, *args):
        out, err = io.StringIO(), io.StringIO()
        paths = args or (str(self.left), str(self.right))
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = cli.main(paths)
        self.assertNotIn(str(self.left.parent), out.getvalue() + err.getvalue())
        return status, out.getvalue(), err.getvalue()

    def test_reordered_bom(self):
        self.assertEqual((0, "unique_before=2 unique_after=2 issues=0\n", ""),
                         self.run_check())

    def test_different_identifiers_are_not_normalized(self):
        self.rows(self.right, ["л-17", "42"])
        status, out, err = self.run_check()
        self.assertEqual((1, ""), (status, err))
        self.assertEqual(2, out.count("missing_after"))
        self.assertEqual(2, out.count("new_after"))
        self.assertNotIn("00042", out)
        self.assertNotIn("л-17", out)

    def test_duplicate_in_both_is_a_problem(self):
        for file in (self.left, self.right):
            self.rows(file, ["x", "y", "x"])
        status, out, _ = self.run_check()
        self.assertEqual(1, status)
        self.assertIn("duplicate_before rows=1,3\n", out)
        self.assertIn("duplicate_after rows=1,3\n", out)
        self.assertIn("issues=2", out)

    def test_examples(self):
        folder = Path(__file__).parent
        result = self.run_check(str(folder / "before.json"), str(folder / "after.json"),
                                "--after-key", "offerId")
        self.assertEqual((1, "missing_after rows=1\nmissing_after rows=3\n"
                             "new_after rows=1\nduplicate_after rows=2,3\n"
                             "unique_before=4 unique_after=3 issues=4\n", ""), result)

    def test_empty_or_wrong_type(self):
        for code in [None, 42, False, {}, [], "", " ", " A", "A ", "A\nB", "X\u200bY"]:
            with self.subTest(code=code):
                self.rows(self.right, ["DO_NOT_ECHO", code])
                status, out, err = self.run_check()
                self.assertEqual((2, ""), (status, out))
                self.assertIn("after: row=2", err)
                self.assertNotIn("DO_NOT_ECHO", err)

    def test_invalid_json_or_missing_field(self):
        for raw, expected in [(b"[", "invalid_json"), (b"\xff", "invalid_json"),
                              (b"{}", "array_required"), (b"[]", "empty_array"),
                              (b"[null]", "object_required"), (b"[{}]", "missing_field"),
                              (b'[{"offer_id":"x","offer_id":"y"}]', "duplicate_json_key"),
                              (b'[{"offer_id":NaN}]', "invalid_number")]:
            with self.subTest(raw=raw):
                self.left.write_bytes(raw)
                status, out, err = self.run_check()
                self.assertEqual((2, ""), (status, out))
                self.assertIn(expected, err)

    def test_size_bound_and_unreadable_file(self):
        self.right.write_bytes(b" " * (cli.MAX_BYTES + 1))
        self.assertEqual((2, "", "after: file_too_large\n"), self.run_check())
        self.assertEqual((2, "", "after: read_error\n"),
                         self.run_check(str(self.left), str(self.right.parent / "absent")))


if __name__ == "__main__":
    unittest.main()
