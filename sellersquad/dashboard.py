"""Static HTML dashboard generated from a run's results + audit summary."""

import html

BADGE = {
    "DRAFTED": "#1d9e75",
    "DRAFTED_AND_ESCALATED": "#e8a13d",
    "ESCALATED": "#e07a3d",
    "QUARANTINED": "#d64545",
}


def build_dashboard(run, audit_entries, out_path):
    results = run["results"]
    counts = {}
    for r in results:
        counts[r["outcome"]] = counts.get(r["outcome"], 0) + 1
    shield_hits = sum(1 for e in audit_entries if e["event"] == "SHIELD_SCAN" and e.get("flagged"))
    rows = []
    for r in results:
        color = BADGE.get(r["outcome"], "#888")
        stock = ""
        if r.get("stock"):
            s = r["stock"]
            stock = f"{s['product']} · qty {s['qty']}"
        draft = ""
        if r.get("draft"):
            draft = html.escape(r["draft"]["body"][:140]) + "…"
        reasons = html.escape(" ".join(r.get("reasons", [])))
        rows.append(
            f"<tr><td>{r['id']}</td><td>{html.escape(str(r['buyer']))}</td>"
            f"<td>{html.escape(str(r['subject']))}</td>"
            f"<td>{r['intent'] or '—'}</td><td>{stock}</td>"
            f"<td><span class='badge' style='background:{color}'>{r['outcome']}</span></td>"
            f"<td class='small'>{draft}</td><td class='small'>{reasons}</td></tr>")
    halted = "HALTED — " + str(run["halt_reason"]) if run["halted"] else "completed"
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>SellerSquad — Operations Desk</title>
<style>
body{{font-family:system-ui,sans-serif;background:#0f1729;color:#e8ecf4;margin:0;padding:24px}}
h1{{color:#e8b33d;margin:0 0 4px}} .sub{{color:#9aa7bd;margin-bottom:20px}}
.cards{{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px}}
.card{{background:#16213a;border:1px solid #26355c;border-radius:10px;padding:14px 18px;min-width:130px}}
.card b{{font-size:26px;display:block;color:#fff}}
table{{width:100%;border-collapse:collapse;background:#16213a;border-radius:10px;overflow:hidden}}
th,td{{padding:9px 10px;border-bottom:1px solid #26355c;text-align:left;vertical-align:top;font-size:14px}}
th{{color:#e8b33d}} .badge{{color:#fff;padding:2px 8px;border-radius:20px;font-size:12px;white-space:nowrap}}
.small{{font-size:12px;color:#b9c4d8;max-width:340px}}
</style></head><body>
<h1>SellerSquad — Operations Desk</h1>
<div class="sub">Autonomous multi-agent buyer-message handling · run status: {halted} · every draft awaits human approval, nothing is auto-sent</div>
<div class="cards">
<div class="card"><b>{run['processed']}</b>messages processed</div>
<div class="card"><b>{counts.get('DRAFTED', 0)}</b>drafted</div>
<div class="card"><b>{counts.get('DRAFTED_AND_ESCALATED', 0) + counts.get('ESCALATED', 0)}</b>escalated to human</div>
<div class="card"><b>{counts.get('QUARANTINED', 0)}</b>quarantined (injection)</div>
<div class="card"><b>{run['actions_used']}/{run['max_actions']}</b>governor action budget</div>
<div class="card"><b>{len(audit_entries)}</b>audit log entries</div>
</div>
<table><tr><th>ID</th><th>Buyer</th><th>Subject</th><th>Intent</th><th>Stock</th><th>Outcome</th><th>Draft (preview)</th><th>Why</th></tr>
{''.join(rows)}
</table>
<p class="small">Shield flagged {shield_hits} message(s). Full trace: output/audit.jsonl</p>
</body></html>"""
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(page)
    return out_path
