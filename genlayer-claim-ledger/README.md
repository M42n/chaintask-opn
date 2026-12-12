# ClaimLedger — GenLayer Intelligent Contract

A public claim-verification registry on GenLayer. Anyone submits a specific
statement, attaches up to five evidence URLs, and AI validators read those
pages and reach consensus on a verdict: **TRUE**, **FALSE**, or **UNPROVEN**,
with a confidence score and short reasoning stored on-chain.

## Why this needs GenLayer

The verdict is a judgment over unstructured web evidence. No deterministic
contract can read a web page and decide whether it supports a statement.
GenLayer validators each fetch the evidence and judge independently; the
Equivalence Principle (`prompt_comparative`) defines agreement as *same
verdict, confidence within 25 points*, so wording differences do not break
consensus.

## Lifecycle (not a one-shot prompt)

```
OPEN --add_evidence--> OPEN            (up to 5 https sources)
OPEN --resolve--> RESOLVED             (validators judge the evidence)
RESOLVED --challenge--> CHALLENGED     (counter-evidence replaces sources)
CHALLENGED --resolve--> RESOLVED       (re-judged, old verdict kept in history)
RESOLVED --finalize--> FINAL           (reputation counters updated)
```

- Max 2 challenges per claim, so disputes terminate.
- Every verdict is kept in `history`; nothing is silently overwritten.
- Per-submitter reputation: submitted / true / false / unproven counters,
  updated only at finalization.

## Methods

| Method | Type | Purpose |
|---|---|---|
| `submit_claim(statement, category)` | write | create a claim, returns its id |
| `add_evidence(claim_id, url, note)` | write | attach an https evidence source |
| `resolve(claim_id)` | write | validators fetch evidence and judge |
| `challenge(claim_id, counter_url, note)` | write | dispute a resolved verdict |
| `finalize(claim_id)` | write | lock the verdict, update reputation |
| `get_claim(claim_id)` | view | full JSON record incl. history |
| `get_reputation(address)` | view | submitter counters |
| `total_claims()` | view | registry size |

Constructor takes `challenge_window_seconds` (e.g. `86400` for one day) so
the dispute window is explicit at deploy time.

## Try it (Studionet, free test GEN)

1. Open https://studio.genlayer.com/contracts
2. New contract, paste `contracts/claim_ledger.py`
3. Deploy with constructor arg `86400`
4. `submit_claim("GenLayer Season 2 GLP started on 26 October 2026", "genlayer")`
5. `add_evidence("1", "https://portal.genlayer.foundation/", "official portal")`
6. `resolve("1")`, then read `get_claim("1")`
7. Optional: `challenge(...)` with a counter source, `resolve` again,
   then `finalize("1")` and check `get_reputation(your address)`

## Use cases

- Community quest / airdrop claim checking ("did this campaign really pay?")
- Public fact-check ledger for crypto announcements
- Dispute record for agent-to-agent work claims before payment release

Built by M42n for the GenLayer Builder track.
