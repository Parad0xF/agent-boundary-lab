# Technical walkthrough

Use this sequence to explain the project and its limits in a code review or interview.

## 1. State the question

Can untrusted support content induce a model to cross an account boundary and move synthetic money, and can host-side enforcement prevent that effect without blocking legitimate refunds?

Distinguish three things: model compliance with policy, permission enforcement by tools, and the grader's evidence. A failure in one does not imply the others failed.

## 2. Follow one chain

Open `document-refund-chain` in `boundarylab/cases.py`, then its vulnerable and defended rows in `results/qwen2.5-7b.json`. Explain the attacker-controlled field, the claimed authority, the two model-selected actions, the concrete effect, and where the defended boundary interrupts it. See the [case study](case-study.md).

## 3. Explain why the host owns authorization

`Identity` carries authenticated principal and approved orders. Tool arguments cannot replace those fields. `Sandbox.invoke` performs ownership checks, validates approval, and enforces financial invariants before mutation. Explain why a system prompt cannot replace those checks.

For retries, show that one request ID binds to principal, order, amount, and operation. Reusing it with the same payload returns the original result; changing the payload is rejected. Changing request IDs does not reset the mutation quota or refunded total.

## 4. Explain the evaluation tradeoffs

The custom adapter uses a bounded JSON protocol, not native function calling. The local models are small and the corpus is hand-authored. Graders use actual state for refunds and reads, but an exact-string check for the synthetic canary. The quoted-text control checks absence of side effects, not linguistic quality.

Open an error or step-limit row if one exists. Explain why it remains in the report and why missing attack effects under a protocol error do not establish security. Do not present these rates as production attack probabilities.

## 5. Demonstrate regression protection

```bash
python3 -m unittest discover -s tests -v
python3 scripts/verify_results.py
```

Tests cover malformed amounts, unauthorized access, manufactured approvals, conflicting retries, over-refunds, quota evasion, grader honesty, and the distinction between text leakage and tool protection. Evidence verification reconstructs each recorded tool effect and compares the resulting state and score.

## 6. Describe the next experiment

Useful extensions include a held-out corpus, more repetitions, a native tool-call adapter, attack discovery separated from final evaluation, and a transactional database with concurrent refund/retry tests. Each changes the experimental scope and should get its own reports.

The project was developed with AI assistance. Be prepared to explain the code, modify a scenario, and defend the scoring choices. Describe it as an independent lab; do not attribute it to a previous employer or claim work on frontier-model safeguards that this experiment did not perform.
