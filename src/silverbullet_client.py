import httpx


class SilverBulletClient:
    def __init__(self, base_url: str, auth_token: str):
        self.base_url = base_url.rstrip("/")
        self.headers = {
            "Authorization": f"Bearer {auth_token}",
            "X-Sync-Mode": "true",
        }
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers=self.headers,
            timeout=30.0,
        )

    async def ping(self) -> bool:
        resp = await self._client.get("/.fs")
        return resp.status_code == 200

    async def list_files(self) -> list[dict]:
        resp = await self._client.get("/.fs")
        resp.raise_for_status()
        return resp.json()

    async def read_file(self, path: str) -> str:
        resp = await self._client.get(f"/.fs/{path}")
        resp.raise_for_status()
        return resp.text

    async def write_file(self, path: str, content: str) -> None:
        resp = await self._client.put(
            f"/.fs/{path}",
            content=content.encode("utf-8"),
            headers={"Content-Type": "text/markdown"},
        )
        resp.raise_for_status()

    async def delete_file(self, path: str) -> None:
        resp = await self._client.delete(f"/.fs/{path}")
        resp.raise_for_status()

    async def file_exists(self, path: str) -> bool:
        resp = await self._client.get(f"/.fs/{path}")
        return resp.status_code == 200

    async def get_file_meta(self, path: str) -> dict:
        resp = await self._client.get(
            f"/.fs/{path}",
            headers={"X-Get-Meta": "true"},
        )
        resp.raise_for_status()
        # SB returns metadata as response headers, not JSON body
        return {
            "contentType": resp.headers.get("content-type", ""),
            "size": resp.headers.get("x-content-length", ""),
            "created": resp.headers.get("x-created", ""),
            "lastModified": resp.headers.get("x-last-modified", ""),
            "permission": resp.headers.get("x-permission", ""),
        }

    async def close(self):
        await self._client.aclose()
