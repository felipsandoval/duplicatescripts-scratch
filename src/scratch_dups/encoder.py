#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# forked from davidrol6/duplicatescripts-scratch @davidrol6
# GitHub: @felipsandoval

from collections import OrderedDict, defaultdict
import json
from pathlib import Path
import string
from typing import Dict, Optional, Union

# Clean alphabet with no unintended whitespace padding.
ALPHABET = (
    string.ascii_letters
    + string.punctuation
    + string.digits
    + "€£ñÑçÇáÁéÉíÍóÓúÚäÄëËïÏöÖüÜàÀèÈìÌòÒùÙâÂêÊîÎôÔûÛ¶§©ŠØ®ГДЕЖИЛśĥčýÿў±žПШΘЯбψξλσαβδ"
)


def build_opcode_map(json_project: dict) -> Dict[str, str]:
    """Count opcodes across all targets and map them to characters by frequency."""
    counts: Dict[str, int] = defaultdict(int)
    for target in json_project.get("targets", []):
        for block_value in target.get("blocks", {}).values():
            if isinstance(block_value, dict) and "opcode" in block_value:
                counts[block_value["opcode"]] += 1

    ordered_words: "OrderedDict[str, str]" = OrderedDict()
    for opcode, _frequency in sorted(counts.items(), key=lambda kv: kv[1], reverse=True):
        idx = len(ordered_words)
        if idx < len(ALPHABET):
            ordered_words[opcode] = ALPHABET[idx]
        else:
            # Fallback beyond ALPHABET length using Unicode Private Use Area.
            ordered_words[opcode] = chr(0xE000 + (idx - len(ALPHABET)))
    return dict(ordered_words)


def main(
    json_project: dict,
    output_path: Optional[Union[str, Path]] = None,
) -> Dict[str, str]:
    """Compute the frequency-ordered opcode map and optionally write it to JSON."""
    ordered_words = build_opcode_map(json_project)
    if output_path is not None:
        path = Path(output_path)
        with path.open("w", encoding="utf-8") as outfile:
            json.dump(ordered_words, outfile, indent=4, ensure_ascii=False)
    return ordered_words
