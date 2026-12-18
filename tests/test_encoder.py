#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# GitHub: @felipsandoval

import json
from pathlib import Path
import unittest

from scratch_dups import encoder

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class TestEncoder(unittest.TestCase):
    def test_main_returns_opcode_map(self):
        with (DATA_DIR / "test.json").open(encoding="utf-8") as file:
            data = json.load(file)
        result = encoder.main(data)
        self.assertIsInstance(result, dict)
        self.assertGreater(len(result), 0)
        # Ensure no whitespace characters leaked into the encoding alphabet.
        self.assertTrue(all(not char.isspace() for char in result.values()))


if __name__ == "__main__":
    unittest.main()
