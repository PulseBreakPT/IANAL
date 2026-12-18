from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import unittest

from research.penaltyblog_walk_forward import measure, window


class PenaltyblogBenchmarkTests(unittest.TestCase):
    def test_strict_training_cutoff(self):
        day = datetime(2026, 2, 1, tzinfo=timezone.utc)
        past = SimpleNamespace(available_at=day-timedelta(hours=1),cutoff=day-timedelta(days=2))
        at = SimpleNamespace(available_at=day,cutoff=day-timedelta(days=2))
        future = SimpleNamespace(available_at=day+timedelta(days=1),cutoff=day)
        self.assertEqual(window([past,at,future], day),[past])

    def test_proper_scores_and_invalid_inputs(self):
        result=measure([([.8,.1,.1],"casa")])
        self.assertAlmostEqual(result["log_loss"],.2231435513142097)
        self.assertAlmostEqual(result["brier"],.06)
        self.assertEqual(result["accuracy"],1)
        for p in ([.8,.1,.2], [.8,-.01,.21], [.8,float("nan"),.2]):
            with self.subTest(p=p), self.assertRaises(ValueError):
                measure([(p,"casa")])
