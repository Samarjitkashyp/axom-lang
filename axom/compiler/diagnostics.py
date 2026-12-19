from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class CompilerDiagnostic:
    stage: str  # "lexer" | "parser" | "semantic" | "transpiler" | "optimizer"
    level: str  # "error" | "warning"
    message: str
    line: int = 0
    col: int = 0
    file: Optional[str] = None

    def format(self) -> str:
        loc_parts = []
        if self.file:
            loc_parts.append(self.file)
        if self.line:
            loc_parts.append(f"Line {self.line}" + (f", Col {self.col}" if self.col else ""))
        loc = f"[{' | '.join(loc_parts)}] " if loc_parts else ""
        return f"[{self.stage}] {loc}{self.level.upper()}: {self.message}"


def format_diagnostic(
    stage: str,
    level: str,
    message: str,
    line: int = 0,
    col: int = 0,
    file: Optional[str] = None,
) -> str:
    return CompilerDiagnostic(
        stage=stage,
        level=level,
        message=message,
        line=line,
        col=col,
        file=file,
    ).format()
