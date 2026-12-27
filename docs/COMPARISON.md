# Comparison of the three implementations

| Aspect | LangGraph | CrewAI | Agno |
|---|---|---|---|
| Control flow | explicit nodes and edges | sequential tasks | single tool-using agent |
| Agents | 5 roles + approval node | 2 | 1 |
| Routing | deterministic | model decides tools | model decides tools |
| Data access | direct secure tools; also served over MCP | MCP client | MCP client |
| LLM calls per question (design) | at most 1 | several (2 agents plus tool turns) | usually 2 or more |
| Human approval | yes | not implemented (read and calculate only) | not implemented |
| LangSmith detail | nodes, tools, LLM | top-level run only | top-level run only |
| Best for | auditable workflows | role-based prototypes | compact agents |

Measured latency and answer quality: run `python -m evaluation.compare` with your key and record the results here. They have not been measured yet.
