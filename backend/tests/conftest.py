"""Test setup: use a throwaway database, a random TCP port and a temp log folder."""
import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="relay-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["LOG_DIR"] = f"{_tmp}/logs"
os.environ["TCP_HOST"] = "127.0.0.1"
os.environ["TCP_PORT"] = "0"
os.environ["SECRET_KEY"] = "test-secret"
