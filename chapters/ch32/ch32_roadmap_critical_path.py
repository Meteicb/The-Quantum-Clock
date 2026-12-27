#!/usr/bin/env python3
"""
Book 1 — Chapter 32: 2027-2035 Post-Quantum Roadmap Critical-Path & Dependency Simulator
Snapshot Date: 2026-12-27 (UTC+4)
Standard library only. Models earliest finish, critical path, and slack/deficit
relative to the 2030-12-31 (48m) and 2035-12-31 (108m) hard regulatory/standards cliffs.
"""

from dataclasses import dataclass
from typing import Dict, List, Tuple

START_YEAR = 2027
START_MONTH = 1  # Month 0 = 2027-01
CLIFF_2030_M = 48   # 2030-12-31 (NIST IR 8547 112-bit deprecation, MAS/HKMA critical systems, CNSA 2.0 legacy phase-out)
CLIFF_2031_M = 60   # 2031-12-31 (CNSSP 15 CNSA 2.0 mandatory use, UK NCSC high-priority systems)
CLIFF_2035_M = 108  # 2035-12-31 (NIST IR 8547 disallowance, EU/UK NCSC full transition)


@dataclass(frozen=True)
class Task:
    tid: str
    label: str
    duration_m: int
    deps: Tuple[str, ...]


def month_to_ym(m: int) -> str:
    total = (START_YEAR * 12 + (START_MONTH - 1)) + m
    year = total // 12
    month = (total % 12) + 1
    return f"{year:04d}-{month:02d}"


def solve_cpm(tasks: List[Task]) -> Tuple[int, List[str], Dict[str, Tuple[int, int]]]:
    task_map = {t.tid: t for t in tasks}
    es: Dict[str, int] = {}
    ef: Dict[str, int] = {}
    pred_crit: Dict[str, str] = {}

    # Topological order (tasks are already ordered)
    for t in tasks:
        if not t.deps:
            es[t.tid] = 0
            pred_crit[t.tid] = ""
        else:
            best_dep = max(t.deps, key=lambda d: ef[d])
            es[t.tid] = ef[best_dep]
            pred_crit[t.tid] = best_dep
        ef[t.tid] = es[t.tid] + t.duration_m

    end_task = max(tasks, key=lambda t: ef[t.tid])
    total_m = ef[end_task.tid]

    # Reconstruct critical path
    path: List[str] = []
    cur = end_task.tid
    while cur:
        path.append(cur)
        cur = pred_crit[cur]
    path.reverse()

    schedule = {t.tid: (es[t.tid], ef[t.tid]) for t in tasks}
    return total_m, path, schedule


def build_scenarios() -> Dict[str, Dict[str, List[Task]]]:
    return {
        "BTC_CUSTODY": {
            "nominal": [
                Task("HSM_GA", "FIPS 140-3 L3 PQC HSM GA", 14, ()),
                Task("L1_SPEC", "BIP-360/P2MR + PQ Sig Spec Freeze", 15, ()),
                Task("L1_FORK", "Bitcoin Soft-Fork Activation", 12, ("L1_SPEC",)),
                Task("CUSTODY_INT", "Custodian MPC/HSM Firmware & Audit", 10, ("HSM_GA", "L1_SPEC")),
                Task("VAULT_SWEEP", "Cold-Vault UTXO Sweep (4 MWU Fee Discipline)", 9, ("CUSTODY_INT", "L1_FORK")),
            ],
            "delayed": [
                Task("HSM_GA", "FIPS 140-3 L3 PQC HSM GA (+6m slip)", 20, ()),
                Task("L1_SPEC", "BIP-360/P2MR + PQ Sig Spec Freeze (+12m)", 27, ()),
                Task("L1_FORK", "Bitcoin Soft-Fork Activation (+6m)", 18, ("L1_SPEC",)),
                Task("CUSTODY_INT", "Custodian MPC/HSM Firmware & Audit", 12, ("HSM_GA", "L1_SPEC")),
                Task("VAULT_SWEEP", "Cold-Vault UTXO Sweep (Congested Mempool)", 12, ("CUSTODY_INT", "L1_FORK")),
            ],
        },
        "ETH_STAKER": {
            "nominal": [
                Task("HSM_GA", "FIPS 140-3 L3 PQC HSM GA", 14, ()),
                Task("L1_SPEC", "EIP-8141/8560 + PQ Orbit Spec Lock", 10, ()),
                Task("L1_FORK", "Ethereum Hegota/Izar Mainnet Activation", 10, ("L1_SPEC",)),
                Task("CUSTODY_INT", "Smart-Account & Validator HSM Integration", 8, ("HSM_GA", "L1_SPEC")),
                Task("VAULT_SWEEP", "Validator Credential & Vault Migration", 6, ("CUSTODY_INT", "L1_FORK")),
            ],
            "delayed": [
                Task("HSM_GA", "FIPS 140-3 L3 PQC HSM GA (+6m slip)", 20, ()),
                Task("L1_SPEC", "EIP-8141/8560 + PQ Orbit Spec Lock (+10m)", 20, ()),
                Task("L1_FORK", "Ethereum Hegota/Izar Activation (+8m)", 18, ("L1_SPEC",)),
                Task("CUSTODY_INT", "Smart-Account & Validator HSM Integration", 10, ("HSM_GA", "L1_SPEC")),
                Task("VAULT_SWEEP", "Validator Credential & Vault Migration", 9, ("CUSTODY_INT", "L1_FORK")),
            ],
        },
        "AGILE_L1_ROLLUP": {
            "nominal": [
                Task("HSM_GA", "FIPS 140-3 L3 PQC HSM GA", 14, ()),
                Task("L1_FORK", "Native PQ / AA Protocol Upgrade", 9, ()),
                Task("CUSTODY_INT", "Custodian SDK & Key-Ceremony Integration", 7, ("HSM_GA", "L1_FORK")),
                Task("VAULT_SWEEP", "Account & Treasury Cutover", 4, ("CUSTODY_INT",)),
            ],
            "delayed": [
                Task("HSM_GA", "FIPS 140-3 L3 PQC HSM GA (+6m slip)", 20, ()),
                Task("L1_FORK", "Native PQ / AA Protocol Upgrade (+6m)", 15, ()),
                Task("CUSTODY_INT", "Custodian SDK & Key-Ceremony Integration", 9, ("HSM_GA", "L1_FORK")),
                Task("VAULT_SWEEP", "Account & Treasury Cutover", 6, ("CUSTODY_INT",)),
            ],
        },
        "REGULATED_BANK": {
            "nominal": [
                Task("BOARD_PLAN", "MAS/HKMA Board Plan & Crypto Inventory", 12, ()),
                Task("HSM_GA", "FIPS 140-3 L3 PQC HSM & PKI Vendor GA", 14, ()),
                Task("CORE_INT", "Core Banking PKI, Custody & Rail Integration", 14, ("BOARD_PLAN", "HSM_GA")),
                Task("AUDIT_CUTOVER", "Parallel Hybrid Run & Supervisory Attestation", 6, ("CORE_INT",)),
            ],
            "delayed": [
                Task("BOARD_PLAN", "MAS/HKMA Board Plan & Crypto Inventory", 12, ()),
                Task("HSM_GA", "FIPS 140-3 L3 PQC HSM & PKI Vendor GA (+6m)", 20, ()),
                Task("CORE_INT", "Core Banking PKI, Custody & Rail Integration (+4m)", 18, ("BOARD_PLAN", "HSM_GA")),
                Task("AUDIT_CUTOVER", "Parallel Hybrid Run & Supervisory Attestation (+3m)", 9, ("CORE_INT",)),
            ],
        },
    }


def main() -> None:
    scenarios = build_scenarios()
    print("=== BOOK 1 CH 32: 2027-2035 CRITICAL-PATH & DEPENDENCY SIMULATOR ===")
    print(f"Baseline Start: {START_YEAR}-{START_MONTH:02d} (Month 0)")
    print(f"Hard Cliffs: 2030-12 = {CLIFF_2030_M}m | 2031-12 = {CLIFF_2031_M}m | 2035-12 = {CLIFF_2035_M}m\n")

    header = f"{'Archetype':<18} {'Mode':<9} {'Finish(m)':>9} {'FinishDate':>11} {'vs 2030':>9} {'vs 2035':>9}  Critical Path"
    print(header)
    print("-" * len(header) + "-" * 30)

    for arch, modes in scenarios.items():
        for mode in ("nominal", "delayed"):
            total_m, cpath, sched = solve_cpm(modes[mode])
            slack_2030 = CLIFF_2030_M - total_m
            slack_2035 = CLIFF_2035_M - total_m
            s30 = f"{slack_2030:+d}m"
            s35 = f"{slack_2035:+d}m"
            print(f"{arch:<18} {mode:<9} {total_m:>9d} {month_to_ym(total_m):>11} {s30:>9} {s35:>9}  {' -> '.join(cpath)}")

    print("\n=== DETAILED TASK WINDOWS (NOMINAL vs DELAYED) ===")
    for arch, modes in scenarios.items():
        print(f"\n[{arch}]")
        for mode in ("nominal", "delayed"):
            total_m, cpath, sched = solve_cpm(modes[mode])
            print(f"  {mode.upper()} (Total {total_m}m -> {month_to_ym(total_m)}):")
            for t in modes[mode]:
                es, ef = sched[t.tid]
                star = "*" if t.tid in cpath else " "
                print(f"   {star} {t.tid:<13} {es:>2d}m..{ef:>2d}m ({month_to_ym(es)}..{month_to_ym(ef)})  {t.label}")


if __name__ == "__main__":
    main()
