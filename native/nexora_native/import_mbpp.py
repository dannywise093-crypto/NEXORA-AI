"""Normalize the pinned MBPP release into NEXORA Free JSONL.

This adapter reads a local export only; it never downloads data. It fails closed
unless a human has approved the exact source revision and train/validation splits.
MBPP test and prompt task IDs are deliberately excluded from training intake.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path
from typing import Any

SOURCE_ID = "google-research-mbpp"
SOURCE_URL = "https://huggingface.co/datasets/google-research-datasets/mbpp"
LICENSE = "CC-BY-4.0"
# Original Google Research MBPP task-ID grouping:
# prompt 1-10; test 11-510; validation 511-600; train 601-974.
SPLIT_RANGES = {
    "validation": range(511, 601),
    "train": range(601, 975),
}
EXCLUDED_RANGES = {
    "prompt": range(1, 11),
    "test": range(11, 511),
}


def load_approved_source(registry_path: Path, revision: str) -> dict[str, Any]:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    if registry.get("model_id") != "nexora-free" or registry.get("phase") != 4:
        raise ValueError("Expected the NEXORA Free Phase 4 source registry")
    matches = [
        source for source in registry.get("sources", [])
        if source.get("source_id") == SOURCE_ID
    ]
    if len(matches) != 1:
        raise ValueError("MBPP source must appear exactly once in the registry")
    source = matches[0]
    if source.get("status") != "approved" or source.get("rights_confirmed") is not True:
        raise ValueError("MBPP is not human-approved; refusing to process records")
    if source.get("approved_revision") != revision:
        raise ValueError("Requested revision does not match the human-approved revision")
    approved_splits = set(source.get("approved_splits", []))
    if not {"train", "validation"}.issubset(approved_splits):
        raise ValueError("Human approval must explicitly include train and validation splits")
    if source.get("declared_license", "").upper() != LICENSE:
        raise ValueError("Registry license does not match the expected MBPP license")
    attribution = str(source.get("attribution_requirements", "")).strip()
    if not attribution:
        raise ValueError("Human-reviewed attribution requirements must be recorded")
    return source


def task_split(task_id: int) -> str | None:
    for split, ids in SPLIT_RANGES.items():
        if task_id in ids:
            return split
    return None


def normalize(input_path: Path, registry_path: Path, revision: str,
              output_path: Path) -> dict[str, Any]:
    source = load_approved_source(registry_path, revision)
    output: list[dict[str, Any]] = []
    counts = {"input": 0, "train": 0, "validation": 0, "excluded_prompt_or_test": 0,
              "invalid": 0, "duplicate_task_id": 0}
    seen_ids: set[int] = set()

    with input_path.open("r", encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            counts["input"] += 1
            try:
                row = json.loads(line)
                task_id = int(row["task_id"])
                description = str(row["text"]).strip()
                code = str(row["code"]).strip()
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                counts["invalid"] += 1
                continue
            if task_id in seen_ids:
                counts["duplicate_task_id"] += 1
                continue
            seen_ids.add(task_id)
            split = task_split(task_id)
            if split is None:
                counts["excluded_prompt_or_test"] += 1
                continue
            if not description or not code:
                counts["invalid"] += 1
                continue
            tests = row.get("test_list", [])
            if not isinstance(tests, list):
                counts["invalid"] += 1
                continue
            test_text = "\n".join(str(test).strip() for test in tests if str(test).strip())
            text = (
                "Task:\n" + description + "\n\n"
                + ("Example tests:\n" + test_text + "\n\n" if test_text else "")
                + "Reference solution:\n" + code
            )
            output.append({
                "text": text,
                "source_id": SOURCE_ID,
                "license": LICENSE,
                "source_revision": revision,
                "split": split,
                "category": "programming_and_software_engineering",
                "source_url": SOURCE_URL,
                "attribution": source["attribution_requirements"],
                "source_record_id": f"mbpp-task-{task_id}",
            })
            counts[split] += 1

    if not output:
        raise ValueError("No approved MBPP train/validation records were produced")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in output)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=output_path.parent,
                                     delete=False) as temp:
        temp.write(serialized)
        temp_name = temp.name
    Path(temp_name).replace(output_path)
    return {
        "format": "nexora-free-mbpp-normalization-v1",
        "revision": revision,
        "counts": counts,
        "records_written": len(output),
        "test_and_prompt_records_included": False,
        "training_authorized": False,
        "warning": "Normalization is not legal approval or final corpus sign-off. Review the source, attribution, privacy, quality, and prepared records before training.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize an approved local MBPP export.")
    parser.add_argument("--input", type=Path, required=True, help="Local upstream MBPP JSONL export")
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--revision", required=True, help="Exact approved dataset commit SHA")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(normalize(args.input, args.registry, args.revision, args.output), indent=2))


if __name__ == "__main__":
    main()
