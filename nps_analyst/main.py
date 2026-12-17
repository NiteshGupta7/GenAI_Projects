from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from nps_analyst.core import build_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run NPS analyst locally.")
    parser.add_argument("--survey", type=str, required=True, help="Path to the survey CSV file")
    parser.add_argument("--product", type=str, default=None, help="Optional product filter")
    parser.add_argument("--channel", type=str, default=None, help="Optional channel filter")
    args = parser.parse_args()

    csv_path = Path(args.survey)
    df = pd.read_csv(csv_path)
    report = build_report(df.to_dict(orient="records"), product=args.product, channel=args.channel)
    print(report)


if __name__ == "__main__":
    main()
