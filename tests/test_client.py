import os
import pytest
import pytest_asyncio

from src.silverbullet_client import SilverBulletClient

SB_URL = os.environ.get("SB_URL", "http://127.0.0.1:3001")
SB_TOKEN = os.environ.get("SB_AUTH_TOKEN", "")

pytestmark = pytest.mark.skipif(not SB_TOKEN, reason="SB_AUTH_TOKEN not set")


@pytest_asyncio.fixture
async def client():
    c = SilverBulletClient(SB_URL, SB_TOKEN)
    yield c
    await c.close()


@pytest.mark.asyncio
async def test_ping(client):
    assert await client.ping() is True


@pytest.mark.asyncio
async def test_list_files(client):
    files = await client.list_files()
    assert isinstance(files, list)
    assert len(files) > 0
    assert "name" in files[0]


@pytest.mark.asyncio
async def test_write_read_delete(client):
    test_page = "_test_mcp_integration.md"
    content = "# Test Page\n\nCreated by MCP test suite."

    # Write
    await client.write_file(test_page, content)

    # Read
    result = await client.read_file(test_page)
    assert result == content

    # Exists
    assert await client.file_exists(test_page) is True

    # Meta
    meta = await client.get_file_meta(test_page)
    assert isinstance(meta, dict)

    # Delete
    await client.delete_file(test_page)
    assert await client.file_exists(test_page) is False
