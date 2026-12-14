# agent-contract-fix

A support agent re-calls the same tool eight times and times out. The user sees a spinner. The log shows the same order id queried eight times with identical arguments.

The cause is not a weak prompt.

## The failure

`query_order` returns the order body — id, amount, state — and nothing else. There is no field that says *this is finished*. On every turn the model receives a result it cannot branch on, so its only move is to call again. Telling it "do not repeat calls" cannot help, because the loop has no predicate to evaluate.

## The fix — three changes, none of them to the prompt

1. **The response body gains two required fields**: `status` (a business-state enum) and `terminal` (boolean). See `schema_after.json` against `schema_before.json`.
2. **A missing field terminates the loop as `contract_violation`**, instead of retrying. A tool that breaks its contract is a bug to surface, not a transient error to absorb.
3. **Tool timeouts are counted separately**, with their own retry ceiling (`MAX_TOOL_RETRIES = 2`), instead of being hidden behind a round limit. `max_turns_exceeded` stops being the catch-all.

Arguments are untouched, so existing callers that ignore the two new fields stay compatible.

## Run it

```bash
python3 test_regression.py
```

Eight cases, four scenarios, each run against **both** builds — the fixed one and the defective one. The defective build's behaviour is part of the evidence: it shows the root cause sits in the contract, not in the model.

| Scenario | Fixed build | Defective build |
| --- | --- | --- |
| Normal refund | completes within 2 turns, `status=refunded` | burns all 8 turns, reported as a timeout |
| Tool timeout | gives up after 2 retries, `reason=tool_timeout` | burns all 8 turns, no distinction |
| Missing field in response | `contract_violation` on turn 1 | retries until the round limit |
| Invalid argument | terminates on turn 1, `invalid_argument` | raises, never converges |

Result: **8 passed**.

## Where this transfers

Any "the model keeps calling the same tool" failure follows the same order of inspection: first the return body — is there a terminal flag? then the loop — is there a violation branch? Prompt edits, temperature changes and model swaps do not fix this class of bug, because the information the loop needs was never in the payload.

The pattern generalises past this one tool: any function a model can call needs to return enough for the model to decide it is done. That is a schema decision, made by the engineer, not by the prompt.

## Files

| File | What |
| --- | --- |
| `loop_before.py` | the defective build |
| `loop_after.py` | the fix |
| `schema_before.json` / `schema_after.json` | the contract change |
| `test_regression.py` | eight cases across four scenarios, both builds |

Standard library only. No dependencies, no network, no service.
