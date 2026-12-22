"""Policy wording parser: splits markdown files into individually citable clauses."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

CLAUSE_HEADING_RE = re.compile(r"^##\s+([A-Z]+-\d+\.\d+)\s+(.+?)\s*$")


@dataclass(frozen=True)
class PolicyClause:
    """A single parsed policy clause."""

    clause_id: str
    title: str
    text: str
    product: str
    source: str


def parse_policy_wordings(data_dir: str | Path | None = None) -> list[PolicyClause]:
    """Load and parse all policy_wordings/*.md files into PolicyClause records."""
    base = Path(data_dir or os.getenv("DATA_DIR", "./data")) / "policy_wordings"
    if not base.exists():
        raise FileNotFoundError(f"Policy wordings directory not found: {base}")

    clauses: list[PolicyClause] = []
    seen_ids: set[str] = set()

    for md_file in sorted(base.glob("*.md")):
        product = md_file.stem.upper()
        lines = md_file.read_text(encoding="utf-8").splitlines()
        current_id: str | None = None
        current_title: str = ""
        buffer: list[str] = []

        def _flush(
            cid: str | None = current_id,
            ctitle: str = current_title,
            buf: list[str] = buffer,
            prod: str = product,
            src: str = md_file.name,
        ) -> None:
            if cid is not None:
                if cid in seen_ids:
                    raise ValueError(f"Duplicate clause_id detected: {cid}")
                seen_ids.add(cid)
                clauses.append(
                    PolicyClause(
                        clause_id=cid,
                        title=ctitle,
                        text="\n".join(buf).strip(),
                        product=prod,
                        source=src,
                    )
                )

        for line in lines:
            match = CLAUSE_HEADING_RE.match(line)
            if match:
                _flush(current_id, current_title, buffer, product, md_file.name)
                current_id = match.group(1)
                current_title = match.group(2)
                buffer = []
            elif current_id is not None:
                buffer.append(line)
        _flush(current_id, current_title, buffer, product, md_file.name)

    return clauses
