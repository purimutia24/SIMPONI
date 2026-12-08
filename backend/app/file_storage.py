import os
from pathlib import Path


def _blob_is_configured() -> bool:
    return any(
        os.getenv(name)
        for name in (
            "BLOB_STORE_ID",
            "BLOB_READ_WRITE_TOKEN",
            "VERCEL_BLOB_READ_WRITE_TOKEN",
        )
    )


def ensure_file_storage_ready() -> None:
    if os.getenv("VERCEL") == "1" and not _blob_is_configured():
        raise RuntimeError(
            "Hubungkan private Vercel Blob store sebelum menjalankan backend di Vercel"
        )


def store_file(
    pathname: str,
    content: bytes,
    content_type: str,
    local_path: Path,
    *,
    allow_overwrite: bool = False,
) -> None:
    if _blob_is_configured():
        from vercel.blob.sync import put_blob

        put_blob(
            pathname,
            content,
            access="private",
            content_type=content_type,
            allow_overwrite=allow_overwrite,
        )
        return

    if os.getenv("VERCEL") == "1":
        raise RuntimeError("Penyimpanan lokal tidak tersedia di Vercel Functions")

    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_bytes(content)


def read_file(pathname: str, local_path: Path) -> tuple[bytes, str | None]:
    if _blob_is_configured():
        from vercel import blob

        try:
            result = blob.sync.get_blob(pathname, access="private")
        except blob.BlobNotFoundError as error:
            raise FileNotFoundError(pathname) from error
        return result.body, result.metadata.content_type

    if os.getenv("VERCEL") == "1":
        raise RuntimeError("Penyimpanan lokal tidak tersedia di Vercel Functions")

    return local_path.read_bytes(), None


def delete_file(pathname: str, local_path: Path) -> None:
    if _blob_is_configured():
        from vercel.blob.sync import delete_blob

        delete_blob(pathname)
        return

    if os.getenv("VERCEL") == "1":
        raise RuntimeError("Penyimpanan lokal tidak tersedia di Vercel Functions")

    local_path.unlink(missing_ok=True)
