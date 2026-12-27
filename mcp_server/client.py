"""Small MCP client used by CrewAI and Agno, so both reach data only through MCP."""
import asyncio
import json
import os
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from app import config


async def _call(name: str, args: dict, customer_id: str) -> str:
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "mcp_server.server"], cwd=str(config.ROOT),
        env={**os.environ, "FOODFLOW_MCP_CUSTOMER_ID": customer_id})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, args)
            return "\n".join(c.text for c in result.content if c.type == "text")


def call_mcp(name: str, args: dict, customer_id: str) -> str:
    return asyncio.run(_call(name, args, customer_id))
