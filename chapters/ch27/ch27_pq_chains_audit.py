#!/usr/bin/env python3
"""
Chapter 27 Technical Artifact: Post-Quantum Chains Comparative & 7-Gate Audit Model
Book 1: The Quantum Clock — Next-Generation Post-Quantum Blockchains (Mete Altinkaya)
Snapshot Date: 2026-12-27 | Standard Library Only
"""

from dataclasses import dataclass
from typing import Dict, List

ED25519_OVERHEAD = 32 + 64  # 96 bytes (pk + sig)
SOLANA_LEGACY_MTU = 1232    # IPv6-safe UDP/QUIC single-packet transaction cap


@dataclass
class ChainPQProfile:
    name: str
    scheme: str
    standard: str
    pk_bytes: int
    sig_bytes: int
    on_trie_pk_bytes: int
    stateful_risk: str
    pq_scope: str
    ch24_score: str
    max_tx_bytes: int


CHAINS: List[ChainPQProfile] = [
    ChainPQProfile("Ed25519 (Baseline)", "Ed25519", "RFC 8032 (Classical)", 32, 64, 32, "Stateless", "None (Broken by Shor)", "N/A", 1232),
    ChainPQProfile("QRL 1.0 (Mainnet 2018)", "XMSS (H=10)", "RFC 8391 / SP 800-208", 67, 2500, 39, "Stateful (1,024 OTS)", "Accounts + PoW SHA-256", "76/100 (T3)", 1000000),
    ChainPQProfile("QRL 2.0 Zond (RC1)", "ML-DSA-87", "NIST FIPS 204 (L5)", 2592, 4627, 20, "Stateless", "Accounts + PoS + Keccak-512", "76/100 (T3)", 131072),
    ChainPQProfile("Mochimo (Mainnet 2018)", "WOTS+ (n=32,w=16)", "RFC 8391 building block", 2208, 2144, 2208, "One-Time (1 sig/addr)", "Accounts + PoW (No ECC)", "Not in Ch24", 8792),
    ChainPQProfile("Algorand (v5.0.0)", "Falcon-1024", "Draft FIPS 206 (L5)", 1793, 1280, 32, "Stateless", "State Proofs (2022) + Opt-In Accts", "68/100 (T3)", 4096),
    ChainPQProfile("Sui (Protocol 145)", "ML-DSA-65", "NIST FIPS 204 (L3)", 1952, 3309, 32, "Stateless", "Opt-In Accts + Multisig + Alias", "65/100 (T3)", 131072),
    ChainPQProfile("NEAR (NEP-645)", "ML-DSA-65", "NIST FIPS 204 (L3)", 1952, 3309, 32, "Stateless", "Opt-In AccessKey (32B trie hash)", "64/100 (T3)", 4194304),
    ChainPQProfile("Aptos (AIP-137)", "SLH-DSA-SHA2-128s", "NIST FIPS 205 (L1)", 32, 7856, 32, "Stateless (Hash-only)", "Opt-In Accts (Same Addr)", "66/100 (T2*)", 65536),
    ChainPQProfile("Solana (SIMD-0759 target)", "ML-DSA-44", "NIST FIPS 204 (L2)", 1312, 2420, 32, "Stateless", "Edgenet Test / Target Feb 2027", "52/100 (T2)", 12288),
    ChainPQProfile("Solana (App Falcon-512)", "Falcon-512", "Draft FIPS 206 (L1)", 897, 666, 32, "Stateless", "App-Layer (Squads; Ed25519 fee)", "52/100 (T2)", 1232),
]


def print_overhead_table() -> None:
    print("=" * 114)
    print("TABLE 1: POST-QUANTUM SIGNATURE, KEY & PACKET OVERHEAD COMPARISON (SNAPSHOT: 2026-12-27)")
    print("=" * 114)
    hdr = f"{'Chain':<26} {'Scheme':<18} {'PK(B)':>6} {'Sig(B)':>6} {'Wire(B)':>7} {'xEd25519':>8} {'%SolMTU':>8} {'TrieSave':>9} {'Statefulness':<21}"
    print(hdr)
    print("-" * 114)
    for c in CHAINS:
        wire = c.pk_bytes + c.sig_bytes
        mult = wire / ED25519_OVERHEAD
        sol_pct = (wire / SOLANA_LEGACY_MTU) * 100.0
        trie_save = (1.0 - (c.on_trie_pk_bytes / c.pk_bytes)) * 100.0 if c.pk_bytes > 0 else 0.0
        print(
            f"{c.name:<26} {c.scheme:<18} {c.pk_bytes:>6} {c.sig_bytes:>6} {wire:>7} "
            f"{mult:>7.1f}x {sol_pct:>7.1f}% {trie_save:>8.1f}% {c.stateful_risk:<21}"
        )

    # Extra domain checks
    print("\n--- KEY ARCHITECTURAL COMPUTATIONS ---")
    mochimo_tx = 3 * 2208 + 24 + 2144
    print(f"Mochimo 2018 canonical single-transfer tx size: 3*2208 + 24 + 2144 = {mochimo_tx} bytes ({mochimo_tx / 250:.1f}x typical 250B classical tx)")
    sui_max_mldsa_sigs = (131072 - 512) // (1952 + 3309)
    print(f"Sui 128 KB max tx capacity for ML-DSA-65 (pk+sig=5,261B, 512B header): up to {sui_max_mldsa_sigs} signatures (supports large k-of-N PQ multisigs)")
    near_trie_pct = (1 - 32 / 1952) * 100.0
    print(f"NEAR NEP-645 state-trie saving (32B SHA3-256 hash vs 1,952B ML-DSA-65 pk): {near_trie_pct:.2f}% reduction per access key")
    for label, wire in [("Falcon-512", 897 + 666), ("ML-DSA-44", 1312 + 2420), ("SLH-DSA-128s", 32 + 7856)]:
        pkts = (wire + SOLANA_LEGACY_MTU - 1) // SOLANA_LEGACY_MTU
        print(f"Solana legacy 1,232B MTU vs {label} ({wire}B): {wire / SOLANA_LEGACY_MTU:.2f}x limit -> needs >= {pkts} packets (explains SIMD-0742 8KB/12KB tx)")


@dataclass
class AuditCandidate:
    label: str
    gates: Dict[str, int]  # g1..g7
    custom_unreviewed_crypto: bool = False
    testnet_only: bool = False


GATE_MAX = {
    "g1_standard": 20,
    "g2_mainnet": 20,
    "g3_e2e_scope": 15,
    "g4_state_safety": 15,
    "g5_audits": 10,
    "g6_agility": 10,
    "g7_tooling": 10,
}

CANDIDATES: List[AuditCandidate] = [
    AuditCandidate(
        "A. Mainnet PQ-Native (QRL 1.0 XMSS)",
        {"g1_standard": 18, "g2_mainnet": 20, "g3_e2e_scope": 13, "g4_state_safety": 8, "g5_audits": 9, "g6_agility": 6, "g7_tooling": 5},
    ),
    AuditCandidate(
        "B. Mainnet Multi-Layer Opt-In (Algorand v5.0)",
        {"g1_standard": 16, "g2_mainnet": 18, "g3_e2e_scope": 11, "g4_state_safety": 14, "g5_audits": 8, "g6_agility": 9, "g7_tooling": 7},
    ),
    AuditCandidate(
        "C. Mainnet Account-Only Opt-In (NEAR/Sui/Aptos)",
        {"g1_standard": 20, "g2_mainnet": 17, "g3_e2e_scope": 7, "g4_state_safety": 15, "g5_audits": 8, "g6_agility": 10, "g7_tooling": 6},
    ),
    AuditCandidate(
        "D. App-Layer Vault + Pre-Mainnet (Solana Dec 2026)",
        {"g1_standard": 14, "g2_mainnet": 5, "g3_e2e_scope": 4, "g4_state_safety": 9, "g5_audits": 4, "g6_agility": 5, "g7_tooling": 5},
        testnet_only=True,
    ),
    AuditCandidate(
        "E. Marketing 'Quantum-Native' Vaporware",
        {"g1_standard": 2, "g2_mainnet": 0, "g3_e2e_scope": 2, "g4_state_safety": 4, "g5_audits": 0, "g6_agility": 2, "g7_tooling": 1},
        custom_unreviewed_crypto=True,
        testnet_only=True,
    ),
]


def classify_audit(c: AuditCandidate) -> str:
    total = sum(c.gates.values())
    if c.custom_unreviewed_crypto:
        return f"FAIL / RED FLAG ({total}/100 — Unreviewed Custom Crypto)"
    if c.testnet_only or c.gates["g2_mainnet"] < 10:
        return f"PRE-PRODUCTION ({total}/100 — Not Mainnet Native)"
    if total >= 75 and c.gates["g3_e2e_scope"] >= 10:
        return f"VERIFIED PQ DEPLOYMENT ({total}/100)"
    return f"PARTIAL-LAYER PQ ({total}/100 — Consensus/Tooling Gaps)"


def print_audit_scorer() -> None:
    print("\n" + "=" * 114)
    print("TABLE 2: 7-GATE 'QUANTUM-NATIVE CLAIM' ENGINEERING AUDIT SCORER (MAX = 100)")
    print("=" * 114)
    print(f"{'Profile':<48} {'G1':>3} {'G2':>3} {'G3':>3} {'G4':>3} {'G5':>3} {'G6':>3} {'G7':>3}  Verdict")
    print("-" * 114)
    for c in CANDIDATES:
        g = c.gates
        assert all(0 <= g[k] <= GATE_MAX[k] for k in GATE_MAX), f"Out of range for {c.label}"
        verdict = classify_audit(c)
        print(
            f"{c.label:<48} {g['g1_standard']:>3} {g['g2_mainnet']:>3} {g['g3_e2e_scope']:>3} "
            f"{g['g4_state_safety']:>3} {g['g5_audits']:>3} {g['g6_agility']:>3} {g['g7_tooling']:>3}  {verdict}"
        )


if __name__ == "__main__":
    print_overhead_table()
    print_audit_scorer()
    print("\n[OK] ch27_pq_chains_audit.py completed with exit code 0.")
