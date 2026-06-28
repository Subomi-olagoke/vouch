//! `odra-cli` entrypoint to deploy and interact with the Vouch contract.

use attestor::vouch::Vouch;
use odra::host::{HostEnv, NoArgs};
use odra::schema::casper_contract_schema::NamedCLType;
use odra_cli::{
    deploy::DeployScript,
    scenario::{Args, Error, Scenario, ScenarioMetadata},
    CommandArg, ContractProvider, DeployedContractsContainer, DeployerExt, OdraCli,
};

/// Deploys the `Vouch` trust-layer contract and registers it in the container.
pub struct VouchDeployScript;

impl DeployScript for VouchDeployScript {
    fn deploy(
        &self,
        env: &HostEnv,
        container: &mut DeployedContractsContainer,
    ) -> Result<(), odra_cli::deploy::Error> {
        let _vouch = Vouch::load_or_deploy(env, NoArgs, container, 350_000_000_000)?;
        Ok(())
    }
}

/// Opens a job slot on the deployed contract (useful for smoke-testing a live deploy).
pub struct OpenJobScenario;

impl Scenario for OpenJobScenario {
    fn args(&self) -> Vec<CommandArg> {
        vec![CommandArg::new(
            "count",
            "How many job slots to open",
            NamedCLType::U64,
        )]
    }

    fn run(
        &self,
        env: &HostEnv,
        container: &DeployedContractsContainer,
        args: Args,
    ) -> Result<(), Error> {
        let mut contract = container.contract_ref::<Vouch>(env)?;
        let n = args.get_single::<u64>("count")?;

        env.set_gas(50_000_000);
        for _ in 0..n {
            contract.try_open_job()?;
        }
        Ok(())
    }
}

impl ScenarioMetadata for OpenJobScenario {
    const NAME: &'static str = "open-job";
    const DESCRIPTION: &'static str = "Opens N job slots on the deployed Vouch contract";
}

pub fn main() {
    OdraCli::new()
        .about("CLI tool for the Vouch trust-layer contract")
        .deploy(VouchDeployScript)
        .contract::<Vouch>()
        .scenario(OpenJobScenario)
        .build()
        .run();
}
