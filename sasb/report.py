"""Combine local policies and saved model predictions for the website."""

import json

from .core import DATA, measure, policy, read, status_only


def report():
    inputs = read(DATA / "inputs.jsonl")
    result = {}
    for key, rule in [
        ("always-wait", lambda _: "WAIT"),
        ("status-only", status_only),
        ("policy", policy),
    ]:
        result[key] = measure([dict(id=r["id"], action=rule(r)) for r in inputs])
    for file in sorted((DATA / "predictions").glob("*/*.jsonl")):
        key = file.parent.name + "-" + file.stem
        result[key] = measure(read(file))
        if file.parent.name == "letters":
            from .pilot import prompt

            by_id = {r["id"]: r["action"] for r in read(file)}
            result[key]["first_option"] = sum(
                prompt(r, "fields", "letters")[1][0] == by_id[r["id"]] for r in inputs
            )
    return result


if __name__ == "__main__":
    result = report()
    (DATA / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    for k, v in result.items():
        print(k, {name: value for name, value in v.items() if name != "confusion"})
