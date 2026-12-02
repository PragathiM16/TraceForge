"""Discovery and knowledge extraction tests."""
import pathlib

from app.discovery import analyzer

LEGACY_DIR = pathlib.Path(__file__).resolve().parents[2] / "legacy_samples" / "pricing"


def _drafts():
    return [
        analyzer.SourceFileDraft(
            path=f"legacy_samples/pricing/{p.name}",
            language=analyzer.detect_language(p.name, ""),
            content=p.read_text(encoding="utf-8"),
        )
        for p in sorted(LEGACY_DIR.glob("*"))
        if p.suffix in (".py", ".sql", ".ini")
    ]


def test_discovery_finds_files_and_evidence():
    result = analyzer.run_discovery(_drafts())
    assert len(result.files) >= 4
    assert len(result.evidence) >= 4
    assert not result.unsupported
    paths = [f.path for f in result.files]
    assert any("order_pricing.py" in p for p in paths)
    assert any("billing_rules.sql" in p for p in paths)


def test_pricing_evidence_has_line_references():
    result = analyzer.run_discovery(_drafts())
    assert result.pricing_evidence, "pricing threshold evidence expected"
    for ev in result.pricing_evidence:
        assert ev.start_line >= 1
        assert ev.evidence_id.startswith("EVD-")


def test_rule_extraction_finds_both_variants():
    result = analyzer.run_discovery(_drafts())
    from app.knowledge import extractor

    ev_dicts = [
        {
            "evidence_id": e.evidence_id, "kind": e.kind, "description": e.description,
            "excerpt": e.excerpt, "file_path": e.file_path, "start_line": e.start_line,
        }
        for e in result.evidence
    ]
    rules = extractor.extract_rules(ev_dicts)
    assert len(rules) == 2
    ops = {r.operator for r in rules}
    assert ops == {">", ">="}


def test_conflict_detected_with_financial_impact():
    result = analyzer.run_discovery(_drafts())
    from app.knowledge import extractor

    ev_dicts = [
        {"evidence_id": e.evidence_id, "kind": e.kind, "description": e.description,
         "excerpt": e.excerpt, "file_path": e.file_path, "start_line": e.start_line}
        for e in result.evidence
    ]
    rules = extractor.extract_rules(ev_dicts)
    conflict = extractor.detect_conflict(rules)
    assert conflict is not None
    assert "100" in conflict.divergence_point
    assert "₹" in conflict.financial_impact


def test_unsupported_files_reported():
    drafts = _drafts() + [analyzer.SourceFileDraft(path="binary.exe", language="unknown", content="MZ\x90\x00")]
    result = analyzer.run_discovery(drafts)
    assert "binary.exe" in result.unsupported
