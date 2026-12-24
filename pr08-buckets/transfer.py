import hashlib
from pathlib import Path

from storage.base import FileStorage

PART_SIZE = 1024 * 1024  # 1 МБ


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(PART_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def upload_in_parts(storage: FileStorage, key: str, path: Path) -> None:
    total = -(-path.stat().st_size // PART_SIZE)  # округлення вгору
    session = storage.initialize_upload_session(key)
    with path.open("rb") as f:
        number = 0
        while chunk := f.read(PART_SIZE):
            number += 1
            storage.upload_part(session, number, chunk)
            print(f"  частина {number}/{total} ({number * 100 // total}%)")
    storage.complete_upload_session(session)


def upload_file(storage: FileStorage, key: str, path: Path) -> None:
    if path.stat().st_size <= PART_SIZE:
        storage.upload(key, path.read_bytes())
    else:
        upload_in_parts(storage, key, path)
