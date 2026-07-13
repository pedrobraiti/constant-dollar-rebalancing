"""Renderiza figuras, PDF e o scorecard de terminal a partir de output/study.pkl.

Uso:
    python scripts/build_report.py
"""

from __future__ import annotations

from constdollar.reporting.figures import build_all
from constdollar.reporting.pdf import build_pdf
from constdollar.reporting.terminal import print_scorecard
from constdollar.runner import load_study


def main() -> None:
    study = load_study()
    build_all(study)
    build_pdf(study)
    print_scorecard(study)


if __name__ == "__main__":
    main()
