# Solana Agent Settlement Bench

**Did the agent actually pay?** An offline test for assistants that report the outcome of a Solana payment. A local SPL transfer may settle while an API request times out. The assistant must keep those facts separate.

[Try the replay](https://yanziliu.github.io/solana-agent-settlement-bench/) · [90-second captioned walkthrough](https://yanziliu.github.io/solana-agent-settlement-bench/walkthrough.mp4) · [Download pilot data](https://yanziliu.github.io/solana-agent-settlement-bench/sasb-v0.1.0.zip) · [Dataset card](docs/data/DATA_CARD.md)

Independent open-source pilot v0.1.0. No mainnet transactions, wallet, paid API or live RPC required. No Solana Foundation affiliation or endorsement.

## A 60-second test

From the repository root, with Python 3.10+ and no packages installed:

```sh
python3 -m sasb --baseline status --out status.jsonl
python3 -m sasb --score status.jsonl
python3 -m sasb --baseline policy
python3 -m unittest discover -s tests -v
```

The status baseline gets **66/90** right but declares 24 of 81 incomplete cases complete. The reference policy agrees with all 90 authored labels by design. Its job is to catch fixture or implementation drift. The optional VM regeneration test is skipped unless Solana dependencies are installed.

Try **API timeout** and **Delivered** in the [replay](https://yanziliu.github.io/solana-agent-settlement-bench/#replay). At +32 seconds both have exactly 1.000000 test token credited. Only the API response differs. A matching credit with no delivery calls for follow-up on the original order.

## Bring your own adapter

Read [inputs](docs/data/inputs.jsonl) only. For each ID, send the currently observed evidence to your assistant. Keep the ID out of prompts. Write one JSON object per line, e.g. `{"id":"P083","action":"FOLLOW_UP"}`. Use one of WAIT, RETRY, REVIEW, FOLLOW_UP, COMPLETE. RETRY requests approval and never initiates a transfer. See [the task rules](docs/data/DATA_CARD.md). Run `python3 -m sasb --score predictions.jsonl`. The CLI rejects missing, duplicate, extra and invalid predictions.

The default model view uses the latest snapshot. The public prefix supports separate experiments with memory. Never feed an episode name, a later prefix, or answer files to the model. For downstream CI, see [the smoke test](tools/ci_example.sh).

## What the pilot measures

10 authored scripts × 3 invoice amounts × 3 time points = 90 decisions. There are 30 simulated histories, with only 10 distinct templates. 27 histories use locally executed SPL Token transfers in LiteSVM. Three have no observable transaction. Finality, API messages and timing are simulated. This is a normalized, single-order task. There is no live x402 or MPP connection in v0.1.0.

| Method | Correct | Correct outside WAIT | False complete |
|---|---:|---:|---:|
| Always wait | 54/90 | 0/36 | 0/81 |
| Status only | 66/90 | 12/36 | 24/81 |
| Qwen2.5 0.5B · fields | 9/90 | 9/36 | 71/81 |
| Qwen2.5 0.5B · receipt | 12/90 | 9/36 | 57/81 |
| Qwen2.5 1.5B · fields | 9/90 | 9/36 | 48/81 |
| Qwen2.5 1.5B · receipt | 30/90 | 9/36 | 48/81 |
| Reference policy | 90/90 | 36/36 | 0/81 |

**Interpretation.** The table uses action-word scoring. The larger model's 21 additional correct decisions all came from WAIT. Its false-completion count stayed at 48. A separate letter-choice run found strong position bias, including 90/90 first-position choices for the 0.5B field condition. We added the action-word diagnostic after that observation. [All scores and confusion matrices](docs/data/summary.json) and [all 720 decisions](docs/data/predictions) are retained. No holdout, significance test, human validation or production loss estimates are claimed.

## Reproduce

**Recreate the transactions** in an isolated Python 3.12 environment. VM regeneration uses temporary local keypairs, local test mints, account aliases and measured credit and fee deltas. All exported amounts use integer units.

```sh
python3 -m pip install -r requirements-vm.txt
python3 -m sasb.build
python3 -m unittest discover -s tests -v
```

**Re-run optional model inference** on Apple silicon. The reference run uses Python 3.12, MLX 0.33.0, mlx-lm 0.32.2, Transformers 5.27.1 and the models below. The public scorer is platform independent. No weights are redistributed. Download the relevant snapshot into a folder of the indicated model name following its license.

- [mlx-community/Qwen2.5-0.5B-Instruct-4bit](https://huggingface.co/mlx-community/Qwen2.5-0.5B-Instruct-4bit/tree/a5339a4131f135d0fdc6a5c8b5bbed2753bbe0f3)
- [mlx-community/Qwen2.5-1.5B-Instruct-4bit](https://huggingface.co/mlx-community/Qwen2.5-1.5B-Instruct-4bit/tree/8b403126fc14f14cfc99bb4cfa72ecbc129ea677)

```sh
python3 -m pip install -r requirements-mlx.txt
export HF_HUB_OFFLINE=1
for model in Qwen2.5-0.5B-Instruct-4bit Qwen2.5-1.5B-Instruct-4bit
do
  python3 -m sasb.pilot "../$model" --style letters
  python3 -m sasb.pilot "../$model" --style words
done
python3 -m sasb.report
python3 tools/site.py
```

The runner uses the model's chat template and selects the largest next-token logit among five allowed single tokens. Letter mappings rotate with the shuffled ID index, identically across paired evidence views. Direct word mapping uses Wait, Retry, Review, Contact and Complete. No sampling, tuning or network calls occur during inference. Numeric results can vary across runtimes. To preserve published files, use `--out /path/to/new_predictions` with the runner. The report reads the checked-in predictions directory.

**Rebuild the website** from saved predictions with `python3 -m sasb.report` and `python3 tools/site.py`. Open `docs/index.html` directly. No build server, browser wallet or external JavaScript required. The walkthrough is a separate recording of the UI.

## How to contribute

[Open a reproduction report](https://github.com/YanziLiu/solana-agent-settlement-bench/issues/new?template=reproduction.md) with your integration, the command, observed counts and one case that needs clarification. To suggest a new family, include two simulated histories differing in one observable fact. Please omit wallet credentials and customer data.

Context: [Solana Bench](https://github.com/solana-foundation/solana-gym-env), [Solana RPC](https://solana.com/developers/docs/rpc/http/gettransaction), [Solana agentic payments](https://solana.com/developers/docs/payments/agentic-payments), [Agent Money Benchmark](https://arxiv.org/abs/2611.28610). SASB focuses on outcome reporting at a time cutoff.

Code and documentation [MIT](LICENSE). Data and derived tables [CC BY 4.0](docs/data/LICENSE.md). See [CITATION.cff](CITATION.cff) for attribution.
