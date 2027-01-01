"""Regression tests for HM-RES-F002 SQLite connection cleanup."""
import sqlite3
import unittest
from unittest import mock

from hive_app.trust import DurableNonceStore, IdempotencyStore


class _FakeConnection:
    def __init__(self):
        self.closed = False

    def execute(self, sql, *args):
        if sql.startswith("PRAGMA"):
            raise sqlite3.OperationalError("pragma denied")
        return self

    def close(self):
        self.closed = True


class TrustConnectionCleanupTests(unittest.TestCase):
    def _assert_closed_on_pragma_failure(self, cls):
        fake = _FakeConnection()
        store = object.__new__(cls)
        store.db_path = "unused.sqlite3"
        with mock.patch("hive_app.trust.sqlite3.connect", return_value=fake):
            with self.assertRaises(sqlite3.OperationalError):
                store._connect()
        self.assertTrue(fake.closed, "connection must be closed when PRAGMA setup fails")

    def test_durable_nonce_store_closes_failed_connection(self):
        self._assert_closed_on_pragma_failure(DurableNonceStore)

    def test_idempotency_store_closes_failed_connection(self):
        self._assert_closed_on_pragma_failure(IdempotencyStore)


if __name__ == "__main__":
    unittest.main()
