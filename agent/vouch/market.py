"""The Vouch market loop — ties workers, the challenger, and a ledger together.

Each round: a job is posted, every active worker attests, the challenger runs
the deterministic verifier on each attestation, and the ledger rewards honest
work or slashes fraud. The ledger is an interface: `InMemoryLedger` here for
zero-cost simulation; the on-chain version drives the deployed Vouch contract
(chain.py) with the identical sequence of calls.

Run directly for an offline demo: `python -m agent.vouch.market`
"""

from dataclasses import dataclass, field

from .sources import DOCS, JOBS
from .verifier import audit_attestation
from .worker import Worker

MIN_STAKE = 100  # CSPR (mirrors the contract's DEFAULT_MIN_STAKE)
REWARD = 10      # fee paid to a worker per verified attestation
SLASH = 100      # bond burned on a proven-false attestation


@dataclass
class LedgerEntry:
    stake: int
    verified: int = 0
    slashed: int = 0


class InMemoryLedger:
    """Stand-in for the on-chain contract; same operations, no gas."""

    def __init__(self):
        self.accounts: dict[str, LedgerEntry] = {}
        self.insurance_pool = 0

    def register(self, worker: str, stake: int):
        self.accounts[worker] = LedgerEntry(stake=stake)

    def reward(self, worker: str):
        e = self.accounts[worker]
        e.stake += REWARD
        e.verified += 1

    def slash(self, worker: str):
        e = self.accounts[worker]
        penalty = min(SLASH, e.stake)
        e.stake -= penalty
        self.insurance_pool += penalty
        e.slashed += 1

    def active(self, worker: str) -> bool:
        return self.accounts[worker].stake >= MIN_STAKE


def run_market(workers: list[Worker], rounds: int, ledger=None, log=print):
    ledger = ledger or InMemoryLedger()
    for w in workers:
        ledger.register(w.name, MIN_STAKE)

    for r in range(rounds):
        job = JOBS[r % len(JOBS)]
        doc = DOCS[job.source_id]
        log(f"\n── round {r} · job {job.job_id}: {job.question}")
        for w in workers:
            if not ledger.active(w.name):
                continue  # bankrupt — out of the market
            att = w.work(job)
            verdict = audit_attestation(att.value, att.quote, doc.text)
            if verdict.fraudulent:
                ledger.slash(w.name)
                log(f"   ✗ {w.name:12} SLASHED — {verdict.reason}")
            else:
                ledger.reward(w.name)
                log(f"   ✓ {w.name:12} verified  '{att.value}'")
    return ledger


def _demo():
    workers = [
        Worker("honest-anke", honest=True),
        Worker("honest-bolt", honest=True),
        Worker("liar-cyrus", honest=False),
    ]
    ledger = run_market(workers, rounds=6)
    print("\n── final standings ──")
    for name, e in ledger.accounts.items():
        status = "BANKRUPT" if e.stake < MIN_STAKE else "active"
        print(f"   {name:12} stake={e.stake:4}  verified={e.verified}  slashed={e.slashed}  [{status}]")
    print(f"   insurance pool: {ledger.insurance_pool}")


if __name__ == "__main__":
    _demo()
