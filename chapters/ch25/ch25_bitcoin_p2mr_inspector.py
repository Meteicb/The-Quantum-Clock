#!/usr/bin/env python3
"""
Book 1, Chapter 25 — Bitcoin P2TR vs. P2MR (BIP-360) Output-Script & Witness-Weight Inspector
Compares exact BIP-141 transaction weights, virtual sizes (vB), 4 MWU block capacity,
and Long-Range vs. Short-Range (mempool) quantum exposure across Bitcoin output types
and candidate post-quantum Tapleaf signature schemes (SHRINCS / FN-DSA / ML-DSA / SLH-DSA).
Snapshot date: December 27, 2026.
"""
from dataclasses import dataclass
import math

MAX_BLOCK_WEIGHT = 4_000_000   # BIP-141 consensus limit (4 MWU)
USABLE_BLOCK_WEIGHT = 3_999_000 # After ~1,000 WU header + coinbase tx
BLOCKS_PER_DAY = 144            # Target 10-minute cadence


def compact_size_len(n: int) -> int:
    if n < 0xFD:
        return 1
    if n <= 0xFFFF:
        return 3
    if n <= 0xFFFFFFFF:
        return 5
    return 9


def push_item_bytes(payload_len: int) -> int:
    """Witness stack item encoding: CompactSize(len) + payload."""
    return compact_size_len(payload_len) + payload_len


@dataclass(frozen=True)
class OutputProfile:
    name: str
    segwit_ver: str
    address_prefix: str
    spk_bytes: int
    script_sig_bytes: int
    witness_items: tuple[int, ...]  # byte length of each witness stack element
    long_range_exposed: str
    short_range_exposed: str
    notes: str

    def tx_weight_1in_2out(self, out_spk_bytes: int | None = None) -> tuple[int, int, int, int]:
        """Return (base_bytes, witness_bytes, weight_wu, vbytes) for a 1-input, 2-output spend."""
        out_spk = self.spk_bytes if out_spk_bytes is None else out_spk_bytes
        # Non-witness (base) serialization:
        # version(4) + vin_cnt(1) + [txid(32)+vout(4)+scriptSigLen+scriptSig+seq(4)]
        # + vout_cnt(1) + 2*[value(8)+spkLen+spk] + locktime(4)
        base_bytes = (
            4
            + 1
            + (32 + 4 + compact_size_len(self.script_sig_bytes) + self.script_sig_bytes + 4)
            + 1
            + 2 * (8 + compact_size_len(out_spk) + out_spk)
            + 4
        )
        if not self.witness_items:
            witness_bytes = 0
            weight_wu = base_bytes * 4
        else:
            # SegWit marker(1) + flag(1) + witness_item_count + each witness item
            witness_bytes = 2 + compact_size_len(len(self.witness_items)) + sum(
                push_item_bytes(n) for n in self.witness_items
            )
            weight_wu = base_bytes * 4 + witness_bytes
        vbytes = math.ceil(weight_wu / 4)
        return base_bytes, witness_bytes, weight_wu, vbytes


PROFILES: list[OutputProfile] = [
    OutputProfile(
        name="P2PK (2009 uncompressed)",
        segwit_ver="Legacy",
        address_prefix="(raw script)",
        spk_bytes=67,               # <65B uncompressed pk> OP_CHECKSIG
        script_sig_bytes=73,        # <72B DER ECDSA sig>
        witness_items=(),
        long_range_exposed="YES (permanent)",
        short_range_exposed="YES",
        notes="Satoshi/Patoshi era; raw 65B pubkey on-chain forever",
    ),
    OutputProfile(
        name="P2WPKH (SegWit v0)",
        segwit_ver="v0 (BIP-141)",
        address_prefix="bc1q",
        spk_bytes=22,               # OP_0 <20B HASH160(pk)>
        script_sig_bytes=0,
        witness_items=(72, 33),     # DER ECDSA sig + 33B compressed pk
        long_range_exposed="NO (unless reused)",
        short_range_exposed="YES (mempool)",
        notes="Hash-protected until first spend; reuse exposes pk permanently",
    ),
    OutputProfile(
        name="P2TR key-path (BIP-341)",
        segwit_ver="v1 (BIP-341)",
        address_prefix="bc1p",
        spk_bytes=34,               # OP_1 <32B tweaked x-only Q>
        script_sig_bytes=0,
        witness_items=(64,),        # 64B Schnorr sig
        long_range_exposed="YES (Q on-chain!)",
        short_range_exposed="YES (mempool)",
        notes="Taproot paradox: tweaked key Q exposed on-chain; Shor bypasses script tree",
    ),
    OutputProfile(
        name="P2MR classical (BIP-360, d=0)",
        segwit_ver="v2 (BIP-360)",
        address_prefix="bc1z",
        spk_bytes=34,               # OP_2 <32B Merkle root r>
        script_sig_bytes=0,
        witness_items=(64, 34, 1),  # 64B Schnorr + 34B Tapleaf(<32B pk> OP_CHECKSIG) + 1B control block (d=0)
        long_range_exposed="NO (protected)",
        short_range_exposed="YES (mempool)",
        notes="No key path; control block omits 32B internal key (1 + 32*m bytes)",
    ),
    OutputProfile(
        name="P2MR + SHRINCS stateful (BIP-363)",
        segwit_ver="v2 + PQ leaf",
        address_prefix="bc1z",
        spk_bytes=34,
        script_sig_bytes=0,
        witness_items=(548, 34, 1), # 548B compact stateful SHRINCS + 34B leaf(32B pk+op) + 1B ctrl
        long_range_exposed="NO (protected)",
        short_range_exposed="NO (SHA-256 PQ)",
        notes="Compact stateful mode (548B min); pure SHA-256 assumption",
    ),
    OutputProfile(
        name="P2MR + FN-DSA-512 (Falcon)",
        segwit_ver="v2 + PQ leaf",
        address_prefix="bc1z",
        spk_bytes=34,
        script_sig_bytes=0,
        witness_items=(666, 899, 1),# 666B sig + 899B leaf(897B pk+push+op) + 1B ctrl
        long_range_exposed="NO (protected)",
        short_range_exposed="NO (lattice PQ)",
        notes="Smallest stateless NIST scheme; complex floating-point signing",
    ),
    OutputProfile(
        name="P2MR + ML-DSA-65 (FIPS 204)",
        segwit_ver="v2 + PQ leaf",
        address_prefix="bc1z",
        spk_bytes=34,
        script_sig_bytes=0,
        witness_items=(3309, 1955, 1), # 3309B sig + 1955B leaf(1952B pk+push+op) + 1B ctrl
        long_range_exposed="NO (protected)",
        short_range_exposed="NO (lattice PQ)",
        notes="NIST primary stateless scheme; 5,264B combined sig+pk",
    ),
    OutputProfile(
        name="P2MR + SHRINCS stateless (BIP-363)",
        segwit_ver="v2 + PQ leaf",
        address_prefix="bc1z",
        spk_bytes=34,
        script_sig_bytes=0,
        witness_items=(5777, 34, 1),# 5777B stateless fallback + 34B leaf(32B pk+op) + 1B ctrl
        long_range_exposed="NO (protected)",
        short_range_exposed="NO (SHA-256 PQ)",
        notes="Stateless fallback (~26% smaller than comparable SLH-DSA)",
    ),
    OutputProfile(
        name="P2MR + SLH-DSA-128s (FIPS 205)",
        segwit_ver="v2 + PQ leaf",
        address_prefix="bc1z",
        spk_bytes=34,
        script_sig_bytes=0,
        witness_items=(7856, 34, 1),# 7856B sig + 34B leaf(32B pk+op) + 1B ctrl
        long_range_exposed="NO (protected)",
        short_range_exposed="NO (hash PQ)",
        notes="Conservative pure hash-based NIST standard; 17x smaller block cap vs P2WPKH",
    ),
]


def main() -> None:
    print("BITCOIN OUTPUT-SCRIPT & WITNESS-WEIGHT INSPECTOR (4 MWU BLOCK LIMIT)")
    print("=" * 112)
    header = f"{'Output / Scheme':<35} {'SPK':>4} {'Base':>5} {'Wit':>6} {'WU':>7} {'vB':>5} {'Tx/Blk':>7} {'TPS':>5}  {'Long-Range':<18} {'Short-Range'}"
    print(header)
    print("-" * 112)
    for p in PROFILES:
        base_b, wit_b, wu, vb = p.tx_weight_1in_2out()
        tx_per_blk = USABLE_BLOCK_WEIGHT // wu
        tps = tx_per_blk / 600.0
        print(
            f"{p.name:<35} {p.spk_bytes:>3}B {base_b:>4}B {wit_b:>5}B {wu:>7} {vb:>5} {tx_per_blk:>7,} {tps:>5.2f}  {p.long_range_exposed:<18} {p.short_range_exposed}"
        )

    print("-" * 112)
    # Compare P2TR vs P2MR classical overhead
    _, _, wu_tr, _ = PROFILES[2].tx_weight_1in_2out()
    _, _, wu_mr, _ = PROFILES[3].tx_weight_1in_2out()
    pct_diff = ((wu_mr - wu_tr) / wu_tr) * 100.0
    print(f"P2TR -> P2MR (classical, depth=0) weight delta: +{wu_mr - wu_tr} WU (+{pct_diff:.1f}%) to eliminate long-range key-path exposure.")
    # Compare P2WPKH vs SHRINCS stateful/stateless and SLH-DSA
    _, _, wu_wpkh, _ = PROFILES[1].tx_weight_1in_2out()
    _, _, wu_sh_st, _ = PROFILES[4].tx_weight_1in_2out()
    _, _, wu_sh_sl, _ = PROFILES[7].tx_weight_1in_2out()
    _, _, wu_slh, _ = PROFILES[8].tx_weight_1in_2out()
    print(f"Capacity ratios vs P2WPKH ({USABLE_BLOCK_WEIGHT // wu_wpkh:,} tx/blk):")
    print(f"  - P2MR + SHRINCS stateful  : {USABLE_BLOCK_WEIGHT // wu_sh_st:,} tx/blk ({(wu_wpkh/wu_sh_st)*100:.1f}% of P2WPKH capacity)")
    print(f"  - P2MR + SHRINCS stateless : {USABLE_BLOCK_WEIGHT // wu_sh_sl:,} tx/blk ({(wu_wpkh/wu_sh_sl)*100:.1f}% of P2WPKH capacity)")
    print(f"  - P2MR + SLH-DSA-128s      : {USABLE_BLOCK_WEIGHT // wu_slh:,} tx/blk ({(wu_wpkh/wu_slh)*100:.1f}% of P2WPKH capacity)")


if __name__ == "__main__":
    main()
