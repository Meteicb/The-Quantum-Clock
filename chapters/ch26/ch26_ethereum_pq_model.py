#!/usr/bin/env python3
"""
Chapter 26 Quantitative Model: Ethereum Post-Quantum Bottlenecks
Snapshot Date: 2026-12-27

Models two core Ethereum PQ constraints with verified late-2026 parameters:
  1. Execution Layer: Signature size, EIP-7623 calldata floor (40 gas/non-zero byte),
     EIP-8141 Frame Transaction proof floor (48 gas/byte), EIP-8288 STARK-aggregated
     leanSPHINCS (49,094 gas/tx ceiling), and 60M-gas block throughput (12s slots).
  2. Consensus Layer: Classic BLS12-381 aggregate attestations vs. naive unaggregated
     PQ signatures (leanXMSS / ML-DSA-44) vs. EIP-8558 PQ Orbit (8,192 seats/epoch =
     256/slot) vs. leanVM STARK-aggregated full attestation, plus PQ Orbit finality math.
"""

from dataclasses import dataclass

# --- Execution Layer Constants (Verified Dec 2026) ---
BLOCK_GAS_LIMIT = 60_000_000
SLOT_SECONDS = 12.0
EIP7623_FLOOR_PER_NONZERO_BYTE = 40
EIP8141_INTRINSIC_COST = 9_000
EIP8141_PER_FRAME_COST = 475
EIP8141_PROOF_FLOOR_PER_BYTE = 48
EIP8288_AGG_TWO_FRAME_TX_GAS = 49_094  # PQ Tracker modeled ceiling for 2-frame tx

@dataclass
class SigScheme:
    name: str
    standard: str
    sig_bytes: int
    pk_bytes: int
    verify_gas_est: int
    mode: str  # "ecdsa_eoa", "calldata_aa", "frame_raw", "frame_stark_agg"

SCHEMES = [
    SigScheme("secp256k1 (ECDSA EOA)", "Current L1", 65, 0, 3_000, "ecdsa_eoa"),
    SigScheme("FN-DSA-512 (Falcon-512)", "Draft FIPS 206", 666, 897, 8_000, "calldata_aa"),
    SigScheme("ML-DSA-44", "FIPS 204", 2_420, 1_312, 12_000, "calldata_aa"),
    SigScheme("leanSPHINCS (160-bit, raw)", "EIP-8141 (21 Dec 2026)", 6_772, 40, 15_000, "frame_raw"),
    SigScheme("SLH-DSA-SHA2-128s", "FIPS 205", 7_856, 32, 20_000, "calldata_aa"),
    SigScheme("leanSPHINCS + EIP-8288 STARK", "Daisugi / Post-leanVM", 6_772, 40, 0, "frame_stark_agg"),
]

def model_execution():
    print("=" * 92)
    print("1. EXECUTION LAYER: CALLDATA / FRAME GAS & 60M-GAS BLOCK THROUGHPUT (12s SLOT)")
    print("=" * 92)
    header = f"{'Scheme':<30} | {'Sig+PK (B)':>10} | {'Floor Gas':>10} | {'Total Tx Gas':>12} | {'Max Tx/Blk':>10} | {'Max TPS':>7}"
    print(header)
    print("-" * len(header))
    for s in SCHEMES:
        payload = s.sig_bytes + s.pk_bytes
        if s.mode == "ecdsa_eoa":
            floor_gas = 0
            total_gas = 21_000
        elif s.mode == "calldata_aa":
            floor_gas = payload * EIP7623_FLOOR_PER_NONZERO_BYTE
            # 21,000 base + max(EIP-7623 floor, standard execution + verify)
            total_gas = 21_000 + max(floor_gas, 16 * payload + s.verify_gas_est)
        elif s.mode == "frame_raw":
            # EIP-8141 2 frames (validate + execute) with unaggregated proof floor
            floor_gas = payload * EIP8141_PROOF_FLOOR_PER_BYTE
            total_gas = EIP8141_INTRINSIC_COST + 2 * EIP8141_PER_FRAME_COST + floor_gas + s.verify_gas_est
        elif s.mode == "frame_stark_agg":
            # EIP-8288 STARK-aggregated proof amortizes signature payload off calldata
            floor_gas = 0
            total_gas = EIP8288_AGG_TWO_FRAME_TX_GAS
        else:
            raise ValueError(s.mode)
        max_tx = BLOCK_GAS_LIMIT // total_gas
        max_tps = max_tx / SLOT_SECONDS
        print(f"{s.name:<30} | {payload:>10,} | {floor_gas:>10,} | {total_gas:>12,} | {max_tx:>10,} | {max_tps:>7.1f}")

# --- Consensus Layer Constants (Verified Dec 2026) ---
ACTIVE_VALIDATORS = 1_050_000
SLOTS_PER_EPOCH = 32
ATTESTERS_PER_SLOT_FULL = ACTIVE_VALIDATORS // SLOTS_PER_EPOCH  # 32,812
COMMITTEES_PER_SLOT = 64
BLS_AGG_SIG_BYTES = 96
LEANXMSS_SIG_BYTES = 2_264  # 2,260 B + 4 B leaf index (leanVM bindings 0.24.0, 15 Dec 2026)
MLDSA44_SIG_BYTES = 2_420

ORBIT_TOTAL_SEATS = 8_192
ORBIT_CORE_SEATS = 7_168
ORBIT_ROTATING_SEATS = 1_024
ORBIT_ATTESTERS_PER_SLOT = ORBIT_TOTAL_SEATS // SLOTS_PER_EPOCH  # 256

STAKED_ETH_TOTAL = 44_400_000
CURRENT_MAX_EB = 2_048
PROPOSED_MAX_EB = 8_192

def model_consensus():
    print("\n" + "=" * 92)
    print("2. CONSENSUS LAYER: ATTESTATION BANDWIDTH PER 12s SLOT (1.05M VALIDATORS)")
    print("=" * 92)
    bls_sig_total = COMMITTEES_PER_SLOT * BLS_AGG_SIG_BYTES
    bls_bitfields = ATTESTERS_PER_SLOT_FULL // 8
    bls_total = bls_sig_total + bls_bitfields

    naive_xmss_total = ATTESTERS_PER_SLOT_FULL * LEANXMSS_SIG_BYTES
    naive_mldsa_total = ATTESTERS_PER_SLOT_FULL * MLDSA44_SIG_BYTES
    orbit_xmss_total = ORBIT_ATTESTERS_PER_SLOT * LEANXMSS_SIG_BYTES
    leanvm_stark_total = 192 * 1024  # 192 KB illustrative STARK aggregate proof + bitfields

    rows = [
        ("Classic Gasper (BLS12-381 agg)", ATTESTERS_PER_SLOT_FULL, bls_total, "Current L1 (quantum-vulnerable)"),
        ("Naive Full leanXMSS (no agg)", ATTESTERS_PER_SLOT_FULL, naive_xmss_total, "Breaks 12s slot P2P budget"),
        ("Naive Full ML-DSA-44 (no agg)", ATTESTERS_PER_SLOT_FULL, naive_mldsa_total, "Breaks 12s slot P2P budget"),
        ("PQ Orbit (EIP-8558, leanXMSS)", ORBIT_ATTESTERS_PER_SLOT, orbit_xmss_total, "Izar interim (~256/slot)"),
        ("Post-leanVM STARK Agg (Full)", ATTESTERS_PER_SLOT_FULL, leanvm_stark_total, "Full attestation restored"),
    ]
    header = f"{'Consensus Design':<32} | {'Voters/Slot':>11} | {'Slot Data':>12} | {'Rate (KB/s)':>11} | {'Status'}"
    print(header)
    print("-" * len(header))
    for name, voters, b_total, status in rows:
        kb = b_total / 1024.0
        rate = kb / SLOT_SECONDS
        size_str = f"{kb/1024:.2f} MB" if kb >= 1024 else f"{kb:.1f} KB"
        print(f"{name:<32} | {voters:>11,} | {size_str:>12} | {rate:>11.1f} | {status}")

    print("\n--- PQ Orbit Economic Finality Trade-off (EIP-8558) ---")
    core_cap_current = ORBIT_CORE_SEATS * CURRENT_MAX_EB
    core_share_current = 100.0 * core_cap_current / STAKED_ETH_TOTAL
    core_cap_proposed = ORBIT_CORE_SEATS * PROPOSED_MAX_EB
    print(f"Total staked ETH (Dec 2026)                : {STAKED_ETH_TOTAL:,} ETH")
    print(f"Core seats (updated spec)                  : {ORBIT_CORE_SEATS:,} (+ {ORBIT_ROTATING_SEATS:,} rotating = {ORBIT_TOTAL_SEATS:,}/epoch)")
    print(f"Max core stake @ 2,048 ETH/validator cap   : {core_cap_current:,} ETH ({core_share_current:.1f}% of staked ETH)")
    print(f"Theoretical max core stake @ 8,192 ETH cap : {core_cap_proposed:,} ETH (>100% of staked ETH)")
    print(f"leanXMSS / BLS12-381 signature size ratio  : {LEANXMSS_SIG_BYTES / BLS_AGG_SIG_BYTES:.1f}x")

if __name__ == "__main__":
    model_execution()
    model_consensus()
