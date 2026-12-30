#!/bin/sh
# Run from the repository root. Supply your adapter's JSONL file as argument 1.
set -eu
python3 -m unittest discover -s tests
if [ "$#" -gt 0 ]; then
  python3 -m sasb --score "$1"
else
  python3 -m sasb --baseline status
fi
