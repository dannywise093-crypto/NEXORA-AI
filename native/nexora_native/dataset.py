"""Prepare auditable, permission-checked JSONL training corpora.

Input records must contain text, source_id, license, and rights_confirmed=true.
The pipeline deliberately fails closed for unknown licenses and likely sensitive data.
Rejected text is never copied into reports or logs.
"""
import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

ALLOWED_LICENSES = {
    "CC0-1.0", "CC-BY-4.0", "PUBLIC-DOMAIN",
    "EXPLICIT-TRAINING-PERMISSION",
}
SENSITIVE_PATTERNS = [
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", re.I),
    re.compile(r"\b(?:api[_ -]?key|secret[_ -]?key|access[_ -]?token|password)\s*[:=]\s*\S+", re.I),
    re.compile(r"\b[A-Za-z0-9_]{20,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    re.compile(r"(?<!\w)(?:\+?\d[\d ()-]{8,}\d)(?!\w)"),
]

def normalized_key(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())

def sensitive_reason(text: str) -> str | None:
    for pattern in SENSITIVE_PATTERNS:
        if pattern.search(text):
            return "possible_sensitive_or_personal_data"
    return None

def prepare(input_path: Path, output_path: Path, manifest_path: Path,
            min_chars: int = 40, max_chars: int = 20000) -> dict:
    counts = Counter()
    seen = set()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    source_hash = hashlib.sha256(input_path.read_bytes()).hexdigest()
    accepted_hash = hashlib.sha256()
    with input_path.open("r", encoding="utf-8") as src, output_path.open("w", encoding="utf-8") as dst:
        for line_no, line in enumerate(src, 1):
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
            text = row.get("text")
            if not isinstance(text, str) or not text.strip():
                counts["missing_text"] += 1
                continue
            license_id = str(row.get("license", "")).strip().upper()
            if license_id not in ALLOWED_LICENSES or row.get("rights_confirmed") is not True:
                counts["rights_not_verified"] += 1
                continue
            if not str(row.get("source_id", "")).strip():
                counts["missing_source_id"] += 1
                continue
            text = unicodedata.normalize("NFC", text).strip()
            if len(text) < min_chars:
                counts["too_short"] += 1
                continue
            if len(text) > max_chars:
                counts["too_long"] += 1
                continue
            reason = sensitive_reason(text)
            if reason:
                counts[reason] += 1
                continue
            key = normalized_key(text)
            if key in seen:
                counts["duplicate"] += 1
                continue
            seen.add(key)
            clean = {
                "text": text,
                "source_id": str(row["source_id"]).strip(),
                "license": license_id,
                "source_url": str(row.get("source_url", "")).strip(),
                "attribution": str(row.get("attribution", "")).strip(),
            }
            serialized = json.dumps(clean, ensure_ascii=False, sort_keys=True) + "\n"
            dst.write(serialized)
            accepted_hash.update(serialized.encode("utf-8"))
            counts["accepted"] += 1
    if counts["accepted"] == 0:
        output_path.unlink(missing_ok=True)
        raise ValueError("No records passed validation; review rights metadata and corpus quality.")
    manifest = {
        "format": "nexora-training-corpus-manifest-v1",
        "source_file_sha256": source_hash,
        "prepared_file_sha256": accepted_hash.hexdigest(),
        "records": dict(sorted(counts.items())),
        "license_policy": sorted(ALLOWED_LICENSES),
        "filters": ["explicit_rights_confirmation", "source_id_required", "exact_normalized_deduplication",
                    "length_bounds", "basic_sensitive-data_screening"],
        "warning": "Automated screening is imperfect. A human must review rights, provenance, privacy, and quality before training.",
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

def main():
    parser = argparse.ArgumentParser(description="Prepare a provenance-tracked NEXORA training corpus.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--min-chars", type=int, default=40)
    parser.add_argument("--max-chars", type=int, default=20000)
    args = parser.parse_args()
    if args.min_chars < 1 or args.max_chars < args.min_chars:
        parser.error("invalid character bounds")
    print(json.dumps(prepare(args.input, args.output, args.manifest, args.min_chars, args.max_chars), indent=2))

if __name__ == "__main__":
    main()
