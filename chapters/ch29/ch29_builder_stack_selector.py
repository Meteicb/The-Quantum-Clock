#!/usr/bin/env python3
"""
Book 1 — Chapter 29: The Builder's Playbook (Snapshot: 2026-12-27)
Deterministic Builder Stack & Crypto-Agility Configurator (stdlib only).

Evaluates 5 builder archetypes across NIST FIPS 203/204/205 wire sizes,
witness overhead vs. classical 97 B baseline (33 B pk + 64 B sig),
hardware-enclave RAM headroom, late-2026 library maturity, and 4-phase rollout.
"""

from dataclasses import dataclass
from typing import List, Dict

# Exact standardized wire sizes (bytes) — NIST FIPS 203 / 204 / 205 (final Aug 2024)
# and FN-DSA-512 draft parameters (FIPS 206, NIST IR 8547 Oct 2026 — agility slot only).
SIG_SPECS: Dict[str, Dict[str, int | str]] = {
    "ECDSA_secp256k1": {"pk": 33, "sig": 64, "ram_kib": 4, "status": "Classical (Vulnerable)"},
    "ML-DSA-44":       {"pk": 1312, "sig": 2420, "ram_kib": 56, "status": "FIPS 204 Final (Cat 2)"},
    "ML-DSA-65":       {"pk": 1952, "sig": 3309, "ram_kib": 78, "status": "FIPS 204 Final (Cat 3)"},
    "ML-DSA-87":       {"pk": 2592, "sig": 4627, "ram_kib": 102, "status": "FIPS 204 Final (Cat 5)"},
    "SLH-DSA-128s":    {"pk": 32,   "sig": 7856, "ram_kib": 16, "status": "FIPS 205 Final (Cat 1)"},
    "FN-DSA-512":      {"pk": 897,  "sig": 666,  "ram_kib": 44, "status": "FIPS 206 Draft (Agility Slot)"},
}

KEM_SPECS: Dict[str, Dict[str, int | str]] = {
    "X25519MLKEM768": {"client_share": 1216, "server_share": 1120, "status": "IETF RFC 10024 (Aug 2026)"},
    "ML-KEM-1024":    {"client_share": 1568, "server_share": 1568, "status": "FIPS 203 Final (Cat 5)"},
}

# Verified late-2026 production & prototyping libraries (Snapshot: 2026-12-27)
LIBRARIES: List[Dict[str, str | int]] = [
    {
        "name": "OpenSSL 3.5.9 FIPS / 3.5.10 LTS",
        "lang": "C / C++",
        "scope": "ML-KEM, ML-DSA, SLH-DSA, X25519MLKEM768",
        "assurance": "FIPS 140-3 Cert #5586 (13 Nov 2026); LTS to Apr 2030",
        "maturity": 96,
        "prod_ready": "YES (Production + Regulated)",
    },
    {
        "name": "libcrux-ml-dsa v0.0.13 (Cryspen)",
        "lang": "Rust (no_std / AVX2)",
        "scope": "ML-DSA-44/65/87 (FIPS 204)",
        "assurance": "Formally verified (hax + F*) field/NTT/serialization",
        "maturity": 90,
        "prod_ready": "YES (High-Assurance Nodes)",
    },
    {
        "name": "Cloudflare circl v1.6.5",
        "lang": "Go",
        "scope": "ML-KEM, ML-DSA, SLH-DSA (pin >= v1.6.3)",
        "assurance": "Production-hardened at Cloudflare edge",
        "maturity": 88,
        "prod_ready": "YES (Go Nodes & Relays)",
    },
    {
        "name": "RustCrypto ml-dsa v0.1.3",
        "lang": "Pure Rust",
        "scope": "ML-DSA (FIPS 204 final), sibling slh-dsa/ml-kem",
        "assurance": "Pure Rust, constant-time design; verify audit pin",
        "maturity": 82,
        "prod_ready": "YES (With Audit Pinning)",
    },
    {
        "name": "@noble/post-quantum v0.8.1",
        "lang": "TypeScript / JS",
        "scope": "FIPS 203/204/205, Falcon, X-Wing (2 minimal deps)",
        "assurance": "Auditable minimal JS; >5M weekly npm downloads",
        "maturity": 85,
        "prod_ready": "YES (Wallets & Browser SDKs)",
    },
    {
        "name": "Open Quantum Safe liboqs v0.17.0",
        "lang": "C (+ wrappers)",
        "scope": "All FIPS + Round 3 on-ramp candidates",
        "assurance": "PQCA / Linux Foundation prototyping & test suite",
        "maturity": 62,
        "prod_ready": "NO (Prototype & Benchmark Only)",
    },
]

@dataclass
class BuilderArchetype:
    code: str
    name_en: str
    name_fa: str
    primary_sig: str
    backup_sig: str
    transport_kem: str
    recommended_libs: str
    target_hw_ram_kib: int
    hw_profile: str
    phase_months: tuple  # (P0, P1, P2, P3)
    primary_bottleneck: str

ARCHETYPES: List[BuilderArchetype] = [
    BuilderArchetype(
        code="A1",
        name_en="Greenfield L1 / App-Chain",
        name_fa="Greenfield L1 / App-Chain",
        primary_sig="ML-DSA-65",
        backup_sig="SLH-DSA-128s",
        transport_kem="X25519MLKEM768",
        recommended_libs="libcrux-ml-dsa v0.0.13 + OpenSSL 3.5.10 / circl v1.6.5",
        target_hw_ram_kib=1024 * 1024,
        hw_profile="Validator Server + Client SDK",
        phase_months=(2, 4, 4, 2),
        primary_bottleneck="Fee metering split (CPU vs witness bytes) & genesis agility",
    ),
    BuilderArchetype(
        code="A2",
        name_en="Existing EVM / Cosmos / Substrate / Move Chain",
        name_fa="Existing EVM / Cosmos / Substrate / Move Chain",
        primary_sig="ML-DSA-44",
        backup_sig="SLH-DSA-128s",
        transport_kem="X25519MLKEM768",
        recommended_libs="OpenSSL 3.5.10 + RustCrypto/libcrux precompile",
        target_hw_ram_kib=512 * 1024,
        hw_profile="Full Nodes + Indexers + Exchanges",
        phase_months=(3, 6, 9, 12),
        primary_bottleneck="RPC/indexer V2 format lag & consensus hard-fork coordination",
    ),
    BuilderArchetype(
        code="A3",
        name_en="Wallet, Hardware & SDK Team",
        name_fa="Wallet, Hardware & SDK Team",
        primary_sig="ML-DSA-44",
        backup_sig="SLH-DSA-128s",
        transport_kem="X25519MLKEM768",
        recommended_libs="@noble/post-quantum v0.8.1 + STM32U5 MCU firmware",
        target_hw_ram_kib=786,
        hw_profile="STM32U5 MCU (786 KiB) vs Legacy SE (50-64 KiB)",
        phase_months=(2, 4, 6, 6),
        primary_bottleneck="Legacy SE 50-64 KiB RAM ceiling & opt-in vault migration UX",
    ),
    BuilderArchetype(
        code="A4",
        name_en="Cross-Chain Bridge & Light-Client Relay",
        name_fa="Cross-Chain Bridge & Light-Client Relay",
        primary_sig="ML-DSA-65",
        backup_sig="SLH-DSA-128s",
        transport_kem="ML-KEM-1024",
        recommended_libs="OpenSSL 3.5.9 FIPS + circl v1.6.5 + STARK prover",
        target_hw_ram_kib=256 * 1024,
        hw_profile="Relayer / HSM / On-Chain Verifier Router",
        phase_months=(2, 4, 6, 6),
        primary_bottleneck="BN254/BLS pairing deprecation & verifier-router gas cost",
    ),
    BuilderArchetype(
        code="A5",
        name_en="Institutional DeFi & ZK-Rollup Protocol",
        name_fa="Institutional DeFi & ZK-Rollup Protocol",
        primary_sig="ML-DSA-65",
        backup_sig="SLH-DSA-128s",
        transport_kem="X25519MLKEM768",
        recommended_libs="OpenSSL 3.5.9 FIPS + Hash-based STARK (Plonky3/SP1)",
        target_hw_ram_kib=512 * 1024,
        hw_profile="Prover Cluster + Safe/Timelock Governance",
        phase_months=(2, 5, 6, 9),
        primary_bottleneck="Replacing Groth16/BN254 verifiers & multisig signer rotation",
    ),
]

def main() -> None:
    baseline_bytes = int(SIG_SPECS["ECDSA_secp256k1"]["pk"]) + int(SIG_SPECS["ECDSA_secp256k1"]["sig"])
    assert baseline_bytes == 97

    print("=== TABLE 1: BUILDER ARCHETYPE STACK & WITNESS OVERHEAD (Snapshot 2026-12-27) ===")
    print(f"Classical baseline (ECDSA secp256k1): pk=33 B, sig=64 B, total={baseline_bytes} B\n")
    hdr = f"{'Code':<4} | {'Archetype':<44} | {'Primary Sig':<10} | {'Wire (B)':>8} | {'vs ECDSA':>8} | {'Backup Sig':<12} | {'Total Mo':>8}"
    print(hdr)
    print("-" * len(hdr))
    for a in ARCHETYPES:
        spec = SIG_SPECS[a.primary_sig]
        wire = int(spec["pk"]) + int(spec["sig"])
        ratio = wire / baseline_bytes
        total_mo = sum(a.phase_months)
        print(f"{a.code:<4} | {a.name_en:<44} | {a.primary_sig:<10} | {wire:>8,d} | {ratio:>7.1f}x | {a.backup_sig:<12} | {total_mo:>5d} mo")

    print("\n=== TABLE 2: FOUR-PHASE ROLLOUT SCHEDULE (MONTHS) & HARDWARE RAM CHECK ===")
    hdr2 = f"{'Code':<4} | {'P0':>3} | {'P1':>3} | {'P2':>3} | {'P3':>3} | {'Sum':>4} | {'Sig RAM':>8} | {'SE 64KiB?':<10} | {'Primary Bottleneck'}"
    print(hdr2)
    print("-" * len(hdr2))
    for a in ARCHETYPES:
        p0, p1, p2, p3 = a.phase_months
        sig_ram = int(SIG_SPECS[a.primary_sig]["ram_kib"])
        se_fit = "TIGHT/FAIL" if sig_ram >= 50 else "OK"
        print(f"{a.code:<4} | {p0:>3} | {p1:>3} | {p2:>3} | {p3:>3} | {p0+p1+p2+p3:>4} | {sig_ram:>5d} KiB | {se_fit:<10} | {a.primary_bottleneck}")

    print("\n=== TABLE 3: PRODUCTION LIBRARY MATURITY MATRIX (2026-12-27) ===")
    hdr3 = f"{'Library':<34} | {'Lang':<19} | {'Score':>5} | {'Production Status'}"
    print(hdr3)
    print("-" * len(hdr3))
    for lib in LIBRARIES:
        print(f"{lib['name']:<34} | {lib['lang']:<19} | {lib['maturity']:>3}/100 | {lib['prod_ready']}")

    # Sanity check: 1,000-tx block witness payload comparison
    print("\n=== BLOCK WITNESS BUDGET (1,000 SINGLE-SIG TXS) ===")
    for alg in ["ECDSA_secp256k1", "FN-DSA-512", "ML-DSA-44", "ML-DSA-65", "SLH-DSA-128s"]:
        wire = int(SIG_SPECS[alg]["pk"]) + int(SIG_SPECS[alg]["sig"])
        mb = (wire * 1000) / (1024 * 1024)
        print(f"  {alg:<16}: {wire:>5,d} B/tx -> {mb:>6.2f} MiB per 1,000 txs ({wire/baseline_bytes:>5.1f}x classical)")

if __name__ == "__main__":
    main()
