"""Stdio MCP server exposing the read-only Salesforce tools.

Run it with ``python -m runmyday.mcp``. A desktop assistant can point at that
command. The tools are the same functions the tests call directly.
"""

from runmyday.mcp.tools import (
    get_accounts_for_meeting,
    get_pipeline,
    get_stale_opportunities,
    run_read_only_soql,
)

TOOL_FUNCTIONS = (
    get_accounts_for_meeting,
    get_stale_opportunities,
    get_pipeline,
    run_read_only_soql,
)


def build_server():
    from mcp.server.mcpserver import MCPServer

    server = MCPServer("runmyday-salesforce")
    for function in TOOL_FUNCTIONS:
        server.tool()(function)
    return server


def main() -> None:
    build_server().run(transport="stdio")
