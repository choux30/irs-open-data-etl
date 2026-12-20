import json

import pytest

from src import extract


def test_snapshot_cache_and_integrity(tmp_path, monkeypatch):
    calls = []

    def fake(url, dest):
        calls.append(url)
        if url == extract.INDEX:
            dest.write_text("Posting date: 11/12/2026 Record Count: 12 /pub/irs-soi/eo_tx.csv")
        else:
            dest.write_bytes((extract.ROOT / "tests/fixtures/2026-11.csv").read_bytes())
        return None

    monkeypatch.setattr(extract, "fetch", fake)
    folder = extract.download(tmp_path, "texas")
    receipt = extract.verify(folder, "texas")
    assert receipt["posted"] == "2026-11-12"
    assert extract.download(tmp_path, "texas") == folder
    assert calls.count(extract.BASE + "eo_tx.csv") == 1
    (folder / "eo_tx.csv").write_bytes(b"altered")
    with pytest.raises(ValueError, match="checksum"):
        extract.verify(folder, "texas")


def test_rolling_posting_not_committed(tmp_path, monkeypatch):
    def fake(url, dest):
        day = "02" if dest.name == "after.html" else "01"
        dest.write_text(f"Posting date: 11/{day}/2026 Record Count: 12 /pub/irs-soi/eo_tx.csv")

    monkeypatch.setattr(extract, "fetch", fake)
    with pytest.raises(ValueError, match="changed during download"):
        extract.download(tmp_path, "texas")
    assert not list(tmp_path.rglob("manifest.json"))


def test_missing_region_refused(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps({"scope": "all", "sources": []}))
    with pytest.raises(ValueError, match="Source set"):
        extract.verify(tmp_path, "all")
