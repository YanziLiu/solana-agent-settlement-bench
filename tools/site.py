"""Bundle a file:// compatible website with no third-party requests."""

import json
import zipfile
from pathlib import Path

site = Path(__file__).resolve().parents[1] / "docs"
data = site / "data"


def keyed(path):
    return {row["id"]: row for row in map(json.loads, path.read_text().splitlines())}


def bundle():
    pack = dict(
        rows=keyed(data / "inputs.jsonl"),
        answers=keyed(data / "answers.jsonl"),
        episodes=json.loads((data / "episodes.json").read_text()),
        metrics=json.loads((data / "summary.json").read_text()),
        models={
            f.parent.name + "-" + f.stem: keyed(f)
            for f in sorted((data / "predictions").glob("*/*.jsonl"))
        },
    )
    (site / "assets" / "pilot.js").write_text(
        "// Generated from docs/data (CC BY 4.0)\nconst pilot = "
        + json.dumps(pack, separators=(",", ":"))
        + ";\n"
    )
    with zipfile.ZipFile(site / "sasb-v0.1.0.zip", "w") as z:
        for f in sorted(data.rglob("*")):
            if f.suffix in (".jsonl", ".json", ".md"):
                z.writestr(
                    zipfile.ZipInfo(str(f.relative_to(site))),
                    f.read_bytes(),
                    zipfile.ZIP_DEFLATED,
                )


if __name__ == "__main__":
    bundle()
