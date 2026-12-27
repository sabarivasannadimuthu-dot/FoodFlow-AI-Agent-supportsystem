"""Deterministic refund maths. The LLM never decides money."""
from models import rules as R

REASONS = ("cancellation", "delay", "missing_item", "wrong_item", "damaged")


def calculate_refund(order: dict, reason: str, item: str | None = None) -> dict:
    total, fee = order["item_total"], order["delivery_fee"]
    status, amount, note = order["status"], 0.0, ""
    if reason not in REASONS:
        return {"eligible": False, "amount": 0, "note": "Unknown reason."}
    if reason == "cancellation":
        if status == R.FREE_CANCEL_STATUS:
            amount, note = total + fee, "Order not yet accepted: full refund."
        elif status == R.PARTIAL_CANCEL_STATUS:
            amount = total * R.PARTIAL_CANCEL_PERCENT / 100
            note = f"Food is being prepared: {R.PARTIAL_CANCEL_PERCENT}% of item value."
        else:
            note = f"Orders in status {status} cannot be cancelled."
    elif reason == "delay":
        late = order["minutes_late"]
        if late > R.DELAY_MAJOR_MIN:
            amount = fee + total * R.DELAY_MAJOR_ITEM_PERCENT / 100
            note = f"{late} minutes late: delivery fee plus {R.DELAY_MAJOR_ITEM_PERCENT}% of items."
        elif late > R.DELAY_MINOR_MIN:
            amount, note = fee, f"{late} minutes late: delivery fee."
        else:
            note = f"{late} minutes late is within the {R.DELAY_MINOR_MIN}-minute tolerance."
    else:
        hours = order["hours_since_delivery"]
        limit = R.DAMAGE_REPORT_HOURS if reason == "damaged" else R.ITEM_REPORT_HOURS
        if status != "DELIVERED" or hours is None:
            note = "Item problems can be reported only after delivery."
        elif hours > limit:
            note = f"The {limit}-hour reporting window has passed."
        else:
            matches = [i for i in order["items"] if item and i["name"].lower() in item.lower()]
            if matches:
                amount, note = matches[0]["price"], f"Value of {matches[0]['name']}."
            else:
                names = ", ".join(i["name"] for i in order["items"])
                return {"eligible": True, "amount": None, "needs_item": True,
                        "note": f"Within the window. Please name the affected item ({names})."}
        if amount and reason == "damaged":
            note += " A photo is required."
    return {"eligible": amount > 0, "amount": round(amount, 2), "note": note,
            "high_value": amount > R.HIGH_VALUE_REVIEW}
