"""MinIO storage client for object storage operations."""

import logging
from io import BytesIO
from pathlib import Path

from minio import Minio
from minio.error import S3Error

from ..config import settings

logger = logging.getLogger(__name__)


class MinioStorage:
    """Client for MinIO object storage operations."""

    def __init__(
        self,
        endpoint: str = settings.minio.ENDPOINT,
        access_key: str = settings.minio.ACCESS_KEY,
        secret_key: str = settings.minio.SECRET_KEY,
        bucket_name: str = settings.minio.BUCKET_NAME,
        secure: bool = settings.minio.SECURE,
    ):
        """Initialize MinIO client.

        Args:
            endpoint: MinIO server endpoint.
            access_key: Access key for authentication.
            secret_key: Secret key for authentication.
            bucket_name: Default bucket name.
            secure: Use HTTPS if True.
        """
        self.client = Minio(
            endpoint=endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure,
        )
        self.bucket_name = bucket_name
        self._ensure_bucket_exists()

    def _ensure_bucket_exists(self) -> None:
        """Create bucket if it doesn't exist."""
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Created bucket: {self.bucket_name}")
        except S3Error as e:
            logger.error(f"Error creating bucket: {e}")
            raise

    def upload_file(
        self,
        file_path: str | Path,
        object_name: str | None = None,
        content_type: str | None = None,
    ) -> str:
        """Upload a file to MinIO.

        Args:
            file_path: Local file path to upload.
            object_name: Object name in storage. Defaults to file name.
            content_type: Content type of the file.

        Returns:
            The object path in MinIO (bucket/object_name format).
        """
        file_path = Path(file_path)
        if object_name is None:
            object_name = file_path.name

        try:
            self.client.fput_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                file_path=str(file_path),
                content_type=content_type,
            )
            logger.info(f"Uploaded {file_path} to {self.bucket_name}/{object_name}")
            return f"{self.bucket_name}/{object_name}"
        except S3Error as e:
            logger.error(f"Error uploading file: {e}")
            raise

    def upload_bytes(
        self,
        data: bytes,
        object_name: str,
        content_type: str | None = None,
    ) -> str:
        """Upload bytes data to MinIO.

        Args:
            data: Bytes data to upload.
            object_name: Object name in storage.
            content_type: Content type of the data.

        Returns:
            The object path in MinIO (bucket/object_name format).
        """
        try:
            data_stream = BytesIO(data)
            self.client.put_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                data=data_stream,
                length=len(data),
                content_type=content_type,
            )
            logger.info(f"Uploaded data to {self.bucket_name}/{object_name}")
            return f"{self.bucket_name}/{object_name}"
        except S3Error as e:
            logger.error(f"Error uploading data: {e}")
            raise

    def download_file(self, object_name: str, file_path: str | Path) -> None:
        """Download a file from MinIO.

        Args:
            object_name: Object name in storage.
            file_path: Local file path to save to.
        """
        try:
            self.client.fget_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
                file_path=str(file_path),
            )
            logger.info(f"Downloaded {self.bucket_name}/{object_name} to {file_path}")
        except S3Error as e:
            logger.error(f"Error downloading file: {e}")
            raise

    def download_bytes(self, object_name: str) -> bytes:
        """Download object as bytes from MinIO.

        Args:
            object_name: Object name in storage.

        Returns:
            The object data as bytes.
        """
        try:
            response = self.client.get_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
            )
            data = response.read()
            response.close()
            response.release_conn()
            return data
        except S3Error as e:
            logger.error(f"Error downloading data: {e}")
            raise

    def get_object_url(self, object_name: str) -> str:
        """Get the URL for an object.

        Args:
            object_name: Object name in storage.

        Returns:
            URL to access the object.
        """
        protocol = "https" if self.client._http.scheme == "https" else "http"
        return f"{protocol}://{self.client._base_url.host}:{self.client._base_url.port}/{self.bucket_name}/{object_name}"

    def delete_object(self, object_name: str) -> None:
        """Delete an object from MinIO.

        Args:
            object_name: Object name to delete.
        """
        try:
            self.client.remove_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
            )
            logger.info(f"Deleted {self.bucket_name}/{object_name}")
        except S3Error as e:
            logger.error(f"Error deleting object: {e}")
            raise

    def object_exists(self, object_name: str) -> bool:
        """Check if an object exists in MinIO.

        Args:
            object_name: Object name to check.

        Returns:
            True if object exists, False otherwise.
        """
        try:
            self.client.stat_object(
                bucket_name=self.bucket_name,
                object_name=object_name,
            )
            return True
        except S3Error:
            return False

