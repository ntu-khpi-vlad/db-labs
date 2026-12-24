import base64
import uuid

from azure.core.exceptions import AzureError, ResourceNotFoundError
from azure.storage.blob import BlobBlock, BlobServiceClient

from .base import (FileInfo, FilePage, FileStorage, StorageError,
                   StoredFileNotFound, UploadSession, ordered_parts)


class AzureBlobStorage(FileStorage):
    name = "azure"

    def __init__(self, connection_string: str, container: str, prefix: str):
        if not prefix.strip("/"):
            raise StorageError("Потрібен префікс (прізвище), контейнер спільний")
        # контейнер спільний, тому всі ключі тільки з моїм префіксом
        self.prefix = prefix.strip("/") + "/"
        try:
            service = BlobServiceClient.from_connection_string(
                connection_string, retry_total=3, connection_timeout=15)
        except ValueError as e:
            raise StorageError("Неправильний AZURE_CONNECTION_STRING у .env") from e
        self.container = service.get_container_client(container)

    def _blob(self, key: str):
        return self.container.get_blob_client(self.prefix + key)

    @staticmethod
    def _block_id(session: UploadSession, number: int) -> str:
        # id блоків одного blob мають бути однакової довжини
        return base64.b64encode(f"{session.id}-{number:06d}".encode()).decode()

    def upload(self, key, data):
        try:
            self._blob(key).upload_blob(data, overwrite=True)
        except AzureError as e:
            raise StorageError(f"Azure: {e}") from e

    def initialize_upload_session(self, key):
        return UploadSession(id=uuid.uuid4().hex, key=key)

    def upload_part(self, session, number, data):
        try:
            self._blob(session.key).stage_block(self._block_id(session, number), data)
        except AzureError as e:
            raise StorageError(f"Azure: {e}") from e
        session.parts.add(number)

    def complete_upload_session(self, session):
        blocks = [BlobBlock(self._block_id(session, n)) for n in ordered_parts(session)]
        try:
            self._blob(session.key).commit_block_list(blocks)
        except AzureError as e:
            raise StorageError(f"Azure: {e}") from e

    def download(self, key, target):
        try:
            stream = self._blob(key).download_blob()
            with target.open("wb") as result:
                for chunk in stream.chunks():
                    result.write(chunk)
        except ResourceNotFoundError as e:
            raise StoredFileNotFound(key) from e
        except AzureError as e:
            raise StorageError(f"Azure: {e}") from e

    def delete(self, key):
        try:
            self._blob(key).delete_blob()
        except ResourceNotFoundError as e:
            raise StoredFileNotFound(key) from e
        except AzureError as e:
            raise StorageError(f"Azure: {e}") from e

    def list(self, prefix="", page_size=10, token=None):
        try:
            pages = self.container.list_blobs(
                name_starts_with=self.prefix + prefix, results_per_page=page_size,
            ).by_page(continuation_token=token)
            items = [FileInfo(b.name.removeprefix(self.prefix), b.size)
                     for b in next(pages, [])]
            return FilePage(items, pages.continuation_token or None)
        except AzureError as e:
            raise StorageError(f"Azure: {e}") from e
