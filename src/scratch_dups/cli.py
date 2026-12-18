#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# forked from davidrol6/duplicatescripts-scratch @davidrol6
# GitHub: @felipsandoval

import argparse
import csv
import html
import io
import json
import logging
from pathlib import Path
import sys
import traceback
from typing import Any, Dict, List, Optional, Tuple, Union
import zipfile

from . import __version__, analyzer, cluster, encoder, stats


def sb3_json_extraction(file_in: Union[str, Path]) -> dict:
    """Extract and parse project JSON directly from a Scratch .sb3 archive."""
    path = Path(file_in)
    with zipfile.ZipFile(path, "r") as zip_file:
        json_names = [name for name in zip_file.namelist() if name.endswith(".json")]
        if not json_names:
            raise ValueError(f"No JSON file found inside archive: {path}")
        target_name = "project.json" if "project.json" in json_names else json_names[0]
        with zip_file.open(target_name) as json_stream:
            return json.loads(json_stream.read().decode("utf-8"))


def obtaining_json(filename: Union[str, Path]) -> Union[dict, List[Tuple[str, dict]]]:
    """Load JSON content from a .json, .sb3, or batch .zip file without disk clutter."""
    path = Path(filename)
    if not path.exists():
        raise FileNotFoundError(f"File does not exist: {path}")

    suffix = path.suffix.lower()
    if suffix == ".zip":
        projects: List[Tuple[str, dict]] = []
        with zipfile.ZipFile(path, "r") as zip_file:
            for name in zip_file.namelist():
                if name.endswith(".json"):
                    with zip_file.open(name) as stream:
                        projects.append((name, json.loads(stream.read().decode("utf-8"))))
        return projects
    if suffix == ".json":
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    if suffix == ".sb3":
        return sb3_json_extraction(path)

    raise ValueError(f"Unsupported file type '{suffix}'. Expected .sb3, .json, or .zip.")


def analyze_project(
    filename: str,
    json_content: dict,
    ignoring: bool = False,
    min_blocks: int = analyzer.N_BLOCKS,
    run_clustering: bool = True,
    ignore_file: Optional[Path] = None,
) -> Dict[str, Any]:
    """Run the full static-analysis pipeline in memory and return a structured report."""
    dup_analyzer = analyzer.DuplicateScripts(
        ignoring=ignoring,
        min_blocks=min_blocks,
        ignore_file=ignore_file,
    )
    report = dup_analyzer.analyze(filename, json_content)
    blocks_map = encoder.build_opcode_map(json_content)

    intra_stats = stats.compute_statistics(
        report["intra_sprite_duplicates"], blocks_dict=blocks_map
    )
    project_stats = stats.compute_statistics(
        report["project_wide_duplicates"], blocks_dict=blocks_map
    )

    if run_clustering:
        clustering = cluster.compute_clusters(
            report["intra_sprite_duplicates"], blocks_dict=blocks_map
        )
    else:
        clustering = {"available": False, "reason": "Disabled by --no-cluster", "clusters": []}

    report["intra_sprite_stats"] = {
        "unique_patterns": intra_stats["unique_patterns"],
        "top_patterns": intra_stats["top_patterns"],
    }
    report["project_wide_stats"] = {
        "unique_patterns": project_stats["unique_patterns"],
        "top_patterns": project_stats["top_patterns"],
    }
    report["clustering"] = clustering
    return report


def analyze_path(
    filename: Union[str, Path],
    ignoring: bool = False,
    min_blocks: int = analyzer.N_BLOCKS,
    run_clustering: bool = True,
    ignore_file: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Analyze a single file (.sb3 / .json) or all JSON projects inside a .zip."""
    path = Path(filename)
    loaded = obtaining_json(path)
    reports: List[Dict[str, Any]] = []

    if isinstance(loaded, list):
        for entry_name, json_content in loaded:
            try:
                reports.append(
                    analyze_project(
                        filename=entry_name,
                        json_content=json_content,
                        ignoring=ignoring,
                        min_blocks=min_blocks,
                        run_clustering=run_clustering,
                        ignore_file=ignore_file,
                    )
                )
            except (KeyError, TypeError, ValueError) as exc:
                logging.warning("Skipping %s due to error: %s", entry_name, exc)
                reports.append({"file": entry_name, "error": str(exc)})
    else:
        reports.append(
            analyze_project(
                filename=path.name,
                json_content=loaded,
                ignoring=ignoring,
                min_blocks=min_blocks,
                run_clustering=run_clustering,
                ignore_file=ignore_file,
            )
        )
    return reports


def format_text(reports: List[Dict[str, Any]]) -> str:
    """Render reports as clean, readable terminal text."""
    lines: List[str] = ["*** STARTING ANALYSIS ***"]
    for report in reports:
        lines.append(f"\n=== FILE: {report['file']} ===")
        if "error" in report:
            lines.append(f"[ERROR] {report['error']}")
            continue

        s = report["summary"]
        lines.append(f"Minimum blocks threshold: {report['min_blocks']}")
        lines.append(f"Ignoring trivial blocks: {report['ignore_enabled']}")
        lines.append(f"  Total blocks:                 {s['total_blocks']}")
        lines.append(f"  Total scripts:                {s['total_scripts']}")
        lines.append(f"  Total sprites:                {s['total_sprites']}")
        lines.append(f"  Total ignored blocks:         {s['total_ignored']}")
        lines.append(f"  Intra-sprite duplicates:      {s['intra_sprite_duplicates']}")
        lines.append(f"  Project-wide duplicates:      {s['project_wide_duplicates']}")
        lines.append(f"  Custom block definitions:     {s['custom_blocks']}")
        lines.append(f"  Custom block calls:           {s['custom_block_calls']}")

        for label, key in (
            ("Intra-sprite top patterns", "intra_sprite_stats"),
            ("Project-wide top patterns", "project_wide_stats"),
        ):
            section = report[key]
            lines.append(f"\n-- {label} (unique: {section['unique_patterns']}) --")
            if not section["top_patterns"]:
                lines.append("  None found.")
            for item in section["top_patterns"]:
                lines.append(f"  {item['count']}x -> {' | '.join(item['opcodes'])}")

        clustering = report["clustering"]
        lines.append("\n-- Clustering --")
        if not clustering["available"]:
            lines.append(f"  Skipped: {clustering['reason']}")
        elif not clustering["clusters"]:
            lines.append("  No clusters to report.")
        else:
            for c in clustering["clusters"]:
                members = ", ".join(
                    f"{m['pattern']} ({m['count']})" for m in c["members"]
                )
                lines.append(f"  {c['total_count']} -- {c['exemplar']}: {members}")

    lines.append("\n*** ENDING ANALYSIS ***")
    return "\n".join(lines)


def format_csv(reports: List[Dict[str, Any]]) -> str:
    """Render summary metrics for one or more projects as CSV."""
    output = io.StringIO()
    fieldnames = [
        "file",
        "min_blocks",
        "ignore_enabled",
        "total_blocks",
        "total_scripts",
        "total_sprites",
        "total_ignored",
        "intra_sprite_duplicates",
        "project_wide_duplicates",
        "custom_blocks",
        "custom_block_calls",
        "error",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for report in reports:
        if "error" in report:
            writer.writerow({"file": report["file"], "error": report["error"]})
            continue
        row = {
            "file": report["file"],
            "min_blocks": report["min_blocks"],
            "ignore_enabled": report["ignore_enabled"],
            "error": "",
        }
        row.update(report["summary"])
        writer.writerow(row)
    return output.getvalue()


def format_html(reports: List[Dict[str, Any]]) -> str:
    """Render a self-contained HTML summary report."""
    rows: List[str] = []
    for report in reports:
        fname = html.escape(str(report["file"]))
        if "error" in report:
            err = html.escape(str(report["error"]))
            rows.append(
                f"<tr><td>{fname}</td><td colspan='8' class='err'>Error: {err}</td></tr>"
            )
            continue
        s = report["summary"]
        rows.append(
            "<tr>"
            f"<td>{fname}</td>"
            f"<td>{s['total_blocks']}</td>"
            f"<td>{s['total_scripts']}</td>"
            f"<td>{s['total_sprites']}</td>"
            f"<td>{s['total_ignored']}</td>"
            f"<td>{s['intra_sprite_duplicates']}</td>"
            f"<td>{s['project_wide_duplicates']}</td>"
            f"<td>{s['custom_blocks']}</td>"
            f"<td>{s['custom_block_calls']}</td>"
            "</tr>"
        )

    table_rows = "\n".join(rows)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Duplicate Scripts Analysis Report</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; margin: 2rem; color: #111827; background: #f9fafb; }}
    h1 {{ margin-bottom: 0.25rem; }}
    p.sub {{ color: #4b5563; margin-top: 0; }}
    table {{ border-collapse: collapse; width: 100%; background: #ffffff; box-shadow: 0 1px 3px rgba(0,0,0,0.08); border-radius: 8px; overflow: hidden; }}
    th, td {{ padding: 0.75rem 1rem; border-bottom: 1px solid #e5e7eb; text-align: left; font-size: 0.92rem; }}
    th {{ background: #111827; color: #f9fafb; font-weight: 600; }}
    tr:last-child td {{ border-bottom: none; }}
    .err {{ color: #b91c1c; }}
  </style>
</head>
<body>
  <h1>Duplicate Scripts Analysis Report</h1>
  <p class="sub">Generated by scratch-dups v{html.escape(__version__)}</p>
  <table>
    <thead>
      <tr>
        <th>File</th>
        <th>Blocks</th>
        <th>Scripts</th>
        <th>Sprites</th>
        <th>Ignored</th>
        <th>Intra-Sprite Dups</th>
        <th>Project-Wide Dups</th>
        <th>Custom Blocks</th>
        <th>Custom Calls</th>
      </tr>
    </thead>
    <tbody>
      {table_rows}
    </tbody>
  </table>
</body>
</html>
"""


def build_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="scratch-dups",
        description="Analyze code duplication and abstraction in Scratch 3.0 projects.",
    )
    parser.add_argument(
        "file",
        type=Path,
        help="Path to a Scratch .sb3, project .json, or batch .zip file.",
    )
    parser.add_argument(
        "-i",
        "--ignore",
        action="store_true",
        help="Ignore block opcodes listed in IgnoreBlocks.txt (including control marks).",
    )
    parser.add_argument(
        "--ignore-file",
        type=Path,
        default=None,
        help="Optional custom ignore-list file path.",
    )
    parser.add_argument(
        "--min-blocks",
        type=int,
        default=analyzer.N_BLOCKS,
        help=f"Minimum matching block sequence length (default: {analyzer.N_BLOCKS}).",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json", "csv", "html"),
        default="text",
        help="Output report format (default: text).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Write the formatted report to a file instead of stdout.",
    )
    parser.add_argument(
        "--no-cluster",
        action="store_true",
        help="Skip Affinity Propagation clustering.",
    )
    parser.add_argument(
        "--log-file",
        type=Path,
        default=None,
        help="Optional path to write debug logs.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main_cli(argv: Optional[List[str]] = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.log_file is not None:
        logging.basicConfig(
            filename=str(args.log_file),
            level=logging.DEBUG,
            format="%(asctime)s - %(levelname)s: %(message)s",
        )

    if args.min_blocks < 1:
        parser.error("--min-blocks must be at least 1.")

    try:
        reports = analyze_path(
            filename=args.file,
            ignoring=args.ignore,
            min_blocks=args.min_blocks,
            run_clustering=not args.no_cluster,
            ignore_file=args.ignore_file,
        )
    except FileNotFoundError as exc:
        logging.critical("File not found: %s", exc)
        sys.stderr.write(f"Error: {exc}\n")
        return 1
    except (ValueError, zipfile.BadZipFile, json.JSONDecodeError) as exc:
        logging.critical("Invalid input file: %s", exc)
        sys.stderr.write(f"Error: {exc}\n")
        return 1
    except KeyboardInterrupt:
        sys.stderr.write("\nExecution interrupted by user. Goodbye.\n")
        return 130
    except Exception:
        logging.critical(traceback.format_exc())
        sys.stderr.write("Unexpected error occurred.\n")
        return 1

    if args.format == "json":
        payload = json.dumps(reports if len(reports) > 1 else reports[0], indent=2, ensure_ascii=False)
    elif args.format == "csv":
        payload = format_csv(reports)
    elif args.format == "html":
        payload = format_html(reports)
    else:
        payload = format_text(reports)

    if args.output is not None:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload)
    return 0


def start(filename: str, ignoring: bool) -> List[Dict[str, Any]]:
    """Backward-compatible helper retained for legacy callers."""
    reports = analyze_path(filename=filename, ignoring=ignoring)
    print(format_text(reports))
    return reports


if __name__ == "__main__":
    raise SystemExit(main_cli())
