import json

from filekit import export


def test_export_writes_json(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "x.txt").write_text("x")
    export.run("out.json")
    assert json.loads((tmp_path / "out.json").read_text())[0]["path"] == "x.txt"


def test_export_writes_csv(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "x.txt").write_text("x")
    export.run("out.csv", "csv")
    assert (tmp_path / "out.csv").read_text().splitlines()[0] == "path,size"
