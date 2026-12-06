"""Fail-closed Phase 4 audit for NEXORA Free corpus intake.

This tool does not download datasets or grant rights. It only accepts records
whose source, exact revision, split, license, and human approval are already
recorded in the source registry. Reports contain aggregate counts only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from .dataset import sensitive_reason

ALLOWED_SPLITS = {"train", "validation", "test"}
MIN_CHARS = 40
MAX_CHARS = 20_000


def load_registry(path: Path) -> dict[str, dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("model_id") != "nexora-free" or payload.get("phase") != 4:
        raise ValueError("Registry is not the NEXORA Free Phase 4 registry")
    entries = payload.get("sources")
    if not isinstance(entries, list):
        raise ValueError("Registry sources must be a list")
    result: dict[str, dict[str, Any]] = {}
    for item in entries:
        if not isinstance(item, dict):
            continue
        source_id = str(item.get("source_id", "")).strip()
        if source_id:
            if source_id in result:
                raise ValueError("Registry contains duplicate source_id values")
            result[source_id] = item
    return result


def normalized_hash(text: str) -> str:
    normalized = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def audit(input_path: Path, registry_path: Path, output_path: Path,
          report_path: Path) -> dict[str, Any]:
    registry = load_registry(registry_path)
    counts: Counter[str] = Counter()
    seen: set[str] = set()
    accepted: list[dict[str, str]] = []
    source_counts: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()
    category_counts: Counter[str] = Counter()

    with input_path.open("r", encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                counts["blank"] += 1
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                counts["invalid_json"] += 1
                continue
            if not isinstance(row, dict):
                counts["invalid_record"] += 1
                continue

            source_id = str(row.get("source_id", "")).strip()
            source = registry.get(source_id)
            if not source:
                counts["unknown_or_unregistered_source"] += 1
                continue
            if source.get("status") != "approved" or source.get("rights_confirmed") is not True:
                counts["source_not_human_approved"] += 1
                continue

            approved_revision = str(source.get("approved_revision", "")).strip()
            record_revision = str(row.get("source_revision", "")).strip()
            if not approved_revision or record_revision != approved_revision:
                counts["revision_not_approved"] += 1
                continue

            split = str(row.get("split", "")).strip().lower()
            approved_splits = source.get("approved_splits", [])
            if split not in ALLOWED_SPLITS or split not in approved_splits:
                counts["split_not_approved"] += 1
                continue

            license_id = str(row.get("license", "")).strip().upper()
            if license_id != str(source.get("declared_license", "")).strip().upper():
                counts["license_mismatch"] += 1
                continue

            text = row.get("text")
            if not isinstance(text, str) or not text.strip():
                counts["missing_text"] += 1
                continue
            text = unicodedata.normalize("NFC", text).strip()
            if len(text) < MIN_CHARS:
                counts["too_short"] += 1
                continue
            if len(text) > MAX_CHARS:
                counts["too_long"] += 1
                continue
            if sensitive_reason(text):
                counts["possible_sensitive_or_personal_data"] += 1
                continue

            category = str(row.get("category", "")).strip()
            if not category or category not in source.get("coverage", []):
                counts["category_not_approved"] += 1
                continue

            digest = normalized_hash(text)
            if digest in seen:
                counts["duplicate"] += 1
                continue
            seen.add(digest)
            accepted.append({
                "text": text,
                "source_id": source_id,
                "license": license_id,
                "source_revision": record_revision,
                "split": split,
                "category": category,
                "source_url": str(source.get("url", "")).strip(),
                "attribution": str(source.get("attribution_requirements", "")).strip(),
            })
            counts["accepted"] += 1
            source_counts[source_id] += 1
            split_counts[split] += 1
            category_counts[category] += 1

    if not accepted:
        output_path.unlink(missing_ok=True)
        raise ValueError("No records passed the approval and quality gates; no corpus was written")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in accepted)
    output_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    # Atomic replacement avoids leaving a partially written prepared corpus.
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output_path.parent,
                                     delete=False) as temporary:
        temporary.write(serialized)
        temp_name = temporary.name
    Path(temp_name).replace(output_path)

    report = {
        "format": "nexora-free-phase4-audit-v1",
        "model_id": "nexora-free",
        "input_sha256": hashlib.sha256(input_path.read_bytes()).hexdigest(),
        "prepared_sha256": output_hash,
        "counts": dict(sorted(counts.items())),
        "accepted_by_source": dict(sorted(source_counts.items())),
        "accepted_by_split": dict(sorted(split_counts.items())),
        "accepted_by_category": dict(sorted(category_counts.items())),
        "training_authorized": False,
        "warning": "This report is an automated quality/provenance gate, not legal advice or final corpus approval. A human must review the prepared sample and separately authorize training.",
    }
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit NEXORA Free Phase 4 JSONL intake.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.input, args.registry, args.output, args.report)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
