"""Compare two local, anonymized 1C offer snapshots. Python 3.9+, MIT."""
import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

MAX_BYTES = 8 * 1024 * 1024


class InvalidSnapshot(ValueError):
    """An error message safe to show without printing data or file paths."""


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InvalidSnapshot("duplicate_json_key")
        obj[key] = value
    return obj


def invalid_constant(_):
    raise InvalidSnapshot("invalid_number")


def snapshot(path: Path, key: str) -> dict[str, list[int]]:
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise InvalidSnapshot("file_too_large")
    rows = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                      parse_constant=invalid_constant)
    if not isinstance(rows, list):
        raise InvalidSnapshot("array_required")
    if not rows:
        raise InvalidSnapshot("empty_array")
    by_id = defaultdict(list)
    for line, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise InvalidSnapshot(f"row={line} object_required")
        if key not in row:
            raise InvalidSnapshot(f"row={line} missing_field")
        code = row[key]
        if not isinstance(code, str):
            raise InvalidSnapshot(f"row={line} string_required")
        if not code.strip():
            raise InvalidSnapshot(f"row={line} blank_code")
        if code != code.strip():
            raise InvalidSnapshot(f"row={line} padding")
        if not code.isprintable():
            raise InvalidSnapshot(f"row={line} non_printable")
        by_id[code].append(line)
    return dict(by_id)


def discrepancies(before: dict[str, list[int]], after: dict[str, list[int]]):
    for code, positions in before.items():
        if len(positions) > 1:
            yield "duplicate_before", positions
        if code not in after:
            yield "missing_after", positions
    for code, positions in after.items():
        if len(positions) > 1:
            yield "duplicate_after", positions
        if code not in before:
            yield "new_after", positions


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--before-key", default="offer_id")
    parser.add_argument("--after-key", default="offer_id")
    args = parser.parse_args(argv)
    tables = []
    for side, path, key in (("before", args.before, args.before_key),
                             ("after", args.after, args.after_key)):
        try:
            tables.append(snapshot(path, key))
        except InvalidSnapshot as error:
            print(f"{side}: {error}", file=sys.stderr)
            return 2
        except OSError:
            print(f"{side}: read_error", file=sys.stderr)
            return 2
        except (ValueError, RecursionError):
            print(f"{side}: invalid_json", file=sys.stderr)
            return 2
    issues = 0
    for issue, positions in discrepancies(*tables):
        print(f"{issue} rows={','.join(map(str, positions))}")
        issues += 1
    print(f"unique_before={len(tables[0])} unique_after={len(tables[1])} issues={issues}")
    return int(issues > 0)


if __name__ == "__main__":
    sys.exit(main())
