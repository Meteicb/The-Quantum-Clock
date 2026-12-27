"""
Book 1, Chapter 16 — Engineering Artifact:
1) PoS Post-Quantum Consensus Attestation & Quorum-Certificate Budget Calculator
2) Safe Stateful Hash-Based (XMSS/leanXMSS) Validator Signing State Machine
"""

from dataclasses import dataclass, field
from typing import Dict, Optional
import math


@dataclass(frozen=True)
class ConsensusProfile:
    name: str
    active_validators: int
    attesters_per_slot: int
    sig_bytes: int
    pk_bytes: int
    slot_seconds: float
    aggregated: bool
    fixed_proof_bytes: int = 0
    quorum_fraction: float = 1.0  # e.g. 2/3+1 for BFT QC

    def quorum_signers(self) -> int:
        if self.quorum_fraction < 1.0:
            return math.floor(self.attesters_per_slot * self.quorum_fraction) + 1
        return self.attesters_per_slot

    def per_slot_bytes(self) -> int:
        signers = self.quorum_signers()
        bitfield_bytes = math.ceil(self.attesters_per_slot / 8)
        if self.aggregated:
            return self.fixed_proof_bytes + bitfield_bytes
        return signers * self.sig_bytes + bitfield_bytes

    def bandwidth_kbps(self) -> float:
        return (self.per_slot_bytes() * 8) / (self.slot_seconds * 1000.0)


def run_budget_report() -> None:
    profiles = [
        ConsensusProfile(
            name="BLS12-381 Baseline (Ethereum)",
            active_validators=1_024_000,
            attesters_per_slot=32_000,
            sig_bytes=96,
            pk_bytes=48,
            slot_seconds=12.0,
            aggregated=True,
            fixed_proof_bytes=96,
        ),
        ConsensusProfile(
            name="BFT-150 Committee (FN-DSA-512)",
            active_validators=150,
            attesters_per_slot=150,
            sig_bytes=666,
            pk_bytes=897,
            slot_seconds=2.0,
            aggregated=False,
            quorum_fraction=2 / 3,
        ),
        ConsensusProfile(
            name="BFT-150 Committee (ML-DSA-65)",
            active_validators=150,
            attesters_per_slot=150,
            sig_bytes=3_309,
            pk_bytes=1_952,
            slot_seconds=2.0,
            aggregated=False,
            quorum_fraction=2 / 3,
        ),
        ConsensusProfile(
            name="Ethereum PQ Orbit (EIP-8558 Cap)",
            active_validators=6_144,
            attesters_per_slot=1_024,
            sig_bytes=1_894,
            pk_bytes=64,
            slot_seconds=12.0,
            aggregated=False,
        ),
        ConsensusProfile(
            name="Lean Consensus (leanXMSS + STARK)",
            active_validators=1_024_000,
            attesters_per_slot=32_000,
            sig_bytes=1_894,
            pk_bytes=64,
            slot_seconds=12.0,
            aggregated=True,
            fixed_proof_bytes=96_000,  # ~70-128 KB STARK range midpoint
        ),
        ConsensusProfile(
            name="Naive Unaggregated (32k ML-DSA-65)",
            active_validators=1_024_000,
            attesters_per_slot=32_000,
            sig_bytes=3_309,
            pk_bytes=1_952,
            slot_seconds=12.0,
            aggregated=False,
        ),
    ]

    print(f"{'Profile':<38} | {'Signers':>7} | {'Per-Slot':>11} | {'Rate (kbps)':>11}")
    print("-" * 78)
    for p in profiles:
        b = p.per_slot_bytes()
        size_str = f"{b/1_048_576:.2f} MB" if b >= 1_048_576 else f"{b/1024:.1f} KB"
        print(f"{p.name:<38} | {p.quorum_signers():>7} | {size_str:>11} | {p.bandwidth_kbps():>11.1f}")


@dataclass
class StatefulValidatorSignerGuard:
    """
    Operational anti-slashing & anti-key-reuse guard for stateful XMSS/leanXMSS
    validator keys. Enforces:
      1) Monotonic leaf index persisted BEFORE signing (simulated fsync).
      2) Strict equivocation check (never sign two different roots for one slot).
      3) Crash-recovery safety skip of K leaves to prevent backup-replay reuse.
      4) Proactive rotation warning before Merkle tree exhaustion.
    """
    tree_height: int
    safety_skip_on_recovery: int = 64
    rotation_warning_ratio: float = 0.85
    next_unused_leaf: int = 0
    signed_slots: Dict[int, str] = field(default_factory=dict)

    @property
    def max_leaves(self) -> int:
        return 1 << self.tree_height

    def authorize_slot_signature(self, slot: int, block_root: str) -> int:
        if slot in self.signed_slots:
            if self.signed_slots[slot] != block_root:
                raise RuntimeError(
                    f"SLASHING BLOCKED: Equivocation attempt at slot {slot} "
                    f"(existing={self.signed_slots[slot][:10]}, new={block_root[:10]})"
                )
            raise RuntimeError(f"REUSE BLOCKED: Slot {slot} already signed.")

        if slot < self.next_unused_leaf:
            raise RuntimeError(
                f"STATEFUL KEY REUSE BLOCKED: Requested leaf/slot {slot} < "
                f"persisted monotonic watermark {self.next_unused_leaf}."
            )

        if slot >= self.max_leaves:
            raise RuntimeError("KEY EXHAUSTED: Rotate to pre-registered hot XMSS key.")

        # CRITICAL: Persist new watermark to durable storage (fsync) BEFORE emitting signature
        self.next_unused_leaf = slot + 1
        self.signed_slots[slot] = block_root
        return slot

    def recover_after_unclean_shutdown(self) -> int:
        """Advance watermark by K leaves after crash/failover to avoid stale-state reuse."""
        self.next_unused_leaf = min(
            self.max_leaves, self.next_unused_leaf + self.safety_skip_on_recovery
        )
        return self.next_unused_leaf

    def needs_key_rotation(self) -> bool:
        return (self.next_unused_leaf / self.max_leaves) >= self.rotation_warning_ratio


if __name__ == "__main__":
    run_budget_report()
    guard = StatefulValidatorSignerGuard(tree_height=20, safety_skip_on_recovery=64)
    leaf = guard.authorize_slot_signature(slot=1000, block_root="0x9a4f1c2e8b")
    print(f"\nAuthorized leaf={leaf}, watermark={guard.next_unused_leaf}")
    new_wm = guard.recover_after_unclean_shutdown()
    print(f"Post-crash watermark after K=64 safety leap: {new_wm}")
