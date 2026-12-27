#!/usr/bin/env python3
"""
Chapter 31 — Analytical Scenario & Risk-Discount Sensitivity Model (2026–2030)
Book 1: The Quantum Clock — Next-Generation Post-Quantum Blockchains
Snapshot Date: 2026-12-27

IMPORTANT DISCLAIMER:
This script is a transparent, deterministic analytical scenario model for
educational and risk-budgeting illustration only. It is NOT a price forecast,
valuation model, or investment advice.

It uses the exact Chapter 24 five-pillar Chain Readiness Rubric scores (0–100)
as of December 27, 2026:
  QRL: 76 (Tier 3), Algorand: 68 (Tier 3), Sui: 65 (Tier 3),
  NEAR: 64 (Tier 3), Aptos: 66 (Tier 2*), Ethereum: 61 (Tier 2*),
  Solana: 52 (Tier 2), Bitcoin: 37 (Tier 1).

It evaluates 3 institutional portfolio archetypes across 3 transition scenarios
(2026–2030) on four risk-budgeting metrics:
  1. Weighted Chain Readiness Score (0–100, higher is better)
  2. Governance & Custody Repricing Sensitivity Index (0–100, lower is better)
  3. Illustrative Governance/Credibility Haircut Range (basis points of risk budget)
  4. Migration Lead-Time Buffer (months vs. 2030 regulatory/SLA checkpoint)
"""

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class AssetProfile:
    name: str
    readiness_score: int       # Ch 24 exact score (0–100) or infra equivalent
    effective_tier: int        # 1..4 (Ch 24 Weakest-Link Tier Cap)
    governance_friction: float # 0.0 (fast/upgradeable) .. 1.0 (high consensus inertia)
    custody_sweep_months: float # months needed to migrate institutional cold vaults
    is_picks_and_shovels: bool = False


ASSETS: Dict[str, AssetProfile] = {
    "BTC": AssetProfile("Bitcoin (Tier 1)", 37, 1, 0.90, 18.0),
    "ETH": AssetProfile("Ethereum (Tier 2*)", 61, 2, 0.55, 10.0),
    "SOL": AssetProfile("Solana (Tier 2)", 52, 2, 0.50, 9.0),
    "APT": AssetProfile("Aptos (Tier 2*)", 66, 2, 0.35, 6.0),
    "NEAR": AssetProfile("NEAR (Tier 3)", 64, 3, 0.35, 6.0),
    "SUI": AssetProfile("Sui (Tier 3)", 65, 3, 0.35, 6.0),
    "ALGO": AssetProfile("Algorand (Tier 3)", 68, 3, 0.30, 5.0),
    "QRL": AssetProfile("QRL (Tier 3)", 76, 3, 0.25, 4.0),
    # Non-token institutional equity / picks-and-shovels sleeve (HSMs, CBOM, PQ audit, STARK infra)
    "PQ_INFRA": AssetProfile("PQ Picks & Shovels Equity", 85, 3, 0.15, 3.0, True),
}


@dataclass(frozen=True)
class PortfolioArchetype:
    code: str
    label: str
    weights: Dict[str, float]        # sum to 1.0
    custody_hygiene: float           # 0.0 (reused keys/legacy HSM) .. 1.0 (single-use + FIPS 140-3 PQ roadmap)
    rebalance_lag_months: float      # IC approval & execution lead time


PORTFOLIOS: List[PortfolioArchetype] = [
    PortfolioArchetype(
        code="A1",
        label="Conservative Corporate / Sovereign-Style Treasury",
        weights={"BTC": 0.70, "ETH": 0.20, "PQ_INFRA": 0.10},
        custody_hygiene=0.80,
        rebalance_lag_months=9.0,
    ),
    PortfolioArchetype(
        code="A2",
        label="Balanced Institutional Digital-Asset Fund",
        weights={"BTC": 0.40, "ETH": 0.30, "SOL": 0.15, "SUI": 0.05, "ALGO": 0.05, "PQ_INFRA": 0.05},
        custody_hygiene=0.70,
        rebalance_lag_months=4.0,
    ),
    PortfolioArchetype(
        code="A3",
        label="Venture Infrastructure & Crypto-Agility Fund",
        weights={"ETH": 0.15, "NEAR": 0.10, "SUI": 0.10, "ALGO": 0.05, "QRL": 0.05, "PQ_INFRA": 0.55},
        custody_hygiene=0.85,
        rebalance_lag_months=3.0,
    ),
]


@dataclass(frozen=True)
class Scenario:
    code: str
    name: str
    shock_multiplier: float          # amplifies governance/credibility discount
    regulatory_deadline_months: float # months from Dec 2026 to binding custody/SLA gate
    infra_tailwind_bps: float        # positive risk-budget offset for PQ Picks & Shovels sleeve


SCENARIOS: List[Scenario] = [
    Scenario(
        code="S1",
        name="Orderly 2027-2030 Migration (Baseline)",
        shock_multiplier=1.00,
        regulatory_deadline_months=48.0,  # Dec 2030 (NIST/EU/UK 2030-2031 gate)
        infra_tailwind_bps=120.0,
    ),
    Scenario(
        code="S2",
        name="Governance-Delayed Repricing Shock",
        shock_multiplier=1.85,
        regulatory_deadline_months=36.0,  # End-2029 institutional SLA tightening
        infra_tailwind_bps=240.0,
    ),
    Scenario(
        code="S3",
        name="Accelerated Logical-Qubit Milestone + Regulatory Crunch",
        shock_multiplier=2.50,
        regulatory_deadline_months=24.0,  # End-2028 emergency IC / custodian mandate
        infra_tailwind_bps=380.0,
    ),
]


def evaluate(portfolio: PortfolioArchetype, scenario: Scenario) -> Dict[str, float]:
    total_w = sum(portfolio.weights.values())
    assert abs(total_w - 1.0) < 1e-9, f"Weights must sum to 1.0, got {total_w}"

    weighted_readiness = sum(
        w * ASSETS[k].readiness_score for k, w in portfolio.weights.items()
    )
    weighted_gov_friction = sum(
        w * ASSETS[k].governance_friction for k, w in portfolio.weights.items()
    )
    tier1_weight = sum(
        w for k, w in portfolio.weights.items() if ASSETS[k].effective_tier == 1
    )
    infra_weight = sum(
        w for k, w in portfolio.weights.items() if ASSETS[k].is_picks_and_shovels
    )

    # Custody risk factor decreases as custody_hygiene approaches 1.0
    custody_residual = 1.0 - 0.65 * portfolio.custody_hygiene

    # Repricing Sensitivity Index (0–100, lower is better)
    # Combines readiness deficit, governance friction, custody residual, and scenario shock
    readiness_deficit = (100.0 - weighted_readiness) / 100.0
    raw_sensitivity = (
        0.45 * readiness_deficit
        + 0.35 * weighted_gov_friction
        + 0.20 * custody_residual
    ) * 100.0 * (0.65 + 0.35 * scenario.shock_multiplier)
    sensitivity_index = min(100.0, round(raw_sensitivity, 1))

    # Illustrative Net Risk-Budget Haircut (basis points, analytical stress metric — NOT a price target)
    gross_haircut_bps = (
        (readiness_deficit * 650.0 + weighted_gov_friction * 420.0 + tier1_weight * 260.0)
        * custody_residual
        * scenario.shock_multiplier
    )
    net_haircut_bps = max(0.0, gross_haircut_bps - infra_weight * scenario.infra_tailwind_bps)

    # Worst-case migration lead time across meaningful (>5%) token holdings + IC rebalance lag
    token_sweep_months = max(
        (ASSETS[k].custody_sweep_months for k, w in portfolio.weights.items()
         if w >= 0.05 and not ASSETS[k].is_picks_and_shovels),
        default=3.0,
    )
    effective_migration_months = token_sweep_months * (1.25 - 0.50 * portfolio.custody_hygiene) + portfolio.rebalance_lag_months
    lead_time_buffer = scenario.regulatory_deadline_months - effective_migration_months

    return {
        "weighted_readiness": round(weighted_readiness, 1),
        "tier1_pct": round(tier1_weight * 100.0, 1),
        "infra_pct": round(infra_weight * 100.0, 1),
        "sensitivity_index": sensitivity_index,
        "net_haircut_bps": round(net_haircut_bps, 0),
        "effective_mig_months": round(effective_migration_months, 1),
        "lead_time_buffer_months": round(lead_time_buffer, 1),
    }


def main() -> None:
    print("=" * 96)
    print("CHAPTER 31 — ANALYTICAL SCENARIO & RISK-DISCOUNT SENSITIVITY MODEL (2026-2030)")
    print("Snapshot: 2026-12-27 | Chain Scores: Ch 24 Rubric (37..76) | Analytical Stress Metric Only")
    print("=" * 96)

    for sc in SCENARIOS:
        print(f"\n[{sc.code}] {sc.name} (Shock={sc.shock_multiplier:.2f}x | Gate={sc.regulatory_deadline_months:.0f}m)")
        print("-" * 96)
        print(
            f"{'Archetype':<46} | {'Read.':>5} | {'T1%':>4} | {'Inf%':>4} | "
            f"{'Sens.':>5} | {'Haircut':>8} | {'Mig(m)':>6} | {'Buf(m)':>7}"
        )
        print("-" * 96)
        for pf in PORTFOLIOS:
            res = evaluate(pf, sc)
            print(
                f"{pf.code + ' ' + pf.label:<46} | "
                f"{res['weighted_readiness']:>5.1f} | "
                f"{res['tier1_pct']:>4.0f} | "
                f"{res['infra_pct']:>4.0f} | "
                f"{res['sensitivity_index']:>5.1f} | "
                f"{int(res['net_haircut_bps']):>5d} bp | "
                f"{res['effective_mig_months']:>6.1f} | "
                f"{res['lead_time_buffer_months']:>+7.1f}"
            )

    print("\n--- SENSITIVITY CHECK: CUSTODY HYGIENE EFFECT ON A1 IN S2 ---")
    for hyg in [0.30, 0.60, 0.80, 0.95]:
        test_pf = PortfolioArchetype(
            code="A1*",
            label=f"A1 @ Hygiene={hyg:.2f}",
            weights=PORTFOLIOS[0].weights,
            custody_hygiene=hyg,
            rebalance_lag_months=PORTFOLIOS[0].rebalance_lag_months,
        )
        r = evaluate(test_pf, SCENARIOS[1])
        print(
            f"  Hygiene={hyg:.2f} -> Sensitivity={r['sensitivity_index']:>5.1f} | "
            f"Net Haircut={int(r['net_haircut_bps']):>4d} bp | "
            f"Mig={r['effective_mig_months']:>4.1f}m | Buffer={r['lead_time_buffer_months']:>+5.1f}m"
        )


if __name__ == "__main__":
    main()
