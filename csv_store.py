import csv
from pathlib import Path
from typing import Iterable, Mapping


def ensure_csv(path: str | Path, fieldnames: Iterable[str]) -> None:
    csv_path = Path(path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    if not csv_path.exists():
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(fieldnames))
            writer.writeheader()
        return

    with csv_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        existing = reader.fieldnames or []
        rows = list(reader)

    needed = list(fieldnames)
    if existing == needed:
        return

    for row in rows:
        for field in needed:
            row.setdefault(field, "")

    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=needed)
        writer.writeheader()
        writer.writerows(rows)


def read_rows(path: str | Path) -> list[dict]:
    csv_path = Path(path)
    if not csv_path.exists():
        return []
    with csv_path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def append_row(path: str | Path, fieldnames: Iterable[str], row: Mapping) -> None:
    ensure_csv(path, fieldnames)
    with Path(path).open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(fieldnames))
        writer.writerow({field: row.get(field, "") for field in fieldnames})


def write_rows(path: str | Path, fieldnames: Iterable[str], rows: Iterable[Mapping]) -> None:
    fields = list(fieldnames)
    ensure_csv(path, fields)
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows([{field: row.get(field, "") for field in fields} for row in rows])
