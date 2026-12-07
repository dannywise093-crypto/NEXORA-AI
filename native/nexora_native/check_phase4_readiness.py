"""Read-only Phase 4 readiness gate for NEXORA Free.

This tool checks governance metadata and corpus artifact integrity. It never
approves sources, edits manifests, or grants training authorization.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def assess(manifest_path: Path, registry_path: Path, repo_root: Path) -> dict[str, Any]:
    manifest = _load(manifest_path)
    registry = _load(registry_path)
    blockers: list[str] = []

    if manifest.get("model_id") != "nexora-free" or manifest.get("phase") != 4:
        blockers.append("dataset manifest is not NEXORA Free Phase 4")
    if registry.get("model_id") != "nexora-free" or registry.get("phase") != 4:
        blockers.append("source registry is not NEXORA Free Phase 4")

    registry_sources = {
        item.get("source_id"): item
        for item in registry.get("sources", [])
        if isinstance(item, dict) and item.get("source_id")
    }
    manifest_sources = {
        item.get("source_id"): item
        for item in manifest.get("sources", [])
        if isinstance(item, dict) and item.get("source_id")
    }
    if set(registry_sources) != set(manifest_sources):
        blockers.append("manifest and source registry source IDs do not match")

    approved_coverage: set[str] = set()
    approved_sources: list[str] = []
    for source_id, entry in registry_sources.items():
        manifest_entry = manifest_sources.get(source_id)
        if not manifest_entry:
            continue
        approved = (
            entry.get("status") == "approved"
            and entry.get("rights_confirmed") is True
            and bool(str(entry.get("approved_revision", "")).strip())
            and bool(entry.get("approved_splits"))
            and bool(str(entry.get("attribution_requirements", "")).strip())
            and manifest_entry.get("decision") == "approved"
            and manifest_entry.get("rights_confirmed") is True
        )
        if approved:
            if entry.get("declared_license") != manifest_entry.get("license_id"):
                blockers.append(f"{source_id}: license differs between registry and manifest")
                continue
            approved_sources.append(source_id)
            approved_coverage.update(entry.get("coverage", []))
        else:
            blockers.append(f"{source_id}: source approval or required evidence is incomplete")

    targets = set(manifest.get("coverage_targets", []))
    missing_coverage = sorted(targets - approved_coverage)
    if missing_coverage:
        blockers.append("coverage targets missing approved sources: " + ", ".join(missing_coverage))

    approvals = manifest.get("approvals", {})
    for key in ("rights_review", "privacy_review", "quality_review"):
        if approvals.get(key) != "approved":
            blockers.append(f"{key} is not approved")
    if approvals.get("final_corpus_approval") != "approved":
        blockers.append("final corpus approval is not approved")

    artifacts = manifest.get("corpus_artifacts", {})
    prepared_name = artifacts.get("prepared_jsonl")
    expected_hash = str(artifacts.get("prepared_sha256") or "").strip()
    expected_count = artifacts.get("record_count")
    if not prepared_name:
        blockers.append("prepared corpus artifact is not recorded")
    else:
        artifact_path = (repo_root / str(prepared_name)).resolve()
        if not artifact_path.is_relative_to(repo_root.resolve()):
            blockers.append("prepared corpus path escapes repository root")
        elif not artifact_path.is_file():
            blockers.append("prepared corpus artifact does not exist at the recorded path")
        else:
            actual_hash = hashlib.sha256(artifact_path.read_bytes()).hexdigest()
            if not expected_hash or actual_hash != expected_hash:
                blockers.append("prepared corpus SHA-256 is missing or mismatched")
            actual_count = sum(1 for line in artifact_path.open(encoding="utf-8") if line.strip())
            if not isinstance(expected_count, int) or actual_count != expected_count:
                blockers.append("prepared corpus record count is missing or mismatched")

    if manifest.get("training_authorized") is not True:
        blockers.append("training_authorized is not explicitly true")

    return {
        "format": "nexora-free-phase4-readiness-v1",
        "model_id": "nexora-free",
        "phase": 4,
        "phase4_complete": not blockers,
        "training_authorized": manifest.get("training_authorized") is True and not blockers,
        "approved_sources": sorted(approved_sources),
        "missing_coverage": missing_coverage,
        "blockers": blockers,
        "note": "Read-only check only. This tool cannot grant rights approval, final corpus sign-off, or training authorization.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Check NEXORA Free Phase 4 readiness.")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    result = assess(args.manifest, args.registry, args.repo_root)
    print(json.dumps(result, indent=2))
    if not result["phase4_complete"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
