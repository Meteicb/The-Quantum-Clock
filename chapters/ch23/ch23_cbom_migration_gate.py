#!/usr/bin/env python3
"""
Book 1, Chapter 23: Cryptographic Bill of Materials (CBOM) Scanner
and Four-Phase Post-Quantum Migration Gate Evaluator.
Aligned with CycloneDX 1.6 CBOM (ECMA-424), NIST IR 8547 (Final, Oct 2026),
and Mosca's Inequality (X + Y > Z).
"""
from __future__ import annotations
import json
from dataclasses import dataclass, asdict
from typing import List, Dict, Any

@dataclass
class CryptoAsset:
    asset_id: str
    component: str
    team: str                  # L1 | Wallet/Custody | dApp
    primitive: str             # e.g., ECDSA-secp256k1, X25519, KZG-BLS12-381, SHA-256
    usage: str                 # signature | key-exchange | commitment | hash
    hndl_exposed: bool         # Harvest-Now-Decrypt-Later exposure today
    shelf_life_years_x: float  # Confidentiality or key-persistence horizon (X)
    migration_years_y: float   # Engineering + ecosystem rollout time (Y)
    pq_ready: bool             # Hybrid or PQ deployed in production
    target_pq: str

def mosca_urgency(asset: CryptoAsset, z_crqc_horizon: float = 10.0) -> Dict[str, Any]:
    if asset.usage == "hash" and "256" in asset.primitive:
        return {"score": 1.0, "tier": "LOW", "mosca_breach": False}
    margin = (asset.shelf_life_years_x + asset.migration_years_y) - z_crqc_horizon
    breach = margin > 0
    if asset.hndl_exposed and breach:
        tier, score = "CRITICAL-HNDL", round(9.0 + min(1.0, margin / 10.0), 2)
    elif breach:
        tier, score = "HIGH", round(7.0 + min(1.9, margin / 10.0), 2)
    elif margin > -2.5:
        tier, score = "MEDIUM", round(4.5 + (margin + 2.5), 2)
    else:
        tier, score = "LOW", 2.0
    return {"score": score, "tier": tier, "mosca_breach": breach}

def build_sample_cbom() -> List[CryptoAsset]:
    return [
        CryptoAsset("CBOM-01", "L1 P2P & Validator Gossip (Noise/TLS 1.3)", "L1",
                    "X25519 + Ed25519", "key-exchange", True, 5.0, 1.5, True,
                    "X25519MLKEM768 + ML-DSA-65"),
        CryptoAsset("CBOM-02", "L1 Consensus Block & Attestation Signing", "L1",
                    "BLS12-381 / secp256k1", "signature", False, 8.0, 3.5, False,
                    "ML-DSA-65 / Hash-based Aggregated"),
        CryptoAsset("CBOM-03", "L1 DA Blob Commitments", "L1",
                    "KZG (BLS12-381)", "commitment", False, 6.0, 3.0, False,
                    "FRI / Hash-based PCS (EIP-8479 path)"),
        CryptoAsset("CBOM-04", "Custody HSM Cold Vault Signing", "Wallet/Custody",
                    "ECDSA-secp256k1 (PKCS#11 v2.40)", "signature", False, 10.0, 2.5, False,
                    "ML-DSA-87 / SLH-DSA-SHA2-256f (PKCS#11 v3.2)"),
        CryptoAsset("CBOM-05", "Custody Client API & Backup Encryption", "Wallet/Custody",
                    "RSA-2048 + ECDHE-P256", "key-exchange", True, 12.0, 1.0, True,
                    "X25519MLKEM768 + AES-256-GCM"),
        CryptoAsset("CBOM-06", "DeFi Router & Permit Verifier Contract", "dApp",
                    "Solidity ecrecover (EOA-only)", "signature", False, 7.0, 1.5, False,
                    "ERC-1271 + ERC-6492 (SignatureChecker)"),
        CryptoAsset("CBOM-07", "Cross-Chain Bridge Relayer & Oracle Feed", "dApp",
                    "ECDSA-secp256k1 Multisig (5/8)", "signature", False, 8.0, 2.0, False,
                    "RFC 10073 Hybrid -> ML-DSA-65 Threshold"),
        CryptoAsset("CBOM-08", "Merkle State Trie & Tx Hashing", "L1",
                    "Keccak-256 / SHA-256", "hash", False, 15.0, 0.5, True,
                    "Keep 256-bit (Grover-safe 128-bit preimage)"),
    ]

def evaluate_phase_gates(metrics: Dict[str, Any]) -> List[Dict[str, Any]]:
    gates = [
        {
            "phase": "Phase 1 -> Phase 2 (Inventory -> Hybrid)",
            "checks": {
                "cbom_coverage_pct >= 98": metrics["cbom_coverage_pct"] >= 98.0,
                "hndl_transport_remediated": metrics["hndl_transport_pct"] >= 100.0,
                "acvp_and_wycheproof_pass": metrics["acvp_pass"] and metrics["wycheproof_pass"],
            },
        },
        {
            "phase": "Phase 2 -> Phase 3 (Hybrid -> Default PQ)",
            "checks": {
                "shadow_fork_zero_divergence": metrics["shadow_fork_divergences"] == 0,
                "erc1271_6492_top_dapps_pct >= 80": metrics["dapp_erc1271_pct"] >= 80.0,
                "hsm_pkcs11_v32_certified": metrics["hsm_fips_ready"],
                "cross_wallet_seed_drill_pass": metrics["seed_recovery_drills_passed"] >= 2,
            },
        },
        {
            "phase": "Phase 3 -> Phase 4 (Default PQ -> Classical Sunset)",
            "checks": {
                "active_tvl_migrated_pct >= 95": metrics["tvl_migrated_pct"] >= 95.0,
                "validators_pq_ready_pct >= 99": metrics["validators_pq_pct"] >= 99.0,
                "sunset_notice_days >= 365": metrics["sunset_notice_days"] >= 365,
                "post_sunset_recovery_spec_frozen": metrics["recovery_spec_frozen"],
            },
        },
    ]
    for g in gates:
        g["decision"] = "GO" if all(g["checks"].values()) else "NO-GO"
        g["blockers"] = [k for k, v in g["checks"].items() if not v]
    return gates

def main() -> None:
    assets = build_sample_cbom()
    print("=== CYCLONEDX-STYLE CBOM RISK INVENTORY (Z = 10 yrs) ===")
    rows = []
    for a in assets:
        u = mosca_urgency(a, z_crqc_horizon=10.0)
        rows.append((u["score"], a, u))
    rows.sort(key=lambda x: x[0], reverse=True)
    for score, a, u in rows:
        print(f"{a.asset_id} | {a.team:<14} | {u['tier']:<13} ({score:>4.2f}) | "
              f"X+Y={a.shelf_life_years_x + a.migration_years_y:>4.1f}y | "
              f"PQ={str(a.pq_ready):<5} | {a.component}")

    # Representative mid-2027 ecosystem snapshot (ready for Phase 2, blocked on Phase 3)
    snapshot = {
        "cbom_coverage_pct": 99.2,
        "hndl_transport_pct": 100.0,
        "acvp_pass": True,
        "wycheproof_pass": True,
        "shadow_fork_divergences": 0,
        "dapp_erc1271_pct": 68.0,        # Blocker: dApps still lagging on ERC-1271/6492
        "hsm_fips_ready": True,
        "seed_recovery_drills_passed": 2,
        "tvl_migrated_pct": 41.5,
        "validators_pq_pct": 74.0,
        "sunset_notice_days": 180,
        "recovery_spec_frozen": False,
    }
    print("\n=== FOUR-PHASE GO / NO-GO GATE EVALUATION ===")
    for g in evaluate_phase_gates(snapshot):
        print(f"{g['phase']}: {g['decision']} | Blockers: {g['blockers']}")

if __name__ == "__main__":
    main()
