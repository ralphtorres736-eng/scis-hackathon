"""
provision_agents.py — v3 FINAL
SCIS — Sovereign Certification Intelligence System
Agents League Hackathon 2026 — Track 2: Reasoning Agents

Path A: Direct completions pattern using Phi-4-reasoning.
No Assistants API. No persistent agent IDs.
Each ALC agent is a function that calls chat.completions.create()
with its system prompt and the incoming payload.

Run this file to verify connectivity and test each agent responds.
"""

import os
import json
import sys
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

ENDPOINT  = os.getenv("AZURE_AI_PROJECT_ENDPOINT", "").rstrip("/")
API_KEY   = os.getenv("AZURE_AI_PROJECT_KEY", "")
MODEL     = os.getenv("PHI4_DEPLOYMENT_NAME", "Phi-4-reasoning")

if not ENDPOINT or not API_KEY:
    print("[ERROR] AZURE_AI_PROJECT_ENDPOINT and AZURE_AI_PROJECT_KEY must be set in .env")
    sys.exit(1)

# Resource-level endpoint for completions
if "/api/projects/" in ENDPOINT:
    BASE = ENDPOINT.split("/api/projects/")[0]
else:
    BASE = ENDPOINT

client = AzureOpenAI(
    azure_endpoint=BASE,
    api_key=API_KEY,
    api_version="2024-12-01-preview",
)

print(f"Endpoint : {BASE}")
print(f"Model    : {MODEL}")
print("=" * 60)

# ── Quick connectivity test ───────────────────────────────────────────────────
print("Running connectivity test...")
try:
    test = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "Reply with OK only."}],
        max_tokens=10,
    )
    print(f"  CONNECTION OK — response: {test.choices[0].message.content.strip()}")
except Exception as exc:
    print(f"  CONNECTION FAILED — {exc}")
    sys.exit(1)

print("=" * 60)
print("All agents use direct completions. No agent IDs required.")
print("Orchestrator calls each agent function with its system prompt.")
print("=" * 60)
print()
print("UPDATE your .env — remove ALC_*_AGENT_ID lines, they are not used.")
print("The model and endpoint are all that is needed.")
print()
print("SCIS is ready to run via: python orchestrator/main.py")