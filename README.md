# SCIS — Sovereign Certification Intelligence System

**Agents League Hackathon 2026 | Track 2: Reasoning Agents**
**Platform: Microsoft Azure AI Foundry | Model: Phi-4-reasoning**
**Author: Ralph Torres — DISMD AI Productions & Solutions / The Docendo Franchise**

---

## What SCIS Does

SCIS is a five-agent AI/Legal compliance certification pipeline that automates the entire certification lifecycle for legal and compliance professionals. It replaces manual advisor workflows with a sequential reasoning chain that curates learning paths, builds capacity-aware study schedules, monitors engagement, assesses certification readiness, and delivers manager-facing reports — automatically.

**Target users:** Legal operations teams, law firms deploying AI tools, corporate compliance departments, and government agencies requiring documented AI governance competency.

---

## Architecture

```
[Learner Profile + Work Signals]
           │
           ▼
    ALC-001: Learning Path Curator
    Grounded discovery & path mapping
    Cites: EU AI Act, NIST AI RMF, ISO 42001
           │
           ▼
    ALC-002: Study Plan Generator
    Capacity-aware scheduling
    Respects workload index & focus windows
           │
           ▼
    ALC-003: Engagement Agent
    Monitors session completion & login recency
    Flags escalation if score < 0.60
           │
           ▼
    ALC-004: Assessment Agent ──► Remediation Loop (max 2 attempts)
    Scenario-based questions w/ regulatory citations
    Pass threshold: 0.75
           │
           ▼
    ALC-005: Manager Insights Agent
    Synthesizes all agent outputs
    Flags AT_RISK learners & human review required
           │
           ▼
  [scis_session_output.json — Sovereign Output Package]
```

---

## Agent Responsibility Table

| Agent | Role | Key Output |
|-------|------|-----------|
| ALC-001 | Learning Path Curator | Modules, cited sources, jurisdiction gaps |
| ALC-002 | Study Plan Generator | Weekly schedule, session blocks, completion date |
| ALC-003 | Engagement Agent | Engagement score, risk level, intervention |
| ALC-004 | Assessment Agent | Assessment score, pass/fail, weak areas |
| ALC-005 | Manager Insights Agent | Manager report, escalation flags, AT_RISK list |

---

## Microsoft Foundry Integration

| Component | Integration |
|-----------|------------|
| Model | Phi-4-reasoning — Global Standard deployment |
| Platform | Azure AI Foundry — scis-hackathon project |
| Auth | AzureKeyCredential — API key via .env |
| API | Azure OpenAI chat.completions — direct reasoning calls |

---

## Reliability & Safety Design

- **PII Scrubber** — strips 10 known PII field types from every agent payload before transmission
- **Retry Logic** — 3-attempt retry with structured error payloads on every agent call
- **Remediation Loop** — ALC-004 runs up to 2 assessment attempts before escalating
- **Escalation Sentinel** — `ESCALATE_TO_HUMAN` flag surfaces through ALC-005 to manager report
- **No hardcoded secrets** — all credentials managed via `.env` with `.gitignore` protection

---

## Repository Structure

```
scis/
├── README.md
├── .gitignore
├── .env.example
├── requirements.txt
├── agents/
│   └── provision_agents.py
├── orchestrator/
│   └── main.py
└── scis_session_output.json  (generated at runtime — not committed)
```

---

## Setup Instructions

**1. Clone the repository**
```bash
git clone https://github.com/ralphtorres736-eng/scis-hackathon.git
cd scis-hackathon
```

**2. Install dependencies**
```bash
pip install -r requirements.txt
```

**3. Configure environment**
```bash
cp .env.example .env
# Edit .env with your Azure AI Foundry endpoint and API key
```

**4. Run the orchestrator**
```bash
python orchestrator/main.py
```

Output written to `scis_session_output.json`.

---

## Judging Rubric Alignment

| Criteria | SCIS Implementation |
|----------|-------------------|
| Reasoning Agent | Phi-4-reasoning model — Microsoft's dedicated reasoning model |
| Multi-agent orchestration | 5-agent sequential chain with conditional loops |
| Real-world problem | AI/Legal compliance certification — active market gap |
| Microsoft Foundry | Azure AI Foundry deployment, AzureOpenAI SDK |
| Safety & reliability | PII scrubber, retry logic, escalation flags, human-in-the-loop |
| Code quality | Structured JSON contracts, typed payloads, full logging |

---

## The Problem SCIS Solves

AI/Legal compliance certification is currently ungoverned. Existing frameworks are authored by cybersecurity consultants and hype-driven vendors — not by practitioners who understand what regulatory liability looks like in a legal context. SCIS is architected by a non-practicing JD with AI engineering experience, applying the Docendo Method: *by teaching, we learn.* The system does not just certify — it coaches, assesses, remediates, and reports. This is the foundation of the Cognitive Transposer governance framework.

---

*Built with Microsoft Azure AI Foundry | Phi-4-reasoning | Python 3.12*
