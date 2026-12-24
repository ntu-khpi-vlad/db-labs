from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


class StorageError(Exception):
    pass


class StoredFileNotFound(StorageError):
    pass


@dataclass
class FileInfo:
    key: str
    size: int


@dataclass
class FilePage:
    items: list[FileInfo]
    next_token: str | None  # None - остання сторінка


@dataclass
class UploadSession:
    id: str
    key: str
    parts: set[int] = field(default_factory=set)  # номери завантажених частин


class FileStorage(ABC):
    name: str

    @abstractmethod
    def upload(self, key: str, data: bytes) -> None:
        ...

    @abstractmethod
    def initialize_upload_session(self, key: str) -> UploadSession:
        ...

    @abstractmethod
    def upload_part(self, session: UploadSession, number: int, data: bytes) -> None:
        ...  # номери частин з 1

    @abstractmethod
    def complete_upload_session(self, session: UploadSession) -> None:
        ...

    @abstractmethod
    def download(self, key: str, target: Path) -> None:
        ...

    @abstractmethod
    def delete(self, key: str) -> None:
        ...

    @abstractmethod
    def list(self, prefix: str = "", page_size: int = 10,
             token: str | None = None) -> FilePage:
        ...


def ordered_parts(session: UploadSession) -> list[int]:
    numbers = sorted(session.parts)
    if not numbers or numbers != list(range(1, len(numbers) + 1)):
        raise StorageError(f"Завантажено не всі частини: {numbers}")
    return numbers
