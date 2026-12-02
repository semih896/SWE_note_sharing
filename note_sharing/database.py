from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import URL, create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker


class Database:
    def __init__(self, path: Path) -> None:
        self.engine = create_engine(
            URL.create("sqlite", database=str(path)), connect_args={"timeout": 3},
            hide_parameters=True,
        )
        event.listen(self.engine, "connect", self._configure_connection)
        self.sessions = sessionmaker(self.engine, expire_on_commit=False)

    @staticmethod
    def _configure_connection(connection, _record) -> None:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.create_function("unicode_casefold", 1, str.casefold, deterministic=True)

    @contextmanager
    def transaction(self, *, serialize_write: bool = False) -> Iterator[Session]:
        with self.sessions.begin() as session:
            session.execute(text("BEGIN IMMEDIATE" if serialize_write else "BEGIN"))
            yield session
