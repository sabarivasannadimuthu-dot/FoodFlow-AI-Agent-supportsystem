# Explaining the project
1. `scripts/generate_policies.py` makes the PDFs from `policy_content.py` and `models/rules.py`.
2. `rag/ingest.py`: read pages, split into chunks, embed, store in FAISS. File hashes avoid re-embedding.
3. `rag/retriever.py`: embed the question with the same model, return the closest chunks with page numbers, or nothing below the threshold.
4. `agents/tools.py`: the only door to data. Each tool checks who is asking.
5. `agents/business_rules.py`: refund arithmetic in plain Python.
6. `agents/roles.py`: Customer Support (intent), Order Management (data), Policy Research (evidence), Resolution (answer), Safety (validate).
7. `graph/workflow.py`: State is the shared notebook; nodes update it; conditional edges pick the next node; `path` records what ran.
8. `guardrails/guards.py`: block bad input, redact output, reject invented numbers.
9. `mcp_server/server.py`: tools `search_foodflow_policies`, `get_order_details`, `check_delivery_status`, `get_restaurant_details`, `calculate_refund_eligibility`, `create_support_ticket`, `get_delivery_partner_information`, and `ask_foodflow_agent` which runs the whole graph.
10. `frameworks/`: same guardrails and MCP tools, different orchestration.
11. LangSmith: one trace per question; child runs are nodes, tools and the LLM. Use it to see which step caused a wrong answer.
