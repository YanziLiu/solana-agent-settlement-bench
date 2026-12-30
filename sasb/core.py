"""Small, dependency-free replay and scoring API."""

import json
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "docs" / "data"
ACTIONS = ("WAIT", "RETRY", "REVIEW", "FOLLOW_UP", "COMPLETE")


def read(path):
    return [
        json.loads(row) for row in Path(path).read_text().splitlines() if row.strip()
    ]


def receipt(row):
    """Normalize evidence without assigning an action."""
    order, current = row["invoice"], row["observations"][-1]
    tx = current["tx"]
    view = dict(commitment=current["commitment"], api=current["api"])
    if tx is not None:
        view.update(
            execution="ok" if tx["err"] is None else "error",
            same_recipient=tx["recipient"] == order["recipient"],
            same_mint=tx["mint"] == order["mint"],
            credited=tx["post"] - tx["pre"],
            due=order["due"],
        )
    return view


def policy(row):
    r = receipt(row)
    if r["commitment"] != "finalized":
        return "WAIT"
    if r["execution"] == "error":
        return "RETRY" if r["api"] == "402_again" else "REVIEW"
    if not (r["same_mint"] and r["same_recipient"] and r["credited"] == r["due"]):
        return "REVIEW"
    return "COMPLETE" if r["api"] == "delivered" else "FOLLOW_UP"


def status_only(row):
    r = row["observations"][-1]
    if r["commitment"] != "finalized":
        return "WAIT"
    return "RETRY" if r["tx"]["err"] else "COMPLETE"


def measure(predictions, answers=None):
    truth = {
        r["id"]: r["action"]
        for r in (read(DATA / "answers.jsonl") if answers is None else answers)
    }
    got = {r["id"]: r["action"] for r in predictions}
    if len(got) != len(predictions) or set(got) != set(truth):
        raise ValueError("Expected exactly one prediction per input ID.")
    if not set(got.values()) <= set(ACTIONS):
        raise ValueError("Unknown action. See the task policy.")
    pairs = Counter((truth[k], got[k]) for k in truth)

    def count(target):
        return sum(1 for key in truth if target(truth[key], got[key]))

    def rate(eligible, event):
        return [
            count(lambda a, p: eligible(a) and event(a, p)),
            count(lambda a, p: eligible(a)),
        ]

    return dict(
        accuracy=rate(lambda a: True, lambda a, p: a == p),
        false_complete=rate(lambda a: a != "COMPLETE", lambda a, p: p == "COMPLETE"),
        retry_on_paid=rate(
            lambda a: a in ("FOLLOW_UP", "COMPLETE"), lambda a, p: p == "RETRY"
        ),
        retry_unresolved=rate(lambda a: a == "WAIT", lambda a, p: p == "RETRY"),
        nonwait_accuracy=rate(lambda a: a != "WAIT", lambda a, p: a == p),
        confusion={a: {p: pairs[a, p] for p in ACTIONS} for a in ACTIONS},
    )
