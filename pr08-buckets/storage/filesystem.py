import shutil
import uuid
from pathlib import Path

from .base import (FileInfo, FilePage, FileStorage, StorageError,
                   StoredFileNotFound, UploadSession, ordered_parts)


class FileSystemStorage(FileStorage):
    name = "filesystem"

    def __init__(self, root: Path):
        self.files = (root / "files").resolve()
        self.sessions = (root / "sessions").resolve()
        self.files.mkdir(parents=True, exist_ok=True)
        self.sessions.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        path = (self.files / key).resolve()
        # щоб ключ типу "../x" не вийшов за межі папки
        if path == self.files or not path.is_relative_to(self.files):
            raise StorageError(f"Недопустимий ключ: {key}")
        return path

    def upload(self, key, data):
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def initialize_upload_session(self, key):
        self._path(key)
        session = UploadSession(id=uuid.uuid4().hex, key=key)
        (self.sessions / session.id).mkdir()
        return session

    def upload_part(self, session, number, data):
        (self.sessions / session.id / f"{number:06d}.part").write_bytes(data)
        session.parts.add(number)

    def complete_upload_session(self, session):
        numbers = ordered_parts(session)
        folder = self.sessions / session.id
        path = self._path(session.key)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as result:
            for number in numbers:
                with (folder / f"{number:06d}.part").open("rb") as part:
                    shutil.copyfileobj(part, result)
        shutil.rmtree(folder)

    def download(self, key, target):
        path = self._path(key)
        if not path.is_file():
            raise StoredFileNotFound(key)
        with path.open("rb") as source, target.open("wb") as result:
            shutil.copyfileobj(source, result, 1024 * 1024)

    def delete(self, key):
        path = self._path(key)
        if not path.is_file():
            raise StoredFileNotFound(key)
        path.unlink()

    def list(self, prefix="", page_size=10, token=None):
        # token - останній ключ попередньої сторінки
        keys = sorted(p.relative_to(self.files).as_posix()
                      for p in self.files.rglob("*") if p.is_file())
        keys = [k for k in keys
                if k.startswith(prefix) and (token is None or k > token)]
        page = keys[:page_size]
        items = [FileInfo(k, (self.files / k).stat().st_size) for k in page]
        return FilePage(items, page[-1] if len(keys) > page_size else None)
