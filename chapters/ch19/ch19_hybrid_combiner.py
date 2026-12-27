"""
Chapter 19 Engineering Artifact:
Non-Separable Composite Hybrid Signature Combiner & Policy Verifier
Modeled after RFC 10073 (Composite ML-DSA) M' = Prefix || Label || len(ctx) || ctx || PH(M).
Uses deterministic HMAC-SHA256 stand-ins for component sign/verify so the script runs
with zero external dependencies while faithfully demonstrating:
  1. Domain-bound composite message construction (Prefix + Label + ctx + PH(M))
  2. Policy evaluation: AND_HYBRID, OR_LEGACY_WINDOW, DUAL_PQ_AND, PURE_PQ
  3. Automated stripping/downgrade attack test: succeeds on naive concat, fails on composite.
"""
from __future__ import annotations
import hashlib
import hmac
import struct
from dataclasses import dataclass
from enum import Enum
from typing import Optional

RFC10073_PREFIX = b"CompositeAlgorithmSignatures2025"  # 32 ASCII bytes


class PolicyMode(Enum):
    AND_HYBRID = "AND_CLASSICAL_PLUS_PQ"
    OR_LEGACY_WINDOW = "OR_CLASSICAL_OR_PQ_TIMEBOUND"
    DUAL_PQ_AND = "AND_MLDSA_PLUS_SLHDSA"
    PURE_PQ = "PURE_MLDSA_ONLY"


@dataclass(frozen=True)
class ComponentKey:
    alg_name: str
    secret: bytes
    is_composite_only: bool = True


def _mock_sign(key: ComponentKey, msg: bytes, ctx: bytes = b"") -> bytes:
    """Stand-in signer binding algorithm name, optional FIPS 204 ctx, and message."""
    tag = key.alg_name.encode("ascii") + b"|" + struct.pack(">H", len(ctx)) + ctx + msg
    return hmac.new(key.secret, tag, hashlib.sha256).digest()


def _mock_verify(key: ComponentKey, msg: bytes, sig: bytes, ctx: bytes = b"") -> bool:
    expected = _mock_sign(key, msg, ctx=ctx)
    return hmac.compare_digest(expected, sig)


def build_composite_m_prime(label: bytes, message: bytes, ctx: bytes = b"") -> bytes:
    """RFC 10073 Section 2.2: M' := Prefix || Label || len(ctx) || ctx || PH(M)."""
    if len(ctx) > 255:
        raise ValueError("Context string exceeds 255-byte FIPS 204 / RFC 10073 limit.")
    ph_m = hashlib.sha512(message).digest()
    return RFC10073_PREFIX + label + bytes([len(ctx)]) + ctx + ph_m


def sign_naive_concat(sk_trad: ComponentKey, sk_pq: ComponentKey, message: bytes):
    """Anti-pattern: signs raw message independently with no composite domain binding."""
    return (_mock_sign(sk_trad, message), _mock_sign(sk_pq, message))


def sign_composite_rfc10073(
    sk_trad: ComponentKey,
    sk_pq: ComponentKey,
    label: bytes,
    message: bytes,
    ctx: bytes = b"",
):
    """Non-separable composite signer: both components sign M', PQ binds ctx=Label."""
    m_prime = build_composite_m_prime(label, message, ctx)
    sig_trad = _mock_sign(sk_trad, m_prime, ctx=b"")
    sig_pq = _mock_sign(sk_pq, m_prime, ctx=label)
    return (sig_trad, sig_pq)


def verify_policy(
    mode: PolicyMode,
    sk_trad: Optional[ComponentKey],
    sk_pq: Optional[ComponentKey],
    sk_pq2: Optional[ComponentKey],
    label: bytes,
    message: bytes,
    sig_trad: Optional[bytes],
    sig_pq: Optional[bytes],
    sig_pq2: Optional[bytes] = None,
    ctx: bytes = b"",
    current_block: int = 0,
    or_sunset_block: int = 0,
) -> tuple[bool, str]:
    """Evaluates signature verification under strict algorithm-agile policy gates."""
    if mode == PolicyMode.AND_HYBRID:
        if not (sk_trad and sk_pq and sig_trad and sig_pq):
            return False, "REJECT: AND policy requires both classical and PQ signatures."
        m_prime = build_composite_m_prime(label, message, ctx)
        ok_t = _mock_verify(sk_trad, m_prime, sig_trad, ctx=b"")
        ok_q = _mock_verify(sk_pq, m_prime, sig_pq, ctx=label)
        return (ok_t and ok_q), f"AND_HYBRID -> trad={ok_t}, pq={ok_q}"

    if mode == PolicyMode.OR_LEGACY_WINDOW:
        if current_block > or_sunset_block:
            return False, f"REJECT: OR window expired at block {or_sunset_block}."
        ok_t = bool(sk_trad and sig_trad and _mock_verify(sk_trad, message, sig_trad))
        ok_q = bool(sk_pq and sig_pq and _mock_verify(sk_pq, message, sig_pq))
        return (ok_t or ok_q), f"OR_WINDOW(active) -> trad={ok_t}, pq={ok_q} [NOT QUANTUM-SAFE]"

    if mode == PolicyMode.DUAL_PQ_AND:
        if not (sk_pq and sk_pq2 and sig_pq and sig_pq2):
            return False, "REJECT: Dual-PQ AND requires both lattice and hash-based sigs."
        m_prime = build_composite_m_prime(label, message, ctx)
        ok_1 = _mock_verify(sk_pq, m_prime, sig_pq, ctx=label)
        ok_2 = _mock_verify(sk_pq2, m_prime, sig_pq2, ctx=label)
        return (ok_1 and ok_2), f"DUAL_PQ_AND -> ml_dsa={ok_1}, slh_dsa={ok_2}"

    if mode == PolicyMode.PURE_PQ:
        if not (sk_pq and sig_pq):
            return False, "REJECT: Pure PQ signature missing."
        ok_q = _mock_verify(sk_pq, message, sig_pq, ctx=ctx)
        return ok_q, f"PURE_PQ -> ml_dsa={ok_q}"

    return False, "REJECT: Unknown policy."


def run_stripping_attack_demo() -> None:
    tx = b"tx:transfer:1000_ICB:to:0x9f3a...d12"
    label = b"COMPSIG-MLDSA65-ECDSA-P256-SHA512"
    sk_ecdsa = ComponentKey("ECDSA-P256", b"ecdsa-secret-key-01")
    sk_mldsa = ComponentKey("ML-DSA-65", b"mldsa-secret-key-01")
    sk_slhdsa = ComponentKey("SLH-DSA-SHA2-128s", b"slhdsa-secret-key-01")

    # 1. Naive concatenation -> Attacker strips PQ sig and replays ECDSA sig standalone
    naive_trad, _naive_pq = sign_naive_concat(sk_ecdsa, sk_mldsa, tx)
    stripped_naive_ok = _mock_verify(sk_ecdsa, tx, naive_trad)
    print(f"[ATTACK 1] Strip PQ from NAIVE concat -> standalone ECDSA accepts? {stripped_naive_ok}")

    # 2. RFC 10073 domain-bound composite -> Attacker strips PQ sig and replays ECDSA sig
    comp_trad, comp_pq = sign_composite_rfc10073(sk_ecdsa, sk_mldsa, label, tx)
    stripped_comp_trad_ok = _mock_verify(sk_ecdsa, tx, comp_trad)
    stripped_comp_pq_ok = _mock_verify(sk_mldsa, tx, comp_pq, ctx=b"")
    print(f"[ATTACK 2] Strip PQ from COMPOSITE -> standalone ECDSA accepts?  {stripped_comp_trad_ok}")
    print(f"[ATTACK 3] Strip Trad from COMPOSITE -> standalone ML-DSA accepts? {stripped_comp_pq_ok}")

    # 3. Legitimate composite AND verification succeeds
    ok_and, msg_and = verify_policy(
        PolicyMode.AND_HYBRID, sk_ecdsa, sk_mldsa, None, label, tx, comp_trad, comp_pq
    )
    print(f"[VERIFY 4] Legitimate Composite AND: {ok_and} ({msg_and})")

    # 4. Expired OR policy gate automatically blocks downgrade
    ok_or_exp, msg_or_exp = verify_policy(
        PolicyMode.OR_LEGACY_WINDOW, sk_ecdsa, sk_mldsa, None, label, tx,
        naive_trad, None, current_block=25_000_001, or_sunset_block=25_000_000
    )
    print(f"[VERIFY 5] Post-sunset OR fallback: {ok_or_exp} ({msg_or_exp})")

    # 5. Dual-PQ AND (ML-DSA + SLH-DSA) for high-value treasury
    dual_label = b"COMPSIG-MLDSA65-SLHDSA128S-SHA512"
    m_prime_dual = build_composite_m_prime(dual_label, tx)
    s_ml = _mock_sign(sk_mldsa, m_prime_dual, ctx=dual_label)
    s_slh = _mock_sign(sk_slhdsa, m_prime_dual, ctx=dual_label)
    ok_dual, msg_dual = verify_policy(
        PolicyMode.DUAL_PQ_AND, None, sk_mldsa, sk_slhdsa, dual_label, tx, None, s_ml, s_slh
    )
    print(f"[VERIFY 6] Dual-PQ AND (Treasury): {ok_dual} ({msg_dual})")


if __name__ == "__main__":
    run_stripping_attack_demo()
