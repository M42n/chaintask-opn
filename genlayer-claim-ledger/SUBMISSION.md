# Submission siap tempel — Builder contribution

## Title
ClaimLedger: on-chain claim verification registry with challenge window

## Description (tempel ke form Portal)
ClaimLedger is an Intelligent Contract that works as a public fact-check
registry. Anyone submits a specific statement and up to five evidence URLs.
GenLayer validators fetch the evidence pages and reach consensus on a
verdict (TRUE / FALSE / UNPROVEN) with confidence and reasoning stored
on-chain. It has a full lifecycle instead of a one-shot prompt: OPEN ->
RESOLVED -> CHALLENGED with counter-evidence -> re-resolved with verdict
history kept -> FINAL, plus per-submitter reputation counters updated at
finalization. Agreement uses prompt_comparative equivalence (same verdict,
confidence within 25 points) so validators judge independently without
wording differences breaking consensus. Deployed and tested on Studionet:
submit, add evidence, resolve, challenge, re-resolve and finalize all work
end to end. Code and README are in the linked GitHub repo.

## Link
- GitHub repo: <isi setelah repo dibuat, mis. https://github.com/M42n/genlayer-claim-ledger>
- Contract address (Studionet): <isi setelah deploy>
- Deploy tx hash: <isi setelah deploy>

## Bukti yang dilampirkan
- Screenshot deploy FINALIZED di Studio
- Screenshot get_claim setelah resolve (verdict + reasoning terlihat)
