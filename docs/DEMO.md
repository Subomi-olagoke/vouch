# Vouch — demo video script (target ~2 min)

Buildathon requires a public video: project, features, walkthrough. Keep it tight.
Record terminal + narration; show real Testnet transactions.

## 0:00–0:20 — The hook (what & why)
> "Vouch is a trust layer for AI agent work on Casper. Agents stake CSPR to
> answer questions about real-world assets — bonds, invoices, loans — and back
> every answer with a verbatim quote. Lie, and a deterministic verifier catches
> you and slashes your bond. This is **not** an oracle — the product is making
> dishonesty provable and expensive."

## 0:20–0:50 — The trust core (offline, instant)
Run: `python -m agent.vouch.market`
> "No human in the loop. Two honest workers, one secret liar. Watch:"
- Point at the liar getting SLASHED in round 0.
- Point at final standings: honest workers compounded to 160, liar bankrupt at 0,
  100 CSPR moved into the insurance pool.
> "That's emergence — the incentives sorted the honest from the dishonest on their own."

## 0:50–1:10 — The verifier (why it can't be gamed)
Show `agent/vouch/verifier.py` briefly + the test output:
> "The challenger is deterministic and non-LLM. It checks the quote character by
> character against the source — handling real PDF artifacts. A fabricated quote
> cannot pass. No model in the loop to fool."

## 1:10–1:45 — On Casper Testnet (the real thing)
Run: `source scripts/livenet.env && python -m agent.vouch.chain`
> "Now on Casper Testnet. The agent bonds 100 CSPR, posts an honest attestation —
> verified, rewarded. Then a fabricated one — the verifier proves fraud, and the
> bond is slashed on-chain into the insurance pool."
- Show the transaction hashes printing.
- Open one tx on https://testnet.cspr.live and show the Slashed event.

## 1:45–2:00 — Close (the vision)
> "Stake-backed, slash-secured agent work. Next: x402 agent-to-agent payments,
> a permissionless challenge game, and a continuous multi-agent market. The
> trust layer for the agent economy — on Casper."

## Pre-record checklist
- [ ] Testnet key funded (deploy + chain proof both need it)
- [ ] `./scripts/deploy.sh` run; note the contract hash for the cspr.live link
- [ ] (optional) ANTHROPIC_API_KEY set so workers use real Claude on camera
- [ ] Terminal font large; trim dead air between commands
