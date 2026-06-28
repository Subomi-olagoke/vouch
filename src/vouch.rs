//! Vouch: a staking-and-slashing trust layer for outsourced agent work.
//!
//! Worker agents bond CSPR, then attest verifiable claims about real-world
//! assets. An authorized challenger that has run the deterministic verifier
//! off-chain can `slash` a worker whose attestation is provably false; the
//! slashed bond flows into an insurance pool. Honest workers accrue a
//! `verified` reputation, liars accrue `slashed` and eventually go bankrupt.
//!
//! The contract deliberately holds and moves CSPR (payable `register`,
//! `withdraw`, slashing transfers) — that economic loop is the whole point.

use odra::prelude::*;
use odra::casper_types::U512;

/// Default minimum bond required to attest: 100 CSPR (motes = CSPR * 1e9).
const DEFAULT_MIN_STAKE: u64 = 100_000_000_000;

#[odra::module(events = [Registered, Attested, Verified, Slashed, Withdrawn])]
pub struct Vouch {
    /// Account allowed to reward/slash (the challenger authority). Set to
    /// deployer at init; decentralized into an open challenge game post-MVP.
    authority: Var<Address>,
    /// Minimum bond a worker must hold to be allowed to attest.
    min_stake: Var<U512>,
    /// Bonded balance per worker.
    stake: Mapping<Address, U512>,
    /// Count of attestations that passed verification, per worker.
    verified: Mapping<Address, u32>,
    /// Count of attestations slashed as fraudulent, per worker.
    slashed: Mapping<Address, u32>,
    /// Slashed funds accumulate here (backs honest clients).
    insurance_pool: Var<U512>,
    /// Monotonic job id counter.
    next_job: Var<u64>,
}

#[odra::odra_error]
pub enum Error {
    /// Bond after deposit is below `min_stake`.
    InsufficientStake = 1,
    /// Caller is not bonded enough to attest.
    NotRegistered = 2,
    /// Caller is not the challenger authority.
    Unauthorized = 3,
    /// Nothing bonded to withdraw.
    NothingToWithdraw = 4,
}

#[odra::event]
pub struct Registered {
    pub worker: Address,
    pub stake: U512,
}

#[odra::event]
pub struct Attested {
    pub job_id: u64,
    pub worker: Address,
    pub claim_hash: String,
    pub source_id: String,
}

#[odra::event]
pub struct Verified {
    pub job_id: u64,
    pub worker: Address,
}

#[odra::event]
pub struct Slashed {
    pub job_id: u64,
    pub worker: Address,
    pub amount: U512,
}

#[odra::event]
pub struct Withdrawn {
    pub worker: Address,
    pub amount: U512,
}

#[odra::module]
impl Vouch {
    pub fn init(&mut self) {
        self.authority.set(self.env().caller());
        self.min_stake.set(U512::from(DEFAULT_MIN_STAKE));
        self.insurance_pool.set(U512::zero());
        self.next_job.set(0);
    }

    /// Bond CSPR to become (or top up) an eligible worker. Payable.
    #[odra(payable)]
    pub fn register(&mut self) {
        let caller = self.env().caller();
        let amount = self.env().attached_value();
        let new_total = self.stake.get(&caller).unwrap_or_default() + amount;
        if new_total < self.min_stake.get_or_default() {
            self.env().revert(Error::InsufficientStake);
        }
        self.stake.set(&caller, new_total);
        self.env().emit_event(Registered {
            worker: caller,
            stake: new_total,
        });
    }

    /// Open a new job slot, returning its id (called by a requesting client).
    pub fn open_job(&mut self) -> u64 {
        let id = self.next_job.get_or_default();
        self.next_job.set(id + 1);
        id
    }

    /// Record an attestation for a job. Requires an active bond. The full
    /// claim + source live off-chain; we anchor a hash + source id on-chain.
    pub fn attest(&mut self, job_id: u64, claim_hash: String, source_id: String) {
        let caller = self.env().caller();
        if self.stake.get(&caller).unwrap_or_default() < self.min_stake.get_or_default() {
            self.env().revert(Error::NotRegistered);
        }
        self.env().emit_event(Attested {
            job_id,
            worker: caller,
            claim_hash,
            source_id,
        });
    }

    /// Authority confirms an attestation passed verification.
    pub fn reward(&mut self, job_id: u64, worker: Address) {
        self.assert_authority();
        let v = self.verified.get(&worker).unwrap_or_default() + 1;
        self.verified.set(&worker, v);
        self.env().emit_event(Verified { job_id, worker });
    }

    /// Authority slashes a worker for a provably-false attestation. The
    /// penalty (capped at the bond) moves into the insurance pool.
    pub fn slash(&mut self, job_id: u64, worker: Address, amount: U512) {
        self.assert_authority();
        let bond = self.stake.get(&worker).unwrap_or_default();
        let penalty = if amount > bond { bond } else { amount };
        self.stake.set(&worker, bond - penalty);
        self.insurance_pool
            .set(self.insurance_pool.get_or_default() + penalty);
        let s = self.slashed.get(&worker).unwrap_or_default() + 1;
        self.slashed.set(&worker, s);
        self.env().emit_event(Slashed {
            job_id,
            worker,
            amount: penalty,
        });
    }

    /// Withdraw the caller's remaining bond and exit.
    pub fn withdraw(&mut self) {
        let caller = self.env().caller();
        let bond = self.stake.get(&caller).unwrap_or_default();
        if bond.is_zero() {
            self.env().revert(Error::NothingToWithdraw);
        }
        self.stake.set(&caller, U512::zero());
        self.env().transfer_tokens(&caller, &bond);
        self.env().emit_event(Withdrawn {
            worker: caller,
            amount: bond,
        });
    }

    // ---- views ----

    pub fn get_stake(&self, worker: Address) -> U512 {
        self.stake.get(&worker).unwrap_or_default()
    }

    pub fn get_verified(&self, worker: Address) -> u32 {
        self.verified.get(&worker).unwrap_or_default()
    }

    pub fn get_slashed(&self, worker: Address) -> u32 {
        self.slashed.get(&worker).unwrap_or_default()
    }

    pub fn get_insurance_pool(&self) -> U512 {
        self.insurance_pool.get_or_default()
    }

    pub fn get_min_stake(&self) -> U512 {
        self.min_stake.get_or_default()
    }

    // ---- internal ----

    fn assert_authority(&self) {
        if self.env().caller() != self.authority.get().unwrap() {
            self.env().revert(Error::Unauthorized);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use odra::host::{Deployer, HostRef, NoArgs};

    fn min_stake() -> U512 {
        U512::from(DEFAULT_MIN_STAKE)
    }

    #[test]
    fn honest_worker_builds_reputation() {
        let env = odra_test::env();
        let mut vouch = Vouch::deploy(&env, NoArgs);

        let worker = env.get_account(1);
        env.set_caller(worker);
        vouch.with_tokens(min_stake()).register();
        assert_eq!(vouch.get_stake(worker), min_stake());

        let job = vouch.open_job();
        vouch.attest(job, "claim-hash-abc".to_string(), "bond-prospectus-1".to_string());

        // authority (deployer) rewards the verified attestation
        env.set_caller(env.get_account(0));
        vouch.reward(job, worker);
        assert_eq!(vouch.get_verified(worker), 1);
        assert_eq!(vouch.get_slashed(worker), 0);
    }

    #[test]
    fn liar_gets_slashed_into_the_pool() {
        let env = odra_test::env();
        let mut vouch = Vouch::deploy(&env, NoArgs);

        let liar = env.get_account(2);
        env.set_caller(liar);
        vouch.with_tokens(min_stake()).register();

        let job = vouch.open_job();
        vouch.attest(job, "fabricated-quote".to_string(), "bond-prospectus-1".to_string());

        // challenger authority proves fraud off-chain and slashes the full bond
        env.set_caller(env.get_account(0));
        vouch.slash(job, liar, min_stake());

        assert_eq!(vouch.get_stake(liar), U512::zero());
        assert_eq!(vouch.get_slashed(liar), 1);
        assert_eq!(vouch.get_insurance_pool(), min_stake());
    }

    #[test]
    fn non_authority_cannot_slash() {
        let env = odra_test::env();
        let mut vouch = Vouch::deploy(&env, NoArgs);

        let worker = env.get_account(1);
        env.set_caller(worker);
        vouch.with_tokens(min_stake()).register();

        // a non-authority attempt to slash must revert
        let attacker = env.get_account(3);
        env.set_caller(attacker);
        let result = vouch.try_slash(0, worker, min_stake());
        assert_eq!(result, Err(Error::Unauthorized.into()));
    }
}
