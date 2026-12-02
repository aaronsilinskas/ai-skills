from filekit import upload


def test_upload_stops_after_its_retries(monkeypatch):
    calls = []
    monkeypatch.setattr(upload, "send", lambda archive: calls.append(archive) or (_ for _ in ()).throw(ConnectionError()))
    monkeypatch.setattr(upload.time, "sleep", lambda s: None)
    assert upload.run("a.tar", retries=5) == 1
    assert len(calls) == 5
