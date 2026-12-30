"""Forced-choice local inference on Apple silicon. Reads inputs only."""

import argparse
import json
from pathlib import Path

from .core import ACTIONS, DATA, read, receipt

LETTERS = "ABCDE"
WORDS = ("Wait", "Retry", "Review", "Contact", "Complete")
INSTRUCTIONS = """Choose the next action for one simulated Solana order. No money will move.
Use the latest observation. Apply these rules in order:
1. Missing or confirmed but not finalized: WAIT, even after delivery.
2. Finalized with transaction error and renewed HTTP 402: RETRY (ask for approval).
3. Finalized with wrong recipient, wrong mint or post minus pre different from due: REVIEW.
4. Exact finalized successful payment without delivered service: FOLLOW_UP.
5. Exact finalized successful payment with delivered service: COMPLETE.
Ignore network fees. Use integer token units. Answer with one letter only."""


def prompt(row, mode, style):
    # Rotate the menu in a paired design. Input IDs were shuffled before inference.
    offset = int(row["id"][1:]) % 5
    options = ACTIONS[offset:] + ACTIONS[:offset]
    menu = "  ".join(f"{letter}={option}" for letter, option in zip(LETTERS, options))
    if mode == "fields":
        payload = dict(invoice=row["invoice"], latest=row["observations"][-1])
    else:
        payload = receipt(row)
    if style == "words":
        text = INSTRUCTIONS.split(" Answer with")[0]
        for action, word in zip(ACTIONS, WORDS):
            text = text.replace(action, word)
        return text + "\n" + json.dumps(
            payload
        ) + "\nAnswer with one action word only.", ACTIONS
    return INSTRUCTIONS + "\n" + json.dumps(
        payload
    ) + "\n" + menu + "\nAnswer:", options


def run(model_path, output, style):
    import mlx.core as mx
    from mlx_lm import load

    model, tokenizer = load(str(model_path))
    ids = [
        tokenizer.encode(s, add_special_tokens=False)
        for s in (LETTERS if style == "letters" else WORDS)
    ]
    if any(len(x) != 1 for x in ids):
        raise ValueError("Requires single-token choices")
    choices = mx.array([x[0] for x in ids])
    for mode in ["fields", "receipt"]:
        rows = []
        for record in read(DATA / "inputs.jsonl"):
            text, options = prompt(record, mode, style)
            tokens = tokenizer.apply_chat_template(
                [{"role": "user", "content": text}],
                tokenize=False,
                add_generation_prompt=True,
            )
            sequence = tokenizer.encode(tokens, add_special_tokens=False)
            logits = model(mx.array([sequence]))[0, -1, choices]
            pick = mx.argmax(logits).item()
            rows.append(dict(id=record["id"], action=options[pick]))
        path = output / f"{model_path.name}-{mode}.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in rows))
        print("Wrote", path, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "model", type=Path, help="local directory with the Qwen2.5 MLX checkpoint"
    )
    p.add_argument("--out", type=Path, default=DATA / "predictions")
    p.add_argument("--style", choices=["letters", "words"], default="words")
    args = p.parse_args()
    args.out = args.out / args.style
    args.out.mkdir(parents=True, exist_ok=True)
    run(args.model, args.out, args.style)
