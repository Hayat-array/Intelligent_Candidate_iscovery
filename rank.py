#!/usr/bin/env python3
import sys
import io
# Fix Windows console UTF-8 encoding
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

"""
AI-Powered Candidate Ranking System
India Runs Data & AI Challenge — Redrob Hackathon

Usage:
    python rank.py --candidates ./candidates.jsonl --out ./submission.csv

Produces exactly 100 ranked candidates with:
  - candidate_id, rank, score (non-increasing), reasoning
"""

import argparse
import sys
from pathlib import Path

from ranker.pipeline import RankingPipeline


def parse_args():
    parser = argparse.ArgumentParser(
        description="Rank candidates from a JSONL file using AI-powered scoring."
    )
    parser.add_argument(
        "--candidates",
        type=Path,
        default=Path("candidates.jsonl"),
        help="Path to candidates.jsonl (default: ./candidates.jsonl)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("submission.csv"),
        help="Output CSV path (default: ./submission.csv)",
    )
    parser.add_argument(
        "--jd",
        type=Path,
        default=None,
        help="Optional path to a custom job description .txt file",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=100,
        help="Number of candidates to output (default: 100)",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Use sample_candidates.json instead of full candidates.jsonl",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Run validation check on output CSV after generation",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # If --sample flag is set, use the smaller sample file
    if args.sample:
        base = Path(__file__).parent / "[PUB] India_runs_data_and_ai_challenge" / "[PUB] India_runs_data_and_ai_challenge" / "India_runs_data_and_ai_challenge"
        candidates_path = base / "sample_candidates.json"
        print(f"[INFO] Using sample candidates: {candidates_path}")
    else:
        candidates_path = args.candidates

    if not candidates_path.exists():
        print(f"[ERROR] Candidates file not found: {candidates_path}")
        sys.exit(1)

    print("=" * 60)
    print("  AI Candidate Ranking System — Redrob Hackathon")
    print("=" * 60)

    pipeline = RankingPipeline(jd_path=args.jd)
    results = pipeline.run(
        candidates_path=candidates_path,
        top_k=args.top_k,
        output_path=args.out,
    )

    print(f"\n[✓] Submission written to: {args.out}")
    print(f"[✓] Total candidates processed: {results['total_processed']}")
    print(f"[✓] Top-{args.top_k} ranked and saved.")

    if args.validate:
        print("\n[INFO] Running submission validator...")
        import subprocess
        base = Path(__file__).parent / "[PUB] India_runs_data_and_ai_challenge" / "[PUB] India_runs_data_and_ai_challenge" / "India_runs_data_and_ai_challenge"
        val_py = base / "validate_submission.py"
        result = subprocess.run(
            [sys.executable, str(val_py), str(args.out)],
            capture_output=True, text=True
        )
        print(result.stdout)
        if result.returncode != 0:
            print(result.stderr)
            sys.exit(1)

    print("\n[✓] Done!")


if __name__ == "__main__":
    main()
