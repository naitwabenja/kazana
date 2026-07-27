"""Database infrastructure - PostgreSQL, MongoDB, Neo4j connections."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class DatabaseConfig:
    host: str = "localhost"
    port: int = 5432
    database: str = "kazana"
    username: str = "kazana"
    password: str = ""
    pool_size: int = 10
    max_overflow: int = 20
    echo: bool = False


class DatabaseConnection(ABC):
    """Abstract database connection interface."""

    @abstractmethod
    async def connect(self) -> None:
        ...

    @abstractmethod
    async def disconnect(self) -> None:
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        ...


class PostgreSQLConnection(DatabaseConnection):
    """PostgreSQL connection wrapper using SQLAlchemy async."""

    def __init__(self, config: DatabaseConfig):
        self.config = config
        self._engine: Any = None
        self._session_factory: Any = None

    async def connect(self) -> None:
        from sqlalchemy.ext.asyncio import (
            AsyncSession,
            async_sessionmaker,
            create_async_engine,
        )
        dsn = (
            f"postgresql+asyncpg://{self.config.username}:{self.config.password}"
            f"@{self.config.host}:{self.config.port}/{self.config.database}"
        )
        self._engine = create_async_engine(
            dsn,
            pool_size=self.config.pool_size,
            max_overflow=self.config.max_overflow,
            echo=self.config.echo,
        )
        self._session_factory = async_sessionmaker(
            self._engine, class_=AsyncSession, expire_on_commit=False
        )

    async def disconnect(self) -> None:
        if self._engine:
            await self._engine.dispose()

    async def health_check(self) -> bool:
        try:
            async with self._engine.connect():
                return True
        except Exception:
            return False

    @property
    def session_factory(self):
        return self._session_factory


class MongoDBConnection(DatabaseConnection):
    """MongoDB connection wrapper using Motor."""

    def __init__(self, config: DatabaseConfig):
        self.config = config
        self._client: Any = None
        self._db: Any = None

    async def connect(self) -> None:
        from motor.motor_asyncio import AsyncIOMotorClient
        dsn = (
            f"mongodb://{self.config.username}:{self.config.password}"
            f"@{self.config.host}:{self.config.port}/{self.config.database}"
        )
        self._client = AsyncIOMotorClient(dsn)
        self._db = self._client[self.config.database]

    async def disconnect(self) -> None:
        if self._client:
            self._client.close()

    async def health_check(self) -> bool:
        try:
            await self._client.admin.command("ping")
            return True
        except Exception:
            return False

    @property
    def db(self):
        return self._db


class Neo4jConnection(DatabaseConnection):
    """Neo4j connection wrapper."""

    def __init__(self, config: DatabaseConfig):
        self.config = config
        self._driver: Any = None

    async def connect(self) -> None:
        from neo4j import AsyncGraphDatabase
        uri = f"bolt://{self.config.host}:{self.config.port}"
        self._driver = AsyncGraphDatabase.driver(
            uri, auth=(self.config.username, self.config.password)
        )

    async def disconnect(self) -> None:
        if self._driver:
            await self._driver.close()

    async def health_check(self) -> bool:
        try:
            async with self._driver.session() as session:
                await session.run("RETURN 1")
                return True
        except Exception:
            return False

    @property
    def driver(self):
        return self._driver