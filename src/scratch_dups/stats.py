#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# forked from davidrol6/duplicatescripts-scratch @davidrol6
# GitHub: @felipsandoval

from collections import Counter
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .encoder import ALPHABET

CONTROL_MARKS = ["END_LOOP", "END_IF", "END_ELSE"]


def json2dna(
    duplicates: List[List[str]],
    blocks_dict: Optional[Dict[str, str]] = None,
) -> Tuple[Optional[List[str]], Optional[Dict[str, str]]]:
    """Encode duplicate script opcode sequences into compact character strings."""
    if not duplicates:
        return (None, None)

    if blocks_dict is None:
        blocks_path = Path("blocks.json")
        if blocks_path.exists():
            with blocks_path.open("r", encoding="utf-8") as file:
                encoding_map = dict(json.load(file))
        else:
            encoding_map = {}
    else:
        encoding_map = dict(blocks_dict)

    scripts: List[str] = []
    for script in duplicates:
        encoded_chars: List[str] = []
        for block in script:
            if block not in encoding_map:
                idx = len(encoding_map)
                if idx < len(ALPHABET):
                    encoding_map[block] = ALPHABET[idx]
                else:
                    encoding_map[block] = chr(0xE000 + (idx - len(ALPHABET)))
            encoded_chars.append(encoding_map[block])
        scripts.append("".join(encoded_chars))
    return (scripts, encoding_map)


def compute_statistics(
    duplicates: List[List[str]],
    blocks_dict: Optional[Dict[str, str]] = None,
    top_n: int = 10,
) -> Dict[str, Any]:
    """Compute top-N most frequent duplicate script patterns."""
    scripts, encoding_map = json2dna(duplicates, blocks_dict=blocks_dict)
    if not scripts or not encoding_map:
        return {"unique_patterns": 0, "top_patterns": [], "encoded_scripts": []}

    inv_map = {char: opcode for opcode, char in encoding_map.items()}
    counter = Counter(scripts)
    top_patterns = [
        {
            "count": count,
            "encoded": encoded,
            "opcodes": [inv_map[char] for char in encoded],
        }
        for encoded, count in counter.most_common(top_n)
    ]
    return {
        "unique_patterns": len(counter),
        "top_patterns": top_patterns,
        "encoded_scripts": scripts,
    }


def main(
    duplicates: List[List[str]],
    blocks_dict: Optional[Dict[str, str]] = None,
    top_n: int = 10,
) -> Optional[Dict[str, Any]]:
    """Compute and print top duplicate script statistics."""
    stats = compute_statistics(duplicates, blocks_dict=blocks_dict, top_n=top_n)
    if not stats["top_patterns"]:
        return None

    print(f"{top_n} most common:")
    for item in stats["top_patterns"]:
        print(item["count"], "times")
        for opcode in item["opcodes"]:
            print("  ", opcode)
    print()
    print("Different patterns:", stats["unique_patterns"])
    return stats
