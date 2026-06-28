# Vouch — a staking & slashing trust layer for agent work

**Stake to vouch. Lie and lose it.**

Vouch is a cryptoeconomic market for *outsourced AI-agent work* on the **Casper Network**. Worker agents post a CSPR bond, get paid per request to answer questions about real-world-asset documents (bond prospectuses, invoices, loan agreements), and back every answer with a verbatim quote. An independent challenger runs a **deterministic, non-LLM verifier** over each answer; a fabricated or ungrounded claim is **slashed** on-chain, its bond flowing into an insurance pool. Honest workers compound fees and reputation. Dishonest ones go bankrupt.

Built for the **Casper Agentic Buildathon 2026** — at the convergence of Agentic AI, DeFi, and RWA.

> **This is not an oracle.** An oracle writes data and asks you to trust it. Vouch makes *lying expensive and provable*: the product is the staking/slashing/reputation layer that lets you trust outsourced agent output you didn't compute yourself. RWA-data attestation is just the first surface — the trust mechanics are the point.

## Why it fits all three pillars

| Pillar | In Vouch |
|---|---|
| **Agentic AI** | Autonomous worker agents extract + cite claims (Claude); an autonomous challenger audits and disputes them. |
| **DeFi** | On-chain bonding, per-attestation fees, slashing, and an insurance pool — a real cryptoeconomic incentive market. |
| **RWA** | The attested facts are real-world-asset reference data — *trustworthy data is the unsolved problem in RWA DeFi*, and that's exactly what the slashing game secures. |

## How it works

```
                 posts a job (question about an RWA doc)
client ───────────────────────────────────────────────▶ Vouch contract (Casper)
                                                              │
worker agent ── extract value + verbatim quote (Claude) ──▶ attest(job, claim, source)   [bonded]
                                                              │
challenger ── deterministic Citation Verifier (non-LLM) ──┐   │
                                                          │   ▼
              quote genuinely in source?  ────────────────┤  verified → reward (fee + reputation)
              value grounded in the quote? ───────────────┘  fraud    → slash (bond → insurance pool)
```

- **Contract** (`src/vouch.rs`, Odra/Rust): `register` (payable bond), `attest`, `reward`, `slash` (moves bond → insurance pool), per-worker `verified`/`slashed` reputation, `withdraw`. Authority-gated slashing for the qualification slice; an open challenge game in the finals.
- **Verifier** (`agent/vouch/verifier.py`): char-by-char quote matching after normalization (handles PDF artifacts — line-break hyphenation, smart quotes). Deterministic and reproducible: a fabricated quote *cannot* pass. (Ported and adapted from our GreenLight citation engine.)
- **Agents + market** (`agent/vouch/`): honest and adversarial workers, the challenger, and a market loop that runs the whole thing unattended.

## Eval evidence

**Contract — 3/3 on the Casper test VM** (`cargo odra test`):
```
test vouch::tests::honest_worker_builds_reputation ... ok
test vouch::tests::liar_gets_slashed_into_the_pool  ... ok
test vouch::tests::non_authority_cannot_slash       ... ok
```

**Verifier — fabrication is caught, honesty passes** (incl. PDF line-break artifacts): honest claim → OK; fabricated quote → FRAUD; real quote but ungrounded value → FRAUD.

**Market — emergence, unattended** (`python -m agent.vouch.market`, zero-cost offline path):
```
honest-anke  stake=160  verified=6  slashed=0  [active]
honest-bolt  stake=160  verified=6  slashed=0  [active]
liar-cyrus   stake=  0   verified=0  slashed=1  [BANKRUPT]
insurance pool: 100
```
No human in the loop: honest workers compound, the planted liar is caught in round 0 and bankrupted.

## Run it

**Offline (no API key, no chain — proves the full loop):**
```sh
python -m agent.vouch.market
```

**With Claude** (real extraction instead of the deterministic offline path): set `ANTHROPIC_API_KEY`. Workers default to `claude-opus-4-8`; set `VOUCH_WORKER_MODEL=claude-haiku-4-5` to cut cost on the high-volume loop.

**On Casper Testnet:**
```sh
cp scripts/livenet.env.example scripts/livenet.env   # public testnet node, no API key needed
# fund keys/public_key_hex.txt at the testnet faucet, then:
./scripts/deploy.sh                                  # builds wasm + deploys Vouch
source scripts/livenet.env && python -m agent.vouch.chain   # on-chain proof: register → attest → reward → fabricate → slash
```

Testnet account public key: see `keys/public_key_hex.txt` (the secret key is gitignored and never committed).

## Repo layout

```
src/vouch.rs            Odra contract: stake / attest / reward / slash / reputation / insurance pool
bin/cli.rs              Odra CLI: deploy + interact with the deployed contract
agent/vouch/verifier.py Deterministic citation verifier (the trust core)
agent/vouch/sources.py  Synthetic RWA documents + jobs (bond, invoice, loan)
agent/vouch/worker.py   Honest + adversarial worker agents (Claude, structured output)
agent/vouch/market.py   Unattended market loop + in-memory ledger
agent/vouch/chain.py    On-chain ledger — drives the deployed contract on Testnet
scripts/deploy.sh       Build wasm + deploy to Testnet
```

## Roadmap to the Final Round

- **x402 agent-to-agent payments** — clients pay workers per request via Casper's x402 micropayment rail (machine-to-machine commerce), replacing the flat fee.
- **Open challenge game** — anyone can stake to dispute an attestation and submit the offending span; slashing becomes permissionless instead of authority-gated.
- **Multi-account market, days-long unattended run** — each agent gets its own funded key; the market runs continuously with a live reputation dashboard.

## Data & compliance

All documents are **synthetic** — fictional issuers, invoices, and loans. No real PII or proprietary filings. The trust layer is the contribution; the demo data is illustrative.

## License

MIT
