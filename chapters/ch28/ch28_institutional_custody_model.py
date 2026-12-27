#!/usr/bin/env python3
"""
Book 1, Chapter 28 — Institutional Custody, Exchange & HSM Post-Quantum Migration Model
Snapshot Date: 2026-12-27
Author: Mete Altinkaya (Book 1 technical verification artifact)

Models:
1. Cold-wallet PQ sweep capacity & operational timeline under ceremony quorum limits,
   HSM signing throughput, and L1 block-space budgets across 4 institutional profiles.
2. Institutional PQ Readiness & Regulatory Pressure Scorecard (2026-2035).

Standard library only. Deterministic output.
"""

from dataclasses import dataclass
import math
import json


@dataclass(frozen=True)
class InstitutionProfile:
    name: str
    vault_count: int
    utxo_count: int
    vault_type: str  # "segregated" or "omnibus"
    max_vaults_per_day: float  # M-of-N geographic ceremony / policy limit
    utxos_per_tx: int  # Max UTXOs consolidated per sweep tx
    max_daily_block_budget_mb: float  # Self-imposed L1 block-space cap (MB/day)
    hsm_fips_pqc_ready: float  # 0-20 (higher = better ready as of Dec 2026)
    mpc_pq_readiness: float  # 0-20 (higher = less trapped by classical MPC-TSS)
    por_key_hygiene: float  # 0-20 (higher = lower public-key leakage via PoR/reuse)
    address_hygiene: float  # 0-20 (higher = single-use hidden-key discipline)
    reg_margin_score: float  # 0-20 (higher = more headroom vs 2027-2030 deadlines)


# Byte sizes per input witness / signature overhead (conservative engineering estimates)
# Classical P2WSH 2-of-3 (~250 B witness), ML-DSA-65 (3,309 B sig + 1,952 B pk = 5,261 B),
# SLH-DSA-128s (7,856 B sig + 32 B pk = 7,888 B)
SCHEMES = {
    "Classical_P2WSH_Hygiene_Sweep": {
        "sig_pk_bytes_per_input": 250,
        "tx_base_bytes": 180,
        "hsm_sign_ms": 0.8,
    },
    "PQ_ML_DSA_65_Single": {
        "sig_pk_bytes_per_input": 5261,
        "tx_base_bytes": 220,
        "hsm_sign_ms": 1.4,  # ~700+ ops/s conservative production FIPS partition
    },
    "PQ_ML_DSA_65_2of3_Vault": {
        "sig_pk_bytes_per_input": 12474,  # 2*3309 + 3*1952
        "tx_base_bytes": 240,
        "hsm_sign_ms": 4.2,
    },
    "PQ_SLH_DSA_128s_Single": {
        "sig_pk_bytes_per_input": 7888,
        "tx_base_bytes": 220,
        "hsm_sign_ms": 48.0,  # Hash-based signing is significantly slower in HSM
    },
}

PROFILES = [
    InstitutionProfile(
        name="Spot ETF Qualified Custodian",
        vault_count=450,
        utxo_count=18000,
        vault_type="segregated",
        max_vaults_per_day=12.0,
        utxos_per_tx=40,
        max_daily_block_budget_mb=15.0,
        hsm_fips_pqc_ready=11.0,  # Hardware FIPS 140-3 exists, PQC-in-FIPS pending CMVP
        mpc_pq_readiness=16.0,    # HSM-rooted custody; low dependence on legacy ECDSA-MPC
        por_key_hygiene=17.0,     # Segregated vaults, auditor attestations, no raw PK dumps
        address_hygiene=18.0,     # ~92%+ single-use hidden-key discipline (Coinbase Dec 2026)
        reg_margin_score=11.0,    # High SEC/bank-charter & 2027-2030 vendor audit pressure
    ),
    InstitutionProfile(
        name="Tier-1 Centralized Exchange (CEX)",
        vault_count=80,
        utxo_count=120000,
        vault_type="omnibus",
        max_vaults_per_day=8.0,
        utxos_per_tx=80,
        max_daily_block_budget_mb=20.0,
        hsm_fips_pqc_ready=10.0,
        mpc_pq_readiness=11.0,    # Mixed HSM cold + MPC warm/hot sweep pipelines
        por_key_hygiene=9.0,      # Public PoR cold-wallet lists + consolidation reuse risk
        address_hygiene=12.0,     # Improving rapidly (e.g., Binance 81%->21% Dec 2026)
        reg_margin_score=10.0,    # Cross-border VARA/MAS/EU/HKMA compliance overlap
    ),
    InstitutionProfile(
        name="MPC-First Institutional Desk",
        vault_count=2400,
        utxo_count=36000,
        vault_type="segregated",
        max_vaults_per_day=120.0,
        utxos_per_tx=30,
        max_daily_block_budget_mb=10.0,
        hsm_fips_pqc_ready=12.0,  # Cloud/SGX/HSM co-signers agile, awaiting FIPS PQC
        mpc_pq_readiness=7.0,     # Heavy GG18/GG20/CMP legacy; threshold ML-DSA just emerging
        por_key_hygiene=14.0,
        address_hygiene=13.0,
        reg_margin_score=9.0,     # Dependent on upstream MPC vendor + L1 support
    ),
    InstitutionProfile(
        name="Hardware-Backed Treasury / Bank Desk",
        vault_count=15,
        utxo_count=450,
        vault_type="segregated",
        max_vaults_per_day=3.0,
        utxos_per_tx=15,
        max_daily_block_budget_mb=5.0,
        hsm_fips_pqc_ready=13.0,  # Small footprint; e.g., Taurus-PROTECT / HSM agile
        mpc_pq_readiness=17.0,    # Direct HSM or AA-based signing, no complex MPC debt
        por_key_hygiene=16.0,
        address_hygiene=16.0,
        reg_margin_score=14.0,    # Fast to execute once HSM firmware is certified
    ),
]


def simulate_migration(profile: InstitutionProfile, scheme_name: str, spec: dict) -> dict:
    # Number of sweep transactions required
    tx_count = max(profile.vault_count, math.ceil(profile.utxo_count / profile.utxos_per_tx))
    total_bytes = (
        profile.utxo_count * spec["sig_pk_bytes_per_input"]
        + tx_count * spec["tx_base_bytes"]
    )
    total_mb = total_bytes / (1024 * 1024)

    # Operational timeline constraints
    ceremony_days = math.ceil(profile.vault_count / profile.max_vaults_per_day)
    block_space_days = math.ceil(total_mb / profile.max_daily_block_budget_mb)
    # Pure HSM signing time in hours (assuming 4 active HSM partitions in parallel)
    hsm_hours = (profile.utxo_count * spec["hsm_sign_ms"]) / (1000.0 * 3600.0 * 4.0)

    effective_days = max(ceremony_days, block_space_days, 1)
    if block_space_days > ceremony_days:
        bottleneck = "Block-Space-Bound"
    elif ceremony_days > block_space_days:
        bottleneck = "Ceremony-Bound"
    else:
        bottleneck = "Balanced"

    return {
        "scheme": scheme_name,
        "tx_count": tx_count,
        "total_mb": round(total_mb, 2),
        "ceremony_days": ceremony_days,
        "block_space_days": block_space_days,
        "effective_days": effective_days,
        "hsm_compute_hours": round(hsm_hours, 3),
        "bottleneck": bottleneck,
    }


def main() -> None:
    print("=== BOOK 1 CHAPTER 28: INSTITUTIONAL CUSTODY & PQ MIGRATION MODEL (2026-12-27) ===\n")

    print("PART A: COLD-WALLET SWEEP CAPACITY & OPERATIONAL TIMELINE")
    header = f"{'Profile':<38} | {'Scheme':<30} | {'Data(MB)':>8} | {'Cerem(d)':>8} | {'Block(d)':>8} | {'Eff(d)':>6} | {'Bottleneck'}"
    print(header)
    print("-" * len(header))

    all_results = []
    for p in PROFILES:
        for s_name in ["Classical_P2WSH_Hygiene_Sweep", "PQ_ML_DSA_65_2of3_Vault", "PQ_SLH_DSA_128s_Single"]:
            res = simulate_migration(p, s_name, SCHEMES[s_name])
            all_results.append({"profile": p.name, **res})
            print(
                f"{p.name:<38} | {s_name:<30} | {res['total_mb']:>8.2f} | "
                f"{res['ceremony_days']:>8d} | {res['block_space_days']:>8d} | "
                f"{res['effective_days']:>6d} | {res['bottleneck']}"
            )

    print("\nPART B: INSTITUTIONAL PQ READINESS SCORECARD (0-100, Snapshot 2026-12-27)")
    s_header = f"{'Profile':<38} | {'HSM':>4} | {'MPC':>4} | {'PoR':>4} | {'Hyg':>4} | {'Reg':>4} | {'Total':>5} | {'Primary Trap'}"
    print(s_header)
    print("-" * len(s_header))
    traps = {
        "Spot ETF Qualified Custodian": "FIPS 140-3 CMVP lag for PQC firmware + L1 soft-fork dependency",
        "Tier-1 Centralized Exchange (CEX)": "High UTXO volume + PoR address reuse + multi-jurisdiction rules",
        "MPC-First Institutional Desk": "Legacy ECDSA/EdDSA MPC-TSS debt; threshold ML-DSA immaturity",
        "Hardware-Backed Treasury / Bank Desk": "HSM vendor certification cycle & air-gapped ceremony latency",
    }
    for p in PROFILES:
        total = p.hsm_fips_pqc_ready + p.mpc_pq_readiness + p.por_key_hygiene + p.address_hygiene + p.reg_margin_score
        print(
            f"{p.name:<38} | {p.hsm_fips_pqc_ready:>4.0f} | {p.mpc_pq_readiness:>4.0f} | "
            f"{p.por_key_hygiene:>4.0f} | {p.address_hygiene:>4.0f} | {p.reg_margin_score:>4.0f} | "
            f"{total:>5.0f} | {traps[p.name]}"
        )

    # Sanity assertions
    cex_pq = next(r for r in all_results if r["profile"] == "Tier-1 Centralized Exchange (CEX)" and r["scheme"] == "PQ_ML_DSA_65_2of3_Vault")
    etf_pq = next(r for r in all_results if r["profile"] == "Spot ETF Qualified Custodian" and r["scheme"] == "PQ_ML_DSA_65_2of3_Vault")
    assert cex_pq["bottleneck"] == "Block-Space-Bound", "Tier-1 CEX with 120k UTXOs should be block-space bound under 2-of-3 ML-DSA-65"
    assert etf_pq["bottleneck"] == "Ceremony-Bound", "Spot ETF Custodian with 450 segregated vaults should be ceremony bound"
    print("\n[OK] All sanity assertions passed. Model deterministic and verified.")


if __name__ == "__main__":
    main()
