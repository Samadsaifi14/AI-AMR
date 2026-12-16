#!/usr/bin/env python3
"""Run the gated ANN challenger and XAI explanations for a completed AMR run."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from amr_discovery.ann_xai import run_ann_xai
from amr_discovery.data import IntegrityError


def main():
    parser = argparse.ArgumentParser(
        description="Run an experimental ANN challenger with SHAP/LIME explanations; does not replace the baseline."
    )
    parser.add_argument("--run", required=True, help="Completed baseline run directory")
    parser.add_argument("--out", required=True, help="New output directory; must not already exist")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-explanations", type=int, default=20)
    args = parser.parse_args()
    try:
        result = run_ann_xai(args.run, args.out, args.seed, args.max_explanations)
    except (IntegrityError, OSError, ValueError) as error:
        print(f"ANN/XAI blocked: {error}", file=sys.stderr)
        return 2
    print(json.dumps({
        "status": result["status"],
        "output": str(Path(args.out).resolve()),
        "ann_metrics": result["ann_test_metrics"],
        "baseline_metrics": result["baseline_test_metrics"],
        "explanations": result["xai"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
