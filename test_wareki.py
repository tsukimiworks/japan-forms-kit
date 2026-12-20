"""Run: python -m unittest test_wareki   (from this folder)"""

import datetime as dt
import json
import subprocess
import sys
import unittest
from pathlib import Path

import wareki

HERE = Path(__file__).resolve().parent
VECTORS = json.loads((HERE / "vectors.json").read_text(encoding="utf-8"))


class FormatTests(unittest.TestCase):
    def test_vectors(self):
        for case in VECTORS["format"]:
            day = dt.date.fromisoformat(case["date"])
            for style in wareki.STYLES:
                with self.subTest(date=case["date"], style=style):
                    self.assertEqual(wareki.to_wareki(day, style), case[style])

    def test_no_gannen(self):
        self.assertEqual(wareki.to_wareki(dt.date(2019, 5, 1), gannen=False), "令和1年5月1日")

    def test_datetime_accepted(self):
        self.assertEqual(wareki.to_wareki(dt.datetime(2019, 5, 1, 23, 59)), "令和元年5月1日")

    def test_too_early(self):
        for text in VECTORS["too_early"]:
            with self.subTest(text):
                with self.assertRaises(wareki.WarekiError):
                    wareki.to_wareki(dt.date.fromisoformat(text))

    def test_bad_style(self):
        with self.assertRaises(ValueError):
            wareki.to_wareki(dt.date(2020, 1, 1), style="roman")


class ParseTests(unittest.TestCase):
    def test_vectors(self):
        for case in VECTORS["parse"]:
            for mode in ("strict", "lenient"):
                with self.subTest(text=case["in"], mode=mode):
                    expected = case[mode]
                    if expected is None:
                        with self.assertRaises(wareki.WarekiError):
                            wareki.from_wareki(case["in"], strict=(mode == "strict"))
                    else:
                        got = wareki.from_wareki(case["in"], strict=(mode == "strict"))
                        self.assertEqual(got.isoformat(), expected)


class RoundTripTests(unittest.TestCase):
    def test_every_day_1873_to_2100(self):
        day = wareki.MIN_DATE
        end = dt.date(2100, 12, 31)
        one = dt.timedelta(days=1)
        count = 0
        while day <= end:
            for style in wareki.STYLES:
                text = wareki.to_wareki(day, style)
                if wareki.from_wareki(text) != day:
                    self.fail("round trip failed: %s -> %s" % (day, text))
            day += one
            count += 1
        self.assertEqual(count, (end - wareki.MIN_DATE).days + 1)


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(HERE / "wareki.py"), *args],
            capture_output=True, text=True, encoding="utf-8",
        )

    def test_both_directions(self):
        result = self.run_cli("2019-05-01", "H31.4.30")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.split(), ["令和元年5月1日", "2019-04-30"])

    def test_error_exit(self):
        result = self.run_cli("平成31年5月1日")
        self.assertEqual(result.returncode, 1)
        self.assertIn("令和元年5月1日", result.stderr)

    def test_lenient_flag(self):
        result = self.run_cli("--lenient", "平成31年5月1日")
        self.assertEqual((result.returncode, result.stdout.strip()), (0, "2019-05-01"))


if __name__ == "__main__":
    unittest.main()
