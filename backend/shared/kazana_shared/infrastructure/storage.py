"""Object storage infrastructure."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class StorageConfig:
    endpoint: str = "localhost:9000"
    access_key: str = ""
    secret_key: str = ""
    bucket: str = "kazana"
    region: str = "us-east-1"
    secure: bool = False


class StorageService(ABC):
    """Abstract storage interface."""

    @abstractmethod
    async def upload(
        self, path: str, data: bytes, content_type: str = ""
    ) -> str:
        ...

    @abstractmethod
    async def download(self, path: str) -> Optional[bytes]:
        ...

    @abstractmethod
    async def delete(self, path: str) -> None:
        ...

    @abstractmethod
    async def exists(self, path: str) -> bool:
        ...

    @abstractmethod
    async def get_url(self, path: str, expires: int = 3600) -> str:
        ...


class LocalStorageService(StorageService):
    """Local filesystem storage for development."""

    def __init__(self, base_path: str = "./storage"):
        self.base_path = base_path

    async def upload(
        self, path: str, data: bytes, content_type: str = ""
    ) -> str:
        import aiofiles
        full_path = f"{self.base_path}/{path}"
        import os
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        async with aiofiles.open(full_path, "wb") as f:
            await f.write(data)
        return f"/storage/{path}"

    async def download(self, path: str) -> Optional[bytes]:
        import aiofiles
        try:
            async with aiofiles.open(f"{self.base_path}/{path}", "rb") as f:
                return await f.read()
        except FileNotFoundError:
            return None

    async def delete(self, path: str) -> None:
        import os
        try:
            os.remove(f"{self.base_path}/{path}")
        except FileNotFoundError:
            pass

    async def exists(self, path: str) -> bool:
        import os
        return os.path.exists(f"{self.base_path}/{path}")

    async def get_url(self, path: str, expires: int = 3600) -> str:
        return f"/storage/{path}"