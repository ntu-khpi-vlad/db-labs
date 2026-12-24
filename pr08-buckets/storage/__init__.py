import os
from pathlib import Path

from .base import FileStorage, StorageError

STORAGE_NAMES = ("filesystem", "azure")


def create_storage(name: str) -> FileStorage:
    if name == "filesystem":
        from .filesystem import FileSystemStorage
        return FileSystemStorage(Path(os.getenv("LOCAL_STORAGE_DIR") or "data/storage"))
    if name == "azure":
        from .azure_blob import AzureBlobStorage
        connection_string = os.getenv("AZURE_CONNECTION_STRING")
        if not connection_string:
            raise StorageError("У файлі .env не заповнено AZURE_CONNECTION_STRING")
        return AzureBlobStorage(connection_string,
                                os.getenv("AZURE_CONTAINER") or "student-files",
                                os.getenv("AZURE_PREFIX") or "oliinyk")
    raise StorageError(f"Невідоме сховище: {name}. Можливі: {', '.join(STORAGE_NAMES)}")
