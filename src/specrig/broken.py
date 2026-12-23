"""A service run with other text in place of a file of it, as "What a suite does under a
break" in the protocol's cells.md has it."""

from __future__ import annotations

import json
import os
from importlib.machinery import SourceFileLoader
from pathlib import Path
from types import CodeType


def directory() -> Path | None:
    at = os.environ.get("SPECRIG_BREAK")
    return Path(at) if at else None


def install() -> None:
    at = directory()
    if at is None:
        return
    overlay = json.loads((at / "overlay.json").read_text("utf-8"))
    replace = {os.path.realpath(file): Path(text) for file, text in overlay["Replace"].items()}
    taken = at / "taken"
    if not replace:
        taken.touch()
        return
    plain = SourceFileLoader.get_code

    def get_code(self: SourceFileLoader, fullname: str) -> CodeType | None:
        path = self.get_filename(fullname)
        text = replace.get(os.path.realpath(path))
        if text is None:
            return plain(self, fullname)
        code = self.source_to_code(text.read_bytes(), path)
        taken.touch()
        return code

    SourceFileLoader.get_code = get_code  # type: ignore[method-assign]
