"""Fetch one complete IRS posting. Store the original bytes and a receipt."""

import hashlib
import html
import json
import re
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
INDEX = "https://www.irs.gov/charities-non-profits/exempt-organizations-business-master-file-extract-eo-bmf"
BASE = "https://www.irs.gov/pub/irs-soi/"
FILES = {"texas": ["eo_tx.csv"], "all": [f"eo{i}.csv" for i in range(1, 5)]}


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def posting(page):
    plain = html.unescape(re.sub(r"<[^>]+>", " ", page))
    date = re.search(r"posting date:\s*(\d{1,2}/\d{1,2}/\d{4})", plain, re.IGNORECASE)
    count = re.search(r"record count:\s*([\d,]+)", plain, re.IGNORECASE)
    if not date or not count:
        raise ValueError("IRS posting date or row count missing. Check the index layout.")
    return datetime.strptime(date[1], "%m/%d/%Y").date().isoformat(), int(count[1].replace(",", ""))


def fetch(url, destination):
    with urlopen(
        Request(url, headers={"User-Agent": "EO-BMF-portfolio/1.0"}), timeout=120
    ) as response:
        if not response.geturl().startswith("https://www.irs.gov/"):
            raise ValueError("Unexpected download origin")
        with destination.open("xb") as out:
            shutil.copyfileobj(response, out, 1024 * 1024)
        size = response.headers.get("Content-Length")
        if size and int(size) != destination.stat().st_size:
            raise ValueError("Incomplete download")
        return response.headers.get("Last-Modified")


def download(home, scope):
    raw = home / "raw" / "eo_bmf"
    raw.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=raw) as tmp:
        folder = Path(tmp)
        index = folder / "index.html"
        fetch(INDEX, index)
        page = index.read_text()
        date, total = posting(page)
        target = raw / f"dt={date[:7]}"
        if target.exists():
            receipt = verify(target, scope)
            if receipt["posted"] != date or receipt["published"] != total:
                raise ValueError("Revised IRS posting. Keep this archive and use a new --home.")
            return target
        sources = []
        for filename in FILES[scope]:
            if "/pub/irs-soi/" + filename not in page:
                raise ValueError("Source link changed: " + filename)
            path = folder / filename
            print("Downloading", filename, flush=True)
            modified = fetch(BASE + filename, path)
            sources.append(
                {
                    "filename": filename,
                    "url": BASE + filename,
                    "sha256": checksum(path),
                    "modified": modified,
                    "downloaded": datetime.now(UTC).isoformat(),
                }
            )
        fetch(INDEX, folder / "after.html")
        if posting((folder / "after.html").read_text()) != (date, total):
            raise ValueError("IRS posting changed during download. Retry.")
        (folder / "after.html").unlink()
        receipt = {
            "scope": scope,
            "posted": date,
            "published": total,
            "index_sha256": checksum(index),
            "sources": sources,
        }
        (folder / "manifest.json").write_text(json.dumps(receipt, indent=2) + "\n")
        folder.rename(target)
        return target


def verify(folder, scope):
    meta = json.loads((folder / "manifest.json").read_text())
    if meta["scope"] != scope or [s["filename"] for s in meta["sources"]] != FILES[scope]:
        raise ValueError("Source set mismatch")
    index = folder / "index.html"
    if checksum(index) != meta["index_sha256"] or posting(index.read_text()) != (
        meta["posted"],
        meta["published"],
    ):
        raise ValueError("Posting metadata mismatch")
    for s in meta["sources"]:
        if s["url"] != BASE + s["filename"] or checksum(folder / s["filename"]) != s["sha256"]:
            raise ValueError("Source URL or checksum mismatch")
    return meta


def fixture(month):
    folder = ROOT / "tests" / "fixtures"
    path = folder / f"{month}.csv"
    return folder, {
        "scope": "demo",
        "posted": month + "-15",
        "published": None,
        "sources": [
            {
                "filename": path.name,
                "url": "fixture://" + path.name,
                "sha256": checksum(path),
                "downloaded": None,
            }
        ],
    }
