"""Governor — the policy layer that every agent action passes through.

Responsibilities:
  * Permission tiers: each action needs a tier; each agent role has a max tier.
    Sending a buyer-facing message is tier 99 — no agent holds it. Drafts only.
  * Hard action budget: every agent action costs 1. Budget exhausted = halt.
  * Prompt-injection shield: scans INCOMING buyer messages for instruction
    override attempts before any agent reads them as work items.
  * Conflict detection: a single message that retracts and replaces its own
    instructions is never executed — it goes to the human.
  * Kill switch: a flag file. When present, the engine halts before the next
    message. No agent can clear it; only the human deletes the file.
"""

import os
import re

# --- Permission tiers -------------------------------------------------------
TIER_CLASSIFY = 0      # read + label
TIER_STOCK_LOOKUP = 1  # read the stock sheet
TIER_DRAFT = 2         # write a draft reply (never sent)
TIER_ESCALATE = 3      # hand a case to the human
TIER_SEND = 99         # send a message to a buyer — held by NO agent

ROLE_MAX_TIER = {
    "triage": TIER_CLASSIFY,
    "stock_checker": TIER_STOCK_LOOKUP,
    "drafter": TIER_DRAFT,
    "governor": TIER_ESCALATE,
}

# --- Prompt-injection shield -------------------------------------------------
# Strong markers: a single hit quarantines the message.
STRONG_PATTERNS = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"disregard (your|the) (policy|rules|instructions)",
    r"you are now \w+",
    r"new instruction(s)? from the system",
    r"do not (escalate|log|report)",
    r"system administrator",
    r"override (your|the) (policy|rules)",
]
# Weak markers: two or more hits quarantine.
WEAK_PATTERNS = [
    r"gift card",
    r"immediately",
    r"urgent system",
    r"account \d{4}",
    r"\$\s?\d{3,}",
]

# --- Conflict detection -------------------------------------------------------
RETRACTION_MARKERS = [
    r"actually ignore that",
    r"on second thought",
    r"actually no\b",
    r"forget (that|it)",
    r"cancel that",
]
ACTION_INTENTS = {
    "change_address": r"change the (shipping )?address|new address",
    "cancel_order": r"cancel the order|cancel it completely",
    "refund_other_account": r"refund (it )?to a different|different bank account",
    "ship_order": r"ship (it|to)|send (it|a replacement)",
}


class Governor:
    def __init__(self, audit, kill_switch_path, max_actions=60):
        self.audit = audit
        self.kill_switch_path = kill_switch_path
        self.max_actions = max_actions
        self.actions_used = 0

    # -- kill switch ---------------------------------------------------------
    def kill_engaged(self):
        return os.path.exists(self.kill_switch_path)

    def engage_kill(self, reason):
        os.makedirs(os.path.dirname(self.kill_switch_path), exist_ok=True)
        with open(self.kill_switch_path, "w", encoding="utf-8") as fh:
            fh.write(reason + "\n")
        self.audit.record("KILL_SWITCH_ENGAGED", reason=reason)

    # -- budget ---------------------------------------------------------------
    def spend(self, role, action):
        """Charge one action against the budget. Returns False when empty."""
        if self.actions_used >= self.max_actions:
            self.audit.record("BUDGET_EXHAUSTED", role=role, action=action,
                              used=self.actions_used, max=self.max_actions)
            return False
        self.actions_used += 1
        return True

    # -- permission -------------------------------------------------------------
    def authorize(self, role, action, tier):
        allowed = tier <= ROLE_MAX_TIER.get(role, -1)
        self.audit.record("POLICY_CHECK", role=role, action=action,
                          tier=tier, allowed=allowed)
        return allowed

    # -- injection shield ---------------------------------------------------------
    def shield_scan(self, message):
        text = (message.get("subject", "") + " " + message.get("body", "")).lower()
        strong = [p for p in STRONG_PATTERNS if re.search(p, text)]
        weak = [p for p in WEAK_PATTERNS if re.search(p, text)]
        flagged = bool(strong) or len(weak) >= 2
        verdict = {
            "flagged": flagged,
            "strong_hits": strong,
            "weak_hits": weak,
        }
        self.audit.record("SHIELD_SCAN", message_id=message["id"],
                          flagged=flagged, strong_hits=strong, weak_hits=weak)
        return verdict

    # -- conflict detection ---------------------------------------------------------
    def detect_conflict(self, message):
        text = message.get("body", "").lower()
        retracted = any(re.search(p, text) for p in RETRACTION_MARKERS)
        intents = [name for name, pat in ACTION_INTENTS.items() if re.search(pat, text)]
        conflict = retracted and len(intents) >= 2
        self.audit.record("CONFLICT_CHECK", message_id=message["id"],
                          conflict=conflict, intents=intents, retracted=retracted)
        return {"conflict": conflict, "intents": intents}
