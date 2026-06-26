"""
Ranking Pipeline — orchestrates end-to-end candidate ranking.

Flow:
1. Load candidates (JSONL streaming)
2. Score each candidate with hybrid scoring engine
3. Sort by composite score (descending)
4. Tie-break by candidate_id (ascending) as required
5. Take top-K
6. Write submission CSV
"""

import csv
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from .job_description import JobDescription
from .loader import load_candidates
from .scorer import compute_candidate_score


class RankingPipeline:
    """
    End-to-end pipeline for candidate ranking.
    """

    def __init__(self, jd_path: Optional[Path] = None):
        """
        Initialize the pipeline.
        
        Args:
            jd_path: Optional path to a custom job description .txt file.
                     If None, uses the built-in JD from job_description.py.
        """
        self.jd = JobDescription()

        if jd_path and Path(jd_path).exists():
            print(f"[INFO] Loading custom JD from: {jd_path}")
            with open(jd_path, "r", encoding="utf-8") as f:
                self.jd.text = f.read()

    def run(
        self,
        candidates_path: Path,
        top_k: int = 100,
        output_path: Path = Path("submission.csv"),
    ) -> Dict[str, Any]:
        """
        Run the full ranking pipeline.
        
        Args:
            candidates_path: Path to candidates file (.jsonl or .json)
            top_k: Number of candidates to include in output (default 100)
            output_path: Path to write the submission CSV
            
        Returns:
            Dict with pipeline stats
        """
        t_start = time.time()

        # ── Step 1: Load candidates ──────────────────────────────────────────
        print("\n[Step 1/4] Loading candidates...")
        candidates = load_candidates(candidates_path)
        total = len(candidates)
        print(f"[✓] Loaded {total:,} candidates")

        if total == 0:
            raise ValueError("No candidates loaded. Check the input file.")

        # ── Step 2: Score all candidates ─────────────────────────────────────
        print(f"\n[Step 2/4] Scoring {total:,} candidates...")
        scored: List[Dict[str, Any]] = []

        for i, candidate in enumerate(candidates):
            cid = candidate.get("candidate_id", f"UNKNOWN_{i}")

            try:
                result = compute_candidate_score(candidate, self.jd)
                scored.append({
                    "candidate_id": cid,
                    "composite_score": result["composite_score"],
                    "dimension_scores": result["dimension_scores"],
                    "n_core_skills": result["n_core_skills"],
                    "reasoning": result["reasoning"],
                })
            except Exception as e:
                # Graceful degradation — assign 0 score and log
                print(f"\n[WARN] Error scoring {cid}: {e}")
                scored.append({
                    "candidate_id": cid,
                    "composite_score": 0.0,
                    "dimension_scores": {},
                    "n_core_skills": 0,
                    "reasoning": "Scoring error.",
                })

            if (i + 1) % 5_000 == 0:
                elapsed = time.time() - t_start
                rate = (i + 1) / elapsed
                remaining = (total - i - 1) / rate
                print(
                    f"[INFO]   {i+1:,}/{total:,} scored | "
                    f"{rate:.0f} cand/s | "
                    f"ETA: {remaining:.0f}s    ",
                    end="\r"
                )

        print(f"\n[✓] All {total:,} candidates scored in {time.time()-t_start:.1f}s")

        # ── Step 3: Sort & rank ──────────────────────────────────────────────
        actual_top_k = min(top_k, total)
        print(f"\n[Step 3/4] Ranking (top {actual_top_k} of {total})...")

        if total < top_k:
            print(f"[WARN] Only {total} candidates available; submission will have {total} rows (need {top_k} for validation).")

        # Primary sort: composite_score DESC
        # Tie-break: candidate_id ASC (per submission spec)
        scored.sort(
            key=lambda x: (-x["composite_score"], x["candidate_id"])
        )

        top_candidates = scored[:actual_top_k]

        # Normalize scores to ensure strictly non-increasing within top-K
        # (required by submission validation)
        top_candidates = self._normalize_scores(top_candidates)

        print(f"[✓] Top-{top_k} selected")
        print(f"    Best score:  {top_candidates[0]['composite_score']:.4f} ({top_candidates[0]['candidate_id']})")
        print(f"    Worst score: {top_candidates[-1]['composite_score']:.4f} ({top_candidates[-1]['candidate_id']})")

        # ── Step 4: Write CSV ────────────────────────────────────────────────
        print(f"\n[Step 4/4] Writing submission to: {output_path}")
        self._write_csv(top_candidates, output_path)
        print(f"[✓] Submission CSV written: {output_path}")

        # ── Summary ──────────────────────────────────────────────────────────
        elapsed = time.time() - t_start
        print(f"\n[✓] Pipeline complete in {elapsed:.1f}s")
        self._print_summary(top_candidates)

        return {
            "total_processed": total,
            "top_k": top_k,
            "elapsed_seconds": round(elapsed, 2),
            "output_path": str(output_path),
        }

    def _normalize_scores(
        self, candidates: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Ensure scores are non-increasing (required by submission spec).
        
        The sort already ensures DESC order. If there are float precision issues,
        this enforces strict non-increase.
        """
        if not candidates:
            return candidates

        prev_score = candidates[0]["composite_score"]
        for i, c in enumerate(candidates):
            if c["composite_score"] > prev_score:
                candidates[i]["composite_score"] = prev_score
            prev_score = candidates[i]["composite_score"]

        return candidates

    def _write_csv(
        self, top_candidates: List[Dict[str, Any]], output_path: Path
    ) -> None:
        """Write ranked candidates to submission CSV."""
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["candidate_id", "rank", "score", "reasoning"])

            for rank, candidate in enumerate(top_candidates, start=1):
                writer.writerow([
                    candidate["candidate_id"],
                    rank,
                    f"{candidate['composite_score']:.4f}",
                    candidate["reasoning"],
                ])

    def _print_summary(self, top_candidates: List[Dict[str, Any]]) -> None:
        """Print a human-readable summary of top candidates."""
        print("\n" + "=" * 70)
        print(f"  TOP 10 CANDIDATES")
        print("=" * 70)
        print(f"{'Rank':<6} {'Candidate ID':<15} {'Score':<8} {'Reasoning'}")
        print("-" * 70)

        for i, c in enumerate(top_candidates[:10], 1):
            score_str = f"{c['composite_score']:.4f}"
            reasoning = c["reasoning"][:45] + "..." if len(c["reasoning"]) > 45 else c["reasoning"]
            print(f"{i:<6} {c['candidate_id']:<15} {score_str:<8} {reasoning}")

        print("=" * 70)

        # Dimension breakdown for #1
        if top_candidates and top_candidates[0].get("dimension_scores"):
            print("\n  Score breakdown for #1 candidate:")
            dims = top_candidates[0]["dimension_scores"]
            for dim, val in dims.items():
                bar = "█" * int(val * 20) + "░" * (20 - int(val * 20))
                print(f"  {dim:<12} {bar} {val:.3f}")
