import importlib.metadata
import json
import os
from pathlib import Path
import tempfile
import unittest

from intelligence.statsbomb_research import PIN, summarise


class StatsBombResearchTests(unittest.TestCase):
    def test_requires_explicit_private_authorisation(self):
        for flag in (False, None, "yes", 1):
            with self.assertRaises(PermissionError):
                summarise("/no-such-directory", 9, 1, authorised=flag)

    def test_ids_rejected_before_io(self):
        with self.assertRaises(ValueError):
            summarise("/no-such-directory", True, 1, authorised=True)

    def test_duplicate_events_rejected_before_dependency_loading(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root) / "events"
            directory.mkdir()
            (directory / "9.json").write_text('[{"id":"a"},{"id":"a"}]')
            with self.assertRaisesRegex(ValueError, "repeated event ID"):
                summarise(root, 9, 1, authorised=True)

    def test_real_spadl_converter_on_synthetic_local_events(self):
        try:
            self.assertEqual(importlib.metadata.version("socceraction"), PIN)
        except importlib.metadata.PackageNotFoundError:
            if os.environ.get("IANAL_REQUIRE_SPADL") == "1":
                self.fail("Pinned optional socceraction environment is required")
            self.skipTest("Optional socceraction environment not installed")
        def ident(id_, name):
            return {"id": id_, "name": name}
        rows = []
        for i in range(2):
            team = ident(i + 1, "Synthetic team")
            rows.append(dict(id=f"synthetic-{i}", index=i + 1, period=1,
                             possession=i + 1, timestamp=f"00:00:0{i}.000",
                             minute=0, second=i, possession_team=team,
                             play_pattern=ident(1, "Regular Play"),
                             team=team, type=ident(30, "Pass"),
                             player=ident(31 + i, "Synthetic player"),
                             position=ident(1, "Goalkeeper"), location=[10.0, 20.0],
                             duration=0.1, under_pressure=False, counterpress=False,
                             related_events=[], **{"pass": {
                                 "end_location": [20.0, 20.0],
                                 "body_part": ident(40, "Right Foot")}}))
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root) / "events"
            directory.mkdir()
            (directory / "9.json").write_text(json.dumps(rows))
            report = summarise(root, 9, 1, authorised=True)
        self.assertEqual(report["events"], 2)
        self.assertEqual(report["action_counts"]["pass"], 2)
        self.assertEqual(len(report["events_sha256"]), 64)
        self.assertNotIn("Synthetic player", json.dumps(report))
