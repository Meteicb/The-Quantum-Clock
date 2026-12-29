#!/usr/bin/env python3
"""
Chapter 15: Block, Propagation, Storage, and STARK-Aggregation Budget Simulator
Book 1: The Quantum Clock - Next-Generation Post-Quantum Blockchains (Mete Altinkaya)

For each signature scheme, computes at a configurable throughput:
  - raw block size and annual archive growth,
  - pruned-node disk (active state + rolling history window, EIP-4444 style),
  - naive gossip vs. BIP-152 compact-block relay bandwidth and serialization delay,
  - block-level STARK aggregation size and annual archive growth.

Byte constants follow FIPS 204, FIPS 205, BIP-152, and EIP-4444.
Python 3, standard library only.

Run:
    python3 ch15_block_propagation_budget.py
"""
from dataclasses import dataclass

SEC_PER_YEAR = 365 * 24 * 3600  # 31,536,000 seconds


@dataclass(frozen=True)
class PQScheme:
    name: str
    sig_bytes: int
    pubkey_bytes: int
    use_key_registry: bool = False  # Replace pubkey with 32B ID in tx

    @property
    def witness_bytes(self) -> int:
        pk_wire = 32 if self.use_key_registry else self.pubkey_bytes
        return self.sig_bytes + pk_wire


@dataclass(frozen=True)
class NetworkProfile:
    tps: int
    slot_sec: float = 12.0
    tx_body_bytes: int = 120
    fanout: int = 8
    uplink_mbps: float = 100.0
    compact_hit_rate: float = 0.95  # BIP-152 mempool hit rate
    history_window_days: float = 63.5  # EIP-4444 ~14,299 epochs
    active_state_gb: float = 120.0
    stark_proof_bytes: int = 100_000  # 100 KB block-level STARK proof


def analyze_budget(scheme: PQScheme, net: NetworkProfile) -> dict:
    tx_total = net.tx_body_bytes + scheme.witness_bytes
    tx_per_block = int(net.tps * net.slot_sec)
    raw_block_bytes = tx_per_block * tx_total

    # 1) Archive vs. Pruned storage (decimal TB / GB)
    annual_archive_tb = (tx_total * net.tps * SEC_PER_YEAR) / 1e12
    window_sec = net.history_window_days * 86_400
    # Pruned node keeps active state + non-witness body in rolling window
    pruned_window_gb = (net.tx_body_bytes * net.tps * window_sec) / 1e9
    pruned_disk_gb = net.active_state_gb + pruned_window_gb

    # 2) Naive gossip vs. BIP-152 Compact Block relay (6B short txid)
    compact_bytes = (tx_per_block * 6) + int(
        tx_per_block * (1.0 - net.compact_hit_rate) * tx_total
    )
    naive_mbps = (raw_block_bytes * 8 * net.fanout) / (net.slot_sec * 1e6)
    compact_mbps = (compact_bytes * 8 * net.fanout) / (net.slot_sec * 1e6)

    # Serialization delay across fanout on the given uplink (seconds)
    raw_tx_delay_s = (raw_block_bytes * 8 * net.fanout) / (net.uplink_mbps * 1e6)
    compact_tx_delay_s = (compact_bytes * 8 * net.fanout) / (net.uplink_mbps * 1e6)

    # 3) STARK-aggregated block comparison (body + 32B sender ID + proof)
    stark_block_bytes = tx_per_block * (net.tx_body_bytes + 32) + net.stark_proof_bytes
    blocks_per_year = SEC_PER_YEAR / net.slot_sec
    stark_annual_tb = (stark_block_bytes * blocks_per_year) / 1e12

    return {
        'scheme': scheme.name,
        'raw_block_mb': round(raw_block_bytes / 1e6, 2),
        'archive_tb_yr': round(annual_archive_tb, 2),
        'pruned_disk_gb': round(pruned_disk_gb, 1),
        'naive_fanout_mbps': round(naive_mbps, 1),
        'compact_fanout_mbps': round(compact_mbps, 1),
        'raw_delay_s': round(raw_tx_delay_s, 2),
        'compact_delay_s': round(compact_tx_delay_s, 2),
        'stark_archive_tb_yr': round(stark_annual_tb, 2),
        'stark_wins': stark_annual_tb < annual_archive_tb,
    }


if __name__ == '__main__':
    net = NetworkProfile(tps=500, slot_sec=12.0, uplink_mbps=100.0)
    candidates = [
        PQScheme('ECDSA/Ed25519', sig_bytes=64, pubkey_bytes=32),
        PQScheme('FN-DSA-512', sig_bytes=666, pubkey_bytes=897),
        PQScheme('ML-DSA-65 (Raw)', sig_bytes=3309, pubkey_bytes=1952),
        PQScheme('ML-DSA-65 (KeyReg)', sig_bytes=3309, pubkey_bytes=1952, use_key_registry=True),
        PQScheme('SLH-DSA-128s', sig_bytes=7856, pubkey_bytes=32),
    ]
    for c in candidates:
        print(analyze_budget(c, net))
