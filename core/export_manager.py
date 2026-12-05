"""Export Manager — streams results to TXT/CSV/JSON without holding everything in memory
twice. Also used by generation itself ("stream large outputs directly to files")."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Callable, Iterable, Iterator

FORMATS = ("txt", "csv", "json")


def export_txt(items: Iterable[str], path: Path, progress: Callable[[int], None] | None = None) -> int:
    n = 0
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for s in items:
            f.write(s)
            f.write("\n")
            n += 1
            if progress and n % 1000 == 0:
                progress(n)
    return n


def export_csv(items: Iterable[str], path: Path, column: str = "value",
               progress: Callable[[int], None] | None = None) -> int:
    n = 0
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow([column])
        for s in items:
            w.writerow([s])
            n += 1
            if progress and n % 1000 == 0:
                progress(n)
    return n


def export_json(items: Iterable[str], path: Path, progress: Callable[[int], None] | None = None) -> int:
    """Streams a JSON array without building the whole list in memory."""
    n = 0
    with open(path, "w", encoding="utf-8") as f:
        f.write("[\n")
        first = True
        for s in items:
            if not first:
                f.write(",\n")
            f.write(json.dumps(s, ensure_ascii=False))
            first = False
            n += 1
            if progress and n % 1000 == 0:
                progress(n)
        f.write("\n]\n")
    return n


EXPORTERS: dict[str, Callable] = {"txt": export_txt, "csv": export_csv, "json": export_json}


def export(items: Iterable[str], path: Path, fmt: str,
           progress: Callable[[int], None] | None = None) -> int:
    fmt = fmt.lower().lstrip(".")
    fn = EXPORTERS.get(fmt)
    if fn is None:
        raise ValueError(f"Unsupported export format '{fmt}'. Use one of: {', '.join(FORMATS)}")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return fn(items, path, progress=progress) if fmt != "csv" else fn(items, path, progress=progress)
