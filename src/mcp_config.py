import logging
from mcp_client import MCPClient
from mcp_manager import MCPManager
from prepare_mcp_tools import prepare_mcp_anthropic
from prepare_mcp_tools import prepare_mcp_google
from prepare_mcp_tools import prepare_mcp_openllm
from prepare_mcp_tools import prepare_mcp_mistral
from prepare_mcp_tools import prepare_mcp_openai

# Logger config
logger = logging.getLogger(__name__)


# creating mcp client
mcp_client_greetings = MCPClient()
# creating mcp manager that takes clients input
mcp_manager_greetings = MCPManager("greetings", mcp_client_greetings)
# defining the mcp server module path
mcp_server_path_greetings = "./mcp_servers/greetings/server.py"

# creating mcp client
mcp_client_arithm = MCPClient()
# creating mcp manager that takes clients input
mcp_manager_arithm = MCPManager("arithm", mcp_client_arithm)
# defining the mcp server module path
mcp_server_path_arithm = "./mcp_servers/arithm/server.py"

# creating mcp client
mcp_client_calendar = MCPClient()
# creating mcp manager that takes clients input
mcp_manager_calendar = MCPManager("calendar", mcp_client_calendar)
# defining the mcp server module path
mcp_server_path_calendar = "./mcp_servers/calendar/server.py"

logger.info("----------- STARTING MCP Manager(s) -----------")
# starting the MCP servers
result_greetings = mcp_manager_greetings.start(mcp_server_path_greetings)
result_arithm = mcp_manager_arithm.start(mcp_server_path_arithm)
result_calendar = mcp_manager_calendar.start(mcp_server_path_calendar)

mcp_managers = {
    mcp_manager_greetings.name: mcp_manager_greetings,
    mcp_manager_arithm.name: mcp_manager_arithm,
    mcp_manager_calendar.name: mcp_manager_calendar,
}


def add_mcp_servers_tools_anthropic(mcp_servers_tools, tools):

    for mcp_server_tools in mcp_servers_tools:
        for t in mcp_server_tools:
            mcp_tool = prepare_mcp_anthropic(t)
            tools.append(mcp_tool)
    return tools


def add_mcp_servers_tools_google(mcp_servers_tools, tools):

    for mcp_server_tools in mcp_servers_tools:
        for t in mcp_server_tools:
            mcp_tool = prepare_mcp_google(t)
            tools.append(mcp_tool)
    return tools


def add_mcp_servers_tools_openllm(mcp_servers_tools, tools):

    for mcp_server_tools in mcp_servers_tools:
        for t in mcp_server_tools:
            mcp_tool = prepare_mcp_openllm(t)
            tools.append(mcp_tool)
    return tools


def add_mcp_servers_tools_mistral(mcp_servers_tools, tools):

    for mcp_server_tools in mcp_servers_tools:
        for t in mcp_server_tools:
            mcp_tool = prepare_mcp_mistral(t)
            tools.append(mcp_tool)
    return tools


def add_mcp_servers_tools_openai(mcp_servers_tools, tools):

    for mcp_server_tools in mcp_servers_tools:
        for t in mcp_server_tools:
            mcp_tool = prepare_mcp_openai(t)
            tools.append(mcp_tool)
    return tools
