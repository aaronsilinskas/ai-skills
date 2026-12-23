"""Commit hooks for the comments-backpressure rules, run by pre-commit on the files it names.

section-banners refuses a comment that is only a rule of ten or more - or =, or a titled one-line
banner such as `--- name ---`. work-tracking refuses a comment that says "later ticket", "issue N"
or a bare issue number such as #12; owner/repo#N, issue URLs, HTML entities such as &#39; and hex
colours with a letter, such as #ff0000, pass. An all-digit colour such as #333 is refused, since
it looks the same as an issue number.

Only comments are read, never strings or code: Python's through its tokenizer, and whole-line
comments by their prefix in shell, YAML and TOML (#), C-family languages, JavaScript, TypeScript,
Kotlin and Rust (//), and SQL and Lua (--). A comment after code on the same line is read only in
Python, since telling it from a string needs the language's own tokenizer. A line that starts with
the prefix is read as a comment even inside a shell here-document or a YAML block scalar. Files of
other languages, files that are not UTF-8 text and Python the tokenizer can't read are skipped.
"""

from __future__ import annotations

import argparse
import io
import re
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path, PurePath
from typing import Callable, Iterator, Optional

PYTHON = (".py", ".pyi")

LINE_PREFIX = {
    **dict.fromkeys((".sh", ".bash", ".zsh", ".yaml", ".yml", ".toml"), "#"),
    **dict.fromkeys(
        (
            *(".c", ".h", ".cc", ".cpp", ".cxx", ".hh", ".hpp", ".cs", ".java", ".go", ".swift"),
            *(".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"),
            *(".kt", ".kts", ".rs"),
        ),
        "//",
    ),
    **dict.fromkeys((".sql", ".lua"), "--"),
}


@dataclass(frozen=True)
class Comment:
    line: int
    text: str
    """The comment as written, its prefix included, stripped of surrounding whitespace."""
    prefix: str

    @property
    def body(self) -> str:
        return self.text[len(self.prefix) :].strip()


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule: str
    match: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.rule} {self.match}"


def read_text(name: str) -> Optional[str]:
    """The file's text, or None when it is not UTF-8 text or can't be read."""
    try:
        return Path(name).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return None


def python_comments(source: str) -> Iterator[Comment]:
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, SyntaxError):
        return
    for token in tokens:
        if token.type == tokenize.COMMENT:
            yield Comment(token.start[0], token.string.strip(), "#")


def comments(name: str) -> Iterator[Comment]:
    suffix = PurePath(name).suffix.lower()
    if suffix not in PYTHON and suffix not in LINE_PREFIX:
        return
    text = read_text(name)
    if text is None:
        return
    if suffix in PYTHON:
        yield from python_comments(text)
        return
    prefix = LINE_PREFIX[suffix]
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith(prefix):
            yield Comment(number, line.strip(), prefix)


BANNER_RULE = re.compile(r"[-=]{10,}")
TITLED_BANNER = re.compile(r"[-=]{3,}\s*[^-=\s].*?\s*[-=]{3,}")


def banners(comment: Comment) -> Iterator[str]:
    # The whole text is tried as well as the body, since a `--` prefix is itself part of a rule.
    if any(
        pattern.fullmatch(text)
        for pattern in (BANNER_RULE, TITLED_BANNER)
        for text in (comment.body, comment.text)
    ):
        yield comment.text


WORK_REFERENCE = re.compile(
    r"\blater tickets?\b|\bissue\s+#?\d+\b|(?<![\w/.&-])#\d+\b", re.IGNORECASE
)


def work_references(comment: Comment) -> Iterator[str]:
    # The text, not the body, so a Python comment that opens with a number keeps its hash.
    for match in WORK_REFERENCE.finditer(comment.text):
        yield match.group()


@dataclass(frozen=True)
class Rule:
    label: str
    matches: Callable[[Comment], Iterator[str]]
    fix: str


RULES = {
    "section-banners": Rule(
        "section banner",
        banners,
        "delete the banner; if the file needs sections, split it into modules or functions",
    ),
    "work-tracking": Rule(
        "work-tracking reference",
        work_references,
        "say what the code does now, and keep the history in the commit or PR; where a link is "
        "needed, use owner/repo#N or the issue's URL",
    ),
}


def findings(rule: Rule, names: list[str]) -> Iterator[Finding]:
    for name in names:
        for comment in comments(name):
            for match in rule.matches(comment):
                yield Finding(name, comment.line, rule.label, match)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Refuse comments that break a comments-backpressure rule."
    )
    parser.add_argument("rule", choices=sorted(RULES))
    parser.add_argument("files", nargs="*", help="the files to check, as pre-commit passes them")
    args = parser.parse_args(argv)
    rule = RULES[args.rule]
    found = list(findings(rule, args.files))
    if not found:
        return 0
    offending_lines = {(finding.path, finding.line) for finding in found}
    lines = [f"{args.rule}: {len(offending_lines)} line(s) break its rule:"]
    lines += [f"  {finding}" for finding in found]
    lines.append(f"  fix: {rule.fix}")
    print("\n".join(lines), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
