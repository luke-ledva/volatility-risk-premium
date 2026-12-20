"""Daily S&P 500 index and VIX closes.

Source: Yahoo Finance chart endpoint (^GSPC, ^VIX). These are unofficial free
feeds: they can change without notice and are not point-in-time. The download
is cached in data/raw/ and every file's SHA-256 is recorded in data/MANIFEST.json.
Price-index data excludes dividends.
"""
from __future__ import annotations

import csv
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

URL = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}?period1={p1}&period2={p2}&interval=1d"
SYMBOLS = {"spx": "%5EGSPC", "vix": "%5EVIX"}
PERIOD1, PERIOD2 = -1325635200, 1798000000  # 1927-12-30 to 2026-12-21 (unix seconds)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(name: str, raw_dir: Path, timeout: int = 60) -> Path:
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    url = URL.format(sym=SYMBOLS[name], p1=PERIOD1, p2=PERIOD2)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode())
    result = payload["chart"]["result"][0]
    rows = zip(result["timestamp"], result["indicators"]["quote"][0]["close"])
    path = raw_dir / f"{name}.csv"
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "close"])
        for ts, close in rows:
            if close is not None:
                w.writerow([datetime.fromtimestamp(ts, tz=timezone.utc).date().isoformat(), round(close, 6)])
    manifest_path = raw_dir.parent / "MANIFEST.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest[name] = {"url": url, "sha256": _sha256(path),
                      "downloaded_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return path


def load(name: str, raw_dir: Path) -> pd.Series:
    df = pd.read_csv(Path(raw_dir) / f"{name}.csv", parse_dates=["date"])
    s = df.set_index("date")["close"].astype(float).sort_index()
    s.name = name
    return s


def load_both(raw_dir: Path):
    """S&P 500 and VIX on the S&P trading calendar (VIX gaps stay NaN)."""
    spx = load("spx", raw_dir)
    vix = load("vix", raw_dir).reindex(spx.index)
    return spx, vix
