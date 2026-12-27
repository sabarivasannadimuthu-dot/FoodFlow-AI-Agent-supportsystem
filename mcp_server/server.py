"""FoodFlow MCP server.

Identity is fixed by whoever STARTS the server (environment variables), never by the client:
  FOODFLOW_MCP_CUSTOMER_ID  default CUS1001
  python -m mcp_server.server            -> stdio (Claude Desktop, CrewAI, Agno)
  python -m mcp_server.server --http     -> http://127.0.0.1:8000/mcp
"""
import os
import sys
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from agents import tools
from graph.workflow import ask
from guardrails import guards
from models.schemas import Session

SESSION = Session(role="customer", user_id=os.getenv("FOODFLOW_MCP_CUSTOMER_ID", "CUS1001"))
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False)

security = None
if host := os.getenv("MCP_ALLOWED_HOST"):  # only needed behind a tunnel
    security = TransportSecuritySettings(enable_dns_rebinding_protection=True,
                                         allowed_hosts=[host, "127.0.0.1:8000", "localhost:8000"],
                                         allowed_origins=[f"https://{host}"])
mcp = FastMCP("FoodFlow", host="127.0.0.1", port=8000, transport_security=security)


def _blocked(text: str) -> str | None:
    return guards.check_input(text, SESSION)


@mcp.tool(annotations=READ)
def search_foodflow_policies(query: str) -> dict:
    """Search FoodFlow policy documents."""
    if refusal := _blocked(query):
        return {"error": refusal}
    return {"results": tools.search_policies(SESSION, query)}


@mcp.tool(annotations=READ)
def get_order_details(order_id: str) -> dict:
    """Details of one of your own orders."""
    return tools.get_order_details(SESSION, order_id)


@mcp.tool(annotations=READ)
def check_delivery_status(order_id: str) -> dict:
    """Delivery status of one of your own orders."""
    return tools.check_delivery_status(SESSION, order_id)


@mcp.tool(annotations=READ)
def get_restaurant_details(restaurant_id: str) -> dict:
    """Public restaurant details."""
    return tools.get_restaurant_details(SESSION, restaurant_id)


@mcp.tool(annotations=READ)
def calculate_refund_eligibility(order_id: str, reason: str, item: str = "") -> dict:
    """reason: cancellation, delay, missing_item, wrong_item or damaged. Calculates only."""
    return tools.calculate_refund_eligibility(SESSION, order_id, reason, item)


@mcp.tool(annotations=WRITE)
def create_support_ticket(category: str, summary: str, order_id: str = "") -> dict:
    """Create a simulated support ticket."""
    if refusal := _blocked(summary):
        return {"error": refusal}
    return tools.create_support_ticket(SESSION, category, summary, order_id)


@mcp.tool(annotations=READ)
def get_delivery_partner_information(order_id: str) -> dict:
    """First name and vehicle of the partner delivering your order."""
    return tools.get_delivery_partner_information(SESSION, order_id)


@mcp.tool(annotations=WRITE)
def ask_foodflow_agent(question: str) -> dict:
    """Ask the full LangGraph multi-agent workflow. May queue a request for human approval."""
    result = ask(question, SESSION)
    return {"answer": result["answer"], "agents": result["path"],
            "sources": [f"{e['source']} p.{e['page']}" for e in result.get("evidence", [])]}


if __name__ == "__main__":
    mcp.run("streamable-http" if "--http" in sys.argv else "stdio")
