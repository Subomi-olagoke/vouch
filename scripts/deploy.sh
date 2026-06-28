#!/usr/bin/env bash
# Deploy the Vouch contract to Casper Testnet.
#   1. source the livenet env (node, chain, secret key)
#   2. build the wasm
#   3. run the Odra CLI deploy script (VouchDeployScript)
# Prereq: keys/secret_key.pem must be FUNDED via the testnet faucet first.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -f scripts/livenet.env ]; then
  echo "Missing scripts/livenet.env — copy scripts/livenet.env.example and adjust." >&2
  exit 1
fi
# shellcheck disable=SC1091
source scripts/livenet.env

echo "▸ Building wasm…"
cargo odra build

echo "▸ Caller account (must be funded):"
cargo run --quiet --bin attestor_cli -- whoami

echo "▸ Deploying Vouch to ${ODRA_CASPER_LIVENET_CHAIN_NAME}…"
cargo run --quiet --bin attestor_cli -- deploy

echo "▸ Deployed contracts:"
cargo run --quiet --bin attestor_cli -- status
