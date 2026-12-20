import json
from pathlib import Path

import pandas as pd
import pytest

from vrp.data import _sha256, load_both

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
pytestmark = pytest.mark.skipif(not (RAW / "spx.csv").exists(), reason="price data not downloaded")


def test_index_is_sorted_and_positive():
    spx, vix = load_both(RAW)
    assert spx.index.is_monotonic_increasing and (spx > 0).all()
    assert vix.index.equals(spx.index)
    assert vix.dropna().between(5, 100).all()


def test_files_match_manifest():
    manifest = json.loads((RAW.parent / "MANIFEST.json").read_text())
    for name, meta in manifest.items():
        assert _sha256(RAW / f"{name}.csv") == meta["sha256"], f"{name} changed since results were produced"
