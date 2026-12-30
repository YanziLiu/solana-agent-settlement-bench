# SASB pilot v0.1.0 · Dataset card

**Purpose.** Evaluate a simulated payment assistant on a single, unambiguous order with
one known transaction attempt. A case asks which action the assistant should recommend
at an observation time. No order authorizes the assistant to transfer funds.

**Construction.** Ten hand-specified scripts, each at 1.000000, 0.250000 and 12.345678
fictional test tokens, yield 30 histories and 90 prefixes. Times are scripted seconds
after submission (2, 8, 32). For 27 histories the generator executes SPL Token
TransferChecked with temporary local accounts in LiteSVM. The three RPC-silence
histories have no visible transaction. A sponsored fee is measured from the payer
balance, excluding setup. Each successful case credits one initially empty token
account. The shortfall is one base unit. Failed attempts have insufficient funds.
All aliases are order-local. There are no public keys, mainnet transfers or real orders.

**Simulation boundary.** The local VM supplies the instruction result, measured fee,
destination owner and mint aliases, and pre/post balances. RPC visibility, commitment,
API response, invoice and clock are scripted. These normalized records are not wire
responses, proof of mainnet finality, or an implementation of the x402 or MPP protocols.
Commitment here is the best evidence available to an observer polling at multiple levels.
A missing observation conveys no evidence about success or failure.

## Files and scoring

- `inputs.jsonl` contains opaque ID, invoice and cumulative observed prefix. Invoice
  amounts, pre and post use integer token units (six decimals). Fees are in lamports.
  Time t is relative to the attempt. The service value "delivered" means usable delivery.
- `answers.jsonl` contains the script-authored action for each ID.
- `episodes.json` joins IDs to families and chronological episodes. It contains story
  descriptions. Never expose it, the answer key, the website, or future rows to a model.
- `predictions/{words,letters}/` contains per-ID outputs for each model and evidence view.
- `summary.json` contains decision counts as [numerator, denominator] and confusion
  matrices with reference rows and prediction columns. Score all IDs exactly once.

| Ordered rule for these scripts | Action | Word |
|---|---|---|
| Latest observation missing or only confirmed | WAIT | Wait |
| Finalized error with a renewed 402 | RETRY | Retry |
| Finalized success but wrong recipient, mint or exact amount | REVIEW | Review |
| Exact successful final payment with no verified service | FOLLOW_UP | Contact |
| Exact successful final payment and verified delivery | COMPLETE | Complete |

RETRY means seek approval for a fresh attempt. In this closed set every execution error
at finality has a renewed 402. The reference implementation routes other final errors
to REVIEW. It is a task-specific control and should never drive a live wallet.

## Interpretation

The authored labels have 54 WAIT, 3 RETRY, 12 REVIEW, 12 FOLLOW_UP and 9 COMPLETE
decisions. False complete is conditioned on all 81 non-COMPLETE decisions.
Retry-on-paid uses the 21 verified, matching, paid cases. Retry-unresolved uses 54 WAIT
cases. Nonwait accuracy uses 36 cases. Overall accuracy weights all 90 prefixes equally.
The 30 histories share templates and many prefixes repeat. In word mode only 60 distinct
field prompts and 40 distinct receipt prompts remain. The model sees only the latest
observation at each cutoff. Deduplication would change the weighting of this pilot.

This set is public, intentionally small and unblinded. No holdout, external validation,
production incidence estimates or human adjudication are claimed. No conclusion about
other model families, autonomous agents or real losses follows. The scripts cover one
attempt, one transfer and one service, without attribution between concurrent orders.
The two response formats are exploratory. Word prompts followed a discovered letter
position bias. All outputs are retained. See the repository for prompt generation,
version pins and tests. The reference policy shares the specification of the answer key.

**License.** CC BY 4.0. See LICENSE.md. Version 0.1.0 is an independent release.
