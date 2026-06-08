"""
orchestrator/main.py — v3 FINAL
Sovereign Certification Intelligence System (SCIS)
Agents League Hackathon 2026 — Track 2: Reasoning Agents

Fix: Phi-4-reasoning exposes internal safety reasoning when system prompt
conflicts with its built-in guidelines. Solution: embed instructions
directly in user message with explicit JSON-only output directive.
Chain: ALC-001 → ALC-002 → ALC-003 → ALC-004 (conditional loop) → ALC-005
"""

import os
import json
import logging
import time
from datetime import datetime
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("SCIS.Orchestrator")

MAX_RETRIES               = 3
RETRY_DELAY_SECONDS       = 2
ASSESSMENT_PASS_THRESHOLD = 0.75
ENGAGEMENT_RISK_THRESHOLD = 0.60
AT_RISK_THRESHOLD         = 0.30
ESCALATION_FLAG           = "ESCALATE_TO_HUMAN"
MAX_ASSESSMENT_ATTEMPTS   = 2

PII_FIELDS = {
    "ssn","social_security","password","credit_card",
    "dob","date_of_birth","real_name","phone","address","email"
}

# ── Agent task templates ──────────────────────────────────────────────────────
# Phi-4-reasoning works best with direct task framing in the user turn.
# We use a minimal system prompt and put all task logic in the user message.

AGENT_TASKS = {
    "ALC_001": """\
TASK: You are a learning path curator for AI/Legal compliance certification.
Analyze the learner data below and produce a structured learning path.
Cite regulatory frameworks: EU AI Act, NIST AI RMF, ISO 42001, US state AI laws.

OUTPUT: Respond with ONLY a valid JSON object. No explanation. No disclaimer. No markdown.
Required keys:
- modules: array of objects with {title, hours, framework_citations}
- estimated_total_hours: number
- cited_sources: array of strings
- jurisdiction_gaps: array of strings

LEARNER DATA:
{payload}""",

    "ALC_002": """\
TASK: You are a study plan generator for AI/Legal compliance certification.
Using the learning path and work capacity signals below, create a time-boxed study plan.
Respect meeting-heavy days, workload index, and peak focus windows.

OUTPUT: Respond with ONLY a valid JSON object. No explanation. No disclaimer. No markdown.
Required keys:
- weekly_schedule: array of objects with {day, topic, duration_minutes}
- daily_session_minutes: number
- buffer_days: array of strings
- estimated_completion_date: string

INPUT DATA:
{payload}""",

    "ALC_003": """\
TASK: You are an engagement assessment agent for AI/Legal compliance certification.
Analyze the engagement signals below and produce an engagement score.
Score range: 0.0 (no engagement) to 1.0 (full engagement).
If score is below 0.60, set escalation_flag to true.

OUTPUT: Respond with ONLY a valid JSON object. No explanation. No disclaimer. No markdown.
Required keys:
- engagement_score: float between 0.0 and 1.0
- risk_level: string — one of: low, medium, high
- escalation_flag: boolean
- intervention_recommendation: string

INPUT DATA:
{payload}""",

    "ALC_004": """\
TASK: You are a certification readiness assessment agent for AI/Legal compliance.
Evaluate the learner's readiness based on the study plan and assessment history below.
Passing threshold is 0.75. If below threshold, identify weak areas.
Base your assessment on: EU AI Act, NIST AI RMF, ISO 42001, US state AI regulations.

OUTPUT: Respond with ONLY a valid JSON object. No explanation. No disclaimer. No markdown.
Required keys:
- assessment_score: float between 0.0 and 1.0
- passed: boolean (true if score >= 0.75)
- question_citations: array of strings citing specific regulatory articles
- weak_areas: array of strings
- remediation_topics: array of strings

INPUT DATA:
{payload}""",

    "ALC_005": """\
TASK: You are a manager insights agent for AI/Legal compliance certification.
Synthesize the engagement summary and assessment results below into a manager report.
Flag human_review_required if any escalation conditions exist.
Flag at_risk as true if engagement_score is below 0.30.

OUTPUT: Respond with ONLY a valid JSON object. No explanation. No disclaimer. No markdown.
Required keys:
- manager_report: string summarizing learner status
- human_review_required: boolean
- at_risk: boolean
- recommended_actions: array of strings
- certification_readiness_summary: string

INPUT DATA:
{payload}""",
}

# ── Client ────────────────────────────────────────────────────────────────────
def build_client() -> AzureOpenAI:
    endpoint = os.getenv("AZURE_AI_PROJECT_ENDPOINT", "").rstrip("/")
    api_key  = os.getenv("AZURE_AI_PROJECT_KEY", "")
    if not endpoint or not api_key:
        raise EnvironmentError("AZURE_AI_PROJECT_ENDPOINT and AZURE_AI_PROJECT_KEY must be set.")
    base = endpoint.split("/api/projects/")[0] if "/api/projects/" in endpoint else endpoint
    return AzureOpenAI(
        azure_endpoint=base,
        api_key=api_key,
        api_version="2024-12-01-preview",
    )

def scrub_pii(payload: dict) -> dict:
    return {k: v for k, v in payload.items() if k.lower() not in PII_FIELDS}

def parse_json(raw: str, agent: str) -> dict:
    clean = raw.strip()
    # Strip think/reasoning tags Phi-4 sometimes emits
    if "<think>" in clean:
        end = clean.rfind("</think>")
        if end != -1:
            clean = clean[end + 8:].strip()
    # Strip markdown fences
    if "```" in clean:
        parts = clean.split("```")
        for part in parts:
            candidate = part.strip().lstrip("json").strip()
            if candidate.startswith("{"):
                clean = candidate
                break
    # Find first { to last }
    start = clean.find("{")
    end   = clean.rfind("}")
    if start != -1 and end != -1 and end > start:
        clean = clean[start:end+1]
    try:
        return json.loads(clean)
    except json.JSONDecodeError:
        logger.warning("%s — JSON parse failed. Raw preview: %s", agent, raw[:200])
        return {"raw_response": raw[:500], "parse_error": True}

def call_agent(client: AzureOpenAI, agent_key: str, payload: dict) -> dict:
    model        = os.getenv("PHI4_DEPLOYMENT_NAME", "Phi-4-reasoning")
    clean        = scrub_pii(payload)
    task_prompt  = AGENT_TASKS[agent_key].replace(
        "{payload}", json.dumps(clean, indent=2)
    )

    for attempt in range(1, MAX_RETRIES + 1):
        logger.info("%s — attempt %d/%d", agent_key, attempt, MAX_RETRIES)
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    # Minimal system prompt — task logic is in user turn
                    {
                        "role": "system",
                        "content": "You are a precise JSON-output agent. Output only valid JSON. No disclaimers. No explanations."
                    },
                    {
                        "role": "user",
                        "content": task_prompt
                    },
                ],
                max_tokens=2000,
                temperature=0.1,
            )
            raw    = response.choices[0].message.content or ""
            result = parse_json(raw, agent_key)
            result["_agent"]     = agent_key
            result["_timestamp"] = datetime.utcnow().isoformat()
            result["_attempt"]   = attempt
            logger.info("%s — completed.", agent_key)
            return result

        except Exception as exc:
            logger.warning("%s attempt %d error: %s", agent_key, attempt, exc)
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS)
            else:
                raise RuntimeError(
                    f"{agent_key} failed after {MAX_RETRIES} attempts: {exc}"
                ) from exc
    return {}

# ── Agent chain ───────────────────────────────────────────────────────────────
def run_alc001(client, learner_profile):
    logger.info("Stage 1/5 — ALC-001: Learning Path Curation")
    return call_agent(client, "ALC_001", learner_profile)

def run_alc002(client, alc001, work_signals):
    logger.info("Stage 2/5 — ALC-002: Study Plan Generation")
    return call_agent(client, "ALC_002", {**alc001, "work_signals": work_signals})

def run_alc003(client, alc002, engagement_history):
    logger.info("Stage 3/5 — ALC-003: Engagement Assessment")
    result = call_agent(client, "ALC_003", {**alc002, "engagement_history": engagement_history})
    score  = result.get("engagement_score", 1.0)
    if isinstance(score, (int, float)) and score < ENGAGEMENT_RISK_THRESHOLD:
        logger.warning("ALC-003: Engagement %.2f below threshold — escalation flagged.", score)
        result["escalation_flag"] = True
    else:
        result.setdefault("escalation_flag", False)
    return result

def run_alc004(client, alc002, assessment_history):
    logger.info("Stage 4/5 — ALC-004: Certification Assessment")
    for attempt_num in range(1, MAX_ASSESSMENT_ATTEMPTS + 1):
        payload = {**alc002, "assessment_history": assessment_history, "attempt_number": attempt_num}
        result  = call_agent(client, "ALC_004", payload)
        result["_assessment_attempt"] = attempt_num
        score = result.get("assessment_score", 0.0)
        if isinstance(score, (int, float)) and score >= ASSESSMENT_PASS_THRESHOLD:
            logger.info("ALC-004: PASSED — score %.2f", score)
            result["passed"] = True
            return result
        logger.warning("ALC-004: Score %.2f below threshold. Attempt %d/%d.",
                       score, attempt_num, MAX_ASSESSMENT_ATTEMPTS)
        assessment_history["last_failed_score"]     = score
        assessment_history["remediation_triggered"] = True
    result["passed"]          = False
    result["escalation_flag"] = ESCALATION_FLAG
    logger.error("ALC-004: FAILED after %d attempts. Escalating.", MAX_ASSESSMENT_ATTEMPTS)
    return result

def run_alc005(client, alc003, alc004, learner_profile):
    logger.info("Stage 5/5 — ALC-005: Manager Insights Synthesis")
    payload = {
        "learner_profile":    scrub_pii(learner_profile),
        "engagement_summary": alc003,
        "assessment_summary": alc004,
    }
    result = call_agent(client, "ALC_005", payload)
    escalations = []
    if alc003.get("escalation_flag"):
        escalations.append("Low engagement risk — ALC-003.")
    if alc004.get("escalation_flag") == ESCALATION_FLAG:
        escalations.append("Assessment failure after max attempts — ALC-004.")
    if escalations:
        result["human_review_required"] = True
        result["escalation_reasons"]    = escalations
        logger.warning("ALC-005: Human review required — %s", "; ".join(escalations))
    else:
        result.setdefault("human_review_required", False)
    return result

# ── Master orchestrator ───────────────────────────────────────────────────────
def orchestrate(learner_profile, work_signals, engagement_history, assessment_history):
    logger.info("═" * 60)
    logger.info("SCIS Session Started — Learner: %s | Target: %s",
                learner_profile.get("learner_id"),
                learner_profile.get("target_certification"))
    logger.info("═" * 60)

    client = build_client()
    alc001 = run_alc001(client, learner_profile)
    alc002 = run_alc002(client, alc001, work_signals)
    alc003 = run_alc003(client, alc002, engagement_history)
    alc004 = run_alc004(client, alc002, assessment_history)
    alc005 = run_alc005(client, alc003, alc004, learner_profile)

    output = {
        "session_id":              f"SCIS-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        "learner_id":              learner_profile.get("learner_id"),
        "target_certification":    learner_profile.get("target_certification"),
        "orchestration_completed": datetime.utcnow().isoformat(),
        "model_used":              os.getenv("PHI4_DEPLOYMENT_NAME", "Phi-4-reasoning"),
        "assessment_passed":       alc004.get("passed", False),
        "engagement_score":        alc003.get("engagement_score"),
        "assessment_score":        alc004.get("assessment_score"),
        "human_review_required":   alc005.get("human_review_required", False),
        "escalation_reasons":      alc005.get("escalation_reasons", []),
        "agent_results": {
            "ALC_001": alc001,
            "ALC_002": alc002,
            "ALC_003": alc003,
            "ALC_004": alc004,
            "ALC_005": alc005,
        },
        "manager_report": alc005.get("manager_report", ""),
    }

    logger.info("═" * 60)
    logger.info("SCIS Complete — %s | Assessment: %s | Engagement: %s | Review: %s",
        output["session_id"],
        "PASS" if output["assessment_passed"] else "FAIL",
        output["engagement_score"],
        "REQUIRED" if output["human_review_required"] else "Clear",
    )
    logger.info("═" * 60)
    return output

# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    result = orchestrate(
        learner_profile={
            "learner_id":               "LRN-0042",
            "role":                     "Legal Operations Analyst",
            "jurisdiction":             "United States",
            "current_certifications":   ["CIPP/US"],
            "target_certification":     "Certified AI Compliance Professional (CAICP)",
            "experience_years":         4,
            "preferred_learning_style": "case-based",
        },
        work_signals={
            "average_weekly_study_hours_available": 6,
            "peak_focus_window":    "07:00-09:00",
            "meeting_heavy_days":   ["Tuesday", "Thursday"],
            "current_workload_index": 0.72,
        },
        engagement_history={
            "sessions_completed_last_30_days":  5,
            "sessions_planned_last_30_days":    10,
            "average_session_duration_minutes": 22,
            "last_login_days_ago":              4,
            "self_reported_motivation":         "medium",
        },
        assessment_history={
            "prior_attempts":        0,
            "last_failed_score":     None,
            "topic_weak_areas":      ["EU AI Act Article 22", "Model Risk Management"],
            "remediation_triggered": False,
        },
    )

    with open("scis_session_output.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, default=str)

    logger.info("Output written to scis_session_output.json")
    print(json.dumps(result, indent=2, default=str))