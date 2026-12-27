#!/usr/bin/env python3
"""
Book 1, Chapter 24: Post-Quantum Chain Readiness Scoring Engine
Snapshot Date: 2026-12-27
Author: Mete Altinkaya (The Quantum Clock)

Implements the 5-Pillar Post-Quantum Chain Readiness Rubric (0-100, 0-20 per pillar),
Weakest-Link Tier Cap, and Evidence-Freshness Verification.
"""

from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Tuple

SNAPSHOT_DATE = date(2026, 12, 27)
MAX_EVIDENCE_AGE_DAYS = 90  # Evidence older than 90 days triggers a staleness flag

TIER_NAMES_EN = {
    0: "Tier 0: Unprepared / Marketing Only",
    1: "Tier 1: Early Research",
    2: "Tier 2: Spec & Devnet",
    3: "Tier 3: Mainnet Opt-In",
    4: "Tier 4: Production PQ-Ready",
}

TIER_NAMES_FA = dict(TIER_NAMES_EN)  # English labels in the public companion repository


def pillar_to_tier(score: int) -> int:
    """Map a single pillar score (0-20) to its Pillar Tier (0-4)."""
    if not (0 <= score <= 20):
        raise ValueError(f"Pillar score must be 0..20, got {score}")
    if score <= 4:
        return 0
    if score <= 9:
        return 1
    if score <= 14:
        return 2
    if score <= 17:
        return 3
    return 4


def total_to_raw_tier(total: int) -> int:
    """Map total score (0-100) to an uncapped Readiness Tier (0-4)."""
    if total < 20:
        return 0
    if total < 40:
        return 1
    if total < 60:
        return 2
    if total < 80:
        return 3
    return 4


@dataclass(frozen=True)
class ChainAssessment:
    name: str
    symbol: str
    exposure: int        # Pillar 1 (0-20): Cryptographic Exposure & Attack Surface
    roadmap: int         # Pillar 2 (0-20): Protocol Roadmap & Live Milestones
    standards: int       # Pillar 3 (0-20): Standards Alignment & Cryptographic Rigor
    tooling: int         # Pillar 4 (0-20): Ecosystem Tooling, Wallets & Custody
    governance: int      # Pillar 5 (0-20): Governance & Coordination Capacity
    last_verified: date
    primary_scheme: str

    def pillars(self) -> Dict[str, int]:
        return {
            "exposure": self.exposure,
            "roadmap": self.roadmap,
            "standards": self.standards,
            "tooling": self.tooling,
            "governance": self.governance,
        }

    def total_score(self) -> int:
        return sum(self.pillars().values())

    def weakest_pillar(self) -> Tuple[str, int, int]:
        p = self.pillars()
        min_key = min(p, key=lambda k: p[k])
        return min_key, p[min_key], pillar_to_tier(p[min_key])

    def evaluate(self, as_of: date = SNAPSHOT_DATE) -> Dict[str, object]:
        total = self.total_score()
        raw_tier = total_to_raw_tier(total)
        w_name, w_score, w_tier = self.weakest_pillar()
        # Weakest-Link Cap: effective tier cannot exceed one tier above weakest pillar
        effective_tier = min(raw_tier, w_tier + 1)
        capped = effective_tier < raw_tier
        age_days = (as_of - self.last_verified).days
        stale = age_days > MAX_EVIDENCE_AGE_DAYS
        return {
            "chain": self.name,
            "symbol": self.symbol,
            "total": total,
            "raw_tier": raw_tier,
            "effective_tier": effective_tier,
            "capped": capped,
            "weakest_pillar": w_name,
            "weakest_score": w_score,
            "weakest_tier": w_tier,
            "evidence_age_days": age_days,
            "stale": stale,
            "label_en": TIER_NAMES_EN[effective_tier],
            "label_fa": TIER_NAMES_FA[effective_tier],
        }


CHAINS_2026_12_27: List[ChainAssessment] = [
    ChainAssessment("QRL", "QRL", 18, 18, 17, 10, 13, date(2026, 12, 24), "XMSS (v1) / ML-DSA-87 (Zond RC1)"),
    ChainAssessment("Algorand", "ALGO", 13, 16, 14, 11, 14, date(2026, 12, 24), "Falcon-1024 (Mainnet) / ML-DSA (FNet)"),
    ChainAssessment("Sui", "SUI", 12, 15, 15, 10, 13, date(2026, 12, 24), "ML-DSA-65 (Mainnet v145)"),
    ChainAssessment("NEAR", "NEAR", 11, 15, 15, 10, 13, date(2026, 12, 19), "ML-DSA-65 (Mainnet nearcore 2.13)"),
    ChainAssessment("Aptos", "APT", 12, 15, 16, 9, 14, date(2026, 12, 24), "SLH-DSA-SHA2-128s (Mainnet AIP-137)"),
    ChainAssessment("Ethereum", "ETH", 9, 13, 13, 10, 16, date(2026, 12, 27), "leanSPHINCS + leanXMSS (Devnet)"),
    ChainAssessment("Solana", "SOL", 7, 11, 13, 9, 12, date(2026, 12, 23), "ML-DSA-44/Falcon/SLH-DSA (Draft/Proto)"),
    ChainAssessment("Bitcoin", "BTC", 7, 7, 10, 6, 7, date(2026, 12, 23), "BIP-360 P2MR / BIP-363 SHRINCS (Draft)"),
]


def main() -> None:
    print(f"=== Post-Quantum Chain Readiness Rubric (Snapshot: {SNAPSHOT_DATE.isoformat()}) ===")
    header = f"{'Chain':<10} {'Exp':>3} {'Rdm':>3} {'Std':>3} {'Tlg':>3} {'Gov':>3} | {'Tot':>3} | {'Raw':>3} -> {'Eff':>3} | {'Capped?':<7} | {'Weakest'}"
    print(header)
    print("-" * len(header))

    results = []
    for c in CHAINS_2026_12_27:
        r = c.evaluate(SNAPSHOT_DATE)
        results.append((c, r))

    # Sort by effective_tier desc, then total desc
    results.sort(key=lambda item: (item[1]["effective_tier"], item[1]["total"]), reverse=True)

    for c, r in results:
        cap_str = "YES" if r["capped"] else "no"
        print(
            f"{c.name:<10} {c.exposure:>3} {c.roadmap:>3} {c.standards:>3} "
            f"{c.tooling:>3} {c.governance:>3} | {r['total']:>3} | "
            f"T{r['raw_tier']:>2} -> T{r['effective_tier']:>2} | {cap_str:<7} | "
            f"{r['weakest_pillar']} ({r['weakest_score']}/20, T{r['weakest_tier']})"
        )

    capped_chains = [r["chain"] for _, r in results if r["capped"]]
    stale_chains = [r["chain"] for _, r in results if r["stale"]]
    tier4_chains = [r["chain"] for _, r in results if r["effective_tier"] == 4]
    print("-" * len(header))
    print(f"Tier 4 (Production PQ-Ready) count : {len(tier4_chains)}")
    print(f"Weakest-Link Capped chains         : {', '.join(capped_chains)}")
    print(f"Stale evidence (> {MAX_EVIDENCE_AGE_DAYS}d) chains     : {len(stale_chains)}")


if __name__ == "__main__":
    main()
