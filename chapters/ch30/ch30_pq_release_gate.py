#!/usr/bin/env python3
"""
Book 1 — Chapter 30: CI/CD Post-Quantum Release-Gate Evaluator
Evaluates 30 verifiable controls across 5 engineering domains for 3 release candidates.
Stdlib only; deterministic output for citation in Chapter 30.
"""
from dataclasses import dataclass
from typing import Dict, List, Tuple
import json
import sys

@dataclass(frozen=True)
class Control:
    control_id: str
    domain: str
    severity: str  # P0-BLOCKER, P1-HIGH, P2-ADVISORY
    title: str
    required_artifact: str

CONTROLS: List[Control] = [
    # Domain 1: Core Protocol & Consensus Engineering (6 controls)
    Control("D1-01", "Protocol & Consensus", "P0-BLOCKER", "Address & tx type versioning", "Protocol spec + wire-format test suite"),
    Control("D1-02", "Protocol & Consensus", "P0-BLOCKER", "FIPS 204/205 ctx domain separation", "Unit test proving cross-chain/cross-context rejection"),
    Control("D1-03", "Protocol & Consensus", "P0-BLOCKER", "Canonical encoding & malleability rejection", "Negative parser corpus + Wycheproof/CCTV pass"),
    Control("D1-04", "Protocol & Consensus", "P0-BLOCKER", "Witness-size gas metering & mempool DoS cap", "Mempool flood benchmark under 100% PQ tx load"),
    Control("D1-05", "Protocol & Consensus", "P0-BLOCKER", "P2P hybrid TLS (RFC 10024 X25519MLKEM768) anti-downgrade", "MITM downgrade simulation test report"),
    Control("D1-06", "Protocol & Consensus", "P1-HIGH",    "Hedged signing default & finality degradation bound", "Devnet latency/finality telemetry under 50% RTT spike"),

    # Domain 2: Cryptographic Implementation, Side-Channel & Test Vectors (6 controls)
    Control("D2-01", "Crypto & Side-Channel", "P0-BLOCKER", "Zero liboqs/prototype code in production consensus paths", "SBOM + cargo/go/ldd dependency graph gate"),
    Control("D2-02", "Crypto & Side-Channel", "P0-BLOCKER", "NIST ACVP + C2SP CCTV + Wycheproof full pass", "Signed CI test-vector report (incl. wrong-length sigs)"),
    Control("D2-03", "Crypto & Side-Channel", "P0-BLOCKER", "Constant-time verification (dudect + ctgrind/Valgrind)", "dudect |t|<4.5 report & zero ctgrind secret branches"),
    Control("D2-04", "Crypto & Side-Channel", "P0-BLOCKER", "Secret key & nonce zeroization in memory", "Compiler-barrier zeroize audit + core-dump scan"),
    Control("D2-05", "Crypto & Side-Channel", "P0-BLOCKER", "Pinned patched dependencies (circl>=v1.6.3, OpenSSL 3.5.9+)", "Lockfile CVE scan (GO-2026-4550 clean)"),
    Control("D2-06", "Crypto & Side-Channel", "P1-HIGH",    "Boundary/wrapper audit on formally verified crates (libcrux)", "Diff-fuzzing report across FFI/fallback paths"),

    # Domain 3: Wallets, Key Management, Stateful Safety & Hardware (6 controls)
    Control("D3-01", "Wallets, HSM & Stateful", "P0-BLOCKER", "Hardware TRNG / NIST SP 800-90A DRBG entropy health", "Startup health-test & entropy certification log"),
    Control("D3-02", "Wallets, HSM & Stateful", "P0-BLOCKER", "HD derivation domain separation for PQ key trees", "Deterministic cross-wallet vector test"),
    Control("D3-03", "Wallets, HSM & Stateful", "P0-BLOCKER", "Stateful HBS (XMSS/LMS) monotonic state & anti-rollback", "HSM NV-counter proof + snapshot-clone block test"),
    Control("D3-04", "Wallets, HSM & Stateful", "P1-HIGH",    "Hardware wallet SRAM & APDU chunking on real silicon", "Ledger ST33 (28-40 KiB) & Trezor MCU test log"),
    Control("D3-05", "Wallets, HSM & Stateful", "P1-HIGH",    "Clear-signing display of PQ tx & recipient hash", "Hardware UI verification video/checksum"),
    Control("D3-06", "Wallets, HSM & Stateful", "P2-ADVISORY","Cold-recovery & emergency key-rotation UX drill", "Timed tabletop recovery drill report (<30 min)"),

    # Domain 4: Smart Contracts, Precompiles, Bridges & ZK Verifiers (6 controls)
    Control("D4-01", "Contracts, Bridges & ZK", "P0-BLOCKER", "Zero hidden BN254/BLS12-381 wrappers in PQ/STARK rollups", "On-chain verifier bytecode & circuit dependency audit"),
    Control("D4-02", "Contracts, Bridges & ZK", "P0-BLOCKER", "Precompile gas-griefing & worst-case OOG bounds", "Adversarial call-depth & gas-cost fuzz report"),
    Control("D4-03", "Contracts, Bridges & ZK", "P0-BLOCKER", "VerifierRouter timelock & emergency pause invariants", "Formal invariant test + multisig timelock verification"),
    Control("D4-04", "Contracts, Bridges & ZK", "P0-BLOCKER", "Cross-chain replay protection (chain_id + ctx + address)", "Cross-chain replay exploit test suite"),
    Control("D4-05", "Contracts, Bridges & ZK", "P1-HIGH",    "Light-client PQ proof size & bridge finality cap", "Bridge relay bandwidth & gas-ceiling benchmark"),
    Control("D4-06", "Contracts, Bridges & ZK", "P2-ADVISORY","Upgradable crypto-agility registry for future FIPS 206", "Governance dry-run adding mock algorithm ID"),

    # Domain 5: Pre-Mainnet Chaos Drills, External Audit & Release Gate (6 controls)
    Control("D5-01", "Chaos, Audit & Gate", "P0-BLOCKER", "Shadow-fork 100% PQ-tx saturation stress test", "72-hour shadow-fork metrics (zero consensus split)"),
    Control("D5-02", "Chaos, Audit & Gate", "P0-BLOCKER", "Malformed witness differential fuzzing across clients", "48-hour multi-client fuzzer run (0 crashes/divergences)"),
    Control("D5-03", "Chaos, Audit & Gate", "P1-HIGH",    "Independent external PQC security audit sign-off", "Signed audit report (0 unresolved Critical/High)"),
    Control("D5-04", "Chaos, Audit & Gate", "P1-HIGH",    "Validator 50% latency-spike & partition recovery drill", "Chaos engineering report with bounded finality recovery"),
    Control("D5-05", "Chaos, Audit & Gate", "P2-ADVISORY","Public bug bounty scope updated for PQ primitives", "Live bounty policy URL + severity table"),
    Control("D5-06", "Chaos, Audit & Gate", "P2-ADVISORY","Reproducible build & signed release provenance (SLSA)", "Attestation hashes matching >=2 independent builders"),
]

WEIGHTS = {"P0-BLOCKER": 4, "P1-HIGH": 2, "P2-ADVISORY": 1}

def evaluate_candidate(name: str, target_env: str, failed_ids: List[str]) -> Dict:
    failed_set = set(failed_ids)
    max_score = sum(WEIGHTS[c.severity] for c in CONTROLS)
    earned = sum(WEIGHTS[c.severity] for c in CONTROLS if c.control_id not in failed_set)
    pct = round((earned / max_score) * 100, 1)

    p0_fails = [c for c in CONTROLS if c.control_id in failed_set and c.severity == "P0-BLOCKER"]
    p1_fails = [c for c in CONTROLS if c.control_id in failed_set and c.severity == "P1-HIGH"]
    p2_fails = [c for c in CONTROLS if c.control_id in failed_set and c.severity == "P2-ADVISORY"]

    if p0_fails:
        decision = "NO-GO / HARD BLOCK"
        allowed_scope = "BLOCKED (Not even public testnet until all P0 blockers are remediated)"
    elif p1_fails:
        if target_env == "TESTNET_BETA":
            decision = "CONDITIONAL GO (TESTNET / OPT-IN BETA ONLY)"
            allowed_scope = "Permitted on incentivized testnet / opt-in beta with value cap; MAINNET BLOCKED until P1 sign-off"
        else:
            decision = "NO-GO (MAINNET BLOCKED BY P1)"
            allowed_scope = "Must remediate all P1-HIGH items before mainnet tag"
    else:
        decision = "GO (MAINNET RELEASE APPROVED)"
        allowed_scope = "Cleared for production mainnet release with standard post-launch telemetry"

    domain_stats = {}
    for c in CONTROLS:
        d = domain_stats.setdefault(c.domain, {"total": 0, "passed": 0, "p0_fail": 0, "p1_fail": 0, "p2_fail": 0})
        d["total"] += 1
        if c.control_id not in failed_set:
            d["passed"] += 1
        else:
            if c.severity == "P0-BLOCKER":
                d["p0_fail"] += 1
            elif c.severity == "P1-HIGH":
                d["p1_fail"] += 1
            else:
                d["p2_fail"] += 1

    return {
        "candidate": name,
        "target_env": target_env,
        "total_controls": len(CONTROLS),
        "passed": len(CONTROLS) - len(failed_set),
        "failed": len(failed_set),
        "weighted_score": f"{earned}/{max_score} ({pct}%)",
        "p0_failures": [f"{c.control_id}: {c.title}" for c in p0_fails],
        "p1_failures": [f"{c.control_id}: {c.title}" for c in p1_fails],
        "p2_failures": [f"{c.control_id}: {c.title}" for c in p2_fails],
        "decision": decision,
        "allowed_scope": allowed_scope,
        "domain_stats": domain_stats,
    }

def main() -> int:
    sev_counts = {s: sum(1 for c in CONTROLS if c.severity == s) for s in WEIGHTS}
    max_score = sum(WEIGHTS[c.severity] for c in CONTROLS)
    print(f"=== Post-Quantum CI/CD Release-Gate Evaluator (Snapshot 2026-12-27) ===")
    print(f"Controls: {len(CONTROLS)} total | P0-BLOCKER: {sev_counts['P0-BLOCKER']} | P1-HIGH: {sev_counts['P1-HIGH']} | P2-ADVISORY: {sev_counts['P2-ADVISORY']} | Max Weighted Score: {max_score}\n")

    candidates = [
        ("Candidate A: L1-Mainnet-v4.2-PQ-RC1", "MAINNET", []),
        ("Candidate B: Premature-PQ-L1-v1.0-RC0", "MAINNET", [
            "D1-02", "D2-01", "D2-03", "D2-05", "D4-01", "D5-01", "D5-03"
        ]),
        ("Candidate C: Controlled-Testnet-OptIn-Beta-v0.9", "TESTNET_BETA", [
            "D3-04", "D5-03", "D5-05"
        ]),
    ]

    results = [evaluate_candidate(n, env, fails) for n, env, fails in candidates]
    for r in results:
        print(f"--- {r['candidate']} ({r['target_env']}) ---")
        print(f"Passed: {r['passed']}/{r['total_controls']} | Weighted Score: {r['weighted_score']}")
        print(f"P0 Fails: {len(r['p0_failures'])} | P1 Fails: {len(r['p1_failures'])} | P2 Fails: {len(r['p2_failures'])}")
        if r['p0_failures']:
            print("  P0-BLOCKER failures:", "; ".join(r['p0_failures']))
        if r['p1_failures']:
            print("  P1-HIGH failures:   ", "; ".join(r['p1_failures']))
        if r['p2_failures']:
            print("  P2-ADVISORY fails:  ", "; ".join(r['p2_failures']))
        print(f"DECISION: {r['decision']}")
        print(f"SCOPE:    {r['allowed_scope']}\n")

    # Sanity assertions
    assert results[0]["decision"].startswith("GO")
    assert results[1]["decision"] == "NO-GO / HARD BLOCK"
    assert results[2]["decision"].startswith("CONDITIONAL GO")
    return 0

if __name__ == "__main__":
    sys.exit(main())
