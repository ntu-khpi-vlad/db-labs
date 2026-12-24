# python demo_large_file.py [filesystem | azure], без аргументу - обидва
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from storage import STORAGE_NAMES, create_storage
from storage.base import StorageError
from transfer import PART_SIZE, sha256, upload_in_parts

KEY = "demo/large-15mb.bin"


def generate(path: Path, parts: int = 15) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        for _ in range(parts):
            f.write(os.urandom(PART_SIZE))


def check(name: str, source: Path) -> bool:
    print(f"\n=== {name} ===")
    storage = create_storage(name)
    upload_in_parts(storage, KEY, source)
    target = source.with_name(f"downloaded-{name}.bin")
    storage.download(KEY, target)
    before, after = sha256(source), sha256(target)
    print(f"  розмір: {source.stat().st_size} -> {target.stat().st_size}")
    print(f"  sha256 до:    {before}")
    print(f"  sha256 після: {after}")
    print("  OK, файл не пошкоджено" if before == after else "  ПОМИЛКА, файли різні")
    return before == after


if __name__ == "__main__":
    load_dotenv()
    source = Path("data/demo/large-15mb.bin")
    generate(source)
    try:
        results = [check(name, source) for name in sys.argv[1:] or STORAGE_NAMES]
    except StorageError as e:
        sys.exit(f"Помилка сховища: {e}")
    sys.exit(0 if all(results) else 1)
