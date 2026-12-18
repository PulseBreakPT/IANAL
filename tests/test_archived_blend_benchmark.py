import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from research import archived_blend_benchmark as benchmark


ARCHIVE = Path(__file__).resolve().parents[1] / "data/lab-pt.json"


class ArchivedBlendTests(unittest.TestCase):
    def test_reproducibility(self):
        data = ARCHIVE.read_bytes()
        result = benchmark.report(data)
        self.assertEqual(result, benchmark.report(data))
        self.assertEqual(result["split_at"], "2026-03-21")
        self.assertEqual(result["calibration_games"], 52)
        self.assertEqual(result["holdout"]["blend"]["n"], 69)
        self.assertAlmostEqual(result["dixon_coles_weight"], 0.45)
        self.assertAlmostEqual(result["holdout"]["blend"]["log_loss"], 0.9986745185801191)

    def test_archive_integrity(self):
        with self.assertRaisesRegex(ValueError, "Unexpected archive bytes"):
            benchmark.report(ARCHIVE.read_bytes() + b"\n")

    def test_leaking_fit_timestamp_is_rejected(self):
        doc = json.loads(ARCHIVE.read_bytes())
        doc["archive"][0]["snapshot"]["fit_at"] = "2099-01-01T00:00:00+00:00"
        data = json.dumps(doc).encode()
        with patch.object(benchmark, "ARCHIVE_SHA", hashlib.sha256(data).hexdigest()):
            with self.assertRaisesRegex(ValueError, "leaking timestamp"):
                benchmark.report(data)
