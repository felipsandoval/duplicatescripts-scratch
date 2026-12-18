#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# GitHub: @felipsandoval

import json
from pathlib import Path
import unittest

from scratch_dups import cli, cluster, stats

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class TestCLI(unittest.TestCase):
    def test_obtaining_json_from_json_and_zip(self):
        with (DATA_DIR / "test.json").open(encoding="utf-8") as file:
            expected_json = json.load(file)

        self.assertEqual(cli.obtaining_json(DATA_DIR / "test.json"), expected_json)

        zip_entries = cli.obtaining_json(DATA_DIR / "test_projects.zip")
        self.assertEqual(
            [name for name, _ in zip_entries],
            ["490593149.json", "490593198.json", "490593289.json"],
        )

    def test_sb3_json_extraction(self):
        extracted = cli.sb3_json_extraction(DATA_DIR / "test.sb3")
        self.assertIsInstance(extracted, dict)
        self.assertIn("targets", extracted)

    def test_analyze_path_and_exports(self):
        reports = cli.analyze_path(
            DATA_DIR / "test_projects.zip",
            ignoring=True,
            min_blocks=6,
            run_clustering=False,
        )
        self.assertEqual(len(reports), 3)
        self.assertIn("summary", reports[0])

        csv_out = cli.format_csv(reports)
        self.assertIn("490593149.json", csv_out)

        html_out = cli.format_html(reports)
        self.assertIn("Duplicate Scripts Analysis Report", html_out)

        text_out = cli.format_text(reports)
        self.assertIn("STARTING ANALYSIS", text_out)

    def test_levenshtein_and_stats(self):
        self.assertEqual(cluster.levenshtein_distance("kitten", "sitting"), 3)
        self.assertEqual(cluster.levenshtein_distance("abc", "abc"), 0)

        sample_dups = [["event_whenflagclicked", "motion_movesteps"]] * 2
        result = stats.compute_statistics(sample_dups, blocks_dict={})
        self.assertEqual(result["unique_patterns"], 1)
        self.assertEqual(result["top_patterns"][0]["count"], 2)


if __name__ == "__main__":
    unittest.main()
