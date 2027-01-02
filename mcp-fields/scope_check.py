"""Compare two selectors on an abbreviated, synthetic 1C XML document."""
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"m": "http://v8.1c.ru/8.3/MDClasses"}
SAMPLE = Path(__file__).with_name("sample.xml")
DIRECT = "m:ChildObjects/m:Attribute"


def named(items):
    fields = {}
    for item in items:
        key = item.findtext("m:Properties/m:Name", "", NS).strip()
        if not key or key.casefold() in fields:
            raise ValueError("Нет имени или оно повторяется на одном уровне")
        fields[key.casefold()] = (key, item)
    return fields.values()


def scopes(text, *, include_nested=False):
    root = ET.fromstring(text)
    docs = root.findall("m:Document", NS)
    if len(docs) != 1:
        raise ValueError("Ожидался один Document в пространстве MDClasses")
    doc = docs[0]
    # Only used for the negative control. A nested field leaks into the header.
    selector = ".//m:Attribute" if include_nested else DIRECT
    header = [name for name, _ in named(doc.findall(selector, NS))]
    parts = {}
    for key, part in named(doc.findall("m:ChildObjects/m:TabularSection", NS)):
        parts[key] = [name for name, _ in named(part.findall(DIRECT, NS))]
    return {"Шапка": header, "Строки": parts}


def verify(result):
    expected = {"Шапка": ["СкладПолучатель"], "Строки": {"Товары": ["Склад"]}}
    if result != expected:
        raise ValueError("Проверьте, на каком уровне найден реквизит")


if __name__ == "__main__":
    import json
    value = SAMPLE.read_bytes()
    for recursive in (True, False):
        data = scopes(value, include_nested=recursive)
        print("Все потомки" if recursive else "Прямые поля", json.dumps(data, ensure_ascii=False))
        if not recursive:
            verify(data)
