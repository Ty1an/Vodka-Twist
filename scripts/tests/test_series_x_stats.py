"""Run with python -m unittest discover -s scripts/tests."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from series_x_stats import generation_summary, latency, summarize, windows


READY = "DLSS: first frame evaluated"
UNLOCK = "2026-12-14T12:00:01.000000Z camera-look lock state changed locked=false"
TIMES = (
    "times between presents over 200 frames: median 24, 95th percentile 28.0, "
    "99th 31.4, longest 40.0; total interval 5000000 us"
)
WORK = (
    "2026-12-14T12:00:07.000000Z 40.0 fps, 25 ms/frame, 5800 draws/frame; dropped per frame: "
    "0 without a host pipeline (0 being made), 0 indirect executions"
)


class SeriesXSweep(unittest.TestCase):
    def test_generation_counts_observed_gameplay_only(self):
        sample = "2026-12-14T12:00:07.000000Z DLSS frame generation: running status=0x0 presented_each="
        lines = [READY, sample + "1", UNLOCK, sample.replace("07.", "04.") + "1",
                 sample + "2", sample + "1", sample + "2", sample.replace("0x0", "0x1") + "3"]
        self.assertEqual(generation_summary(lines), "Streamline samples, 1x in 1, 2x in 2")
        self.assertIsNone(generation_summary(lines[:4]))

    def test_pacing_excludes_drops_and_requires_all_windows(self):
        change = "change from one to the next: median 2.5 ms, 95th percentile 8.4, largest 12.0; "
        paced = TIMES.replace("total interval", change + "total interval")
        lines = [READY, UNLOCK, paced, WORK, paced.replace("8.4", "99.2"), WORK.replace("0 indirect", "1 indirect")]
        self.assertIn("2.50 ms, p95 8.40 ms", summarize(list(windows(lines))))
        self.assertNotIn("frame-to-frame", summarize(list(windows(lines + [TIMES, WORK]))))

    def test_latency_matches_only_complete_frames_across_threads(self):
        stamp = "2026-12-14T12:00:07.000000Z INFO Reflex "
        tick = stamp + "timing frame=7 marker=0 ns=1000000"
        submit = stamp + "timing frame=7 marker=2 ns=11000000"
        warp = stamp + "warp timing frame=7 ns=32000000 age_ms=17.4"
        end = stamp + "timing frame=7 marker=5 ns=37000000"
        start = [READY, UNLOCK, tick, tick.replace("frame=7", "frame=8"), submit]
        self.assertEqual(dict(latency(start + [warp, end])), {
            "tick to Present return": 36,
            "submit to Present return": 26,
            "warp start to Present return": 5,
            "reference input age at warp": 17.4,
            "reference input age at Present return": 22.4,
        })
        self.assertFalse(list(latency(start + [warp, UNLOCK, end])))
        self.assertFalse(list(latency(start + [end.replace("frame=7", "frame=8")])))
        self.assertEqual(len(list(latency(start + [warp.replace("320", "420"), end]))), 2)
        self.assertNotIn("reference input age at Present return",
                         dict(latency(start + [warp.replace("17.4", "100.0"), end])))

    def test_loading_and_relocking(self):
        lines = [UNLOCK, READY, TIMES, WORK, UNLOCK, TIMES, WORK.replace("07.", "06."),
                 UNLOCK.replace("false", "true"), TIMES, WORK]
        self.assertEqual(list(windows(lines)), [])

    def test_incomplete_or_dropped_work(self):
        for marker in ["0 without", "0 being", "0 indirect"]:
            bad = WORK.replace(marker, marker.replace("0", "1"))
            self.assertEqual(list(windows([READY, UNLOCK, TIMES, bad, WORK])), [])

    def test_draw_band_and_time_weighting(self):
        lines = [READY, UNLOCK, TIMES, WORK, TIMES.replace("5000000", "6000000"), WORK]
        self.assertEqual(list(windows(lines, 5801)), [])
        self.assertEqual(list(windows(lines, max_draws=5799)), [])
        self.assertIn("36.36 rendered FPS", summarize(list(windows(lines, 5800, 5800))))

    def test_slow_frame_counts_require_all_windows(self):
        counts = ", over 30 FPS budget 2, over 45 FPS budget 140"
        lines = [READY, UNLOCK, TIMES + counts, WORK]
        result = summarize(list(windows(lines)))
        self.assertIn("2/200 (1.00%) slower than 30 FPS", result)
        self.assertIn("140/200 (70.00%) slower than 45 FPS", result)
        self.assertNotIn("slower than", summarize(list(windows(lines + [TIMES, WORK]))))
