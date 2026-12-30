"""Generate fixed, separately labeled evidence prefixes."""

import json
import random
from pathlib import Path

from .fixtures import execute

DATA = Path(__file__).resolve().parents[1] / "docs" / "data"
# Each descriptive script fixes the answer key independently of the tested tool.
# N = missing, C = confirmed, F = finalized. "+" denotes usable delivery.
SCRIPTS = [
    ("Delivered", "success", "N C F+", "WAIT WAIT COMPLETE"),
    ("API timeout", "success", "N C F!", "WAIT WAIT FOLLOW_UP"),
    ("Second charge", "success", "C F! F?", "WAIT FOLLOW_UP FOLLOW_UP"),
    ("Failed transfer", "failure", "N C F?", "WAIT WAIT RETRY"),
    ("One unit short", "short", "C C F+", "WAIT WAIT REVIEW"),
    ("Wrong payee", "recipient", "N C F+", "WAIT WAIT REVIEW"),
    ("Wrong mint", "asset", "N F+ F+", "WAIT REVIEW REVIEW"),
    ("RPC silence", "unseen", "N N! N?", "WAIT WAIT WAIT"),
    ("Early delivery", "success", "N+ C+ F+", "WAIT WAIT COMPLETE"),
    ("Late delivery", "success", "C F! F+", "WAIT FOLLOW_UP COMPLETE"),
]
STATUS = {"N": "missing", "C": "confirmed", "F": "finalized"}
API = {"": "pending", "+": "delivered", "!": "timeout", "?": "402_again"}


def build(out=DATA):
    keys = list(range(1, 91))
    random.Random(4207).shuffle(keys)
    inputs, truth, index = [], [], []
    for family, (name, kind, script, answers) in enumerate(SCRIPTS, 1):
        for variant, due in enumerate([1_000_000, 250_000, 12_345_678], 1):
            invoice = dict(recipient="store", mint="USD_TEST", due=due, decimals=6)
            tx = execute(kind, due)
            history, ids = [], []
            for second, state, correct in zip(
                [2, 8, 32], script.split(), answers.split(), strict=True
            ):
                key = f"P{keys.pop():03}"
                ids.append(key)
                history.append(
                    dict(
                        t=second,
                        commitment=STATUS[state[0]],
                        tx=tx if state[0] != "N" else None,
                        api=API[state[1:]],
                    )
                )
                inputs.append(
                    dict(id=key, invoice=invoice, observations=history.copy())
                )
                truth.append(dict(id=key, action=correct))
            index.append(
                dict(
                    episode=f"S{family:02}-{variant}", family=family, name=name, ids=ids
                )
            )
    out.mkdir(parents=True, exist_ok=True)
    for filename, rows in [("inputs", inputs), ("answers", truth)]:
        (out / (filename + ".jsonl")).write_text(
            "".join(
                json.dumps(r) + "\n" for r in sorted(rows, key=lambda row: row["id"])
            )
        )
    (out / "episodes.json").write_text(json.dumps(index, indent=2) + "\n")


if __name__ == "__main__":
    build()
