"""On-chain ledger — drives the deployed Vouch contract on Casper Testnet.

Same surface as market.InMemoryLedger, but every operation is a real Testnet
transaction issued through the Odra CLI (`attestor_cli`), which we already
mapped: each contract entrypoint is a typed subcommand. Drop this into
`run_market(..., ledger=OnChainLedger())` and the simulation produces
on-chain stake / attest / reward / slash transactions.

Prereqs: scripts/livenet.env sourced into the environment, wasm built, and the
contract deployed (scripts/deploy.sh). The funded key is the single account; in
the qualification slice it plays both worker and challenger-authority roles (one
faucet funding). The finals build gives each agent its own funded key for a true
multi-party market.

Run the on-chain proof directly:  python -m agent.vouch.chain
"""

import subprocess

CLI = ["cargo", "run", "--quiet", "--bin", "attestor_cli", "--", "contract", "Vouch"]
GAS = "2.5cspr"


def _call(entrypoint: str, *args: str, print_events: bool = False) -> str:
    cmd = CLI + [entrypoint, *args, "--gas", GAS]
    if print_events:
        cmd.append("--print-events")
    print(f"   $ attestor_cli contract Vouch {entrypoint} {' '.join(args)}")
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"{entrypoint} failed:\n{out.stderr.strip()}")
    return out.stdout.strip()


def _read(entrypoint: str, *args: str) -> str:
    out = subprocess.run(CLI + [entrypoint, *args, "--json"], capture_output=True, text=True)
    return out.stdout.strip()


class OnChainLedger:
    """Mirrors InMemoryLedger; each method is a Testnet transaction."""

    def register(self, worker: str, stake: int):
        _call("register", "--attached_value", f"{stake}cspr")

    def reward(self, worker_addr: str, job_id: int):
        _call("reward", "--job_id", str(job_id), "--worker", worker_addr)

    def slash(self, worker_addr: str, job_id: int, amount: int):
        _call("slash", "--job_id", str(job_id), "--worker", worker_addr,
              "--amount", f"{amount}cspr", print_events=True)

    def attest(self, job_id: int, claim_hash: str, source_id: str):
        _call("attest", "--job_id", str(job_id), "--claim_hash", claim_hash,
              "--source_id", source_id, print_events=True)

    def insurance_pool(self) -> str:
        return _read("get_insurance_pool")


def prove_loop():
    """One full cycle on Testnet — the on-chain proof artifact for the demo:
    register a bond, post an honest attestation (verified → reward), then a
    fabricated one (caught off-chain → slashed on-chain into the pool)."""
    import json
    from .verifier import audit_attestation
    from .sources import DOCS, JOBS

    addr = subprocess.run(
        ["cargo", "run", "--quiet", "--bin", "attestor_cli", "--", "whoami"],
        capture_output=True, text=True,
    ).stdout.strip()
    print(f"▸ caller: {addr}")

    led = OnChainLedger()
    print("▸ register (bond 100 CSPR)")
    led.register(addr, 100)

    job = JOBS[0]
    doc = DOCS[job.source_id]
    print(f"▸ honest attestation for job {job.job_id}")
    led.attest(job.job_id, "honest-claim-hash", job.source_id)
    # challenger verifies off-chain → genuine → reward on-chain
    led.reward(addr, job.job_id)

    print("▸ fabricated attestation → challenger proves fraud → slash")
    v = audit_attestation("9.99%", "the document states 9.99% throughout", doc.text)
    assert v.fraudulent, "verifier should catch the fabrication"
    led.slash(addr, job.job_id, 100)

    print(f"▸ insurance pool now: {led.insurance_pool()}")


if __name__ == "__main__":
    prove_loop()
