from shelfrecall_fetchers.migrate import apply_migrations


def test_each_migration_runs_once_in_order(connection, tmp_path):
    (tmp_path / "902_second.sql").write_text("INSERT INTO migrate_test VALUES (1);")
    (tmp_path / "901_first.sql").write_text("CREATE TABLE migrate_test (n int);")
    assert apply_migrations(connection, tmp_path) == ["901_first.sql", "902_second.sql"]
    assert apply_migrations(connection, tmp_path) == []
    assert connection.execute("SELECT count(*) FROM migrate_test").fetchone() == (1,)
