"""Pipeline ponta a ponta: estudo -> figuras -> PDF -> scorecard.

Uso:
    python main.py
"""

from __future__ import annotations

from constdollar.reporting.figures import build_all
from constdollar.reporting.pdf import build_pdf
from constdollar.reporting.tables import write_results_markdown
from constdollar.reporting.terminal import print_scorecard
from constdollar.runner import run_study


def main() -> None:
    study = run_study()
    write_results_markdown(study)
    build_all(study)
    build_pdf(study)
    print_scorecard(study)


if __name__ == "__main__":
    main()
