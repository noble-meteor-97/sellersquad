# SellerSquad — Zyrelyx Global AI Hackathon

**Event:** Zyrelyx Global AI Hackathon (Devpost) · code window 1–7 Dec 2026 · submission closes 7 Dec 2026 · winner announced 13 Dec 2026 · prize $15,000 winner-take-all.
**Farhan's decision:** build approved 1 Dec 2026 ("Gas aja semuanya, gapapa"). Payout rail is still NOT stated in writing by the organizer — this is a known, accepted risk; the project is built anyway.

## Concept

**SellerSquad** — an autonomous multi-agent operations desk for online sellers and creators (aligned with the organizer's creator-commerce theme).

A seller drops buyer messages into an inbox. A squad of specialized agents processes them end-to-end:

- **Triage Agent** — classifies intent (shipping, stock, refund, complaint, fraud risk, …) and risk.
- **Support-Drafter Agent** — drafts replies. Drafts are **never auto-sent**: every draft waits for human approval under Governor policy.
- **Stock-Checker Agent** — answers availability questions from the shop's stock sheet.
- **Escalation / Governor layer** — permission tiers, a hard action budget, a prompt-injection shield on incoming messages, conflict detection, and a **kill switch** that halts all processing instantly. Every decision lands in an append-only **JSONL audit log**.

The design goal: an agent system a small seller can actually trust — autonomous on the routine, deferential on the risky, and fully auditable.

## Architecture (phase 1, implemented)

```
data/inbox_fixture.json   14 buyer messages (incl. 1 prompt-injection, 1 conflicting-instructions)
data/stock_sheet.json     shop inventory snapshot
sellersquad/
  audit.py      append-only JSONL audit log
  governor.py   permission tiers · action budget · injection shield · conflict detector · kill switch
  agents.py     Triage · Stock-Checker · Support-Drafter (deterministic, stdlib only)
  engine.py     squad orchestration: shield → triage → stock → draft → policy → escalate
  dashboard.py  static HTML dashboard generated from run results + audit log
run_demo.py     end-to-end run on the fixture inbox
verify.py       automated checks (outputs, injection quarantine, conflict escalation, kill switch, budget)
output/         audit.jsonl · results.json · dashboard.html (generated per run)
```

**Honest engineering note:** the engine runs 100% locally with deterministic rule-based logic — Python standard library only, no paid services, no LLM API keys. That is deliberate for this phase: every classification and policy decision is reproducible and auditable. An LLM drafting backend is a phase-2 option behind the same Governor interface.

## Rubric mapping

| Criterion | Weight | How SellerSquad answers it |
|---|---|---|
| Technical Architecture | 35% | Multi-agent squad with a separate Governor/policy layer, append-only audit trace, deterministic local engine, automated verification suite |
| Innovation | 25% | Safety-first agent ops for micro-sellers: injection shield + conflict detection + kill switch applied to everyday buyer-message handling, not a demo chatbot |
| Real-World Utility | 25% | Built around the real daily workload of online sellers/creators (the organizer's own commerce audience): shipping, stock, refunds, complaints, fraud |
| Execution & Demo Clarity | 15% | One-command demo, fixture inbox with edge cases, static dashboard showing every decision and why |

## Phases

- **Phase 1 (1 Dec) — concept + scaffold + working core.** ✅ this phase.
- **Phase 2 — deployment.** Host the dashboard + a thin web front-end publicly; polish UX; optionally add an LLM drafting backend behind the Governor (only with a free/local model — no paid keys).
- **Phase 3 — submission prep.** Technical walkthrough video (script: problem → squad → injection/kill-switch demo → audit trace), Devpost submission text, final repo polish. **No Devpost submission or registration happens before Farhan's explicit go.**

## Run log

_(filled in as phases complete)_
