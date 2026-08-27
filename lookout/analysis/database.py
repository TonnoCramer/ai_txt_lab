"""Local SQLite storage for classified crawler observations."""

import hashlib
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

if TYPE_CHECKING:
    from .fetch_logs import LogRequest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "data" / "site2ai_observations.sqlite3"

CREATE_OBSERVATIONS_TABLE = """
CREATE TABLE IF NOT EXISTS observations (
    observation_id TEXT PRIMARY KEY,
    timestamp TEXT NOT NULL,
    ip TEXT NOT NULL,
    method TEXT NOT NULL,
    path TEXT NOT NULL,
    status TEXT NOT NULL,
    user_agent TEXT NOT NULL,
    provider TEXT NOT NULL,
    bot_name TEXT NOT NULL,
    category TEXT NOT NULL,
    verification TEXT NOT NULL
)
"""


class ObservationDatabase:
    """Persist classified requests in a local SQLite database."""

    def __init__(self, path: str | Path = DEFAULT_DATABASE_PATH) -> None:
        self.path = Path(path)
        self.initialize()

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute(CREATE_OBSERVATIONS_TABLE)

    def insert(self, request: "LogRequest") -> bool:
        values = (
            request.timestamp,
            request.ip,
            request.method,
            request.path,
            request.status,
            request.user_agent,
        )
        observation_id = hashlib.sha256("\x1f".join(values).encode("utf-8")).hexdigest()
        with self._connection() as connection:
            cursor = connection.execute(
                """
                INSERT OR IGNORE INTO observations (
                    observation_id, timestamp, ip, method, path, status,
                    user_agent, provider, bot_name, category, verification
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (observation_id, *values, request.provider, request.bot_name,
                 request.category, request.verification),
            )
        return cursor.rowcount == 1

    def count(self) -> int:
        with self._connection() as connection:
            return connection.execute("SELECT COUNT(*) FROM observations").fetchone()[0]

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        try:
            with connection:
                yield connection
        finally:
            connection.close()