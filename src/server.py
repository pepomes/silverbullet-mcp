import subprocess
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from .config import get_config
from .silverbullet_client import SilverBulletClient

_cfg = get_config()
# When MCP_AUTH_TOKEN is set, use it as a secret path segment so the endpoint
# is only reachable at /mcp/<token> instead of the default /mcp.
_secret = _cfg.get("mcp_auth_token", "")
_mcp_path = f"/mcp/{_secret}" if _secret else "/mcp"

mcp = FastMCP(
    "silverbullet",
    host=_cfg["mcp_host"],
    port=_cfg["mcp_port"],
    streamable_http_path=_mcp_path,
)
_client: SilverBulletClient | None = None


def _get_client() -> SilverBulletClient:
    global _client
    if _client is None:
        cfg = get_config()
        _client = SilverBulletClient(cfg["sb_url"], cfg["sb_auth_token"])
    return _client


@mcp.tool()
async def sb_list_pages(prefix: str = "", include_library: bool = False) -> str:
    """List pages in SilverBullet vault.

    Args:
        prefix: Optional path prefix to filter pages (e.g. "Journal/")
        include_library: Include Library/ system pages (default: false)
    """
    client = _get_client()
    files = await client.list_files()

    pages = []
    for f in files:
        name = f["name"]
        if not name.endswith(".md"):
            continue
        if not include_library and name.startswith("Library/"):
            continue
        page = name.removesuffix(".md")
        if prefix and not page.startswith(prefix):
            continue
        pages.append(page)

    pages.sort()
    return "\n".join(pages)


@mcp.tool()
async def sb_read_page(page: str) -> str:
    """Read the markdown content of a SilverBullet page.

    Args:
        page: Page name without .md extension (e.g. "Journal/2024-01-15")
    """
    client = _get_client()
    return await client.read_file(f"{page}.md")


@mcp.tool()
async def sb_create_page(page: str, content: str) -> str:
    """Create a new page in SilverBullet. Fails if the page already exists.

    Args:
        page: Page name without .md extension
        content: Markdown content for the page
    """
    client = _get_client()
    if await client.file_exists(f"{page}.md"):
        return f"Error: Page '{page}' already exists. Use sb_update_page to modify it."
    await client.write_file(f"{page}.md", content)
    return f"Created page '{page}'"


@mcp.tool()
async def sb_update_page(page: str, content: str) -> str:
    """Update the content of an existing SilverBullet page.

    Args:
        page: Page name without .md extension
        content: New markdown content for the page
    """
    client = _get_client()
    await client.write_file(f"{page}.md", content)
    return f"Updated page '{page}'"


@mcp.tool()
async def sb_delete_page(page: str) -> str:
    """Delete a page from SilverBullet.

    Args:
        page: Page name without .md extension
    """
    client = _get_client()
    await client.delete_file(f"{page}.md")
    return f"Deleted page '{page}'"


@mcp.tool()
async def sb_search(query: str, max_results: int = 20) -> str:
    """Full-text search across SilverBullet pages.

    Args:
        query: Search query string
        max_results: Maximum number of results to return (default: 20)
    """
    cfg = get_config()
    vault_path = cfg.get("sb_vault_path", "")

    if vault_path and Path(vault_path).is_dir():
        return _search_filesystem(vault_path, query, max_results)

    return await _search_api(query, max_results)


def _search_filesystem(vault_path: str, query: str, max_results: int) -> str:
    try:
        result = subprocess.run(
            ["grep", "-ril", "--include=*.md", query, vault_path],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return "Error: filesystem search failed"

    if not result.stdout.strip():
        return "No results found."

    vault = Path(vault_path)
    matches = []
    for line in result.stdout.strip().split("\n"):
        path = Path(line)
        try:
            rel = path.relative_to(vault)
        except ValueError:
            continue
        page = str(rel).removesuffix(".md")
        if page.startswith("Library/"):
            continue
        matches.append(page)
        if len(matches) >= max_results:
            break

    if not matches:
        return "No results found."

    output = []
    for page in matches:
        filepath = vault / f"{page}.md"
        try:
            text = filepath.read_text(encoding="utf-8")
        except OSError:
            continue
        # Find matching lines for context
        context_lines = []
        for i, line in enumerate(text.split("\n"), 1):
            if query.lower() in line.lower():
                context_lines.append(f"  L{i}: {line.strip()}")
                if len(context_lines) >= 3:
                    break
        output.append(f"**{page}**\n" + "\n".join(context_lines))

    return "\n\n".join(output) if output else "No results found."


async def _search_api(query: str, max_results: int) -> str:
    client = _get_client()
    files = await client.list_files()

    matches = []
    for f in files:
        name = f["name"]
        if not name.endswith(".md") or name.startswith("Library/"):
            continue
        content = await client.read_file(name)
        if query.lower() in content.lower():
            page = name.removesuffix(".md")
            context_lines = []
            for i, line in enumerate(content.split("\n"), 1):
                if query.lower() in line.lower():
                    context_lines.append(f"  L{i}: {line.strip()}")
                    if len(context_lines) >= 3:
                        break
            matches.append(f"**{page}**\n" + "\n".join(context_lines))
            if len(matches) >= max_results:
                break

    return "\n\n".join(matches) if matches else "No results found."


@mcp.tool()
async def sb_get_page_meta(page: str) -> str:
    """Get metadata for a SilverBullet page (size, dates, content type).

    Args:
        page: Page name without .md extension
    """
    client = _get_client()
    meta = await client.get_file_meta(f"{page}.md")
    lines = []
    for key, value in meta.items():
        lines.append(f"{key}: {value}")
    return "\n".join(lines)


def main():
    cfg = get_config()
    mcp.run(transport=cfg["mcp_transport"])


if __name__ == "__main__":
    main()
