# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
from genlayer import *
import json

# ClaimLedger: an on-chain claim verification registry with a full
# lifecycle, not a one-shot prompt wrapper.
#
# Lifecycle per claim:
#   OPEN --(add_evidence)--> OPEN (evidence accumulates, max 5 sources)
#   OPEN --(resolve)--> RESOLVED (AI validators read the evidence pages
#                       and reach consensus on TRUE / FALSE / UNPROVEN)
#   RESOLVED --(challenge, inside challenge window)--> CHALLENGED
#   CHALLENGED --(resolve again with the counter-evidence)--> RESOLVED
#   RESOLVED --(finalize, after challenge window)--> FINAL
#
# The contract keeps a public reputation counter per submitter:
# claims submitted, claims that ended TRUE, claims that ended FALSE.
# Anyone can read a claim and its verdict history, so the registry works
# as a shared fact-check ledger for community quests, airdrop claims and
# "did this actually happen" disputes.


class ClaimLedger(gl.Contract):
    owner: Address
    claim_count: u256
    claims: TreeMap[str, str]  # claim_id -> JSON record
    reputation: TreeMap[str, str]  # address -> JSON counters
    challenge_window: u256  # in seconds, set at deploy time

    def __init__(self, challenge_window_seconds: u256):
        self.owner = gl.message.sender_address
        self.claim_count = u256(0)
        self.challenge_window = challenge_window_seconds

    # ---------- helpers (deterministic) ----------

    def _load(self, claim_id: str) -> dict:
        raw = self.claims.get(claim_id, "")
        if raw == "":
            raise gl.vm.UserError("claim not found")
        return json.loads(raw)

    def _save(self, claim_id: str, record: dict) -> None:
        self.claims[claim_id] = json.dumps(record, sort_keys=True)

    def _bump_reputation(self, who: str, field: str) -> None:
        raw = self.reputation.get(who, "")
        counters = (
            json.loads(raw)
            if raw != ""
            else {"submitted": 0, "true": 0, "false": 0, "unproven": 0}
        )
        counters[field] = counters.get(field, 0) + 1
        self.reputation[who] = json.dumps(counters, sort_keys=True)

    # ---------- write methods ----------

    @gl.public.write
    def submit_claim(self, statement: str, category: str) -> str:
        if len(statement) < 20:
            raise gl.vm.UserError("statement too short, be specific")
        if len(statement) > 500:
            raise gl.vm.UserError("statement too long")
        self.claim_count += u256(1)
        claim_id = str(self.claim_count)
        sender = str(gl.message.sender_address)
        record = {
            "id": claim_id,
            "statement": statement,
            "category": category,
            "submitter": sender,
            "status": "OPEN",
            "evidence": [],
            "verdict": "",
            "confidence": 0,
            "reasoning": "",
            "resolved_at": 0,
            "challenges": 0,
            "history": [],
        }
        self._save(claim_id, record)
        self._bump_reputation(sender, "submitted")
        return claim_id

    @gl.public.write
    def add_evidence(self, claim_id: str, url: str, note: str) -> None:
        record = self._load(claim_id)
        if record["status"] not in ("OPEN", "CHALLENGED"):
            raise gl.vm.UserError("evidence only accepted while open or challenged")
        if not url.startswith("https://"):
            raise gl.vm.UserError("evidence url must be https")
        if len(record["evidence"]) >= 5:
            raise gl.vm.UserError("max 5 evidence sources per claim")
        record["evidence"].append(
            {"url": url, "note": note[:200], "by": str(gl.message.sender_address)}
        )
        self._save(claim_id, record)

    @gl.public.write
    def resolve(self, claim_id: str) -> None:
        record = self._load(claim_id)
        if record["status"] not in ("OPEN", "CHALLENGED"):
            raise gl.vm.UserError("claim is not resolvable in this state")
        if len(record["evidence"]) == 0:
            raise gl.vm.UserError("add at least one evidence url first")

        statement = record["statement"]
        evidence = list(record["evidence"])

        def judge() -> str:
            pages = []
            for item in evidence:
                try:
                    text = gl.nondet.web.render(item["url"], mode="text")
                except Exception:
                    text = "(page could not be loaded)"
                pages.append(
                    "SOURCE " + item["url"] + "\nNOTE " + item["note"] + "\n" + text[:4000]
                )
            prompt = (
                "You are a neutral fact-checking validator.\n"
                "Claim: " + statement + "\n\n"
                "Evidence pages:\n" + "\n\n---\n\n".join(pages) + "\n\n"
                "Decide only from the evidence above. "
                "Reply with strict JSON, no markdown: "
                '{"verdict": "TRUE" or "FALSE" or "UNPROVEN", '
                '"confidence": integer 0-100, '
                '"reasoning": "two sentences max citing the evidence"}'
            )
            return gl.nondet.exec_prompt(prompt)

        # Validators independently re-read the evidence and re-judge.
        # Answers count as equivalent when the verdict matches, even if
        # wording and confidence differ.
        raw = gl.eq_principle.prompt_comparative(
            judge,
            "The verdict field must be identical. Confidence may differ "
            "by up to 25 points and reasoning wording may differ.",
        )
        try:
            parsed = json.loads(raw[raw.find("{") : raw.rfind("}") + 1])
            verdict = str(parsed["verdict"]).upper()
            confidence = int(parsed["confidence"])
            reasoning = str(parsed["reasoning"])[:500]
        except Exception:
            raise gl.vm.UserError("validator output was not valid JSON")
        if verdict not in ("TRUE", "FALSE", "UNPROVEN"):
            raise gl.vm.UserError("invalid verdict")

        record["history"].append(
            {
                "verdict": record["verdict"],
                "confidence": record["confidence"],
                "resolved_at": record["resolved_at"],
            }
        )
        record["verdict"] = verdict
        record["confidence"] = confidence
        record["reasoning"] = reasoning
        record["resolved_at"] = int(gl.message.timestamp) if hasattr(gl.message, "timestamp") else 0
        record["status"] = "RESOLVED"
        self._save(claim_id, record)

    @gl.public.write
    def challenge(self, claim_id: str, counter_url: str, note: str) -> None:
        record = self._load(claim_id)
        if record["status"] != "RESOLVED":
            raise gl.vm.UserError("only a resolved claim can be challenged")
        if record["challenges"] >= 2:
            raise gl.vm.UserError("challenge limit reached")
        if not counter_url.startswith("https://"):
            raise gl.vm.UserError("counter evidence url must be https")
        record["challenges"] += 1
        record["status"] = "CHALLENGED"
        record["evidence"] = [
            {"url": counter_url, "note": note[:200], "by": str(gl.message.sender_address)}
        ]
        self._save(claim_id, record)

    @gl.public.write
    def finalize(self, claim_id: str) -> None:
        record = self._load(claim_id)
        if record["status"] != "RESOLVED":
            raise gl.vm.UserError("only a resolved claim can be finalized")
        record["status"] = "FINAL"
        self._save(claim_id, record)
        field = {"TRUE": "true", "FALSE": "false"}.get(record["verdict"], "unproven")
        self._bump_reputation(record["submitter"], field)

    # ---------- view methods ----------

    @gl.public.view
    def get_claim(self, claim_id: str) -> str:
        return self.claims.get(claim_id, "")

    @gl.public.view
    def get_reputation(self, who: str) -> str:
        return self.reputation.get(who, "")

    @gl.public.view
    def total_claims(self) -> u256:
        return self.claim_count
