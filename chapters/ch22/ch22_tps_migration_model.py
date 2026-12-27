#!/usr/bin/env python3
"""
Chapter 22: Network-Wide PQ Throughput, Bandwidth & Migration-Queue Simulator
Book 1: The Quantum Clock — Next-Generation Post-Quantum Blockchains (Mete Altinkaya)
All baseline parameters verified against late-2026 primary sources (Dec 2026).
"""
from dataclasses import dataclass
import math
import json

SECONDS_PER_DAY = 86_400
SECONDS_PER_YEAR = 365 * SECONDS_PER_DAY

@dataclass(frozen=True)
class SigProfile:
    name: str
    code: str
    pk_bytes: int
    sig_bytes: int
    evm_verify_gas: int  # precompile gas (ECDSA included in 21k intrinsic)

    @property
    def witness_bytes(self) -> int:
        return self.pk_bytes + self.sig_bytes

PROFILES = [
    SigProfile("Classical (ECDSA/Ed25519)", "classical", 33, 67, 0),
    SigProfile("Compact PQ (FN-DSA-512)", "fn_dsa_512", 897, 666, 3_000),
    SigProfile("Standard NIST PQ (ML-DSA-65)", "ml_dsa_65", 1_952, 3_309, 17_000),
    SigProfile("Hybrid (ECDSA + ML-DSA-65)", "hybrid", 1_985, 3_376, 20_000),
    SigProfile("Conservative Hash (SLH-DSA-128s)", "slh_dsa_128s", 32, 7_856, 45_000),
]

def model_utxo_l1():
    """Conservative UTXO L1 (Bitcoin-like): 4 MWU, 600s blocks, BIP-141 1/4 witness discount."""
    block_wu = 4_000_000
    block_sec = 600
    blocks_per_year = SECONDS_PER_YEAR / block_sec  # 52,560
    base_bytes = 140  # 1-in, 2-out SegWit non-witness bytes
    rows = []
    for p in PROFILES:
        tx_wu = base_bytes * 4 + p.witness_bytes
        tx_per_block = block_wu // tx_wu
        tps = tx_per_block / block_sec
        raw_block_bytes = tx_per_block * (base_bytes + p.witness_bytes)
        archive_tb_yr = (raw_block_bytes * blocks_per_year) / 1e12
        # Node egress assuming 8 outbound peers relaying each block
        egress_mbps = (raw_block_bytes * 8 * 8) / (block_sec * 1e6)
        # Migration queue: 17.1M economic UTXOs (>=0.01 BTC, 99.6% value) & 160M total UTXOs
        # Note: Wave 1 (Classical -> PQ) uses classical witness (~100B) to spend, while Wave 2 (PQ -> PQ rotation) uses PQ witness.
        # For clean apples-to-apples queue time per signature regime (1-in, 1-out sweep = 100B base + witness):
        sweep_wu = 100 * 4 + p.witness_bytes
        sweeps_per_block = block_wu // sweep_wu
        days_17m_100 = 17_100_000 / (sweeps_per_block * 144)
        days_17m_20 = days_17m_100 / 0.20
        days_160m_100 = 160_000_000 / (sweeps_per_block * 144)
        rows.append({
            "profile": p.code,
            "witness_B": p.witness_bytes,
            "tx_wu": tx_wu,
            "tps": round(tps, 2),
            "block_MB": round(raw_block_bytes / 1e6, 2),
            "archive_TB_yr": round(archive_tb_yr, 3),
            "egress_Mbps_8peers": round(egress_mbps, 2),
            "days_17m_100pct": round(days_17m_100, 1),
            "days_17m_20pct": round(days_17m_20, 1),
            "days_160m_100pct": round(days_160m_100, 1),
        })
    return rows

def model_evm_l1():
    """General-Purpose EVM L1 (Ethereum Fusaka late-2026): 60M gas limit, 12s slot, EIP-7623 floor (40 gas/nonzero B)."""
    gas_limit = 60_000_000
    slot_sec = 12
    slots_per_day = SECONDS_PER_DAY / slot_sec  # 7,200
    slots_per_year = SECONDS_PER_YEAR / slot_sec  # 2,628,000
    base_bytes = 110
    rows = []
    for p in PROFILES:
        if p.code == "classical":
            # Native ECDSA EOA: 65B sig (pk recovered via ecrecover), 21,000 intrinsic gas
            sig_wire = 65
            tx_gas = 21_000
        else:
            sig_wire = p.witness_bytes
            # EIP-7623: max(16 * bytes + exec_gas, 40 * bytes) + 21,000
            standard_cost = 16 * sig_wire + p.evm_verify_gas
            floor_cost = 40 * sig_wire
            tx_gas = 21_000 + max(standard_cost, floor_cost)
        tx_per_slot = gas_limit // tx_gas
        tps = tx_per_slot / slot_sec
        raw_slot_bytes = tx_per_slot * (base_bytes + sig_wire)
        archive_tb_yr = (raw_slot_bytes * slots_per_year) / 1e12
        # Validator gossip egress (8 mesh peers in gossipsub)
        egress_mbps = (raw_slot_bytes * 8 * 8) / (slot_sec * 1e6)
        # Migration queue: 50M active/exposed EOAs (out of ~215M non-empty wallets)
        days_50m_100 = 50_000_000 / (tx_per_slot * slots_per_day)
        days_50m_20 = days_50m_100 / 0.20
        rows.append({
            "profile": p.code,
            "wire_auth_B": sig_wire,
            "tx_gas": tx_gas,
            "tps": round(tps, 2),
            "slot_KB": round(raw_slot_bytes / 1e3, 1),
            "archive_TB_yr": round(archive_tb_yr, 2),
            "egress_Mbps_8peers": round(egress_mbps, 2),
            "days_50m_100pct": round(days_50m_100, 1),
            "days_50m_20pct": round(days_50m_20, 1),
        })
    return rows

def model_high_tps_l1():
    """High-Throughput Parallel L1 (Solana-like): 1,500 target non-vote TPS, 1 Gbps NIC cap analysis."""
    target_tps = 1_500
    base_bytes = 180
    fec_mult = 2.0        # Reed-Solomon coding shreds (~2x data)
    turbine_fanout = 10   # Leader root fanout peers
    nic_cap_mbps = 1_000.0  # 1 Gbps validator floor
    rows = []
    for p in PROFILES:
        auth_bytes = 96 if p.code == "classical" else p.witness_bytes
        tx_bytes = base_bytes + auth_bytes
        raw_mbps = (target_tps * tx_bytes * 8) / 1e6
        egress_mbps_at_1500 = raw_mbps * fec_mult * turbine_fanout
        # Effective TPS sustainable under 1 Gbps leader egress cap
        tps_at_1gbps = min(target_tps, (nic_cap_mbps * 1e6) / (tx_bytes * 8 * fec_mult * turbine_fanout))
        archive_tb_yr_at_1500 = (target_tps * tx_bytes * SECONDS_PER_YEAR) / 1e12
        # Migration queue: 50M active accounts at sustainable TPS
        days_50m_100 = 50_000_000 / (tps_at_1gbps * SECONDS_PER_DAY)
        days_50m_20 = days_50m_100 / 0.20
        rows.append({
            "profile": p.code,
            "tx_bytes": tx_bytes,
            "egress_Mbps_at_1500tps": round(egress_mbps_at_1500, 1),
            "tps_under_1gbps_cap": round(tps_at_1gbps, 1),
            "archive_TB_yr_at_1500tps": round(archive_tb_yr_at_1500, 1),
            "days_50m_100pct": round(days_50m_100, 2),
            "days_50m_20pct": round(days_50m_20, 1),
        })
    return rows

def model_l2_rollups():
    """L2 Rollups on Ethereum Fusaka DA: 14 target blobs/slot x 131,072 B / 12s = 152,917 B/s."""
    da_bytes_per_sec = (14 * 131_072) / 12.0  # 152,917.33 B/s
    opt_base_payload = 55  # compressed non-sig EVM tx payload (Celestia Dec 2026: 120B total = 55B + 65B sig)
    zk_state_diff = 45     # compressed state diff per tx
    zk_proof_bytes = 100_000  # ~100 KB STARK validity proof per batch
    zk_batch_size = 4_000     # 4,000 txs per batch -> 25 B/tx amortized
    zk_da_per_tx = zk_state_diff + (zk_proof_bytes / zk_batch_size)  # 70 B/tx

    rows = []
    for p in PROFILES:
        sig_da = 65 if p.code == "classical" else p.witness_bytes
        opt_da = opt_base_payload + sig_da
        opt_tps = da_bytes_per_sec / opt_da
        zk_tps = da_bytes_per_sec / zk_da_per_tx
        advantage = zk_tps / opt_tps
        rows.append({
            "profile": p.code,
            "opt_da_B_per_tx": opt_da,
            "opt_tps": round(opt_tps, 1),
            "zk_da_B_per_tx": round(zk_da_per_tx, 1),
            "zk_tps": round(zk_tps, 1),
            "zk_advantage_x": round(advantage, 1),
        })
    return rows

def model_mitigations_ml_dsa_65():
    """Mitigation leverage waterfall starting from raw ML-DSA-65 (5,261B witness + 110B payload = 5,371B)."""
    raw_tx = 5_261 + 110
    # 1. Batching (10 transfers per signed tx)
    batched_per_transfer = (5_261 / 10.0) + 110  # 636.1 B
    # 2. On-chain Pubkey Registry (replaces 1,952B pk with 4B index; standalone mitigation on single tx)
    registry_tx = (3_309 + 4) + 110  # 3,423 B (36.3% total tx saving, 37.0% witness saving)
    registry_fn_dsa_saving_pct = (897 - 4) / 1_563 * 100  # 57.1% witness saving
    # 3. Block-level zk-STARK signature aggregation (100 KB proof / 1,000 txs = 100 B/tx auth + 110 B payload)
    stark_agg_tx = 100 + 110  # 210 B
    crossover_ml_dsa = math.ceil(100_000 / 5_261)  # 20 txs
    crossover_fn_dsa = math.ceil(100_000 / 1_563)  # 64 txs
    # 4. L2 Validity Rollup with Witness Stripping (45B state diff + 25B amortized STARK proof)
    l2_zk_da = 70.0
    # 5. Hybrid -> Pure PQ sunset saving
    hybrid_tx = 5_361 + 110
    sunset_saving_B = hybrid_tx - raw_tx  # 100 B
    return {
        "raw_ml_dsa_65_B": raw_tx,
        "batch_10x_B_per_transfer": round(batched_per_transfer, 1),
        "batch_10x_leverage": round(raw_tx / batched_per_transfer, 2),
        "registry_single_tx_B": registry_tx,
        "registry_ml_dsa_witness_saving_pct": round((1952 - 4) / 5261 * 100, 1),
        "registry_fn_dsa_witness_saving_pct": round(registry_fn_dsa_saving_pct, 1),
        "registry_100m_accounts_state_GB": round((100_000_000 * 1_952) / 1e9, 1),
        "stark_agg_1000tx_B": stark_agg_tx,
        "stark_agg_leverage": round(raw_tx / stark_agg_tx, 1),
        "stark_crossover_ml_dsa_txs": crossover_ml_dsa,
        "stark_crossover_fn_dsa_txs": crossover_fn_dsa,
        "l2_zk_witness_strip_B": l2_zk_da,
        "l2_zk_leverage": round(raw_tx / l2_zk_da, 1),
        "hybrid_sunset_saving_B": sunset_saving_B,
    }

if __name__ == "__main__":
    out = {
        "utxo_l1": model_utxo_l1(),
        "evm_l1": model_evm_l1(),
        "high_tps_l1": model_high_tps_l1(),
        "l2_rollups": model_l2_rollups(),
        "mitigations": model_mitigations_ml_dsa_65(),
    }
    print(json.dumps(out, indent=2))
