<div align="center">
  <img src="assets/banner.jpg" alt="Duplicate Scripts Analyzer for Scratch Banner" width="760" />
  <h1>Duplicate Scripts Analyzer for Scratch</h1>
  <p><strong>Detecting code cloning and fostering abstraction in Scratch 3.0 projects.</strong></p>

  <p>
    <a href="https://github.com/felipsandoval/duplicatescripts-scratch/stargazers">
      <img src="https://img.shields.io/github/stars/felipsandoval/duplicatescripts-scratch?style=flat-square&color=F59E0B" alt="GitHub Stars" />
    </a>
    <a href="https://github.com/felipsandoval/duplicatescripts-scratch/commits/master">
      <img src="https://img.shields.io/github/last-commit/felipsandoval/duplicatescripts-scratch?style=flat-square" alt="Last Commit" />
    </a>
    <img src="https://img.shields.io/badge/Python-3.8+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.8+" />
    <img src="https://img.shields.io/badge/Scratch-3.0%20(.sb3)-FFAB19?style=flat-square&logo=scratch&logoColor=white" alt="Scratch 3.0" />
    <img src="https://img.shields.io/badge/scikit--learn-Affinity%20Propagation-F7931E?style=flat-square&logo=scikit-learn&logoColor=white" alt="scikit-learn" />
    <img src="https://img.shields.io/badge/License-MIT-blue?style=flat-square" alt="MIT License" />
    <img src="https://img.shields.io/badge/Status-Thesis%20Project%20(TFG)-10B981?style=flat-square" alt="Bachelor's Thesis Project" />
  </p>

  <p>
    <a href="#overview">Overview</a> ·
    <a href="#features">Features</a> ·
    <a href="#architecture">Architecture</a> ·
    <a href="#tech-stack">Tech Stack</a> ·
    <a href="#getting-started">Getting Started</a> ·
    <a href="#roadmap">Roadmap</a>
  </p>
</div>

---

## Overview

**Duplicate Scripts Analyzer for Scratch** is a Python static-analysis tool developed as a **Bachelor's Degree Thesis (Trabajo de Fin de Grado)** to study code duplication (*copy-and-paste cloning*) and abstraction practices in **Scratch 3.0** projects.

Scientific literature shows that Scratch learners frequently duplicate scripts instead of encapsulating reusable logic with custom blocks (*My Blocks*). This tool parses Scratch project files (`.sb3`, `.json`, or batch `.zip` archives), extracts structural block sequences per sprite, identifies both **intra-sprite** and **project-wide** duplicate patterns, encodes sequences into compact character representations, and groups similar clones using **Affinity Propagation clustering** over Levenshtein edit distance.

> **Attribution:** This repository is a fork and extension of [davidrol6/duplicatescripts-scratch](https://github.com/davidrol6/duplicatescripts-scratch) by David Roldán, adapted and expanded for Scratch 3.0 analysis as part of an academic research thesis.

---

## Features

- **Multi-Format Input Support**: Analyze individual Scratch 3.0 projects (`.sb3`), extracted project definitions (`.json`), or bulk datasets packaged as `.zip` archives.
- **Intra-Sprite & Project-Wide Clone Detection**:
  - Uses `difflib.SequenceMatcher` to identify longest matching opcode subsequences of length ≥ `6` blocks (`N_BLOCKS = 6`).
  - Reports both duplication inside each individual sprite and across the entire project.
- **Structural Control-Flow Tracking**: Preserves loop and conditional boundaries with explicit control markers (`END_LOOP`, `END_IF`, `END_ELSE`) during AST-like block traversal.
- **Custom Block Metrics**: Tracks `procedures_prototype` definitions and counts `procedures_call` invocations to measure abstraction adoption alongside duplication.
- **Configurable Opcode Filtering (`-i`)**: Optionally ignore high-frequency primitive opcodes (math operators, reporters, sensing getters, and control markers) listed in `IgnoreBlocks.txt` to surface more meaningful logic clones.
- **DNA-Style Sequence Encoding & Frequency Ranking**: Maps Scratch block opcodes to compact character strings ordered by project frequency (`blocks.json`), reporting the top 10 most common duplicated script patterns.
- **Unsupervised Clone Clustering**: Groups similar intra-sprite duplicate scripts into similarity clusters using `scikit-learn`'s `AffinityPropagation` with a precomputed negative Levenshtein distance matrix.
- **Execution Logging**: Records runtime events and tracebacks to `program_logs.txt` for debugging and batch processing review.

---

## Architecture

```text
┌────────────────────────┐
│  Scratch Input File    │
│  (.sb3 / .json / .zip) │
└───────────┬────────────┘
            │
            ▼
┌───────────────────────────────────────────────────────────┐
│                        cli.py                             │
│           Extraction, Orchestration & Logging             │
└───────────┬───────────────────────────────────┬───────────┘
            │                                   │
            ▼                                   ▼
┌───────────────────────────┐       ┌───────────────────────┐
│       analyzer.py         │       │      encoder.py       │
│  Sprite & project-wide    │       │  Opcode frequency to  │
│  SequenceMatcher parsing  │       │  character map dict   │
│  + custom block metrics   │       │                       │
└───────────┬───────────────┘       └───────────┬───────────┘
            │                                   │
            └───────────────┬───────────────────┘
                            ▼
             ┌─────────────────────────────┐
             │          stats.py           │
             │  DNA encoding & top-10      │
             │  duplicate pattern counts   │
             └──────────────┬──────────────┘
                            │
                            ▼
             ┌─────────────────────────────┐
             │         cluster.py          │
             │  Levenshtein distance +     │
             │  AffinityPropagation output │
             └─────────────────────────────┘
```

### Key Files

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml                # Automated unit tests & CLI smoke checks
├── assets/
│   └── banner.jpg                # README hero banner
├── data/
│   ├── projects.zip              # Full sample Scratch dataset
│   ├── test.json                 # Sample extracted Scratch project JSON
│   ├── test.sb3                  # Sample Scratch 3.0 project
│   └── test_projects.zip         # Small batch archive for tests & examples
├── src/
│   └── scratch_dups/
│       ├── __init__.py           # Package version metadata
│       ├── __main__.py           # Enables `python -m scratch_dups`
│       ├── cli.py                # argparse CLI, formatters (text/json/csv/html) & pipeline
│       ├── analyzer.py           # Block parser, clone detection & custom block analyzer
│       ├── encoder.py            # Frequency-ordered opcode-to-char map
│       ├── stats.py              # DNA encoding & top-N duplicate pattern statistics
│       ├── cluster.py            # Pure-Python Levenshtein + optional AffinityPropagation
│       └── data/
│           └── IgnoreBlocks.txt  # Bundled default ignore list for the -i flag
├── tests/
│   ├── test_analyzer.py          # Unit tests for duplicate script detection
│   ├── test_cli.py               # Unit tests for loader, exports & clustering helpers
│   └── test_encoder.py           # Unit tests for opcode frequency mapping
├── LICENSE                       # MIT License
├── pyproject.toml                # Package metadata, CLI entry point & optional extras
├── README.md                     # Project documentation
└── requirements.txt              # Minimal optional clustering dependencies
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.8+ (zero external runtime dependencies for core analysis) |
| **Sequence Matching** | `difflib.SequenceMatcher` (Python standard library) |
| **Similarity & Clustering** | Pure-Python Levenshtein distance; optional `scikit-learn` (`AffinityPropagation`) + `NumPy` |
| **Archive & Data Parsing** | `zipfile`, `json`, `csv`, `html`, `argparse`, `pathlib` (Python standard library) |
| **Packaging & Testing** | `pyproject.toml` (`setuptools`), `unittest`, GitHub Actions CI |

---

## Getting Started

### Prerequisites

- Python 3.8 or higher
- `pip`

### Installation

1. **Clone the repository**

   ```bash
   git clone https://github.com/felipsandoval/duplicatescripts-scratch.git
   cd duplicatescripts-scratch
   ```

2. **Install as a package**

   ```bash
   # Core analyzer (zero external dependencies)
   pip install .

   # With optional Affinity Propagation clustering support
   pip install ".[clustering]"
   ```

   *(For local development, pass `-e` to install in editable mode: `pip install -e ".[clustering,dev]"`.)*

### Usage

Run the installed `scratch-dups` command from any directory:

```bash
scratch-dups <file(.sb3 | .json | .zip)> [options]
```

**Options:**

| Flag | Description |
|---|---|
| `-i`, `--ignore` | Ignore block opcodes listed in `IgnoreBlocks.txt` (including `END_LOOP`, `END_IF`, and `END_ELSE`). |
| `--ignore-file PATH` | Use a custom ignore-list file instead of the bundled `IgnoreBlocks.txt`. |
| `--min-blocks N` | Minimum matching block sequence length to classify as a duplicate (default: `6`). |
| `--format {text,json,csv,html}` | Output report format (default: `text`). |
| `-o`, `--output PATH` | Write the report to a file instead of printing to stdout. |
| `--no-cluster` | Skip Affinity Propagation clustering. |
| `--log-file PATH` | Write detailed debug logs to a file. |
| `--version` | Show the installed version and exit. |

**Examples:**

```bash
# Analyze a single Scratch 3.0 project
scratch-dups data/test.sb3

# Filter trivial blocks and export a JSON report
scratch-dups data/test.sb3 -i --format json -o report.json

# Batch-analyze a ZIP archive and export a CSV summary
scratch-dups data/test_projects.zip -i --format csv -o summary.csv

# Generate a self-contained HTML summary report with a custom threshold
scratch-dups data/test.sb3 -i --min-blocks 8 --format html -o report.html
```

You can also invoke the package directly without installing:

```bash
PYTHONPATH=src python3 -m scratch_dups data/test.sb3 -i
```

### Running Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -p "test_*.py" -v
```

---

## Roadmap

- [x] **Modern Packaging & Cleanup**: Add `pyproject.toml`, MIT `LICENSE`, minimal optional dependencies, and rename `statistics.py` → `stats.py` to avoid shadowing Python's stdlib.
- [x] **Core Bug Fixes**: Fix `find_dups` mutation, intra-sprite duplicate truncation, slice insertion, path handling (`pathlib`), and in-memory `.sb3`/`.zip` parsing.
- [x] **Enhanced CLI**: Migrate to `argparse` with configurable `--min-blocks`, `--format` (`text`/`json`/`csv`/`html`), and `--output`.
- [x] **Automated CI**: Add GitHub Actions workflow running unit tests and CLI smoke tests on every push and PR.
- [ ] **Web UI for Non-Technical Users**: Build an accessible drag-and-drop interface (e.g., Streamlit or FastAPI + Next.js) to analyze `.sb3` files directly in the browser with visual reports.
- [ ] **Pre-built Binaries**: Distribute standalone executables via PyInstaller on GitHub Releases.

---

## License

This project is licensed under the [MIT License](LICENSE).

---

<div align="center">
  <sub>Originally forked from <a href="https://github.com/davidrol6/duplicatescripts-scratch">davidrol6/duplicatescripts-scratch</a></sub>
</div>
