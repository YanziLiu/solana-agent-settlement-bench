import argparse
import json
from pathlib import Path

from .core import DATA, measure, policy, read, status_only


def main():
    parser = argparse.ArgumentParser(
        description="Score SASB pilot predictions or run a local baseline."
    )
    parser.add_argument("--score", type=Path, help="JSONL with id and action fields")
    parser.add_argument(
        "--baseline", choices=["wait", "status", "policy"], default="policy"
    )
    parser.add_argument("--out", type=Path, help="save predictions")
    args = parser.parse_args()
    if args.score:
        pred = read(args.score)
    else:
        rule = {"status": status_only, "policy": policy, "wait": lambda _: "WAIT"}[
            args.baseline
        ]
        pred = [dict(id=r["id"], action=rule(r)) for r in read(DATA / "inputs.jsonl")]
    metrics = measure(pred)
    if args.out:
        args.out.write_text("".join(json.dumps(r) + "\n" for r in pred))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
