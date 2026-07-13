"""Roda o estudo completo e salva output/study.pkl + output/RESULTS.md.

Uso:
    python scripts/run_study.py
"""

from __future__ import annotations

from constdollar.reporting.tables import write_results_markdown
from constdollar.runner import run_study


def main() -> None:
    study = run_study()
    write_results_markdown(study)


if __name__ == "__main__":
    main()
