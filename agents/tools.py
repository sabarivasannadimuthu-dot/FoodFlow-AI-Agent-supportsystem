"""Safe tools. Every function takes a trusted Session and enforces ownership."""
from langsmith import traceable
from agents.business_rules import calculate_refund
from data.database import connect, many, one
from guardrails.guards import redact
from models.schemas import Session
from rag import retriever

DENIED = {"error": "Order not found or you are not allowed to view it."}


def _owned_order(session: Session, order_id: str) -> dict | None:
    order = one("SELECT * FROM orders WHERE order_id = ?", (str(order_id).upper(),))
    if not order:
        return None
    column = {"customer": "customer_id", "delivery_partner": "partner_id",
              "restaurant": "restaurant_id"}.get(session.role)
    if session.role == "supervisor" or (column and order[column] == session.user_id):
        return order
    return None


@traceable(run_type="tool")
def search_policies(session: Session, query: str) -> list[dict]:
    return retriever.search(query)


@traceable(run_type="tool")
def get_order_details(session: Session, order_id: str) -> dict:
    return _owned_order(session, order_id) or DENIED


@traceable(run_type="tool")
def check_delivery_status(session: Session, order_id: str) -> dict:
    order = _owned_order(session, order_id)
    if not order:
        return DENIED
    return {k: order[k] for k in ("order_id", "status", "minutes_late")}


@traceable(run_type="tool")
def get_restaurant_details(session: Session, restaurant_id: str) -> dict:
    row = one("SELECT restaurant_id, name, cuisine, rating FROM restaurants "
              "WHERE restaurant_id = ?", (str(restaurant_id).upper(),))
    return row or {"error": "Restaurant not found."}


@traceable(run_type="tool")
def get_delivery_partner_information(session: Session, order_id: str = "") -> dict:
    """Partners see their own payout; customers see only first name and vehicle for their order."""
    if session.role == "delivery_partner":
        return one("SELECT partner_id, name, vehicle, pending_payout, payout_status "
                   "FROM partners WHERE partner_id = ?", (session.user_id,)) or DENIED
    order = _owned_order(session, order_id)
    if not order:
        return DENIED
    row = one("SELECT name, vehicle FROM partners WHERE partner_id = ?", (order["partner_id"],))
    return {"first_name": row["name"].split()[-1], "vehicle": row["vehicle"]}


@traceable(run_type="tool")
def calculate_refund_eligibility(session: Session, order_id: str, reason: str,
                                 item: str = "") -> dict:
    if session.role not in ("customer", "supervisor"):
        return {"error": "Only customers or supervisors can check refunds."}
    order = _owned_order(session, order_id)
    return calculate_refund(order, reason, item) if order else DENIED


@traceable(run_type="tool")
def create_support_ticket(session: Session, category: str, summary: str,
                          order_id: str = "") -> dict:
    if order_id and not _owned_order(session, order_id):
        return DENIED
    summary = redact(summary.strip())[:300]
    if len(summary) < 5:
        return {"error": "Please describe the problem."}
    with connect() as con:
        old = con.execute("SELECT ticket_id FROM tickets WHERE owner_id=? AND summary=? "
                          "AND status='OPEN'", (session.user_id, summary)).fetchone()
        if old:
            return {"ticket_id": old[0], "status": "OPEN", "note": "Ticket already exists."}
        number = con.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] + 1
        ticket = f"TKT-{number:04d}"
        con.execute("INSERT INTO tickets VALUES (?,?,?,?,?,'OPEN')",
                    (ticket, session.user_id, order_id.upper(), category[:40], summary))
    return {"ticket_id": ticket, "status": "OPEN"}


def request_approval(session: Session, order_id: str, action: str, amount) -> int:
    """Queue a sensitive action for a human. Nothing real is ever executed."""
    with connect() as con:
        old = con.execute("SELECT id FROM approvals WHERE order_id=? AND action=? "
                          "AND status!='REJECTED'", (order_id, action)).fetchone()
        if old:
            return old[0]
        cur = con.execute("INSERT INTO approvals (owner_id, order_id, action, amount, status) "
                          "VALUES (?,?,?,?,'PENDING')", (session.user_id, order_id, action, amount))
        return cur.lastrowid


def decide_approval(session: Session, approval_id: int, approve: bool) -> bool:
    if session.role != "supervisor":
        raise PermissionError("Only a supervisor can approve actions.")
    with connect() as con:
        cur = con.execute("UPDATE approvals SET status=?, decided_by=? "
                          "WHERE id=? AND status='PENDING'",
                          ("APPROVED_SIMULATED" if approve else "REJECTED",
                           session.user_id, approval_id))
        return cur.rowcount == 1


def my_tickets(session: Session) -> list[dict]:
    if session.role == "supervisor":
        return many("SELECT * FROM tickets")
    return many("SELECT * FROM tickets WHERE owner_id = ?", (session.user_id,))
