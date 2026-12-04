import os

MCP_BETA = "mcp-client-2026-09-15"

mcp_servers = [
    {
        "type": "url",
        "url": os.environ.get("NORTHGROVE_MCP_URL", "https://mcp.northgrovegear.com"),
        "name": "northgrove-shop",
    }
]


def toolset(*tool_names: str) -> dict:
    return {
        "type": "mcp_toolset",
        "mcp_server_name": "northgrove-shop",
        "default_config": {"enabled": False},
        "configs": {name: {"enabled": True} for name in tool_names},
    }
