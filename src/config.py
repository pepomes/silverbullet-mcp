import os


def get_config() -> dict:
    return {
        "sb_url": os.environ.get("SB_URL", "http://127.0.0.1:3001"),
        "sb_auth_token": os.environ["SB_AUTH_TOKEN"],
        "sb_vault_path": os.environ.get("SB_VAULT_PATH", ""),
        "mcp_transport": os.environ.get("MCP_TRANSPORT", "stdio"),
        "mcp_host": os.environ.get("MCP_HOST", "0.0.0.0"),
        "mcp_port": int(os.environ.get("MCP_PORT", "3002")),
        "mcp_auth_token": os.environ.get("MCP_AUTH_TOKEN", ""),
    }
