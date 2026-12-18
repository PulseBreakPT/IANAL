import unittest
from types import SimpleNamespace
from intelligence.roboflow_tracks import frame_rows, summarize


def fixture():
    # Synthetic fixture, not tracking derived from a real game.
    return {"schema": "ianal-pitch-tracks-v1", "origin": "synthetic",
            "pitch_length_m": 105, "pitch_width_m": 68, "samples": [
                {"track": 7, "time_s": 0.5, "x_m": 13, "y_m": 14},
                {"track": 7, "time_s": 0, "x_m": 10, "y_m": 10},
                {"track": 7, "time_s": 2, "x_m": 105, "y_m": 68},
                {"track": 9, "time_s": 2, "x_m": 18, "y_m": 33},
            ]}


class RoboflowTracksTests(unittest.TestCase):
    def test_distance_excludes_gaps_and_histogram_includes_pitch_boundaries(self):
        report = summarize(fixture(), rights_confirmed=True)
        self.assertEqual(report["origin"], "synthetic")
        one, two = report["tracks"]
        self.assertEqual(one["observed_distance_m"], 5)
        self.assertEqual(one["observed_duration_s"], 0.5)
        self.assertEqual(one["observed_mean_speed_m_s"], 10)
        self.assertEqual(one["gap_segments_skipped"], 1)
        self.assertEqual(one["sample_bins"][-1], {"column": 5, "row": 3, "samples": 1})
        self.assertIsNone(two["observed_mean_speed_m_s"])

    def test_import_needs_rights_and_rejects_bad_samples(self):
        with self.assertRaisesRegex(ValueError, "rights"):
            summarize(fixture())
        bad = fixture()
        bad["samples"].append(bad["samples"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            summarize(bad, rights_confirmed=True)
        bad = fixture()
        bad["samples"][0]["x_m"] = -1
        with self.assertRaisesRegex(ValueError, "coordinate"):
            summarize(bad, rights_confirmed=True)

    def test_adapter_filters_ball_and_referee(self):
        det = SimpleNamespace(tracker_id=[1, 2, 3, 4], class_id=[0, 1, 2, 3])
        self.assertEqual(frame_rows(det, [(1, 2), (3, 4), (5, 6), (7, 8)], time_s=1),
                         [{"track": 2, "time_s": 1., "x_m": 3., "y_m": 4.},
                          {"track": 3, "time_s": 1., "x_m": 5., "y_m": 6.}])
        with self.assertRaisesRegex(ValueError, "Aligned"):
            frame_rows(det, [(1, 2)], time_s=1)
