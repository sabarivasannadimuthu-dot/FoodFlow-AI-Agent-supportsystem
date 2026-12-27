"""LangGraph orchestration. Studio loads the variable `graph` from this file."""
from typing import TypedDict
from langgraph.graph import END, START, StateGraph
from agents import roles, tools
from guardrails import guards
from models.schemas import Session


class State(TypedDict, total=False):
    question: str
    role: str
    user_id: str
    intent: str
    order_id: str
    wants_action: bool
    denied: bool
    facts: dict
    evidence: list
    answer: str
    context: str
    fallback: str
    safety: str
    note: str
    approval_id: int
    path: list


def _session(state: State) -> Session:
    return Session(role=state.get("role", "customer"), user_id=state.get("user_id", "CUS1001"))


def _step(state, name, update):
    return {**update, "path": state.get("path", []) + [name]}


def input_guard(state: State):
    # Reset per-question fields so nothing leaks from an earlier run.
    fresh = {"denied": False, "facts": {}, "evidence": [], "answer": "", "context": "",
             "fallback": "", "safety": "", "note": "", "approval_id": 0, "order_id": "", "intent": ""}
    refusal = guards.check_input(state.get("question", ""), _session(state))
    if refusal:
        fresh.update(denied=True, answer=refusal, safety="blocked at input")
    return {**fresh, "path": ["input_guard"]}


def support(state: State):
    return _step(state, "customer_support", roles.customer_support_agent(state["question"]))


def orders(state: State):
    return _step(state, "order_management",
                 roles.order_management_agent(_session(state), state))


def policy(state: State):
    return _step(state, "policy_research", roles.policy_research_agent(_session(state), state))


def resolution(state: State):
    return _step(state, "resolution", roles.resolution_agent(_session(state), state))


def safety(state: State):
    return _step(state, "safety_validation", roles.safety_agent(state))


def human_approval(state: State):
    """Queue for a supervisor. The requester can never approve their own request."""
    refund = state.get("facts", {}).get("refund", {})
    session = _session(state)
    if state["intent"] == "escalation":
        ticket = tools.create_support_ticket(session, "escalation", state["question"],
                                             state.get("order_id", ""))
        extra = f"Escalated to a human agent: ticket {ticket.get('ticket_id', 'not created')}."
        return _step(state, "human_approval", {"answer": state["answer"] + "\n\n" + extra})
    number = tools.request_approval(session, state["order_id"], state["intent"], refund["amount"])
    extra = (f"Request #{number} is waiting for supervisor approval. "
             "Nothing has been refunded or cancelled (simulation).")
    return _step(state, "human_approval",
                 {"approval_id": number, "answer": state["answer"] + "\n\n" + extra})


def after_guard(state):
    return END if state["denied"] else "customer_support"


def after_support(state):
    needs_data = state["order_id"] or state["intent"] == "partner_payment"
    return "order_management" if needs_data else "policy_research"


def after_orders(state):
    return END if state["denied"] else "policy_research"


def after_safety(state):
    eligible = state.get("facts", {}).get("refund", {}).get("amount")
    if state["intent"] == "escalation" or (state["wants_action"] and eligible):
        return "human_approval"
    return END


builder = StateGraph(State)
for name, fn in [("input_guard", input_guard), ("customer_support", support),
                 ("order_management", orders), ("policy_research", policy),
                 ("resolution", resolution), ("safety_validation", safety),
                 ("human_approval", human_approval)]:
    builder.add_node(name, fn)
builder.add_edge(START, "input_guard")
builder.add_conditional_edges("input_guard", after_guard, ["customer_support", END])
builder.add_conditional_edges("customer_support", after_support, ["order_management", "policy_research"])
builder.add_conditional_edges("order_management", after_orders, ["policy_research", END])
builder.add_edge("policy_research", "resolution")
builder.add_edge("resolution", "safety_validation")
builder.add_conditional_edges("safety_validation", after_safety, ["human_approval", END])
builder.add_edge("human_approval", END)
graph = builder.compile()


def ask(question: str, session: Session) -> dict:
    return graph.invoke(
        {"question": question, "role": session.role, "user_id": session.user_id},
        config={"run_name": "FoodFlow-LangGraph",
                "metadata": {"role": session.role, "implementation": "langgraph"}})
