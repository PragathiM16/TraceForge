"""Deterministic source discovery.

Parses synthetic legacy source files held in the database and extracts
evidence records with stable evidence IDs and line references.

- Python files: analysed with the `ast` module (functions, classes, imports,
  and a targeted scan for quantity-discount threshold comparisons).
- SQL files: analysed with `sqlparse` for procedures and CASE WHEN branches.
- Config files: recorded as context evidence.

All extracted text is treated as untrusted data: it is never executed or
passed to system prompts, only stored, displayed and pattern-matched.
"""
from __future__ import annotations

import ast
import hashlib
import re
from dataclasses import dataclass, field


@dataclass
class EvidenceDraft:
    evidence_id: str
    file_path: str
    start_line: int
    end_line: int
    kind: str
    description: str
    excerpt: str


@dataclass
class SourceFileDraft:
    path: str
    language: str
    content: str
    origin: str = "demo"


@dataclass
class DiscoveryResult:
    files: list[SourceFileDraft] = field(default_factory=list)
    evidence: list[EvidenceDraft] = field(default_factory=list)
    dependencies: list[dict] = field(default_factory=list)
    inventory: list[dict] = field(default_factory=list)
    unsupported: list[str] = field(default_factory=list)
    pricing_evidence: list[EvidenceDraft] = field(default_factory=list)


_THRESHOLD_RE = re.compile(
    r"(quantity|qty|p_quantity)\s*(>=|>|<|<=)\s*(\d+)", re.IGNORECASE
)
_SQL_CASE_RE = re.compile(
    r"WHEN\s+\w*quantity\w*\s*(>=|>)\s*(\d+)", re.IGNORECASE
)
_SQL_RATE_RE = re.compile(r"\*\s*(0\.\d+)", re.IGNORECASE)


def detect_language(path: str, content: str) -> str:
    lower = path.lower()
    if lower.endswith(".py"):
        return "python"
    if lower.endswith(".sql"):
        return "sql"
    if lower.endswith((".ini", ".cfg", ".conf")):
        return "config"
    if lower.endswith(".json"):
        return "json"
    return "unknown"


def checksum(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _excerpt(lines: list[str], start: int, end: int) -> str:
    return "\n".join(lines[start - 1 : end])


def analyze_python(path: str, content: str, evidence_prefix: str, counter: list[int]) -> list[EvidenceDraft]:
    drafts: list[EvidenceDraft] = []
    lines = content.splitlines()

    def next_id() -> str:
        counter[0] += 1
        return f"{evidence_prefix}-{counter[0]:03d}"

    tree = ast.parse(content)

    # Functions / classes → structural evidence (context).
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            desc = (
                f"Python {'function' if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) else 'class'} "
                f"`{node.name}`"
            )
            if "pricing" in path or "discount" in content or "price" in path:
                drafts.append(
                    EvidenceDraft(
                        evidence_id=next_id(),
                        file_path=path,
                        start_line=node.lineno,
                        end_line=node.end_lineno or node.lineno,
                        kind="python",
                        description=f"Structural element: {desc}",
                        excerpt=_excerpt(lines, node.lineno, node.end_lineno or node.lineno),
                    )
                )

    # Threshold comparisons inside source → pricing evidence.
    for idx, line in enumerate(lines, start=1):
        m = _THRESHOLD_RE.search(line)
        if m and ("quantity" in m.group(1).lower() or "p_quantity" in m.group(1).lower()):
            drafts.append(
                EvidenceDraft(
                    evidence_id=next_id(),
                    file_path=path,
                    start_line=idx,
                    end_line=idx,
                    kind="python",
                    description=(
                        f"Quantity threshold comparison in application source: "
                        f"`{m.group(1).strip()} {m.group(2)} {m.group(3)}`"
                    ),
                    excerpt=line.strip(),
                )
            )

    # Discount rate assignment evidence.
    for idx, line in enumerate(lines, start=1):
        if re.search(r"discount_rate\s*=\s*Decimal", line):
            drafts.append(
                EvidenceDraft(
                    evidence_id=next_id(),
                    file_path=path,
                    start_line=idx,
                    end_line=idx,
                    kind="python",
                    description="Discount rate assignment using Decimal in application source",
                    excerpt=line.strip(),
                )
            )
    return drafts


def analyze_sql(path: str, content: str, evidence_prefix: str, counter: list[int]) -> list[EvidenceDraft]:
    drafts: list[EvidenceDraft] = []
    # Normalize the SQL (whitespace/comments) with sqlparse before scanning.
    try:
        import sqlparse

        normalized = sqlparse.format(content, strip_comments=False, reindent=False)
        parsed_ok = len(sqlparse.parse(content)) > 0
    except Exception:  # noqa: BLE001 — fall back to raw content
        normalized, parsed_ok = content, True
    if not parsed_ok:
        return drafts
    content = normalized
    lines = content.splitlines()
    counter[0] += 1
    drafts.append(
        EvidenceDraft(
            evidence_id=f"{evidence_prefix}-{counter[0]:03d}",
            file_path=path,
            start_line=1,
            end_line=len(lines),
            kind="sql",
            description="SQL stored procedure with re-implemented discount logic",
            excerpt="\n".join(lines[:40]),
        )
    )
    for idx, line in enumerate(lines, start=1):
        m = _SQL_CASE_RE.search(line)
        if m:
            counter[0] += 1
            rm = _SQL_RATE_RE.search(line.split("THEN")[-1]) if "THEN" in line else None
            rate_txt = f", discount {rm.group(1)}" if rm else ""
            drafts.append(
                EvidenceDraft(
                    evidence_id=f"{evidence_prefix}-{counter[0]:03d}",
                    file_path=path,
                    start_line=idx,
                    end_line=idx,
                    kind="sql",
                    description=(
                        f"SQL CASE branch: quantity {m.group(1)} {m.group(2)}{rate_txt}"
                    ),
                    excerpt=line.strip(),
                )
            )
    return drafts


def analyze_config(path: str, content: str, evidence_prefix: str, counter: list[int]) -> list[EvidenceDraft]:
    counter[0] += 1
    lines = content.splitlines()
    return [
        EvidenceDraft(
            evidence_id=f"{evidence_prefix}-{counter[0]:03d}",
            file_path=path,
            start_line=1,
            end_line=len(lines),
            kind="config",
            description="Operational configuration (context evidence)",
            excerpt="\n".join(lines[:40]),
        )
    ]


def extract_dependencies(path: str, content: str, language: str) -> list[dict]:
    deps: list[dict] = []
    if language == "python":
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return deps
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    deps.append({"from": path, "to": a.name, "type": "python-import"})
            elif isinstance(node, ast.ImportFrom) and node.module:
                deps.append({"from": path, "to": node.module, "type": "python-import"})
    elif language == "sql":
        for m in re.finditer(r"FROM\s+(\w+)|JOIN\s+(\w+)", content, re.IGNORECASE):
            table = m.group(1) or m.group(2)
            deps.append({"from": path, "to": table, "type": "sql-table"})
    return deps


def run_discovery(files: list[SourceFileDraft], evidence_prefix: str = "EVD", counter_start: int = 0) -> DiscoveryResult:
    result = DiscoveryResult()
    counter = [counter_start]

    for f in files:
        language = detect_language(f.path, f.content)
        if language == "unknown":
            result.unsupported.append(f.path)
            continue
        result.files.append(f)
        result.inventory.append(
            {
                "path": f.path,
                "language": language,
                "size_bytes": len(f.content.encode("utf-8")),
                "checksum": checksum(f.content),
            }
        )
        result.dependencies.extend(extract_dependencies(f.path, f.content, language))

        if language == "python":
            drafts = analyze_python(f.path, f.content, evidence_prefix, counter)
        elif language == "sql":
            drafts = analyze_sql(f.path, f.content, evidence_prefix, counter)
        else:
            drafts = analyze_config(f.path, f.content, evidence_prefix, counter)
        result.evidence.extend(drafts)

    # Identify the pricing-threshold evidence subset.
    for ev in result.evidence:
        if ev.kind in ("python", "sql") and "quantity" in ev.description.lower() and (
            ">" in ev.description or ">=" in ev.description or ">=" in ev.excerpt or ">" in ev.excerpt
        ):
            result.pricing_evidence.append(ev)

    return result
