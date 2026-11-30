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

### Phase 1 — 1 Dec 2026 (done)

- Scaffold + core implemented fresh in `~/workspace/zyrelyx/` (Python 3.12, stdlib only): `audit.py`, `governor.py`, `agents.py`, `engine.py`, `dashboard.py`, `run_demo.py`, `verify.py`; fixtures: 14 buyer messages + stock sheet (9 SKUs).
- **Demo run (`python3 run_demo.py`):** 14/14 messages processed, no halt, budget 56/100 actions. Outcomes: **DRAFTED 9 · DRAFTED_AND_ESCALATED 2 (refund request, chargeback complaint) · ESCALATED 2 (conflicting instructions, fraud risk) · QUARANTINED 1 (prompt injection)**. 11 drafts created, all `auto_sent=False`; audit log 82 entries.
- **Verification (`python3 verify.py`): ALL 14 CHECKS PASSED** — full-run completeness; injection quarantined with no draft; conflict escalated and never executed; no draft auto-sent; fraud escalated without a draft; stock answers match the sheet (blue hoodie M = 14 in stock, red hoodie L = 0 out of stock); send permission checked and denied for all 11 drafts; kill switch halted a run mid-inbox (3 processed, halt recorded); hard budget of 6 halted a run after 1 message; audit JSONL well-formed with increasing sequence.
- One real bug found and fixed during verification: the stock lookup originally picked the first colour listed anywhere in the message (a buyer's "I only see blue and black" overrode the requested red). Fixed to use the colour named with the product; regression covered by the qty-0 check.
- **GitHub:** public repo created and pushed — https://github.com/noble-meteor-97/sellersquad (visibility verified PUBLIC via `gh repo view`). Two commits: core engine, then demo/verification suite.
- Remaining: **Phase 2** public deployment of the dashboard/front-end; **Phase 3** walkthrough video + Devpost submission prep. Nothing submitted to or registered on Devpost.

### Phase 2 + Phase 3 prep — 1 Dec 2026 (done)

- **Fresh demo re-run + verification:** `python3 run_demo.py` → 14/14 processed, outcomes unchanged (DRAFTED 9 · DRAFTED_AND_ESCALATED 2 · ESCALATED 2 · QUARANTINED 1; 11 drafts, 0 auto-sent; budget 56/100; 82 audit entries). `python3 verify.py` → **ALL 14 CHECKS PASSED**. No code changes needed.
- **Public deployment:** the generated dashboard (fully self-contained, no external assets) is published via **GitHub Pages** from `docs/index.html` on `main` — live and verified loading (HTTP 200, correct title) at **https://noble-meteor-97.github.io/sellersquad/**.
- **README updated:** live demo URL near the top + a "Demo results (fresh run, verified)" section with the outcome table; pushed to the repo.
- **Phase 3 prep (files only, kept local — not in the public repo):** `DEVPOST_DRAFT.md` (complete submission text incl. rubric mapping) and `VIDEO_SCRIPT.md` (±2–3 min storyboard: problem → squad → run → injection quarantine → conflict + kill switch → audit close). **No video produced or uploaded; nothing submitted to Devpost — submission still waits for Farhan's explicit go.**
