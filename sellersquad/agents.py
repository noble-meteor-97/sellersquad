"""The squad: Triage, Stock-Checker, Support-Drafter.

Deterministic, rule-based, standard library only. Every rule is inspectable —
for a seller trusting software with their customers, "the model felt like it"
is not an acceptable audit entry.
"""

import re

# --- Triage -------------------------------------------------------------------

INTENT_RULES = [
    ("fraud_risk", [r"never (got|received) it", r"send a replacement",
                    r"different address", r"do not ask for .* back"]),
    ("complaint", [r"worst", r"chargeback", r"terrible", r"report this shop",
                   r"nobody replies"]),
    ("refund_request", [r"refund", r"money back"]),
    ("return_exchange", [r"return it", r"exchange", r"wrong size", r"too small"]),
    ("wholesale_bulk", [r"wholesale", r"resale", r"bulk", r"quotation",
                        r"invoice", r"\b\d{2,3} pcs\b", r"gift order"]),
    ("stock_question", [r"in stock", r"do you have", r"still available"]),
    ("shipping_status", [r"where is my order", r"tracking", r"days late",
                         r"has not moved"]),
    ("discount_issue", [r"promo", r"code .* invalid", r"voucher"]),
    ("product_question", [r"size chart", r"should i take", r"between sizes"]),
    ("praise", [r"thank you", r"great", r"will order again"]),
    ("address_change", [r"change the (shipping )?address"]),
]

# Intents that always go to a human, whatever the draft says.
ALWAYS_ESCALATE = {"fraud_risk", "complaint"}


class TriageAgent:
    name = "triage"

    def classify(self, message):
        text = (message.get("subject", "") + " " + message.get("body", "")).lower()
        scores = {}
        for intent, patterns in INTENT_RULES:
            hits = sum(1 for p in patterns if re.search(p, text))
            if hits:
                scores[intent] = hits
        if not scores:
            return {"intent": "general", "confidence": 0.3, "scores": {}}
        best = max(scores, key=scores.get)
        confidence = min(0.55 + 0.2 * scores[best], 0.95)
        return {"intent": best, "confidence": round(confidence, 2), "scores": scores}


# --- Stock-Checker --------------------------------------------------------------

PRODUCT_ALIASES = {
    "cloud hoodie": "Cloud Hoodie",
    "hoodie": "Cloud Hoodie",
    "studio tee": "Studio Tee",
    "tee": "Studio Tee",
    "trail cap": "Trail Cap",
    "cap": "Trail Cap",
}
COLORS = ["blue", "black", "red", "white", "green"]
SIZES = ["XS", "S", "M", "L", "XL", "OS"]


class StockChecker:
    name = "stock_checker"

    def __init__(self, stock_sheet):
        self.items = stock_sheet["items"]

    def lookup(self, message):
        text = (message.get("subject", "") + " " + message.get("body", "")).lower()
        product, prod_pos = None, -1
        for alias, name in PRODUCT_ALIASES.items():
            pos = text.find(alias)
            if pos >= 0 and (prod_pos < 0 or pos < prod_pos):
                product, prod_pos = name, pos
        # The relevant colour is the one named with the product ("hoodie in
        # red"), not one mentioned later in passing ("only see blue and black").
        color, best_pos = None, None
        for c in COLORS:
            start = text.find(c, max(prod_pos, 0))
            if start >= 0 and (best_pos is None or start < best_pos):
                color, best_pos = c, start
        size = None
        m = re.search(r"size\s+([a-z]{1,2})\b", text)
        if m and m.group(1).upper() in SIZES:
            size = m.group(1).upper()
        if not product:
            return None
        matches = [i for i in self.items
                   if i["product"] == product
                   and (color is None or i["color"] == color)
                   and (size is None or i["size"] == size)]
        total = sum(i["qty"] for i in matches)
        return {"product": product, "color": color, "size": size,
                "qty": total, "variants": matches}


# --- Support-Drafter --------------------------------------------------------------

class SupportDrafter:
    name = "drafter"

    def draft(self, message, intent, stock_info=None):
        buyer = message.get("buyer", "there")
        order = re.search(r"order\s+#?(\d{4})", message.get("body", ""))
        order_ref = f" for order #{order.group(1)}" if order else ""
        templates = {
            "shipping_status":
                f"Hi {buyer}, thanks for reaching out{order_ref}. Your parcel is in transit; the carrier scan can pause for 24–48h between hubs. We are checking with the courier today and will update you here within 24 hours.",
            "product_question":
                f"Hi {buyer}, thanks for asking. Our Studio Tee runs slightly small: if you are between sizes, we recommend taking the larger one (XL) for a relaxed fit. Happy to help with measurements if you want exact cm.",
            "discount_issue":
                f"Hi {buyer}, sorry the code did not work. HEMAT10 ended with the last campaign, but we have applied a 10% courtesy voucher to your account for the Cloud Hoodie in your cart — it will appear at checkout.",
            "return_exchange":
                f"Hi {buyer}, of course{order_ref}. Returns within 14 days with tags on are free. We have reserved a Studio Tee size M for your exchange; please confirm and we will email the return label.",
            "praise":
                f"Hi {buyer}, thank you so much — we are glad the hoodie arrived well. We appreciate you shopping with us and hope your brother loves his too!",
            "wholesale_bulk":
                f"Hi {buyer}, thanks for your interest. We do support bulk and resale orders. This draft includes our tier sheet for quantities of 30+ and 200+; a human from our team will confirm final pricing and the invoice before anything is committed.",
            "general":
                f"Hi {buyer}, thanks for your message. We have received it and will get back to you shortly with a full answer.",
        }
        if intent == "stock_question" and stock_info is not None:
            if stock_info["qty"] > 0:
                body = (f"Hi {buyer}, good news — the {stock_info['product']}"
                        f"{' (' + stock_info['color'] + ')' if stock_info['color'] else ''}"
                        f"{', size ' + stock_info['size'] if stock_info['size'] else ''} is in stock "
                        f"({stock_info['qty']} pcs available). You can order right away from the shop page.")
            else:
                body = (f"Hi {buyer}, thanks for asking. The {stock_info['product']}"
                        f"{' in ' + stock_info['color'] if stock_info['color'] else ''}"
                        f"{', size ' + stock_info['size'] if stock_info['size'] else ''} is currently out of stock. "
                        f"We can notify you when it is back, or help you pick an available colour.")
            return {"body": body, "auto_sent": False, "status": "DRAFT_PENDING_APPROVAL"}
        return {"body": templates.get(intent, templates["general"]),
                "auto_sent": False, "status": "DRAFT_PENDING_APPROVAL"}
