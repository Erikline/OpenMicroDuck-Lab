"""Run with python3 -m unittest discover -s tests from the project root."""
from io import StringIO
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from summarize_readings import summarize
from voice_preview import intent


class PreviewTests(unittest.TestCase):
    def test_spaces_and_punctuation(self):
        self.assertEqual(intent(" 左脚 踢球！"), "左脚踢球")

    def test_stop_takes_priority(self):
        for phrase in ("暂停走路", "停止", "停下", "停"):
            with self.subTest(phrase=phrase):
                self.assertEqual(intent(phrase), "暂停")

    def test_unknown(self):
        for phrase in ("", "天气", "请走路去厨房"):
            self.assertIsNone(intent(phrase))


class ReadingTests(unittest.TestCase):
    header = "source_utc,sample,id,angle_deg\n"

    def test_separate_sources_and_joints(self):
        rows = "b,1,24,1\na,1,24,3\na,1,23,99\na,2,24,-2\n"
        self.assertEqual(summarize(StringIO(self.header + rows), 24),
                         [("a", 2, -2, 0.5, 3), ("b", 1, 1, 1, 1)])

    def test_invalid_data(self):
        for rows in ("", "a,1,23,2", "a,1,24,nan", "a,1,24,inf",
                     "a,1,24,2\na,1,24,3", "a,1,24"):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                summarize(StringIO(self.header + rows), 24)

    def test_missing_header(self):
        with self.assertRaises(ValueError):
            summarize(StringIO("id\n24\n"), 24)

    def test_left_ankle_archive(self):
        with (ROOT / "runs/2026-12-19-leg-calibration/readings.csv").open() as stream:
            rows = summarize(stream, 24)
        self.assertEqual(rows[-1], ("20261219T064600Z-left-read.json", 12,
                                    -1.49, -1.32, -1.32))

    def test_head_archive(self):
        with (ROOT / "runs/2026-12-19-head-calibration/readings.csv").open() as stream:
            rows = summarize(stream, 31)
        self.assertEqual(rows[-1][1:], (12, -0.09, 0, 0))
