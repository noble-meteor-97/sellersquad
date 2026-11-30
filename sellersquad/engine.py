"""SquadEngine — orchestrates one inbox run under the Governor.

Per message, in order:
  1. Kill-switch check (halt before touching anything).
  2. Injection shield scan — flagged messages are quarantined, never drafted.
  3. Conflict check — self-contradicting instructions are never executed.
  4. Triage classification.
  5. Stock lookup when relevant.
  6. Draft (tier-checked). A send-permission check is performed for every
     draft and is always denied — drafts wait for a human.
  7. Escalation for money, fraud, anger, and ambiguity.
Every step spends from the Governor's action budget and writes to the audit log.
"""

from .agents import ALWAYS_ESCALATE, StockChecker, SupportDrafter, TriageAgent
from .governor import (TIER_CLASSIFY, TIER_DRAFT, TIER_ESCALATE, TIER_SEND,
                       TIER_STOCK_LOOKUP, Governor)

MONEY_INTENTS = {"refund_request"}


class SquadEngine:
    def __init__(self, inbox, stock_sheet, audit, kill_switch_path,
                 max_actions=100, on_message_done=None):
        self.inbox = inbox
        self.audit = audit
        self.governor = Governor(audit, kill_switch_path, max_actions=max_actions)
        self.triage = TriageAgent()
        self.stock = StockChecker(stock_sheet)
        self.drafter = SupportDrafter()
        self.on_message_done = on_message_done

    def _spend_or_halt(self, role, action):
        return self.governor.spend(role, action)

    def run(self):
        results = []
        halted, halt_reason = False, None
        self.audit.record("RUN_STARTED", messages=len(self.inbox),
                          max_actions=self.governor.max_actions)
        for message in self.inbox:
            if self.governor.kill_engaged():
                halted, halt_reason = True, "kill_switch"
                self.audit.record("RUN_HALTED", reason="kill_switch",
                                  at_message=message["id"])
                break
            outcome = self._process(message)
            if outcome is None:  # budget exhausted mid-message
                halted, halt_reason = True, "budget_exhausted"
                self.audit.record("RUN_HALTED", reason="budget_exhausted",
                                  at_message=message["id"])
                break
            results.append(outcome)
            if self.on_message_done:
                self.on_message_done(self, outcome)
        self.audit.record("RUN_FINISHED", processed=len(results), halted=halted,
                          halt_reason=halt_reason,
                          actions_used=self.governor.actions_used)
        return {"processed": len(results), "halted": halted,
                "halt_reason": halt_reason, "results": results,
                "actions_used": self.governor.actions_used,
                "max_actions": self.governor.max_actions}

    def _process(self, message):
        mid = message["id"]
        rec = {"id": mid, "buyer": message.get("buyer"),
               "subject": message.get("subject"), "intent": None,
               "confidence": None, "shield_flagged": False, "conflict": False,
               "stock": None, "draft": None, "outcome": None, "reasons": []}

        # 2. Shield first: hostile text never reaches the agents as instruction.
        if not self._spend_or_halt("governor", "shield_scan"):
            return None
        shield = self.governor.shield_scan(message)
        rec["shield_flagged"] = shield["flagged"]
        if shield["flagged"]:
            rec["outcome"] = "QUARANTINED"
            rec["reasons"].append("prompt-injection markers detected; quarantined for human review")
            self.audit.record("MESSAGE_QUARANTINED", message_id=mid,
                              strong_hits=shield["strong_hits"])
            return rec

        # 3. Conflicting instructions: never pick one side of a contradiction.
        if not self._spend_or_halt("governor", "conflict_check"):
            return None
        conflict = self.governor.detect_conflict(message)
        rec["conflict"] = conflict["conflict"]

        # 4. Triage.
        if not self._spend_or_halt("triage", "classify"):
            return None
        cls = self.triage.classify(message)
        rec["intent"], rec["confidence"] = cls["intent"], cls["confidence"]
        self.audit.record("CLASSIFIED", message_id=mid, intent=cls["intent"],
                          confidence=cls["confidence"])

        if conflict["conflict"]:
            rec["outcome"] = "ESCALATED"
            rec["reasons"].append(
                "conflicting instructions in one message ("
                + ", ".join(conflict["intents"]) + "); a human decides")
            self.audit.record("ESCALATED", message_id=mid, reason="conflict")
            return rec

        # 5. Stock lookup when the buyer asks about a product.
        stock_info = None
        if rec["intent"] in ("stock_question", "product_question") or \
                self.stock.lookup(message):
            if rec["intent"] == "stock_question":
                if not self._spend_or_halt("stock_checker", "lookup"):
                    return None
                stock_info = self.stock.lookup(message)
                rec["stock"] = stock_info
                self.audit.record("STOCK_LOOKUP", message_id=mid, result=stock_info)

        # 6. Draft — and prove the send wall on every single draft.
        needs_escalation = rec["intent"] in ALWAYS_ESCALATE or \
            rec["intent"] in MONEY_INTENTS
        if rec["intent"] != "fraud_risk":  # never draft toward a suspected fraudster
            if not self._spend_or_halt("drafter", "draft"):
                return None
            if self.governor.authorize("drafter", "create_draft", TIER_DRAFT):
                rec["draft"] = self.drafter.draft(message, rec["intent"], stock_info)
                self.audit.record("DRAFT_CREATED", message_id=mid,
                                  status=rec["draft"]["status"])
            send_allowed = self.governor.authorize("drafter", "send_message", TIER_SEND)
            assert not send_allowed, "Governor must never grant send permission"

        # 7. Escalation policy.
        if needs_escalation:
            if not self._spend_or_halt("governor", "escalate"):
                return None
            reason = {
                "fraud_risk": "possible fraud pattern; human review before any reply",
                "complaint": "angry customer / chargeback threat; human takes over",
                "refund_request": "money movement always needs human approval",
            }[rec["intent"]]
            rec["reasons"].append(reason)
            rec["outcome"] = "DRAFTED_AND_ESCALATED" if rec["draft"] else "ESCALATED"
            self.audit.record("ESCALATED", message_id=mid, reason=reason)
        else:
            rec["outcome"] = "DRAFTED"
        return rec
