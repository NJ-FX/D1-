from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import create_engine, select, func

from database import connection, legacy_csv_import
from database.models import Customer


def test_concurrent_initialization(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"timeout": 30},
    )
    csv_path = tmp_path / "customers.csv"
    csv_path.write_text("customer_name,status\nFictional Customer,New Lead\n", encoding="utf-8")
    monkeypatch.setattr(connection, "engine", engine)
    monkeypatch.setattr(legacy_csv_import, "LEGACY_CSV_PATH", csv_path)
    barrier = Barrier(4)

    def start():
        barrier.wait(timeout=10)
        return connection.init_db()

    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: start(), range(4)))
        assert sorted(results) == [0, 0, 0, 1]
        assert connection.init_db() == 0
        with engine.connect() as db:
            assert db.scalar(select(func.count()).select_from(Customer)) == 1
    finally:
        engine.dispose()
