"""Two pipeline steps writing to the store at once wait for each other instead of failing."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import sqlite3  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402

from pipeline.store import Store  # noqa: E402


def test_second_writer_waits(tmp_path):
    path = tmp_path / "s.sqlite"
    b = Store(path)
    assert b.db.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
    locked = threading.Event()

    def other_step():  # another pipeline step holding the write lock for one second
        con = sqlite3.connect(path)
        con.execute("BEGIN IMMEDIATE")
        con.execute("CREATE TABLE IF NOT EXISTS t (x)")
        locked.set()
        time.sleep(1.0)
        con.commit()
        con.close()

    th = threading.Thread(target=other_step)
    th.start()
    locked.wait(5)
    start = time.time()
    b.db.execute("CREATE TABLE IF NOT EXISTS u (x)")  # raised 'database is locked' before the fix
    b.db.commit()
    th.join()
    assert time.time() - start >= 0.5
    assert sqlite3.connect(path).execute("SELECT name FROM sqlite_master WHERE name='u'").fetchone()


def test_upsert_existing_row_without_alias_does_not_crash(tmp_path):
    from pipeline.store import Store
    st = Store(tmp_path / "c.sqlite")
    c = {"doi": "10.1/x", "title": "A study"}
    key, created = st.upsert(c, "openalex", "q")
    assert created
    st.db.execute("DELETE FROM aliases")  # as after a second run wrote the row but not yet its alias
    key2, created2 = st.upsert(c, "europepmc", "link:X")
    assert key2 == key and not created2
