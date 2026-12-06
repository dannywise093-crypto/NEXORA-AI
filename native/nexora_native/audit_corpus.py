"""Audit a prepared corpus and enforce an explicit human approval gate.

The report contains aggregate metadata only; source text is never copied into it.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import datetime
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def script_profile(text: str) -> Counter:
    counts = Counter()
    for char in text:
        if not char.isalpha():
            continue
        name = __import__("unicodedata").name(char, "")
        if "LATIN" in name:
            counts["latin"] += 1
        elif "CYRILLIC" in name:
            counts["cyrillic"] += 1
        elif "ARABIC" in name:
            counts["arabic"] += 1
        elif "HAN" in name or "HIRAGANA" in name or "KATAKANA" in name:
            counts["cjk_or_japanese"] += 1
        elif "DEVANAGARI" in name:
            counts["devanagari"] += 1
        else:
            counts["other"] += 1
    return counts


def audit_corpus(data_path: Path, min_documents: int = 1000, min_sources: int = 10) -> dict:
    source_counts = Counter()
    scripts = Counter()
    lengths = []
    seen = set()
    duplicates = 0
    invalid = 0
    total_chars = 0

    with data_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                invalid += 1
                continue
            if not isinstance(row, dict) or not isinstance(row.get("text"), str) or not row["text"].strip():
                invalid += 1
                continue
            text = row["text"]
            source_id = str(row.get("source_id", "")).strip()
            if not source_id:
                invalid += 1
                continue
            normalized = " ".join(text.casefold().split())
            if normalized in seen:
                duplicates += 1
            seen.add(normalized)
            source_counts[source_id] += 1
            lengths.append(len(text))
            total_chars += len(text)
            scripts.update(script_profile(text))

    documents = sum(source_counts.values())
    unique_sources = len(source_counts)
    largest_source_share = max(source_counts.values(), default=0) / documents if documents else 1.0
    issues = []
    if invalid:
        issues.append("invalid_records_present")
    if duplicates:
        issues.append("duplicate_documents_present")
    if documents < min_documents:
        issues.append("document_count_below_minimum")
    if unique_sources < min_sources:
        issues.append("source_count_below_minimum")
    if largest_source_share > 0.50:
        issues.append("single_source_dominates_corpus")
    if not documents:
        issues.append("empty_corpus")

    return {
        "format": "nexora-corpus-audit-v1",
        "corpus_sha256": sha256(data_path),
        "documents": documents,
        "unique_sources": unique_sources,
        "total_characters": total_chars,
        "average_document_characters": round(sum(lengths) / len(lengths), 2) if lengths else 0,
        "min_document_characters": min(lengths, default=0),
        "max_document_characters": max(lengths, default=0),
        "largest_source_share": round(largest_source_share, 4),
        "script_character_counts": dict(sorted(scripts.items())),
        "invalid_records": invalid,
        "duplicate_documents": duplicates,
        "minimums": {"documents": min_documents, "sources": min_sources},
        "issues": issues,
        "quality_gate_passed": not issues,
        "human_review_required": True,
        "training_eligible": False,
        "note": "Aggregate checks are not proof of legal rights, privacy, factual quality, or language balance. Human review is mandatory.",
    }


def validate_approval(data_path: Path, audit_path: Path, approval_path: Path) -> dict:
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    approval = json.loads(approval_path.read_text(encoding="utf-8"))
    required = ("rights_reviewed", "privacy_reviewed", "quality_reviewed", "attribution_reviewed")
    if audit.get("format") != "nexora-corpus-audit-v1" or not audit.get("quality_gate_passed"):
        raise ValueError("Corpus audit quality gate has not passed")
    if audit.get("corpus_sha256") != sha256(data_path):
        raise ValueError("Audit report does not match the current corpus")
    if approval.get("corpus_sha256") != sha256(data_path):
        raise ValueError("Approval record does not match the current corpus")
    if approval.get("audit_report_sha256") != sha256(audit_path):
        raise ValueError("Approval record does not match the current audit report")
    if approval.get("approved") is not True or any(approval.get(key) is not True for key in required):
        raise ValueError("Approval must explicitly confirm rights, privacy, quality, attribution, and approval")
    if not str(approval.get("reviewer", "")).strip():
        raise ValueError("Approval record must identify a human reviewer")
    timestamp = str(approval.get("reviewed_at", ""))
    try:
        datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("reviewed_at must be an ISO-8601 timestamp") from exc
    return {"approved": True, "reviewer": approval["reviewer"], "reviewed_at": timestamp}


def main():
    parser = argparse.ArgumentParser(description="Audit a prepared NEXORA corpus without exposing its text.")
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("data/corpus-audit.json"))
    parser.add_argument("--min-documents", type=int, default=1000)
    parser.add_argument("--min-sources", type=int, default=10)
    parser.add_argument("--approval-record", type=Path)
    args = parser.parse_args()
    if args.min_documents < 1 or args.min_sources < 1:
        parser.error("minimum document and source counts must be positive")
    report = audit_corpus(args.data, args.min_documents, args.min_sources)
    if args.approval_record:
        try:
            review = validate_approval(args.data, args.output, args.approval_record)
            report["training_eligible"] = True
            report["human_approval"] = review
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            parser.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
