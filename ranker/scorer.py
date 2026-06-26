"""
Hybrid Scoring Engine — 6-Dimensional Candidate Scorer

Scores each candidate against the Job Description across:
  1. AI Skill Match (35%)       — core ML/AI skills presence, proficiency, endorsements
  2. Title & Career Fit (25%)   — current & historical titles vs JD roles
  3. Experience Match (15%)     — years of experience vs JD requirements
  4. Redrob Engagement (12%)    — platform signals: responsiveness, activity, GitHub
  5. Education & Certs (8%)     — field of study, institution tier, certifications
  6. Career Trajectory (5%)     — growth, company sizes, industry relevance

Final score is in [0.0, 1.0] — must be non-increasing by rank.
"""

import re
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Set, Tuple

from .job_description import (
    AI_CORE_SKILLS,
    BONUS_SKILLS,
    PREFERRED_COMPANY_SIZES,
    GOOD_COMPANY_SIZES,
    PREFERRED_INDUSTRIES,
    RELEVANT_TITLES,
    JobDescription,
)

# ─────────────────────────────────────────────────────────────────────────────
# Weights (must sum to 1.0)
# ─────────────────────────────────────────────────────────────────────────────
WEIGHTS = {
    "skill":       0.35,
    "title":       0.25,
    "experience":  0.15,
    "engagement":  0.12,
    "education":   0.08,
    "trajectory":  0.05,
}

# ─────────────────────────────────────────────────────────────────────────────
# Proficiency level scores
# ─────────────────────────────────────────────────────────────────────────────
PROFICIENCY_SCORE = {
    "beginner":     0.30,
    "intermediate": 0.60,
    "advanced":     0.85,
    "expert":       1.00,
}

# ─────────────────────────────────────────────────────────────────────────────
# Education field relevance
# ─────────────────────────────────────────────────────────────────────────────
RELEVANT_FIELDS = {
    "computer science", "cs", "data science", "machine learning",
    "artificial intelligence", "ai", "information technology", "it",
    "software engineering", "electronics", "electrical engineering",
    "mathematics", "statistics", "information science",
    "computational science",
}

DEGREE_SCORE = {
    "ph.d": 1.00, "phd": 1.00, "doctor": 1.00,
    "m.tech": 0.90, "m.e.": 0.90, "m.eng": 0.90,
    "m.sc": 0.85, "msc": 0.85, "m.s": 0.85, "ms": 0.85,
    "mba": 0.70,
    "b.tech": 0.80, "b.e.": 0.80, "b.eng": 0.80,
    "b.sc": 0.70, "bsc": 0.70, "b.s": 0.70,
    "b.a": 0.55, "ba": 0.55,
    "diploma": 0.50,
}

TIER_SCORE = {
    "tier_1": 1.00,
    "tier_2": 0.80,
    "tier_3": 0.60,
    "tier_4": 0.40,
    "unknown": 0.50,
}

# ─────────────────────────────────────────────────────────────────────────────
# Relevant certifications
# ─────────────────────────────────────────────────────────────────────────────
AI_CERTS = {
    "tensorflow developer", "aws certified machine learning",
    "google professional machine learning", "deep learning specialization",
    "machine learning", "ai", "data science", "nlp", "computer vision",
    "pytorch", "coursera", "deeplearning.ai", "fast.ai",
    "databricks certified", "azure ai",
}


import functools

@functools.lru_cache(maxsize=100000)
def _normalize(text: str) -> str:
    """Lowercase + strip + replace delimiters with spaces + collapse spaces."""
    text_lower = text.strip().lower()
    text_clean = text_lower.replace("-", " ").replace("/", " ").replace("_", " ")
    if "  " in text_clean:
        return re.sub(r"\s+", " ", text_clean)
    return text_clean


def _skill_in_set(skill_name: str, skill_set: Set[str]) -> bool:
    """Check if a skill name (normalized) matches any entry in skill_set."""
    name = _normalize(skill_name)
    if name in skill_set:
        return True
    # Partial substring match for compound skill names
    for ref in skill_set:
        if ref in name or name in ref:
            return True
    return False


def _parse_date(date_str: Optional[str]) -> Optional[date]:
    """Parse a date string to a date object."""
    if not date_str:
        return None
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except Exception:
        return None


# ═════════════════════════════════════════════════════════════════════════════
# DIMENSION 1: AI Skill Match Score (0–1)
# ═════════════════════════════════════════════════════════════════════════════
def score_skills(candidate: Dict[str, Any], jd: JobDescription) -> Tuple[float, int]:
    """
    Returns (score, n_core_skills_matched).
    
    Scoring logic:
    - Each core AI skill matched contributes based on proficiency + endorsements + duration
    - Bonus skills add a smaller multiplier
    - Skill assessment scores from platform are factored in
    - Endorsement-weighted trust score to penalise keyword-stuffers
    """
    skills: List[Dict] = candidate.get("skills", [])
    redrob: Dict = candidate.get("redrob_signals", {})
    assessment_scores: Dict[str, float] = redrob.get("skill_assessment_scores", {}) or {}

    core_matched = []
    bonus_matched = []

    for skill in skills:
        name = skill.get("name", "")
        proficiency = skill.get("proficiency", "beginner")
        endorsements = min(skill.get("endorsements", 0), 100)  # cap at 100
        duration_months = skill.get("duration_months", 0)

        is_core = _skill_in_set(name, jd.core_skills)
        is_bonus = _skill_in_set(name, jd.bonus_skills)

        # Base proficiency score
        prof_score = PROFICIENCY_SCORE.get(proficiency, 0.30)

        # Endorsement trust multiplier (0.5–1.0)
        # Many endorsements = trusted, few = possibly padded
        endorsement_multiplier = 0.5 + 0.5 * min(endorsements / 30.0, 1.0)

        # Duration multiplier (longer usage = more real)
        duration_multiplier = min(duration_months / 24.0, 1.0) * 0.3 + 0.7

        # Platform assessment boost
        assess_key = name.lower()
        assess_score = 0.0
        for ak, av in assessment_scores.items():
            if ak.lower() in assess_key or assess_key in ak.lower():
                assess_score = av / 100.0
                break

        # Combined skill score for this skill
        skill_score = prof_score * endorsement_multiplier * duration_multiplier
        if assess_score > 0:
            # Blend assessment with self-reported
            skill_score = 0.6 * skill_score + 0.4 * assess_score

        if is_core:
            core_matched.append(skill_score)
        elif is_bonus:
            bonus_matched.append(skill_score * 0.4)  # bonus skills worth less

    n_core = len(core_matched)

    if n_core == 0:
        base_score = 0.0
    else:
        # Top-N core skills contribute most
        core_matched_sorted = sorted(core_matched, reverse=True)
        # Weight by position: first skill counts most
        weights = [1.0 / (i + 1) for i in range(len(core_matched_sorted))]
        total_weight = sum(weights)
        weighted_sum = sum(w * s for w, s in zip(weights, core_matched_sorted))
        base_score = weighted_sum / total_weight

    # Bonus skill contribution (capped at 15% boost)
    bonus_contribution = 0.0
    if bonus_matched:
        bonus_contribution = min(sum(bonus_matched) / len(bonus_matched) * 0.15, 0.15)

    # Coverage ratio of core skills (having more core skills = better)
    # Ideal: 6+ core skills
    coverage_ratio = min(n_core / 6.0, 1.0)
    coverage_boost = coverage_ratio * 0.2  # up to 20% boost

    final_skill_score = min(base_score + bonus_contribution + coverage_boost, 1.0)
    return final_skill_score, n_core


# ═════════════════════════════════════════════════════════════════════════════
# DIMENSION 2: Title & Career Fit Score (0–1)
# ═════════════════════════════════════════════════════════════════════════════
def score_title_career(candidate: Dict[str, Any], jd: JobDescription) -> float:
    """
    Evaluates current title and career history for role alignment.
    
    - Exact or near match to AI/ML titles = high score
    - Career history with AI-adjacent companies/roles = bonus
    - Non-technical roles with recent AI interest = partial credit
    """
    profile: Dict = candidate.get("profile", {})
    current_title = _normalize(profile.get("current_title", ""))
    career_history: List[Dict] = candidate.get("career_history", [])
    current_industry = _normalize(profile.get("current_industry", ""))

    # Score current title
    current_title_score = 0.0
    for rel_title in jd.relevant_titles:
        if rel_title in current_title or current_title in rel_title:
            current_title_score = 1.0
            break
    
    # Partial credit for technical roles
    if current_title_score == 0.0:
        tech_keywords = ["engineer", "developer", "scientist", "analyst", "architect"]
        if any(kw in current_title for kw in tech_keywords):
            current_title_score = 0.5
        elif any(kw in current_title for kw in ["manager", "lead", "director"]):
            current_title_score = 0.3

    # Score career history (look at last 3 roles)
    history_scores = []
    for job in career_history[:3]:
        job_title = _normalize(job.get("title", ""))
        job_industry = _normalize(job.get("industry", ""))
        job_desc = _normalize(job.get("description", ""))
        company_size = job.get("company_size", "")
        
        role_score = 0.0
        
        # Title match
        for rel_title in jd.relevant_titles:
            if rel_title in job_title or job_title in rel_title:
                role_score = 0.9
                break
        
        if role_score == 0.0:
            tech_kws = ["engineer", "developer", "scientist", "analyst"]
            if any(kw in job_title for kw in tech_kws):
                role_score = 0.5

        # Industry boost
        for ind in jd.preferred_industries:
            if ind in job_industry:
                role_score = min(role_score + 0.15, 1.0)
                break

        # Description relevance — count AI/ML keyword hits
        ai_hit_count = sum(
            1 for kw in ["machine learning", "ai", "nlp", "deep learning",
                          "model", "training", "neural", "data science", "llm"]
            if kw in job_desc
        )
        role_score = min(role_score + ai_hit_count * 0.03, 1.0)

        # Prefer large tech company experience
        if company_size in jd.preferred_company_sizes:
            role_score = min(role_score + 0.05, 1.0)

        # Weight by recency (most recent = weight 1.0, next = 0.6, oldest = 0.3)
        history_scores.append(role_score)

    # Weighted history score
    history_score = 0.0
    if history_scores:
        weights = [1.0, 0.6, 0.3][:len(history_scores)]
        total_w = sum(weights)
        history_score = sum(w * s for w, s in zip(weights, history_scores)) / total_w

    # Industry alignment of current role
    industry_score = 0.0
    for ind in jd.preferred_industries:
        if ind in current_industry:
            industry_score = 0.15
            break

    # Combine: current title (50%) + history (35%) + industry (15%)
    final_score = (
        0.50 * current_title_score +
        0.35 * history_score +
        0.15 * industry_score
    )
    return min(final_score, 1.0)


# ═════════════════════════════════════════════════════════════════════════════
# DIMENSION 3: Experience Match Score (0–1)
# ═════════════════════════════════════════════════════════════════════════════
def score_experience(candidate: Dict[str, Any], jd: JobDescription) -> float:
    """
    Evaluates years of experience against JD requirements.
    
    - Sweet spot: 3–10 years → score ~1.0
    - Below 3 → penalized but not zero (potential)
    - Above 10 → slight penalty (may be overqualified / expensive)
    - Recency of experience also matters
    """
    profile: Dict = candidate.get("profile", {})
    years_val = profile.get("years_of_experience", 0)
    try:
        years = float(years_val) if years_val is not None else 0.0
    except (ValueError, TypeError):
        years = 0.0

    # Core experience score
    if years < 1.0:
        exp_score = 0.15
    elif years < 2.0:
        exp_score = 0.35
    elif years < jd.min_experience:
        # Below minimum — partial credit (shows potential)
        exp_score = 0.35 + 0.40 * (years - 1.0) / (jd.min_experience - 1.0)
    elif years <= jd.max_experience:
        # Within sweet spot — full credit, favor middle
        center = (jd.min_experience + jd.max_experience) / 2
        distance = abs(years - center) / (jd.max_experience - jd.min_experience)
        exp_score = 1.0 - 0.1 * distance
    elif years <= 15:
        # Slightly overqualified
        exp_score = 0.80 - 0.02 * (years - jd.max_experience)
    else:
        # Very senior — likely overqualified
        exp_score = max(0.5, 0.80 - 0.03 * (years - jd.max_experience))

    # Recency check: is the candidate currently active?
    redrob: Dict = candidate.get("redrob_signals", {})
    last_active_str = redrob.get("last_active_date", "")
    recency_boost = 0.0
    if last_active_str:
        last_active = _parse_date(last_active_str)
        if last_active:
            days_since = (date.today() - last_active).days
            if days_since < 30:
                recency_boost = 0.05
            elif days_since < 90:
                recency_boost = 0.03
            elif days_since < 180:
                recency_boost = 0.01

    return min(exp_score + recency_boost, 1.0)


# ═════════════════════════════════════════════════════════════════════════════
# DIMENSION 4: Redrob Engagement & Platform Signals (0–1)
# ═════════════════════════════════════════════════════════════════════════════
def score_engagement(candidate: Dict[str, Any], jd: JobDescription) -> float:
    """
    Evaluates Redrob platform signals:
    - Recruiter response rate (big signal for availability)
    - Profile completeness
    - Open to work flag
    - GitHub activity
    - Profile views, saves by recruiters
    - Interview completion rate
    - Offer acceptance rate
    - Verification status
    - Notice period
    """
    redrob: Dict = candidate.get("redrob_signals", {})

    scores = []

    # 1. Open to work (binary but important)
    open_to_work = redrob.get("open_to_work_flag", False)
    scores.append(("open_to_work", 1.0 if open_to_work else 0.4, 0.20))

    # 2. Recruiter response rate (0–1) — critical availability signal
    response_rate = redrob.get("recruiter_response_rate", 0) or 0
    scores.append(("response_rate", float(response_rate), 0.20))

    # 3. Profile completeness (0–100 → 0–1)
    completeness = (redrob.get("profile_completeness_score", 0) or 0) / 100.0
    scores.append(("completeness", completeness, 0.10))

    # 4. GitHub activity (-1 means no GitHub; 0–100)
    github_score = redrob.get("github_activity_score", -1)
    if github_score == -1:
        github_norm = 0.0  # no GitHub = penalty for AI role
    else:
        github_norm = float(github_score) / 100.0
    scores.append(("github", github_norm, 0.15))

    # 5. Interview completion rate (0–1)
    interview_rate = redrob.get("interview_completion_rate", 0) or 0
    scores.append(("interview_rate", float(interview_rate), 0.10))

    # 6. Offer acceptance rate (-1 means no history)
    offer_rate = redrob.get("offer_acceptance_rate", -1)
    if offer_rate == -1:
        offer_norm = 0.5  # neutral — no history
    else:
        offer_norm = float(offer_rate)
    scores.append(("offer_rate", offer_norm, 0.05))

    # 7. Saved by recruiters recently (0 to 30+ saves)
    saves = min(redrob.get("saved_by_recruiters_30d", 0) or 0, 30)
    scores.append(("recruiter_saves", saves / 30.0, 0.05))

    # 8. Verification signals
    verified_email = 1.0 if redrob.get("verified_email", False) else 0.0
    verified_phone = 1.0 if redrob.get("verified_phone", False) else 0.0
    linkedin = 1.0 if redrob.get("linkedin_connected", False) else 0.0
    verify_score = (verified_email + verified_phone + linkedin) / 3.0
    scores.append(("verified", verify_score, 0.05))

    # 9. Notice period (shorter = better for urgency)
    notice = redrob.get("notice_period_days", 90) or 90
    if notice <= 15:
        notice_score = 1.0
    elif notice <= 30:
        notice_score = 0.90
    elif notice <= 60:
        notice_score = 0.75
    elif notice <= 90:
        notice_score = 0.60
    else:
        notice_score = 0.40
    scores.append(("notice", notice_score, 0.05))

    # 10. Willingness to relocate (bonus)
    relocate = 1.0 if redrob.get("willing_to_relocate", False) else 0.7
    scores.append(("relocate", relocate, 0.05))

    # Weighted sum
    total_weight = sum(w for _, _, w in scores)
    weighted_sum = sum(s * w for _, s, w in scores)
    return min(weighted_sum / total_weight, 1.0)


# ═════════════════════════════════════════════════════════════════════════════
# DIMENSION 5: Education & Certifications Score (0–1)
# ═════════════════════════════════════════════════════════════════════════════
def score_education(candidate: Dict[str, Any], jd: JobDescription) -> float:
    """
    Evaluates education background and certifications.
    Note: College PRESTIGE is deprioritized (tier used minimally).
    Field of study and degree level matter more.
    """
    education: List[Dict] = candidate.get("education", [])
    certifications: List[Dict] = candidate.get("certifications", []) or []

    if not education:
        edu_score = 0.3  # Graceful default
    else:
        best_edu_score = 0.0
        for edu in education:
            degree = _normalize(edu.get("degree", ""))
            field = _normalize(edu.get("field_of_study", ""))
            tier = edu.get("tier", "unknown")

            # Degree level score
            deg_score = 0.60  # default for unknown degrees
            for deg_key, deg_val in DEGREE_SCORE.items():
                if deg_key in degree:
                    deg_score = deg_val
                    break

            # Field of study relevance
            field_score = 0.40  # default for non-CS fields
            for rel_field in RELEVANT_FIELDS:
                if rel_field in field:
                    field_score = 1.0
                    break

            # Tier (minimal weight — fairness consideration)
            tier_bonus = TIER_SCORE.get(tier, 0.50) * 0.1  # only 10% of edu score

            edu_entry_score = 0.60 * deg_score + 0.30 * field_score + 0.10 * tier_bonus
            best_edu_score = max(best_edu_score, edu_entry_score)

        edu_score = best_edu_score

    # Certifications
    cert_score = 0.0
    if certifications:
        ai_cert_count = 0
        for cert in certifications:
            cert_name = _normalize(cert.get("name", ""))
            cert_issuer = _normalize(cert.get("issuer", ""))
            combined = cert_name + " " + cert_issuer
            for ai_cert in AI_CERTS:
                if ai_cert in combined:
                    ai_cert_count += 1
                    break
        # Up to 3 relevant certs = full cert score
        cert_score = min(ai_cert_count / 3.0, 1.0) * 0.30

    # Combine: education (70%) + certifications (30%)
    return min(0.70 * edu_score + 0.30 * cert_score, 1.0)


# ═════════════════════════════════════════════════════════════════════════════
# DIMENSION 6: Career Trajectory Score (0–1)
# ═════════════════════════════════════════════════════════════════════════════
def score_trajectory(candidate: Dict[str, Any], jd: JobDescription) -> float:
    """
    Evaluates career growth pattern:
    - Promotions / title progression
    - Company size growth (small → large = good)
    - Increasing responsibility in descriptions
    - Consistency in domain (no random career jumps)
    """
    career_history: List[Dict] = candidate.get("career_history", [])
    
    if not career_history or len(career_history) < 2:
        return 0.5  # neutral for short careers

    scores = []

    # 1. Company size progression (higher = better)
    COMPANY_SIZE_RANK = {
        "1-10": 1, "11-50": 2, "51-200": 3,
        "201-500": 4, "501-1000": 5, "1001-5000": 6,
        "5001-10000": 7, "10001+": 8,
    }

    sizes = [
        COMPANY_SIZE_RANK.get(job.get("company_size", ""), 0)
        for job in career_history
    ]
    # Is the career trajectory towards larger companies?
    if len(sizes) >= 2:
        max_size = max(sizes)
        latest_size = sizes[0]  # most recent first
        if latest_size >= max_size * 0.75:
            scores.append(0.8)  # currently at or near biggest company
        else:
            scores.append(0.5)
    
    # 2. Domain consistency
    industries = [_normalize(job.get("industry", "")) for job in career_history]
    tech_count = sum(
        1 for ind in industries
        if any(kw in ind for kw in ["software", "it", "technology", "ai", "data"])
    )
    domain_score = tech_count / max(len(industries), 1)
    scores.append(domain_score)

    # 3. Average tenure at each role (1–3 years ideal, shows commitment)
    tenures = [job.get("duration_months", 0) for job in career_history]
    avg_tenure = sum(tenures) / max(len(tenures), 1)
    if 12 <= avg_tenure <= 36:
        tenure_score = 1.0
    elif avg_tenure < 12:
        tenure_score = 0.5  # job hopper
    elif avg_tenure <= 60:
        tenure_score = 0.8
    else:
        tenure_score = 0.6  # too long in same role
    scores.append(tenure_score)

    # 4. Career momentum: is the candidate currently employed?
    is_currently_employed = any(job.get("is_current", False) for job in career_history)
    scores.append(1.0 if is_currently_employed else 0.5)

    return sum(scores) / len(scores) if scores else 0.5


# ═════════════════════════════════════════════════════════════════════════════
# MAIN SCORING FUNCTION
# ═════════════════════════════════════════════════════════════════════════════

def compute_candidate_score(
    candidate: Dict[str, Any],
    jd: JobDescription,
) -> Dict[str, Any]:
    """
    Compute the full hybrid score for a candidate.
    
    Returns a dict with:
      - composite_score (float, 0–1)
      - dimension_scores (dict of each dimension's raw score)
      - n_core_skills (int)
      - reasoning (str)
    """
    # ── Compute each dimension ──────────────────────────────────────────────
    skill_score, n_core = score_skills(candidate, jd)
    title_score = score_title_career(candidate, jd)
    exp_score = score_experience(candidate, jd)
    engage_score = score_engagement(candidate, jd)
    edu_score = score_education(candidate, jd)
    traj_score = score_trajectory(candidate, jd)

    # ── Weighted composite ───────────────────────────────────────────────────
    composite = (
        WEIGHTS["skill"]       * skill_score +
        WEIGHTS["title"]       * title_score +
        WEIGHTS["experience"]  * exp_score +
        WEIGHTS["engagement"]  * engage_score +
        WEIGHTS["education"]   * edu_score +
        WEIGHTS["trajectory"]  * traj_score
    )
    composite = round(min(max(composite, 0.0), 1.0), 4)

    # ── Build reasoning string ───────────────────────────────────────────────
    profile = candidate.get("profile", {})
    redrob = candidate.get("redrob_signals", {})
    
    current_title = profile.get("current_title", "Unknown")
    years_exp = profile.get("years_of_experience", 0)
    response_rate = redrob.get("recruiter_response_rate", 0) or 0
    github = redrob.get("github_activity_score", -1)
    
    reasoning = (
        f"{current_title} with {years_exp:.1f} yrs; "
        f"{n_core} AI core skills; "
        f"response rate {response_rate:.2f}."
    )
    
    if github >= 0:
        reasoning += f" GitHub: {github:.0f}/100."
    
    return {
        "composite_score": composite,
        "dimension_scores": {
            "skill": round(skill_score, 4),
            "title": round(title_score, 4),
            "experience": round(exp_score, 4),
            "engagement": round(engage_score, 4),
            "education": round(edu_score, 4),
            "trajectory": round(traj_score, 4),
        },
        "n_core_skills": n_core,
        "reasoning": reasoning,
    }
