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


# Evidence provenance for every scored chain (book rule: at least two independent sources).
# source_1 = official project source (blog, release note, protocol proposal, or official repository)
# source_2 = independent tracker or report
# ref ids match the numbered reference list of Chapter 24.
EVIDENCE_SOURCES = {
    "QRL": {
        "source_1": {"ref": 21, "title": "The QRL - Eight Years of Building the Quantum-Safe Future (official blog)",
                     "url": "https://www.theqrl.org/blog/celebrating-8-years/"},
        "source_2": {"ref": 15, "title": "Hadamard Post-Quantum Tracker - QRL",
                     "url": "https://hadamard.com/post-quantum-tracker/qrl/"},
        "checked": date(2026, 12, 27),
    },
    "Algorand": {
        "source_1": {"ref": 22, "title": "Algorand - Algorand v5.0.0 Is Here (official blog)",
                     "url": "https://algorand.co/blog/algorand-v5.0.0-is-here.-heres-what-it-means-for-you"},
        "source_2": {"ref": 6, "title": "PQ Tracker - Algorand",
                     "url": "https://pqtracker.xyz/chains/algorand/"},
        "checked": date(2026, 12, 27),
    },
    "Sui": {
        "source_1": {"ref": 7, "title": "Sui Foundation - Post-Quantum Signature Support on Sui Mainnet",
                     "url": "https://www.sui.io/blog/post-quantum-signatures-mainnet"},
        "source_2": {"ref": 8, "title": "PQ Tracker - Sui",
                     "url": "https://pqtracker.xyz/chains/sui/"},
        "checked": date(2026, 12, 27),
    },
    "NEAR": {
        "source_1": {"ref": 23, "title": "NEAR Protocol - NEP-645 ML-DSA-65 Post-Quantum Transaction Signatures",
                     "url": "https://github.com/near/NEPs/blob/master/neps/nep-0645.md"},
        "source_2": {"ref": 13, "title": "PQ Tracker - NEAR",
                     "url": "https://pqtracker.xyz/chains/near/"},
        "checked": date(2026, 12, 27),
    },
    "Aptos": {
        "source_1": {"ref": 24, "title": "Aptos Foundation - AIP-137 Post-quantum accounts via SLH-DSA-SHA2-128s",
                     "url": "https://github.com/aptos-foundation/AIPs/blob/main/aips/aip-137-post-quantum-aptos-accounts-via-slh-dsa-sha2-128s.md"},
        "source_2": {"ref": 9, "title": "PQ Tracker - Aptos",
                     "url": "https://pqtracker.xyz/chains/aptos/"},
        "checked": date(2026, 12, 27),
    },
    "Ethereum": {
        "source_1": {"ref": 1, "title": "Ethereum Foundation Post-Quantum Team - PQAI27 plan",
                     "url": "https://pq.ethereum.org/plan/"},
        "source_2": {"ref": 2, "title": "PQ Tracker - Ethereum",
                     "url": "https://pqtracker.xyz/chains/ethereum/"},
        "checked": date(2026, 12, 27),
    },
    "Solana": {
        "source_1": {"ref": 11, "title": "Solana Foundation - Post-Quantum Update: December 14",
                     "url": "https://solana.com/news/post-quantum-update-december-14"},
        "source_2": {"ref": 12, "title": "PQ Tracker - Solana",
                     "url": "https://pqtracker.xyz/chains/solana/"},
        "checked": date(2026, 12, 27),
    },
    "Bitcoin": {
        "source_1": {"ref": 25, "title": "Bitcoin BIPs - BIP-360 Pay to Merkle Root (official repository)",
                     "url": "https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki"},
        "source_2": {"ref": 5, "title": "PQ Tracker - Bitcoin",
                     "url": "https://pqtracker.xyz/chains/bitcoin/"},
        "checked": date(2026, 12, 27),
    },
}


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

    print()
    print("=== EVIDENCE PROVENANCE (two independent sources per chain) ===")
    for c in CHAINS_2026_12_27:
        ev = EVIDENCE_SOURCES[c.name]
        assert ev["source_1"]["url"] != ev["source_2"]["url"]
        print(f"{c.name} (total {c.total_score()}, checked {ev['checked'].isoformat()}):")
        print(f"    Source 1 (official)    [ref {ev['source_1']['ref']:>2}] {ev['source_1']['url']}")
        print(f"    Source 2 (independent) [ref {ev['source_2']['ref']:>2}] {ev['source_2']['url']}")
    missing = [c.name for c in CHAINS_2026_12_27 if c.name not in EVIDENCE_SOURCES]
    print(f"Chains without two recorded sources: {len(missing)}")


if __name__ == "__main__":
    main()
