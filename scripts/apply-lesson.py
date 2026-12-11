#!/usr/bin/env python3
"""Apply the code blocks of a lesson note to the current directory.

Usage: apply-lesson.py lessons/day-02.md [--lecture N]

A block is applied when a fenced code block directly follows a marker line:
  <!-- file: path/to/file -->    writes the whole file
  <!-- append: path/to/file -->  appends to the file
The fence may be three or more backticks (use four when the file itself contains code blocks).
Lectures are the '## Lecture N' headings; --lecture N applies only that lecture's blocks.
"""
import re
import sys
from pathlib import Path

args = sys.argv[1:]
if not args:
    sys.exit(__doc__)
note = Path(args[0]).read_text()
only = int(args[args.index("--lecture") + 1]) if "--lecture" in args else None

pattern = re.compile(
    r"^## Lecture (\d+)\b|^<!--\s*(file|append):\s*(\S+)\s*-->\s*\n(`{3,})[^\n]*\n(.*?)\n\4",
    re.M | re.S,
)
lecture = 0
for m in pattern.finditer(note):
    if m.group(1):
        lecture = int(m.group(1))
        continue
    if only is not None and lecture != only:
        continue
    kind, path, body = m.group(2), Path(m.group(3)), m.group(5)
    if path.is_absolute() or ".." in path.parts:
        sys.exit(f"Refusing unsafe path: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if kind == "file":
        path.write_text(body + "\n")
    else:
        old = path.read_text() if path.exists() else ""
        if old and not old.endswith("\n"):
            old += "\n"
        path.write_text(old + body + "\n")
    print(f"  lecture {lecture}: {kind} {path}")
