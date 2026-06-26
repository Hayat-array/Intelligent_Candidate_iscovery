#!/usr/bin/env python3
"""
Analysis script — shows distribution of scores and dimension breakdowns.
Useful for debugging and understanding how candidates are being ranked.

Usage:
    python analyze.py
    python analyze.py --candidates ./sample_candidates.json
"""

import argparse
import json
from pathlib import Path
from typing import List, Dict, Any

from ranker.job_description import JobDescription
from ranker.loader import load_candidates
from ranker.scorer import compute_candidate_score


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidates", type=Path,
                        default=Path("[PUB] India_runs_data_and_ai_challenge/[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/sample_candidates.json"))
    parser.add_argument("--top", type=int, default=20, help="Show top N")
    return parser.parse_args()


def print_distribution(scores: List[float], label: str = "Score"):
    """Print a histogram of scores."""
    buckets = [0] * 10
    for s in scores:
        idx = min(int(s * 10), 9)
        buckets[idx] += 1

    print(f"\n  {label} Distribution:")
    for i, count in enumerate(buckets):
        lo = i * 0.1
        hi = lo + 0.1
        bar = "█" * min(count, 50)
        print(f"  {lo:.1f}–{hi:.1f}: {bar} ({count})")


def main():
    args = parse_args()

    print("[INFO] Loading and scoring candidates for analysis...")
    jd = JobDescription()
    candidates = load_candidates(args.candidates)
    
    results = []
    for c in candidates:
        cid = c.get("candidate_id", "?")
        try:
            r = compute_candidate_score(c, jd)
            results.append({
                "candidate_id": cid,
                "current_title": c.get("profile", {}).get("current_title", "?"),
                "years_exp": c.get("profile", {}).get("years_of_experience", 0),
                **r,
            })
        except Exception as e:
            print(f"[WARN] {cid}: {e}")

    results.sort(key=lambda x: (-x["composite_score"], x["candidate_id"]))

    # Print top candidates
    print(f"\n{'='*80}")
    print(f"  TOP {args.top} CANDIDATES")
    print(f"{'='*80}")
    print(f"{'#':<4} {'ID':<15} {'Score':<7} {'Title':<30} {'Skills':<7} {'Reasoning'}")
    print("-"*80)
    
    for i, r in enumerate(results[:args.top], 1):
        title = r['current_title'][:28]
        reasoning = r['reasoning'][:30] + "..."
        print(f"{i:<4} {r['candidate_id']:<15} {r['composite_score']:.4f} "
              f"{title:<30} {r['n_core_skills']:<7} {reasoning}")

    # Score distribution
    all_scores = [r["composite_score"] for r in results]
    print_distribution(all_scores, "Composite Score")

    # Dimension analysis
    print(f"\n  Average dimension scores across all {len(results)} candidates:")
    dims = ["skill", "title", "experience", "engagement", "education", "trajectory"]
    for dim in dims:
        vals = [r["dimension_scores"].get(dim, 0) for r in results if r.get("dimension_scores")]
        avg = sum(vals) / max(len(vals), 1)
        bar = "█" * int(avg * 20) + "░" * (20 - int(avg * 20))
        print(f"  {dim:<12} {bar} avg={avg:.3f}")

    # Top-10 by individual dimension
    print(f"\n  Top-5 by SKILL score:")
    by_skill = sorted(results, key=lambda x: -x["dimension_scores"].get("skill", 0))
    for r in by_skill[:5]:
        print(f"    {r['candidate_id']} | {r['current_title']:<30} | skill={r['dimension_scores'].get('skill',0):.3f}")

    print(f"\n  Top-5 by ENGAGEMENT (response rate / GitHub):")
    by_eng = sorted(results, key=lambda x: -x["dimension_scores"].get("engagement", 0))
    for r in by_eng[:5]:
        print(f"    {r['candidate_id']} | {r['current_title']:<30} | engagement={r['dimension_scores'].get('engagement',0):.3f}")

    print(f"\n[✓] Analysis complete. {len(results)} candidates analyzed.")


if __name__ == "__main__":
    main()
