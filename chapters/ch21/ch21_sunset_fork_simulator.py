"""
Chapter 21 — Post-Quantum Sunset-Fork & Recovery Eligibility Simulator
Models a 4-phase protocol sunset schedule (Opt-In -> Phase A No New Legacy ->
Phase B Classical Freeze -> Phase C Post-Quantum Recovery) and classifies
dormant/active coins by cryptographic recoverability and chain-split risk.
"""

from dataclasses import dataclass
from enum import Enum
from typing import List, Dict


class OutputType(Enum):
    RAW_P2PK_PRE_BIP32 = "raw_p2pk_pre_bip32"       # Exposed pubkey, random key (2009-2010)
    HD_EXPOSED_LEGACY = "hd_exposed_legacy"          # Exposed pubkey, derived from BIP-32/39 seed
    UNSPENT_HASHED_LEGACY = "unspent_hashed_legacy"  # P2PKH/P2WPKH/EOA, pubkey still hidden
    SMART_ACCOUNT_PQ_UPGRADABLE = "smart_account"    # AA / contract wallet upgradable via gov/hook
    NATIVE_PQ_OUTPUT = "native_pq_output"            # Already migrated to PQ witness/signature


class RecoveryPath(Enum):
    ALREADY_SAFE = "already_pq_safe"
    COMMIT_REVEAL_OR_STARK = "commit_reveal_or_stark"
    ZK_STARK_HD_SEED_ONLY = "zk_stark_hd_seed_only"
    UNRECOVERABLE_CRYPTOGRAPHICALLY = "unrecoverable_raw_p2pk"


@dataclass
class CoinCohort:
    name: str
    output_type: OutputType
    supply_units: int
    expected_voluntary_migration_rate: float  # Fraction migrating before Phase B freeze


@dataclass
class SunsetSchedule:
    opt_in_activation_block: int = 1_000_000
    phase_a_no_new_legacy_offset: int = 160_000   # ~3.04 years (BIP-361 Phase A reference)
    phase_b_freeze_offset: int = 262_800          # ~5.00 years (BIP-361 Phase B flag-day)
    commit_reveal_delay_blocks: int = 6           # Minimum confirmation gap between commit & reveal
    bip8_lockin_threshold: float = 0.90           # 90% signaling threshold in retarget window
    bip8_lot: bool = False                        # LOT=False (advisory) vs LOT=True (mandatory)

    def phase_at_block(self, height: int) -> str:
        if height < self.opt_in_activation_block:
            return "PRE_ACTIVATION"
        if height < self.opt_in_activation_block + self.phase_a_no_new_legacy_offset:
            return "PHASE_0_OPT_IN_SOFT_FORK"
        if height < self.opt_in_activation_block + self.phase_b_freeze_offset:
            return "PHASE_A_NO_NEW_LEGACY_OUTPUTS"
        return "PHASE_B_CLASSICAL_FREEZE_AND_RECOVERY"


def classify_recovery(output_type: OutputType) -> RecoveryPath:
    if output_type in (OutputType.NATIVE_PQ_OUTPUT, OutputType.SMART_ACCOUNT_PQ_UPGRADABLE):
        return RecoveryPath.ALREADY_SAFE
    if output_type == OutputType.UNSPENT_HASHED_LEGACY:
        return RecoveryPath.COMMIT_REVEAL_OR_STARK
    if output_type == OutputType.HD_EXPOSED_LEGACY:
        return RecoveryPath.ZK_STARK_HD_SEED_ONLY
    return RecoveryPath.UNRECOVERABLE_CRYPTOGRAPHICALLY


def evaluate_chain_split_risk(
    miner_signaling: float,
    economic_node_support: float,
    stablecoin_exchange_alignment: float,
    lot: bool,
) -> Dict[str, object]:
    """
    Evaluates governance activation & contentious chain-split risk across
    hashrate/validator signaling, economic full nodes, and off-chain kingmakers.
    """
    if miner_signaling >= 0.90 and economic_node_support >= 0.85 and stablecoin_exchange_alignment >= 0.90:
        outcome = "SMOOTH_ACTIVATION"
        split_risk = "LOW"
    elif lot and miner_signaling < 0.75 and economic_node_support >= 0.80:
        outcome = "UASF_CONTENTIOUS_SPLIT_RISK"
        split_risk = "HIGH"
    elif abs(economic_node_support - stablecoin_exchange_alignment) >= 0.30:
        outcome = "ECONOMIC_GRAVITY_CONFLICT"
        split_risk = "CRITICAL"
    else:
        outcome = "TIMEOUT_OR_EXTENDED_COORDINATION"
        split_risk = "MEDIUM"
    return {
        "outcome": outcome,
        "split_risk": split_risk,
        "miner_signaling": miner_signaling,
        "economic_nodes": economic_node_support,
        "offchain_alignment": stablecoin_exchange_alignment,
        "lot_enabled": lot,
    }


def run_simulation() -> None:
    schedule = SunsetSchedule()
    cohorts: List[CoinCohort] = [
        CoinCohort("Early P2PK (2009-2010 era)", OutputType.RAW_P2PK_PRE_BIP32, 170_000, 0.05),
        CoinCohort("Exposed HD Legacy (reused/EOA)", OutputType.HD_EXPOSED_LEGACY, 250_000, 0.72),
        CoinCohort("Unspent Hashed Legacy (P2WPKH)", OutputType.UNSPENT_HASHED_LEGACY, 380_000, 0.85),
        CoinCohort("Upgradable Smart Accounts", OutputType.SMART_ACCOUNT_PQ_UPGRADABLE, 120_000, 0.95),
        CoinCohort("Native PQ Outputs", OutputType.NATIVE_PQ_OUTPUT, 80_000, 1.00),
    ]

    total_supply = sum(c.supply_units for c in cohorts)
    migrated_before_freeze = 0
    post_freeze_buckets: Dict[RecoveryPath, int] = {p: 0 for p in RecoveryPath}

    print("=== SUNSET SCHEDULE CHECKPOINTS ===")
    for blk in [999_000, 1_050_000, 1_200_000, 1_300_000]:
        print(f"  Block {blk:>9,}: {schedule.phase_at_block(blk)}")

    print("\n=== POST-FREEZE RECOVERY CLASSIFICATION (1,000,000-unit model) ===")
    for c in cohorts:
        migrated = int(round(c.supply_units * c.expected_voluntary_migration_rate))
        remaining = c.supply_units - migrated
        migrated_before_freeze += migrated
        path = classify_recovery(c.output_type)
        post_freeze_buckets[path] += remaining
        print(
            f"  {c.name:<34} | Total: {c.supply_units:>7,} | Migrated: {migrated:>7,} "
            f"| Frozen: {remaining:>7,} | Path: {path.value}"
        )

    print("\n=== SUMMARY AT PHASE B FLAG-DAY ===")
    print(f"  Migrated voluntarily before freeze : {migrated_before_freeze:>7,} ({migrated_before_freeze/total_supply:.1%})")
    for path, units in post_freeze_buckets.items():
        if units > 0:
            print(f"  Frozen -> {path.value:<24} : {units:>7,} ({units/total_supply:.1%})")

    print("\n=== GOVERNANCE & CHAIN-SPLIT SCENARIOS ===")
    scenarios = [
        ("Broad Consensus (Planned Soft Fork)", 0.94, 0.92, 0.95, False),
        ("Minority Miner Holdout + LOT=True", 0.65, 0.88, 0.85, True),
        ("Off-Chain Kingmaker Divergence", 0.85, 0.85, 0.45, False),
    ]
    for label, m, e, o, lot in scenarios:
        res = evaluate_chain_split_risk(m, e, o, lot)
        print(f"  {label:<38} -> {res['outcome']} (Risk: {res['split_risk']})")


if __name__ == "__main__":
    run_simulation()
