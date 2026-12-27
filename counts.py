"""Compare two headerless TSV exports, preserving duplicates and leading zeros."""
import argparse
from collections import Counter
from pathlib import Path
import sys


def read_rows(path, width=None):
    counts = Counter()
    with path.open(encoding="utf-8-sig") as stream:
        for n, line in enumerate(stream, 1):
            line = line.rstrip("\n")
            if not line:
                continue
            row = tuple(line.split("\t"))
            if width is None:
                width = len(row)
            if len(row) != width:
                raise ValueError(f"{path}:{n}: ожидалось полей {width}, получено {len(row)}")
            counts[row] += 1
    return counts, width


def main():
    cli = argparse.ArgumentParser(description="Сравнить две выгрузки 1С в формате TSV без шапки")
    cli.add_argument("before", type=Path)
    cli.add_argument("after", type=Path)
    args = cli.parse_args()
    try:
        left, width = read_rows(args.before)
        right, _ = read_rows(args.after, width)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    if left == right:
        print("Различий нет")
        return 0
    print("Было", "Стало", "Строка", sep="\t")
    for key in sorted(left.keys() | right.keys()):
        if left[key] != right[key]:
            print(left[key], right[key], *key, sep="\t")
    return 1


if __name__ == "__main__":
    sys.exit(main())
