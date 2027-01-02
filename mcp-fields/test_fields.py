import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from scope_check import NS, SAMPLE, scopes, verify


class ScopeTest(unittest.TestCase):
    def setUp(self):
        self.xml = SAMPLE.read_text(encoding="utf-8")

    def test_header_and_rows(self):
        result = scopes(self.xml)
        verify(result)
        self.assertNotIn("Склад", result["Шапка"])
        self.assertEqual(result["Строки"]["Товары"], ["Склад"])

    def test_recursive_selector_fails(self):
        wrong = scopes(self.xml, include_nested=True)
        self.assertIn("Склад", wrong["Шапка"])
        with self.assertRaises(ValueError):
            verify(wrong)

    def test_same_name_different_scopes(self):
        result = scopes(self.xml.replace("СкладПолучатель", "Склад"))
        self.assertEqual(result["Шапка"], ["Склад"])
        self.assertEqual(result["Строки"]["Товары"], ["Склад"])

    def test_each_part_has_its_own_key(self):
        xml = self.xml.replace("Товары", "Шапка")
        self.assertEqual(scopes(xml)["Строки"]["Шапка"], ["Склад"])

    def test_missing_or_duplicate_name(self):
        with self.assertRaises(ValueError):
            scopes(self.xml.replace("СкладПолучатель", "  "))
        root = ET.fromstring(self.xml)
        container = root.find("m:Document/m:ChildObjects", NS)
        attr = container.find("m:Attribute", NS)
        container.append(ET.fromstring(ET.tostring(attr)))
        with self.assertRaises(ValueError):
            scopes(ET.tostring(root))

    def test_wrong_namespace(self):
        with self.assertRaises(ValueError):
            scopes(self.xml.replace(NS["m"], "urn:other"))

    def test_onescript_example_uses_same_data(self):
        code = Path(__file__).with_name("check.os").read_text(encoding="utf-8")
        data = code.split('ТекстJSON = "', 1)[1].split('";', 1)[0].replace('""', '"')
        self.assertEqual(json.loads(data), scopes(self.xml))


if __name__ == "__main__":
    unittest.main()
