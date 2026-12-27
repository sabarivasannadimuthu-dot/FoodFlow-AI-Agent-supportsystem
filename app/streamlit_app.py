"""Dashboard. Run from the project root: streamlit run app/streamlit_app.py"""
import os
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st
from app import config
from agents import tools
from data.database import many
from graph.workflow import ask
from models.schemas import Session
from rag import retriever

st.set_page_config("FoodFlow AI", "🍲", layout="wide")
st.markdown("""<style>
.hero{padding:22px 28px;border-radius:16px;background:linear-gradient(120deg,#13203B,#1D4ED8);margin-bottom:18px}
.hero h1{margin:0;font-size:2rem}.hero p{margin:4px 0 0;color:#cbd9f5}
[data-testid="stMetric"]{background:#13203B;border:1px solid #24406f;border-radius:14px;padding:14px}
</style><div class="hero"><h1>FoodFlow AI</h1>
<p>Agentic food delivery intelligence and support. Fictional company, synthetic data.</p></div>""",
            unsafe_allow_html=True)

USERS = {"Customer": ("customer", [f"CUS100{i}" for i in range(1, 7)]),
         "Delivery partner": ("delivery_partner", ["DP001", "DP002", "DP003"]),
         "Supervisor": ("supervisor", ["SUP001"])}
with st.sidebar:
    st.subheader("Demo sign-in")
    st.caption("Simulated login for demonstration. Not real authentication.")
    label = st.selectbox("Role", list(USERS))
    role, ids = USERS[label]
    user = st.selectbox("User ID", ids)
    page = st.radio("Navigate", ["Assistant", "Order lookup", "Policy search", "Support tickets",
                                 "Workflow", "Approvals", "Analytics"])
    st.divider()
    st.write("OpenAI:", "🟢 ready" if config.has_openai() else "🟡 offline mode")
    st.write("Retrieval:", retriever.mode())
    if os.getenv("LANGSMITH_TRACING") == "true":
        st.write("LangSmith: 🟢", os.environ["LANGSMITH_PROJECT"])
        st.link_button("Open LangSmith", "https://smith.langchain.com")
    else:
        st.write("LangSmith: ⚪ off")

session = Session(role=role, user_id=user)
if st.session_state.get("who") != (role, user):  # never show one user's chat to another
    st.session_state.update(who=(role, user), chat=[], last=None)


def show_sources(evidence):
    for n, e in enumerate(evidence, 1):
        with st.expander(f"[{n}] {e['source']} · page {e['page']}"):
            st.text(e["text"])


if page == "Assistant":
    choice = st.selectbox("Implementation", ["LangGraph", "CrewAI", "Agno"],
                          disabled=role != "customer")
    for who, text in st.session_state.chat:
        st.chat_message(who).text(text)
    if question := st.chat_input("Ask about an order or a policy", max_chars=1000):
        st.chat_message("user").text(question)
        start = time.time()
        try:
            with st.spinner("Agents working..."):
                if choice == "LangGraph" or role != "customer":
                    result = ask(question, session)
                elif choice == "CrewAI":
                    from frameworks.crewai.run import run
                    result = run(question, session)
                else:
                    from frameworks.agno.run import run
                    result = run(question, session)
        except Exception as exc:
            result = {"answer": f"Something went wrong ({type(exc).__name__}). Check the terminal."}
            print(exc)
        result["seconds"] = round(time.time() - start, 2)
        st.session_state.last = result
        st.session_state.chat += [("user", question), ("assistant", result["answer"])]
        st.chat_message("assistant").text(result["answer"])
    if last := st.session_state.last:
        a, b, c = st.columns(3)
        a.metric("Safety", "Blocked" if last.get("denied") else "Checked")
        b.metric("Agent steps", len(last.get("path", [])) or "n/a")
        c.metric("Seconds", last.get("seconds"))
        st.caption(f"Guardrail: {last.get('safety') or 'ownership check'} {last.get('note', '')}")
        show_sources(last.get("evidence", []))

elif page == "Order lookup":
    order_id = st.text_input("Order ID", "ORD-FF-1001")
    order = tools.get_order_details(session, order_id.strip())
    if "error" in order:
        st.error(order["error"])
    else:
        a, b, c = st.columns(3)
        a.metric("Status", order["status"].replace("_", " ").title())
        b.metric("Minutes late", order["minutes_late"])
        c.metric("Total (Rs)", order["item_total"] + order["delivery_fee"])
        st.dataframe(pd.DataFrame(order["items"]), hide_index=True)
        st.write(tools.get_restaurant_details(session, order["restaurant_id"]))

elif page == "Policy search":
    query = st.text_input("Search the policies", "missing item reporting window")
    hits = tools.search_policies(session, query)
    show_sources(hits) if hits else st.info("Not available in the policy documents.")

elif page == "Support tickets":
    with st.form("ticket", clear_on_submit=True):
        category = st.selectbox("Category", ["delay", "missing_item", "partner_payment", "other"])
        order_id = st.text_input("Order ID (optional)")
        summary = st.text_area("What happened?", max_chars=300)
        if st.form_submit_button("Create ticket"):
            st.write(tools.create_support_ticket(session, category, summary, order_id.strip()))
    st.dataframe(pd.DataFrame(tools.my_tickets(session)), hide_index=True)

elif page == "Workflow":
    path = (st.session_state.last or {}).get("path", [])
    nodes = ["input_guard", "customer_support", "order_management", "policy_research",
             "resolution", "safety_validation", "human_approval"]
    style = "".join(f'{n}[fillcolor="{"#2563EB" if n in path else "#1f2b47"}"];' for n in nodes)
    st.graphviz_chart(
        'digraph{bgcolor="transparent";rankdir=LR;node[shape=box,style="rounded,filled",'
        'fontcolor=white,color="#60a5fa"];edge[color="#94a3b8"];' + style +
        'input_guard->customer_support->order_management->policy_research->resolution->'
        'safety_validation->human_approval;customer_support->policy_research}')
    st.write("Blue nodes ran for your last question:", " → ".join(path) or "none yet")

elif page == "Approvals":
    if role != "supervisor":
        st.warning("Only a supervisor can view and decide approvals.")
    else:
        rows = many("SELECT * FROM approvals")
        st.dataframe(pd.DataFrame(rows), hide_index=True)
        for row in (r for r in rows if r["status"] == "PENDING"):
            st.write(f"#{row['id']} {row['action']} on {row['order_id']}: Rs {row['amount']}")
            a, b = st.columns(2)
            if a.button("Approve (simulated)", key=f"a{row['id']}"):
                tools.decide_approval(session, row["id"], True)
                st.rerun()
            if b.button("Reject", key=f"r{row['id']}"):
                tools.decide_approval(session, row["id"], False)
                st.rerun()

else:
    if role != "supervisor":
        st.warning("Analytics are available to supervisors.")
    else:
        orders = pd.DataFrame(many("SELECT * FROM orders"))
        a, b, c = st.columns(3)
        a.metric("Orders", len(orders))
        b.metric("Over 20 min late", int((orders.minutes_late > 20).sum()))
        c.metric("Tickets", len(tools.my_tickets(session)))
        st.subheader("Orders by status")
        st.bar_chart(orders.status.value_counts())
        st.subheader("Minutes late by order")
        st.bar_chart(orders.set_index("order_id").minutes_late)
