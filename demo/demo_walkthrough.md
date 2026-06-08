# SCIS Demo Walkthrough
## Sovereign Certification Intelligence System
### Agents League Hackathon 2026 — Track 2: Reasoning Agents

---

## What This Demo Shows

A legal operations professional (LRN-0042) targeting the Certified AI Compliance
Professional (CAICP) certification is run through the full SCIS pipeline.
The system automatically curates their learning path, builds a study schedule,
assesses engagement risk, evaluates certification readiness, and delivers a
manager report — all without human intervention until escalation is required.

---

## Prerequisites

- Python 3.10+
- Azure AI Foundry account with a deployed chat completion model
- `.env` file populated from `.env.example`

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your Azure credentials
```

---

## Step 1 — Run the Orchestrator

```bash
python orchestrator/main.py
```

**Expected log output:**
```
SCIS Session Started — Learner: LRN-0042 | Target: CAICP
Stage 1/5 — ALC-001: Learning Path Curation
Stage 2/5 — ALC-002: Study Plan Generation
Stage 3/5 — ALC-003: Engagement Assessment
Stage 4/5 — ALC-004: Certification Assessment
Stage 5/5 — ALC-005: Manager Insights Synthesis
SCIS Complete — Assessment: PASS | Engagement: 0.45 | Review: REQUIRED
```

---

## Step 2 — Observe the Reasoning Chain

### ALC-001 Output
The Learning Path Curator returns 7 modules totaling 34 hours, citing EU AI Act,
NIST AI RMF, ISO 42001, and US state AI laws. It identifies 3 jurisdiction gaps
specific to this learner's profile.

### ALC-002 Output
The Study Plan Generator respects the learner's work signals — Tuesday and Thursday
are correctly blocked as meeting-heavy days. Buffer days are automatically assigned.
Estimated completion date calculated based on available weekly capacity.

### ALC-003 Output — Escalation Triggered
```json
{
  "engagement_score": 0.45,
  "risk_level": "high",
  "escalation_flag": true,
  "intervention_recommendation": "Increase monitoring and provide motivational support"
}
```
Engagement score 0.45 falls below the 0.60 threshold. Escalation flag fires.
This demonstrates the safety guardrail operating correctly.

### ALC-004 Output — Remediation Loop
```
Attempt 1: Score 0.68 — below 0.75 threshold — remediation triggered
Attempt 2: Score 0.78 — PASSED
```
The conditional retry loop fires on the first attempt. The agent identifies
EU AI Act Article 22 as the weak area and adjusts. Second attempt passes.
This is the core reasoning demonstration — the agent adapts, not just retries.

### ALC-005 Output — Manager Report
```json
{
  "manager_report": "The Legal Operations Analyst passed the assessment with 0.78
    but engagement score of 0.45 indicates high risk. EU AI Act Article 22
    requires targeted remediation.",
  "human_review_required": true,
  "at_risk": false,
  "recommended_actions": [
    "Increase monitoring and motivational support",
    "Focus remediation on EU AI Act Article 22",
    "Enhance NIST AI RMF Model Risk Management training"
  ]
}
```

---

## Step 3 — Review the Sovereign Output Package

```bash
type scis_session_output.json
```

The complete JSON package contains all five agent outputs, escalation reasons,
assessment scores, engagement scores, and the full manager report in one
structured, auditable document.

---

## Key Behaviors to Highlight in Demo

| Behavior | Where It Appears |
|----------|-----------------|
| Regulatory citation | ALC-001 modules cite specific frameworks |
| Capacity-aware scheduling | ALC-002 blocks Tuesday/Thursday automatically |
| Guardrail escalation | ALC-003 fires at 0.45 engagement score |
| Conditional retry loop | ALC-004 remediates and passes on attempt 2 |
| Human-in-the-loop flag | ALC-005 surfaces escalation to manager |
| PII protection | No real names in any payload — learner_id only |

---

## Synthetic Data Notice

The learner profile used in this demo (`LRN-0042`) is entirely synthetic.
No real personal data, credentials, or assessment records were used.
All regulatory citations reference publicly available frameworks.

---

## Architecture Diagram

See `architecture_diagram.png` in the repository root.

---

*SCIS — Built on Microsoft Azure AI Foundry | gpt-4.1-mini | Python 3.12*
*DISMD AI Productions & Solutions | The Docendo Franchise*
