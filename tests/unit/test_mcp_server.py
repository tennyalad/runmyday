from runmyday.mcp.salesforce_server import TOOL_FUNCTIONS, build_server
from runmyday.mcp.tools import TOOL_NAMES


def test_server_registers_the_read_only_tools():
    server = build_server()
    registered = {tool.name for tool in server._tool_manager.list_tools()}
    assert registered == set(TOOL_NAMES)
    assert {function.__name__ for function in TOOL_FUNCTIONS} == registered
