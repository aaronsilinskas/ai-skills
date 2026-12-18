"""prose-marks commit hook: refuse em dashes and curly quotes in Markdown, the marks that give
prose away as machine-written; en dashes stay allowed, for ranges.

Run it as `python3 prose_marks.py [files...]`, as pre-commit passes them. It needs only the
standard library. Files that are not Markdown, or can't be read as UTF-8 text, are skipped.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

MARKDOWN = (".md", ".markdown")

MARKS = {
    "\u2014": "em dash",
    "\u2018": "left single quote",
    "\u2019": "right single quote",
    "\u201c": "left double quote",
    "\u201d": "right double quote",
}

FIX = (
    "replace each mark with a plain one: a comma, colon, parentheses or a hyphen for an em dash,"
    " straight quotes for curly ones"
)


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    description: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: prose mark {self.description}"


def read_text(name: str) -> Optional[str]:
    try:
        return Path(name).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def findings(names: list[str]) -> list[Finding]:
    found = []
    for name in names:
        if Path(name).suffix.lower() not in MARKDOWN or (text := read_text(name)) is None:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for mark, label in MARKS.items():
                if mark in line:
                    found.append(Finding(name, number, f"{label} (U+{ord(mark):04X})"))
    return found


def main(names: list[str]) -> int:
    found = findings(names)
    if not found:
        return 0
    lines = len({(finding.path, finding.line) for finding in found})
    print(f"prose-marks: {lines} line(s) break its rule:", file=sys.stderr)
    for finding in found:
        print(f"  {finding}", file=sys.stderr)
    print(f"  fix: {FIX}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
