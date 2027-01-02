"""Create, check or restore a Hive Mind engineering memory snapshot offline."""
import argparse
import gzip
import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
from contextlib import closing, contextmanager, nullcontext
from pathlib import Path

TABLES = ("results", "lessons", "result_aliases")
TRIGGERS = {"results_no_update", "results_no_delete", "lessons_no_update",
            "lessons_no_delete", "aliases_validate", "aliases_no_update", "aliases_no_delete"}


def digest(path):
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
        return h.hexdigest()


def inspect(db, previous=None):
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as con:
        con.execute("PRAGMA trusted_schema=OFF")
        if con.execute("PRAGMA integrity_check").fetchall() != [("ok",)] or con.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("SQLite integrity or relationship check failed")
        if con.execute("SELECT value FROM schema_meta WHERE key='schema_version'").fetchone() != ("3",):
            raise ValueError("expected engineering memory schema 3")
        triggers = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='trigger'")}
        if not TRIGGERS.issubset(triggers):
            raise ValueError("missing append-only protections")
        if con.execute("""SELECT 1 FROM results r WHERE
            (previous_result_id IS NOT NULL AND NOT EXISTS
              (SELECT 1 FROM results p WHERE p.result_id=r.previous_result_id)) OR
            (lesson_id IS NOT NULL AND NOT EXISTS
              (SELECT 1 FROM lessons l WHERE l.lesson_id=r.lesson_id)) LIMIT 1""").fetchone():
            raise ValueError("broken history link")
        if previous:
            con.execute("ATTACH DATABASE ? AS old", (previous.resolve().as_uri() + "?mode=ro",))
            for table in TABLES:
                if con.execute(f"SELECT * FROM old.{table} EXCEPT SELECT * FROM main.{table} LIMIT 1").fetchone():
                    raise ValueError(f"missing or modified historical rows in {table}")
        return {t: con.execute(f"SELECT count(*) FROM main.{t}").fetchone()[0] for t in TABLES}


def unpack(snapshot, target):
    with gzip.open(snapshot, "rb") as source, target.open("xb") as output:
        shutil.copyfileobj(source, output)
    return inspect(target)


@contextmanager
def writer_lock(snapshot):
    """Serialize cooperating publishers before reading the baseline."""
    lock = snapshot.with_name(snapshot.name + ".lock")
    with lock.open("x") as stream:
        stream.write(str(os.getpid()))
    try:
        yield
    finally:
        lock.unlink()


def snapshot_command(action, snapshot, database=None):
    snapshot = Path(snapshot)
    db = Path(database) if database else None
    if action not in ("create", "verify", "restore") or (action != "verify" and db is None):
        raise ValueError("invalid action or missing database")
    if db and db.resolve() == snapshot.resolve():
        raise ValueError("snapshot and database must differ")
    folder = db.parent if action == "restore" else snapshot.parent if action == "create" else None
    guard = writer_lock(snapshot) if action == "create" else nullcontext()
    with guard, tempfile.TemporaryDirectory(dir=folder) as tmp:
        tmp = Path(tmp)
        restored = tmp / "restored.sqlite3"
        if action == "create":
            baseline = tmp / "old.sqlite3"
            prior = digest(snapshot) if snapshot.exists() else None
            if prior:
                unpack(snapshot, baseline)
            copy = tmp / "memory.sqlite3"
            # Include committed WAL pages without closing other readers or writers.
            with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as source:
                with closing(sqlite3.connect(copy)) as target:
                    source.backup(target)
            inspect(copy, baseline if prior else None)
            candidate = tmp / "snapshot.gz"
            with copy.open("rb") as inp, candidate.open("xb") as out:
                with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as gz:
                    shutil.copyfileobj(inp, gz)
                out.flush()
                os.fsync(out.fileno())
            counts = unpack(candidate, restored)
            if digest(restored) != digest(copy):
                raise ValueError("snapshot round trip failed")
            if prior:
                if digest(snapshot) != prior:
                    raise ValueError("snapshot changed during backup")
                os.replace(candidate, snapshot)
            else:
                os.link(candidate, snapshot)
        else:
            counts = unpack(snapshot, restored)
            if action == "restore":
                if any(Path(str(db) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
                    raise FileExistsError("destination has SQLite sidecars")
                os.link(restored, db)  # Exclusive creation, never replace a live registry.
        return dict(counts, database_sha256=digest(restored), gzip_sha256=digest(snapshot))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "verify", "restore"))
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--database", type=Path)
    args = parser.parse_args()
    print(json.dumps(snapshot_command(args.action, args.snapshot, args.database), sort_keys=True))
