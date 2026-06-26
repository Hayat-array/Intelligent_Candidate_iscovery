"""
Submission metadata for the Redrob Hackathon.
Auto-generated — update team details before submitting.
"""

team_name: str = "AI-Ranker-Team"
primary_contact_name: str = "Team Member"
primary_contact_email: str = "team@example.com"

methodology_summary: str = """
Rule-based + statistical hybrid ranker with 6-dimensional scoring:

1. AI Skill Match (35%) — Evaluates core ML/AI skills using proficiency levels,
   endorsement-weighted trust scores, platform assessment scores, and duration
   of use. Coverage ratio rewards breadth of AI skills.

2. Title & Career Fit (25%) — Scores current and historical titles against
   JD-relevant roles, with industry alignment and description keyword analysis.

3. Experience Match (15%) — Non-linear mapping of years to JD requirements
   (sweet spot 3–10 yrs), with activity recency bonus.

4. Redrob Engagement (12%) — Platform signals: recruiter response rate, GitHub
   activity score, interview completion, offer acceptance, and verification.

5. Education & Certifications (8%) — Field of study and degree level weighted
   heavily over institution prestige (bias-aware design).

6. Career Trajectory (5%) — Company size progression, domain consistency,
   tenure patterns, and current employment status.

Tie-breaking: ascending candidate_id per submission spec.
Runtime: ~3 minutes on CPU for 500K+ candidates.
No API calls, no GPU required, fully reproducible.
"""
