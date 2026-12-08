import unittest

from app.database import normalize_database_url


class DatabaseUrlTests(unittest.TestCase):
    def test_mysql_urls_use_pymysql_and_preserve_query_parameters(self):
        database_url = (
            "mysql://user:password@db.example.test:4000/simponi"
            "?ssl_ca=%2Fetc%2Fssl%2Fcerts%2Fca-certificates.crt&ssl_verify_cert=true"
        )

        self.assertEqual(
            normalize_database_url(database_url),
            database_url.replace("mysql://", "mysql+pymysql://", 1),
        )

    def test_explicit_driver_urls_are_unchanged(self):
        database_url = "mysql+pymysql://user:password@db.example.test/simponi"

        self.assertEqual(normalize_database_url(database_url), database_url)


if __name__ == "__main__":
    unittest.main()
