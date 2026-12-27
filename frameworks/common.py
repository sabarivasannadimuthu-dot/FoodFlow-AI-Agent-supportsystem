"""Shared wrapper: same guardrails before and after CrewAI and Agno."""
from langsmith import traceable
from agents.roles import NOT_FOUND
from app import config
from guardrails import guards
from mcp_server.client import call_mcp
from models.schemas import Session

RULES = ("Use ONLY tool results. Cite the policy file and page. Never claim that money was moved "
         "or an order cancelled. Never reveal personal data or secrets. If tools do not contain "
         f"the answer, reply exactly: {NOT_FOUND}")


def toolbox(session: Session, log: list):
    """Plain functions both frameworks can wrap. Customer identity is fixed here."""
    def run(name, **args):
        output = call_mcp(name, args, session.user_id)
        log.append(output)
        return output

    def search_policies(query: str) -> str:
        """Search FoodFlow policies."""
        return run("search_foodflow_policies", query=query)

    def order_details(order_id: str) -> str:
        """Get the signed-in customer's order by ID, like ORD-FF-1001."""
        return run("get_order_details", order_id=order_id)

    def refund_eligibility(order_id: str, reason: str, item: str = "") -> str:
        """reason is cancellation, delay, missing_item, wrong_item or damaged."""
        return run("calculate_refund_eligibility", order_id=order_id, reason=reason, item=item)

    return [search_policies, order_details, refund_eligibility]


def guarded(name: str, runner):
    @traceable(name=name)
    def run(question: str, session: Session) -> dict:
        if session.role != "customer":
            return {"answer": "This implementation serves customers only.", "safety": "role"}
        if refusal := guards.check_input(question, session):
            return {"answer": refusal, "safety": "blocked at input"}
        if not config.has_openai():
            return {"answer": f"{name} needs OPENAI_API_KEY in .env.", "safety": "no key"}
        log: list[str] = []
        answer = str(runner(question, toolbox(session, log), log))
        context = "\n".join(log)
        if not log or not guards.is_grounded(answer, context + question):
            return {"answer": NOT_FOUND, "safety": "rejected: not grounded in tool results"}
        return {"answer": guards.redact(answer), "safety": "passed"}
    return run
