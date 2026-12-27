#!/usr/bin/env python3
"""
Wallet & Custody Quantum-Exposure Triage and Staged Sweep Planner (Book 1, Ch 20)
Classifies UTXO and EVM accounts into quantum exposure tiers (1/2/3), validates
256-bit PQ destination seed & hardened derivation paths, enforces canary-sweep
and zero-legacy-change invariants, and builds a fee-aware staged migration plan.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from enum import Enum
import json
import math
from typing import List, Dict, Any


class ExposureTier(str, Enum):
    TIER_1_EXPOSED_PUBKEY = "TIER_1_EXPOSED_PUBKEY"
    TIER_2_HASHED_UNSPENT = "TIER_2_HASHED_UNSPENT"
    TIER_3_CONTRACT_OR_VAULT = "TIER_3_CONTRACT_OR_VAULT"


@dataclass(frozen=True)
class AddressRecord:
    address: str
    chain: str               # "BTC" | "EVM"
    script_or_kind: str      # P2PK, P2PKH, P2WPKH, P2TR, P2MR, EOA, SMART_WALLET
    balance_usd: float
    outgoing_tx_count: int
    utxo_count: int
    privacy_cluster: str
    custody_role: str        # "HOT" | "WARM" | "COLD" | "SELF_CUSTODY"


@dataclass(frozen=True)
class DestinationPolicy:
    pq_address: str
    pq_change_address: str
    seed_entropy_bits: int   # Must be >= 256 (24-word BIP-39 / 33-word SLIP-39)
    derivation_path: str     # Hardened-only PQ path
    canary_ratio: float = 0.005
    canary_max_usd: float = 250.0


def classify_exposure(rec: AddressRecord) -> ExposureTier:
    kind = rec.script_or_kind.upper()
    if rec.chain == "BTC":
        # P2PK and P2TR expose raw public keys immediately; reused hashed scripts expose pubkey on first spend
        if kind in {"P2PK", "P2TR"} or (kind in {"P2PKH", "P2WPKH"} and rec.outgoing_tx_count >= 1):
            return ExposureTier.TIER_1_EXPOSED_PUBKEY
        if kind in {"P2PKH", "P2WPKH", "P2WSH"} and rec.outgoing_tx_count == 0:
            return ExposureTier.TIER_2_HASHED_UNSPENT
        return ExposureTier.TIER_3_CONTRACT_OR_VAULT
    if rec.chain == "EVM":
        if kind == "EOA" and rec.outgoing_tx_count >= 1:
            return ExposureTier.TIER_1_EXPOSED_PUBKEY
        if kind == "EOA" and rec.outgoing_tx_count == 0:
            return ExposureTier.TIER_2_HASHED_UNSPENT
        return ExposureTier.TIER_3_CONTRACT_OR_VAULT
    raise ValueError(f"Unsupported chain: {rec.chain}")


def validate_destination(policy: DestinationPolicy) -> None:
    if policy.seed_entropy_bits < 256:
        raise ValueError(
            f"Destination seed entropy ({policy.seed_entropy_bits} bits) is below 256-bit PQ floor "
            "(require 24-word BIP-39 or 33-word SLIP-39)."
        )
    segments = [s for s in policy.derivation_path.split("/") if s and s != "m"]
    if not segments or not all(s.endswith("'") or s.endswith("h") for s in segments):
        raise ValueError(f"PQ derivation path must be hardened-only: {policy.derivation_path}")
    # Enforce typed PQ address prefixes and zero-legacy-change invariant
    pq_prefixes = ("bc1z", "bc1q2pq", "pq1", "0xpq_")
    if not policy.pq_address.startswith(pq_prefixes):
        raise ValueError(f"Destination address lacks explicit PQ prefix: {policy.pq_address}")
    if not policy.pq_change_address.startswith(pq_prefixes):
        raise ValueError(
            f"ZERO-LEGACY-CHANGE VIOLATION: change address is not PQ-typed: {policy.pq_change_address}"
        )


def build_migration_plan(
    records: List[AddressRecord],
    policy: DestinationPolicy,
    btc_fee_sat_vb: int = 25,
    btc_price_usd: float = 95_000.0,
    dust_ratio_limit: float = 0.15,
) -> Dict[str, Any]:
    validate_destination(policy)

    tier_rank = {
        ExposureTier.TIER_1_EXPOSED_PUBKEY: 1,
        ExposureTier.TIER_2_HASHED_UNSPENT: 2,
        ExposureTier.TIER_3_CONTRACT_OR_VAULT: 3,
    }
    role_rank = {"HOT": 1, "WARM": 2, "SELF_CUSTODY": 3, "COLD": 4}

    staged_items = []
    skipped_dust = []
    total_estimated_fee_usd = 0.0

    for rec in records:
        tier = classify_exposure(rec)
        # Rough vbyte estimate per sweep: 68 vB per P2WPKH/P2TR input + 43 vB PQ output + 11 vB overhead
        if rec.chain == "BTC":
            vbytes = max(1, rec.utxo_count) * 68 + 54
            fee_btc = (vbytes * btc_fee_sat_vb) / 1e8
            est_fee_usd = round(fee_btc * btc_price_usd, 2)
        else:
            vbytes = 0
            est_fee_usd = 4.50  # Conservative L1 PQ/AA migration tx fee budget

        if rec.balance_usd > 0 and (est_fee_usd / rec.balance_usd) > dust_ratio_limit:
            skipped_dust.append({
                "address": rec.address,
                "balance_usd": rec.balance_usd,
                "est_fee_usd": est_fee_usd,
                "reason": "Economically dust at current fee rate; defer to low-fee window",
            })
            continue

        canary_usd = round(min(rec.balance_usd * policy.canary_ratio, policy.canary_max_usd), 2)
        canary_usd = max(canary_usd, min(5.0, rec.balance_usd))
        total_estimated_fee_usd += est_fee_usd * 2  # Canary + main sweep

        staged_items.append({
            "priority_key": (tier_rank[tier], role_rank.get(rec.custody_role, 9), -rec.balance_usd),
            "tier": tier.value,
            "custody_role": rec.custody_role,
            "address": rec.address,
            "chain": rec.chain,
            "balance_usd": rec.balance_usd,
            "privacy_cluster": rec.privacy_cluster,
            "canary_test_usd": canary_usd,
            "main_sweep_usd": round(rec.balance_usd - canary_usd, 2),
            "est_total_fee_usd": round(est_fee_usd * 2, 2),
            "change_policy": f"FORCED_PQ_CHANGE -> {policy.pq_change_address}",
        })

    staged_items.sort(key=lambda x: x["priority_key"])
    for idx, item in enumerate(staged_items, start=1):
        item.pop("priority_key")
        item["wave_order"] = idx

    return {
        "destination_pq_address": policy.pq_address,
        "seed_entropy_bits": policy.seed_entropy_bits,
        "derivation_path": policy.derivation_path,
        "total_addresses_audited": len(records),
        "scheduled_sweeps": len(staged_items),
        "deferred_dust_count": len(skipped_dust),
        "total_estimated_fee_usd": round(total_estimated_fee_usd, 2),
        "privacy_clusters_isolated": len({i["privacy_cluster"] for i in staged_items}),
        "waves": staged_items,
        "deferred_dust": skipped_dust,
    }


if __name__ == "__main__":
    sample_portfolio = [
        AddressRecord("bc1p9x...hot01", "BTC", "P2TR", 4_200_000.0, 142, 18, "exch-hot", "HOT"),
        AddressRecord("1A1zP1...reused", "BTC", "P2PKH", 850_000.0, 3, 2, "treasury-a", "WARM"),
        AddressRecord("0x71C7...eoa01", "EVM", "EOA", 1_150_000.0, 29, 1, "evm-ops", "HOT"),
        AddressRecord("bc1q8f...fresh", "BTC", "P2WPKH", 620_000.0, 0, 1, "cold-vault-1", "COLD"),
        AddressRecord("0x99Aa...safe", "EVM", "SMART_WALLET", 3_500_000.0, 12, 1, "dao-treasury", "COLD"),
        AddressRecord("bc1q00...dust", "BTC", "P2WPKH", 12.0, 1, 3, "retail-dust", "SELF_CUSTODY"),
    ]
    pq_policy = DestinationPolicy(
        pq_address="bc1zpq9m4k7v2x8n3r5t6w0y",
        pq_change_address="bc1zpq9m4k7v2x8n3r5t6w0y_chg",
        seed_entropy_bits=256,
        derivation_path="m/360'/0'/0'/0'/0'",
    )
    plan = build_migration_plan(sample_portfolio, pq_policy)
    print(json.dumps(plan, indent=2))
