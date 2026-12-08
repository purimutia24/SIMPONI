import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.file_storage import ensure_file_storage_ready, read_file, store_file
from app.database import ensure_database_configured
from app.routers.admin import upsert_statistic
from app.routers import statistik
from app.schemas import StatisticUpdate
from app.security import validate_secret_key


class FileStorageTests(unittest.TestCase):
    def test_vercel_requires_blob_storage(self):
        with patch.dict(os.environ, {"VERCEL": "1"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "private Vercel Blob"):
                ensure_file_storage_ready()

    def test_vercel_rejects_ephemeral_sqlite_database(self):
        with patch.dict(os.environ, {"VERCEL": "1"}, clear=True):
            with patch("app.database.SQLALCHEMY_DATABASE_URL", "sqlite:///tmp.db"):
                with self.assertRaisesRegex(RuntimeError, "database persisten"):
                    ensure_database_configured()

    def test_vercel_requires_a_production_secret(self):
        with patch.dict(os.environ, {"VERCEL": "1"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "SECRET_KEY"):
                validate_secret_key()

    def test_vercel_files_use_private_blob_storage(self):
        blob_environment = {
            "VERCEL": "1",
            "BLOB_STORE_ID": "store-test",
        }
        response = SimpleNamespace(
            body=b"private evidence",
            metadata=SimpleNamespace(content_type="application/pdf"),
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            local_path = Path(temporary_directory) / "evidence.pdf"
            with patch.dict(os.environ, blob_environment, clear=True):
                with patch("vercel.blob.sync.put_blob") as put_blob:
                    store_file(
                        "uploads/evidence.pdf",
                        b"private evidence",
                        "application/pdf",
                        local_path,
                    )
                with patch("vercel.blob.sync.get_blob", return_value=response) as get_blob:
                    content, content_type = read_file(
                        "uploads/evidence.pdf",
                        local_path,
                    )

        put_blob.assert_called_once_with(
            "uploads/evidence.pdf",
            b"private evidence",
            access="private",
            content_type="application/pdf",
            allow_overwrite=False,
        )
        get_blob.assert_called_once_with(
            "uploads/evidence.pdf",
            access="private",
        )
        self.assertEqual(content, b"private evidence")
        self.assertEqual(content_type, "application/pdf")
        self.assertFalse(local_path.exists())

    def test_statistics_reads_private_blob_overrides(self):
        content = b'[{"id": 1, "tahun": 2026}]'
        response = SimpleNamespace(
            body=content,
            metadata=SimpleNamespace(content_type="application/json"),
        )
        with patch.dict(os.environ, {"VERCEL": "1", "BLOB_STORE_ID": "store-test"}, clear=True):
            with patch("vercel.blob.sync.get_blob", return_value=response) as get_blob:
                data = statistik.load_json_file(statistik.PATH_PERNIKAHAN)

        get_blob.assert_called_once_with(
            "statistics/pernikahan_dini.json",
            access="private",
        )
        self.assertEqual(data, [{"id": 1, "tahun": 2026}])

    def test_admin_statistic_updates_write_through_storage_adapter(self):
        payload = StatisticUpdate(
            tahun=2026,
            kode_kabupaten_kota=3201,
            nama_kabupaten_kota="KABUPATEN BOGOR",
            jumlah_perkawinan=10,
            jenis_kelamin="WANITA",
        )
        with patch("app.routers.admin.load_json_file", return_value=[]) as load_data:
            with patch("app.routers.admin.store_file") as store:
                result = upsert_statistic(payload, user=None)

        load_data.assert_called_once_with(statistik.PATH_PERNIKAHAN)
        store.assert_called_once()
        self.assertEqual(store.call_args.args[0], "statistics/pernikahan_dini.json")
        self.assertTrue(store.call_args.kwargs["allow_overwrite"])
        self.assertEqual(result["data"]["tahun"], 2026)


if __name__ == "__main__":
    unittest.main()
