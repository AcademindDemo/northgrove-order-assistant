from northgrove.config import settings

MCP_BETA = "mcp-client-2026-09-15"

mcp_servers = [
    {
        "type": "url",
        "url": settings["shop"]["MCP_URL"],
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
