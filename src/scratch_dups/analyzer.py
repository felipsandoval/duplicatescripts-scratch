#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# forked from davidrol6/duplicatescripts-scratch @davidrol6
# GitHub: @felipsandoval

from difflib import SequenceMatcher
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

N_BLOCKS = 6  # Default minimum number of blocks to consider duplicated

LOOP_BLOCKS = [
    "control_repeat",
    "control_forever",
    "control_if",
    "control_if_else",
    "control_repeat_until",
]

CONDITIONALS = ["control_if", "control_if_else", "control_repeat_until"]

CONTROL_MARKS = ["END_LOOP", "END_IF", "END_ELSE"]

DEFAULT_IGNORE_FILE = Path(__file__).resolve().parent / "data" / "IgnoreBlocks.txt"


def find_dups(blocks: List[List[str]], min_blocks: int = N_BLOCKS) -> List[List[str]]:
    """
    Given a list of opcode sequences, return duplicated subsequences
    with length >= min_blocks without mutating the caller's list.
    """
    used = set()
    return_list: List[List[str]] = []
    for i in range(len(blocks)):
        for j in range(i + 1, len(blocks)):
            if j in used:
                continue
            matcher = SequenceMatcher(None, blocks[i], blocks[j])
            match = matcher.find_longest_match(0, len(blocks[i]), 0, len(blocks[j]))
            if match.size >= min_blocks:
                return_list.append(blocks[i][match.a : match.a + match.size])
                used.add(j)
    return return_list


def blocks2ignore(ignore_file: Optional[Path] = None) -> List[str]:
    """Read block opcodes to ignore from IgnoreBlocks.txt."""
    path = Path(ignore_file) if ignore_file is not None else DEFAULT_IGNORE_FILE
    with path.open("r", encoding="utf-8") as file:
        return [line.strip() for line in file.read().splitlines() if line.strip()]


def get_next_blocks(start: str, blocks_dict: Dict[str, dict]) -> List[str]:
    """Follow linked 'next' block IDs starting from `start`."""
    b_inside_loop = [start]
    if start not in blocks_dict:
        return b_inside_loop

    next_block_id = blocks_dict[start]["next"]
    while next_block_id is not None and next_block_id in blocks_dict:
        b_inside_loop.append(next_block_id)
        next_block_id = blocks_dict[next_block_id]["next"]
    return b_inside_loop


def change_blockid(
    scripts_list: List[List[str]],
    opcode_dict: Dict[str, str],
    ignore: bool,
    ignore_file: Optional[Path] = None,
) -> int:
    """Replace block IDs with opcodes and optionally strip ignored blocks."""
    ignored = 0
    ignore_list = set(blocks2ignore(ignore_file)) if ignore else set()
    for script in scripts_list:
        i = 0
        while i < len(script):
            if script[i] not in CONTROL_MARKS:
                script[i] = opcode_dict[script[i]]
            if ignore and script[i] in ignore_list:
                script.pop(i)
                ignored += 1
            else:
                i += 1
    return ignored


def getloop_ids(
    block_value: dict,
    blocks_dict: Dict[str, dict],
    block_id: str,
) -> List[str]:
    """Extract block IDs nested inside loops and conditional blocks."""
    loop_list: List[str] = []
    if "SUBSTACK" in block_value.get("inputs", {}):
        start = block_value["inputs"]["SUBSTACK"][1]
        if start is not None:
            loop_list.extend(get_next_blocks(start, blocks_dict))
    if block_value["opcode"] in CONDITIONALS:
        loop_list.append("END_IF")
        if block_value["opcode"] == "control_if_else":
            if "SUBSTACK2" in block_value.get("inputs", {}):
                start = block_value["inputs"]["SUBSTACK2"][1]
                if start is not None:
                    loop_list.extend(get_next_blocks(start, blocks_dict))
            loop_list.append("END_ELSE")
    loop_list.append("END_LOOP")
    return loop_list


def add_loop_block(
    loops_dict: Dict[str, List[str]],
    scripts_dict: Dict[str, List[List[str]]],
    sprite: str,
) -> Dict[str, List[List[str]]]:
    """Insert extracted loop/conditional bodies into their parent scripts."""
    for parent, body in loops_dict.items():
        if not body:
            continue
        for script in scripts_dict[sprite]:
            if parent in script:
                pos = script.index(parent)
                if pos + 1 != len(script):
                    if script[pos + 1] == body[0]:
                        del script[pos + 1]
                    script[pos + 1 : pos + 1] = body
                else:
                    script.extend(body)
    return scripts_dict


def get_custominfo(block: dict) -> Dict[str, Any]:
    """Extract metadata from a Scratch custom block prototype."""
    return {
        "type": "procedures_prototype",
        "custom_name": block["mutation"]["proccode"],
        "argument_names": block["mutation"]["argumentnames"],
        "n_calls": 0,
        "blocks": block.get("parent", "empty"),
    }


def get_totalblocks(
    scripts_dict: Dict[str, List[List[str]]],
    ignore_file: Optional[Path] = None,
) -> int:
    """Count total non-ignored blocks across all sprites."""
    total = 0
    ignore_list = set(blocks2ignore(ignore_file))
    for scripts in scripts_dict.values():
        for script in scripts:
            for block in script:
                if block not in ignore_list:
                    total += 1
    return total


def add_custom_call(
    block: dict,
    custom_dict: Dict[str, List[Dict[str, Any]]],
    sprite: str,
) -> Dict[str, List[Dict[str, Any]]]:
    """Increment call counter for the matching custom block definition."""
    proccode = block["mutation"]["proccode"]
    for entry in custom_dict[sprite]:
        if entry["custom_name"] == proccode:
            entry["n_calls"] += 1
    return custom_dict


def add_blocks(
    scripts_dict: Dict[str, List[List[str]]],
    custom_dict: Dict[str, List[Dict[str, Any]]],
    sprite: str,
) -> Dict[str, List[Dict[str, Any]]]:
    """Attach the enclosing script to each custom block definition."""
    for entry in custom_dict[sprite]:
        for script in scripts_dict[sprite]:
            if entry["blocks"] in script:
                entry["blocks"] = script
                break
    return custom_dict


class DuplicateScripts:
    """Analyzer of duplicate scripts within a Scratch 3.0 project JSON."""

    def __init__(
        self,
        ignoring: bool,
        min_blocks: int = N_BLOCKS,
        ignore_file: Optional[Path] = None,
    ):
        self.ignore = ignoring
        self.min_blocks = min_blocks
        self.ignore_file = ignore_file
        self.total_blocks = 0
        self.total_ignored = 0
        self.total_scripts = 0
        self.total_sprites = 0
        self.total_custom_blocks = 0
        self.total_custom_calls = 0
        self.all_customs_blocks: Dict[str, Any] = {}
        self.toplevel_list: List[str] = []
        self.intra_dups_list: List[List[str]] = []
        self.intra_dups_by_sprite: Dict[str, List[List[str]]] = {}
        self.project_dups_list: List[List[str]] = []
        self.blocks_dict: Dict[str, dict] = {}

    def analyze(self, filename: str, json_project: dict) -> Dict[str, Any]:
        """Parse a Scratch 3.0 JSON project and detect duplicate scripts."""
        scripts_dict: Dict[str, List[List[str]]] = {}
        custom_dict: Dict[str, List[Dict[str, Any]]] = {}
        list_customb: List[Any] = []

        for sprites_dict in json_project.get("targets", []):
            self.blocks_dict = {}
            sprite = sprites_dict["name"]
            scripts_dict[sprite] = []
            custom_dict[sprite] = []

            for block_id, block_value in sprites_dict.get("blocks", {}).items():
                if isinstance(block_value, dict):
                    self.blocks_dict[block_id] = block_value

            loops_dict: Dict[str, List[str]] = {}
            opcode_dict: Dict[str, str] = {}

            for block_id, block in self.blocks_dict.items():
                opcode_dict[block_id] = block["opcode"]
                if block["opcode"] in LOOP_BLOCKS:
                    loop_list = getloop_ids(block, self.blocks_dict, block_id)
                    parent = block.get("parent")
                    if parent is not None:
                        if (
                            parent in self.blocks_dict
                            and self.blocks_dict[parent]["opcode"] not in LOOP_BLOCKS
                        ):
                            loop_list.insert(0, block_id)
                            loops_dict[parent] = loop_list
                        else:
                            loops_dict[block_id] = loop_list
                    else:
                        scripts_dict[sprite].append(loop_list)
                        self.toplevel_list.append(block_id)
                elif block["opcode"] == "procedures_prototype":
                    custom_dict[sprite].append(get_custominfo(block))
                    self.total_custom_blocks += 1
                elif block["opcode"] == "procedures_call":
                    self.total_custom_calls += 1
                    list_customb.append(add_custom_call(block, custom_dict, sprite))

                if block.get("topLevel") and block["opcode"] not in LOOP_BLOCKS:
                    sucesive_list = self.search_next([], block_id)
                    scripts_dict[sprite].append(sucesive_list)
                    self.toplevel_list.append(block_id)

            if custom_dict[sprite]:
                custom_dict = add_blocks(scripts_dict, custom_dict, sprite)
            if loops_dict:
                scripts_dict = add_loop_block(loops_dict, scripts_dict, sprite)

            self.total_ignored += change_blockid(
                scripts_dict[sprite],
                opcode_dict,
                self.ignore,
                ignore_file=self.ignore_file,
            )
            self.total_sprites += 1
            self.total_scripts += len(scripts_dict[sprite])

        self.total_blocks = get_totalblocks(scripts_dict, ignore_file=self.ignore_file)
        self.get_dup_intra_sprite(scripts_dict)
        self.get_dup_project_wide(scripts_dict)
        self.all_customs_blocks = {
            "name": filename,
            "custom_blocks": list_customb,
            "number_custom_blocks": self.total_custom_blocks,
            "number_custom_blocks_calls": self.total_custom_calls,
        }
        return self.to_dict(filename)

    def get_dup_intra_sprite(self, scripts_dict: Dict[str, List[List[str]]]) -> None:
        """Find all intra-sprite duplicate script subsequences."""
        self.intra_dups_list = []
        self.intra_dups_by_sprite = {}
        for sprite, blocks in scripts_dict.items():
            dups = find_dups(blocks, min_blocks=self.min_blocks)
            if dups:
                self.intra_dups_by_sprite[sprite] = dups
                self.intra_dups_list.extend(dups)

    def get_dup_project_wide(self, scripts_dict: Dict[str, List[List[str]]]) -> None:
        """Find project-wide duplicate script subsequences."""
        blocks: List[List[str]] = []
        for sprite_blocks in scripts_dict.values():
            blocks.extend(sprite_blocks)
        self.project_dups_list = find_dups(blocks, min_blocks=self.min_blocks)

    def search_next(self, block_list: List[str], block_id: str) -> List[str]:
        """Recursively follow 'next' pointers to collect a linear script."""
        block = self.blocks_dict[block_id]
        block_list.append(block_id)
        next_id = block.get("next")
        if next_id is not None and next_id in self.blocks_dict:
            return self.search_next(block_list, next_id)
        return block_list

    def to_dict(self, filename: str = "") -> Dict[str, Any]:
        """Return a structured summary dictionary suitable for JSON/CSV/HTML export."""
        return {
            "file": filename,
            "min_blocks": self.min_blocks,
            "ignore_enabled": self.ignore,
            "summary": {
                "total_blocks": self.total_blocks,
                "total_scripts": self.total_scripts,
                "total_sprites": self.total_sprites,
                "total_ignored": self.total_ignored,
                "intra_sprite_duplicates": len(self.intra_dups_list),
                "project_wide_duplicates": len(self.project_dups_list),
                "custom_blocks": self.total_custom_blocks,
                "custom_block_calls": self.total_custom_calls,
            },
            "intra_sprite_duplicates": self.intra_dups_list,
            "intra_sprite_duplicates_by_sprite": self.intra_dups_by_sprite,
            "project_wide_duplicates": self.project_dups_list,
        }

    def format_summary(self) -> str:
        """Format human-readable analysis metrics."""
        return (
            f"\n{self.total_blocks} total blocks found\n"
            f"{self.total_scripts} total scripts found\n"
            f"{self.total_sprites} total sprites found\n"
            f"{self.total_ignored} total blocks ignored\n"
            f"{len(self.intra_dups_list)} intra-sprite duplicate scripts found\n"
            f"{len(self.project_dups_list)} project-wide duplicate scripts found\n"
            f"{self.total_custom_blocks} custom blocks found in all project\n"
            f"{self.total_custom_calls} custom blocks calls found in all project\n"
        )

    def finalize(self, filename: str) -> str:
        """Write legacy JSON artifacts and return summary string."""
        stem = Path(filename).with_suffix("")
        with Path(f"{stem}-sprite.json").open("w", encoding="utf-8") as outfile:
            json.dump(self.intra_dups_list, outfile)
        with Path(f"{stem}-project.json").open("w", encoding="utf-8") as outfile:
            json.dump(self.project_dups_list, outfile)
        with Path(f"{stem}-custom.json").open("w", encoding="utf-8") as outfile:
            json.dump(self.all_customs_blocks, outfile)
        return self.format_summary()


def main(
    filename: str,
    json_file: dict,
    ignoring: bool,
    min_blocks: int = N_BLOCKS,
) -> Dict[str, Any]:
    """Run duplicate script analysis on a Scratch project JSON."""
    duplicate = DuplicateScripts(ignoring, min_blocks=min_blocks)
    print("\n-- STARTING DUPLICATESCRIPTS.PY SCRIPT --\n")
    print("Looking for duplicate blocks in", filename, "\n")
    result = duplicate.analyze(filename, json_file)
    print("Minimum number of blocks:", min_blocks)
    print(duplicate.format_summary())
    print("\n-- END OF DUPLICATESCRIPTS.PY SCRIPT --\n")
    return result
