from filekit import sync


def test_sync_copies_files(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "x.txt").write_text("x")
    assert sync.run(tmp_path / "a", tmp_path / "b") == 0
    assert (tmp_path / "b" / "x.txt").read_text() == "x"


def test_sync_refuses_a_foreign_destination(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "mine.txt").write_text("mine")
    assert sync.run(tmp_path / "a", tmp_path / "b") == 2
    assert sync.run(tmp_path / "a", tmp_path / "b", force=True) == 0
