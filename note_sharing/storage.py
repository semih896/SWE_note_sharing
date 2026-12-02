import re
from pathlib import Path
from shutil import copyfileobj
from typing import BinaryIO, Protocol
from uuid import uuid4


class FileStorage(Protocol):
    def save(self, file: BinaryIO) -> str: ...
    def open(self, key: str) -> BinaryIO: ...
    def delete(self, key: str) -> None: ...
    def size(self, key: str) -> int | None: ...


class LocalFileStorage:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        if not re.fullmatch(r"[0-9a-f]{32}", key):
            raise ValueError("Invalid storage key")
        path = self.root / key
        if path.resolve() != path:
            raise ValueError("Invalid storage path")
        return path

    def save(self, file: BinaryIO) -> str:
        while True:
            key = uuid4().hex
            path = self._path(key)
            try:
                output = path.open("xb")
                break
            except FileExistsError:
                continue
        try:
            with output:
                copyfileobj(file, output)
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        return key

    def open(self, key: str) -> BinaryIO:
        return self._path(key).open("rb")

    def delete(self, key: str) -> None:
        self._path(key).unlink(missing_ok=True)

    def size(self, key: str) -> int | None:
        try:
            return self._path(key).stat().st_size
        except (OSError, ValueError):
            return None
