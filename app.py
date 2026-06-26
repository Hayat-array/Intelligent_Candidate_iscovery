#!/usr/bin/env python3
"""
AI Candidate Ranking Dashboard — Flask Web App
Run: python app.py
Then open: http://localhost:5000
"""

import sys, io
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import csv
import json
import os
import threading
import time
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

# ── Paths ────────────────────────────────────────────────────────────────────
BASE = Path(__file__).parent
DATA_DIR = (
    BASE
    / "[PUB] India_runs_data_and_ai_challenge"
    / "[PUB] India_runs_data_and_ai_challenge"
    / "India_runs_data_and_ai_challenge"
)
SAMPLE_JSON  = DATA_DIR / "sample_candidates.json"
FULL_JSONL   = DATA_DIR / "candidates.jsonl"
OUTPUT_CSV   = BASE / "submission.csv"
VALIDATOR_PY = DATA_DIR / "validate_submission.py"

# ── Flask app ────────────────────────────────────────────────────────────────
app = Flask(__name__, template_folder="templates", static_folder="static")

# ── Global pipeline state (for progress tracking) ────────────────────────────
pipeline_state = {
    "status": "idle",       # idle | running | done | error
    "progress": 0,
    "total": 0,
    "message": "",
    "results": [],
    "stats": {},
    "elapsed": 0.0,
}
pipeline_lock = threading.Lock()


# ═══════════════════════════════════════════════════════════════════════════
# Routes
# ═══════════════════════════════════════════════════════════════════════════

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/favicon.ico")
def favicon():
    return send_file(BASE / "static" / "favicon.svg", mimetype="image/svg+xml")



@app.after_request
def add_header(r):
    r.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    r.headers["Pragma"] = "no-cache"
    r.headers["Expires"] = "0"
    return r


@app.route("/api/status")
def api_status():
    with pipeline_lock:
        return jsonify(pipeline_state.copy())


@app.route("/api/run", methods=["POST"])
def api_run():
    """Start ranking pipeline in a background thread."""
    data = request.get_json() or {}
    use_sample = data.get("use_sample", True)

    with pipeline_lock:
        if pipeline_state["status"] == "running":
            return jsonify({"error": "Pipeline already running"}), 409

        pipeline_state["status"] = "running"
        pipeline_state["progress"] = 0
        pipeline_state["total"] = 0
        pipeline_state["message"] = "Starting..."
        pipeline_state["results"] = []
        pipeline_state["stats"] = {}
        pipeline_state["elapsed"] = 0.0

    candidates_path = SAMPLE_JSON if use_sample else FULL_JSONL

    thread = threading.Thread(
        target=_run_pipeline_thread,
        args=(candidates_path,),
        daemon=True,
    )
    thread.start()
    return jsonify({"ok": True, "file": str(candidates_path.name)})


@app.route("/api/results")
def api_results():
    """Return current top results."""
    with pipeline_lock:
        return jsonify({
            "status": pipeline_state["status"],
            "results": pipeline_state["results"][:100],
            "stats": pipeline_state["stats"],
        })


@app.route("/api/download")
def api_download():
    """Download the submission CSV."""
    if OUTPUT_CSV.exists():
        return send_file(OUTPUT_CSV, as_attachment=True, download_name="submission.csv")
    return jsonify({"error": "No submission CSV yet"}), 404


@app.route("/api/download_xlsx")
def api_download_xlsx():
    """Download the submission XLSX."""
    OUTPUT_XLSX = BASE / "submission.xlsx"
    if OUTPUT_XLSX.exists():
        return send_file(OUTPUT_XLSX, as_attachment=True, download_name="submission.xlsx")
    return jsonify({"error": "No submission XLSX yet"}), 404



@app.route("/api/validate")
def api_validate():
    """Validate the submission CSV."""
    if not OUTPUT_CSV.exists():
        return jsonify({"valid": False, "errors": ["No submission.csv found"]}), 404

    import subprocess
    result = subprocess.run(
        [sys.executable, str(VALIDATOR_PY), str(OUTPUT_CSV)],
        capture_output=True, text=True
    )
    valid = result.returncode == 0
    message = result.stdout.strip() or result.stderr.strip()
    return jsonify({"valid": valid, "message": message})


@app.route("/api/files")
def api_files():
    """Return info about available data files."""
    return jsonify({
        "sample": {
            "exists": SAMPLE_JSON.exists(),
            "size_mb": round(SAMPLE_JSON.stat().st_size / 1_048_576, 2) if SAMPLE_JSON.exists() else 0,
            "name": SAMPLE_JSON.name,
        },
        "full": {
            "exists": FULL_JSONL.exists(),
            "size_mb": round(FULL_JSONL.stat().st_size / 1_048_576, 1) if FULL_JSONL.exists() else 0,
            "name": FULL_JSONL.name,
        },
        "submission": {
            "exists": OUTPUT_CSV.exists(),
            "size_kb": round(OUTPUT_CSV.stat().st_size / 1024, 1) if OUTPUT_CSV.exists() else 0,
        }
    })


# ═══════════════════════════════════════════════════════════════════════════
# Background pipeline thread
# ═══════════════════════════════════════════════════════════════════════════

def _run_pipeline_thread(candidates_path: Path):
    """Run the ranking pipeline and update global state."""
    t_start = time.time()
    try:
        from ranker.job_description import JobDescription
        from ranker.loader import load_candidates
        from ranker.scorer import compute_candidate_score

        jd = JobDescription()

        # Load
        with pipeline_lock:
            pipeline_state["message"] = "Loading candidates..."

        candidates = load_candidates(candidates_path)
        total = len(candidates)

        with pipeline_lock:
            pipeline_state["total"] = total
            pipeline_state["message"] = f"Scoring {total:,} candidates..."

        # Score
        scored = []
        for i, candidate in enumerate(candidates):
            cid = candidate.get("candidate_id", f"UNKNOWN_{i}")
            profile = candidate.get("profile", {})
            redrob = candidate.get("redrob_signals", {})

            try:
                result = compute_candidate_score(candidate, jd)
                scored.append({
                    "candidate_id": cid,
                    "composite_score": result["composite_score"],
                    "dimension_scores": result["dimension_scores"],
                    "n_core_skills": result["n_core_skills"],
                    "reasoning": result["reasoning"],
                    # Extra fields for UI display
                    "current_title": profile.get("current_title", ""),
                    "current_company": profile.get("current_company", ""),
                    "years_exp": profile.get("years_of_experience", 0),
                    "location": profile.get("location", ""),
                    "country": profile.get("country", ""),
                    "headline": profile.get("headline", ""),
                    "open_to_work": redrob.get("open_to_work_flag", False),
                    "response_rate": redrob.get("recruiter_response_rate", 0),
                    "github_score": redrob.get("github_activity_score", -1),
                    "notice_days": redrob.get("notice_period_days", 90),
                    "work_mode": redrob.get("preferred_work_mode", ""),
                    "skills": [s["name"] for s in candidate.get("skills", [])[:8]],
                })
            except Exception as e:
                scored.append({
                    "candidate_id": cid,
                    "composite_score": 0.0,
                    "dimension_scores": {},
                    "n_core_skills": 0,
                    "reasoning": f"Error: {e}",
                    "current_title": "",
                    "current_company": "",
                    "years_exp": 0,
                    "location": "", "country": "",
                    "headline": "",
                    "open_to_work": False,
                    "response_rate": 0,
                    "github_score": -1,
                    "notice_days": 90,
                    "work_mode": "",
                    "skills": [],
                })

            # Update progress every 100 candidates
            if (i + 1) % 100 == 0 or (i + 1) == total:
                with pipeline_lock:
                    pipeline_state["progress"] = i + 1
                    pipeline_state["elapsed"] = round(time.time() - t_start, 1)
                    pipeline_state["message"] = f"Scored {i+1:,} / {total:,} candidates..."

        # Sort
        scored.sort(key=lambda x: (-x["composite_score"], x["candidate_id"]))
        top100 = scored[:100]

        # Write CSV
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["candidate_id", "rank", "score", "reasoning"])
            for rank, c in enumerate(top100, 1):
                writer.writerow([
                    c["candidate_id"], rank,
                    f"{c['composite_score']:.4f}",
                    c["reasoning"],
                ])

        # Write XLSX
        try:
            import pandas as pd
            df = pd.DataFrame([
                {
                    "candidate_id": c["candidate_id"],
                    "rank": rank,
                    "score": round(float(c["composite_score"]), 4),
                    "reasoning": c["reasoning"]
                }
                for rank, c in enumerate(top100, 1)
            ])
            OUTPUT_XLSX = BASE / "submission.xlsx"
            df.to_excel(OUTPUT_XLSX, index=False)
            print(f"[✓] Submission XLSX written: {OUTPUT_XLSX}")
        except Exception as ex:
            print(f"[WARN] Error writing XLSX: {ex}")


        # Compute stats
        all_scores = [s["composite_score"] for s in scored]
        title_counts = {}
        for s in scored:
            t = s["current_title"]
            title_counts[t] = title_counts.get(t, 0) + 1
        top_titles = sorted(title_counts.items(), key=lambda x: -x[1])[:8]

        elapsed = round(time.time() - t_start, 1)

        with pipeline_lock:
            pipeline_state["status"] = "done"
            pipeline_state["progress"] = total
            pipeline_state["elapsed"] = elapsed
            pipeline_state["message"] = f"Done! Ranked {total:,} candidates in {elapsed}s"
            pipeline_state["results"] = top100
            pipeline_state["stats"] = {
                "total": total,
                "elapsed": elapsed,
                "avg_score": round(sum(all_scores) / max(len(all_scores), 1), 4),
                "max_score": round(max(all_scores), 4),
                "min_score": round(min(all_scores), 4),
                "top_titles": [{"title": t, "count": c} for t, c in top_titles],
                "score_buckets": _score_buckets(all_scores),
            }

    except Exception as e:
        import traceback
        with pipeline_lock:
            pipeline_state["status"] = "error"
            pipeline_state["message"] = f"Error: {e}"
        traceback.print_exc()


def _score_buckets(scores):
    """Build histogram buckets for score distribution."""
    buckets = [0] * 10
    for s in scores:
        idx = min(int(s * 10), 9)
        buckets[idx] += 1
    return [
        {"label": f"{i/10:.1f}–{(i+1)/10:.1f}", "count": buckets[i]}
        for i in range(10)
    ]


# ═══════════════════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 55)
    print("  AI Candidate Ranking Dashboard")
    print("  http://localhost:5000")
    print("=" * 55)
    app.run(debug=False, host="0.0.0.0", port=5000, threaded=True)
