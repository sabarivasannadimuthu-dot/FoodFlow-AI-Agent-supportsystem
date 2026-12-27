# Architecture

```mermaid
flowchart LR
  UI[Streamlit] --> LG[LangGraph]
  MCPc[Claude / ChatGPT / Inspector] --> MCP[MCP server]
  MCP --> LG
  Crew[CrewAI] -->|MCP stdio| MCP
  Agno[Agno] -->|MCP stdio| MCP
  LG --> T[Secure tools]
  MCP --> T
  T --> DB[(SQLite)]
  T --> R[(FAISS)]
```

## Graph
input_guard → customer_support → order_management (if needed) → policy_research → resolution → safety_validation → human_approval (if sensitive)

| Node | Role | Uses LLM |
|---|---|---|
| input_guard | length, injection, privacy, ID format | no |
| customer_support | intent and order ID (keyword rules) | no |
| order_management | ownership-checked order data | no |
| policy_research | retrieval | query embedding only |
| resolution | refund maths, then written answer | one call |
| safety_validation | number grounding, redaction | no |
| human_approval | queues request or escalation ticket | no |

## Design decisions
- Identity comes from the application or server operator, never from chat or tool arguments.
- Money is calculated by code, not by the LLM.
- Human approval is a database queue decided by a supervisor, not a LangGraph interrupt, so the requester cannot approve their own request.

## Limits
- Sign-in is simulated. Injection detection is pattern based and can be bypassed by rephrasing; the real protection is that tools enforce ownership.
- The grounding check verifies numbers and "action done" claims, not every sentence.
- Intent routing is keyword based and English only.
- LangGraph Studio lets the developer type any user_id. Never expose Studio publicly.
