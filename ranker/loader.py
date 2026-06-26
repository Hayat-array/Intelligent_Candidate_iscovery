"""
Candidate data loader.

Supports both:
  - JSONL format (candidates.jsonl) — one JSON object per line
  - JSON array format (sample_candidates.json) — list of objects
"""

import json
import sys
from pathlib import Path
from typing import Iterator, List, Dict, Any


def load_candidates(path: Path) -> List[Dict[str, Any]]:
    """
    Load candidates from either .jsonl or .json file.
    Returns a list of candidate dicts.
    """
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix == ".jsonl":
        return list(_load_jsonl(path))
    elif suffix == ".json":
        return _load_json_array(path)
    else:
        # Try JSONL first, then JSON
        try:
            candidates = list(_load_jsonl(path))
            if candidates:
                return candidates
        except Exception:
            pass
        return _load_json_array(path)


def _load_jsonl(path: Path) -> Iterator[Dict[str, Any]]:
    """Stream candidates from a JSONL file — memory efficient for 487MB files."""
    print(f"[INFO] Loading candidates from JSONL: {path}")
    count = 0
    with open(path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                yield obj
                count += 1
                if count % 10_000 == 0:
                    print(f"[INFO]   ... loaded {count:,} candidates", end="\r")
            except json.JSONDecodeError as e:
                print(f"[WARN] Line {line_num} JSON parse error: {e}", file=sys.stderr)
    print(f"[INFO] Total candidates loaded: {count:,}        ")


def _load_json_array(path: Path) -> List[Dict[str, Any]]:
    """Load candidates from a JSON array file."""
    print(f"[INFO] Loading candidates from JSON array: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        print(f"[INFO] Total candidates loaded: {len(data):,}")
        return data
    elif isinstance(data, dict):
        # Maybe wrapped: {"candidates": [...]}
        for key in ("candidates", "data", "results"):
            if key in data and isinstance(data[key], list):
                return data[key]
        return [data]
    return []
