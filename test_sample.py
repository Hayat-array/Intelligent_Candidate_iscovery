#!/usr/bin/env python3
"""
Quick test script — runs the ranker on sample_candidates.json
and validates the output.

Usage:
    python test_sample.py
"""
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).parent
DATA_DIR = BASE / "[PUB] India_runs_data_and_ai_challenge" / "[PUB] India_runs_data_and_ai_challenge" / "India_runs_data_and_ai_challenge"
SAMPLE = DATA_DIR / "sample_candidates.json"
OUTPUT = BASE / "test_submission.csv"
VALIDATOR = DATA_DIR / "validate_submission.py"


def main():
    print("=" * 60)
    print("  Running ranker on sample_candidates.json")
    print("=" * 60)

    if not SAMPLE.exists():
        print(f"[ERROR] Sample file not found: {SAMPLE}")
        sys.exit(1)

    # Run the ranker
    result = subprocess.run(
        [sys.executable, "rank.py",
         "--candidates", str(SAMPLE),
         "--out", str(OUTPUT)],
        cwd=str(BASE),
    )

    if result.returncode != 0:
        print("[FAIL] Ranker exited with error.")
        sys.exit(1)

    # Validate the output
    if VALIDATOR.exists():
        print(f"\n[INFO] Validating {OUTPUT}...")
        val_result = subprocess.run(
            [sys.executable, str(VALIDATOR), str(OUTPUT)],
        )
        if val_result.returncode == 0:
            print("[✓] Validation PASSED!")
        else:
            print("[FAIL] Validation FAILED!")
            sys.exit(1)
    else:
        print(f"[WARN] Validator not found at {VALIDATOR}, skipping validation.")

    print(f"\n[✓] Test complete. Output: {OUTPUT}")


if __name__ == "__main__":
    main()
