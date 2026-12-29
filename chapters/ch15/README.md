# Chapter 15: Blocks, State, and Network Propagation

Part IV - Building a Post-Quantum Blockchain from Scratch

Companion material for this chapter of *The Quantum Clock: Next-Generation Post-Quantum Blockchains* by Mete Altinkaya.

## Code

- `ch15_block_propagation_budget.py` - Block, propagation, storage, and STARK-aggregation budget simulator printed in Chapter 15.
- Run with `python3 ch15_block_propagation_budget.py` (Python 3, standard library only).
- `sample_output.txt` - captured output of the reference run (snapshot date: 27 December 2026).

Expected output: one dictionary per scheme (ECDSA/Ed25519, FN-DSA-512, ML-DSA-65 raw,
ML-DSA-65 with key registry, SLH-DSA-128s) for the default profile of 500 TPS,
12-second slots, and a 100 Mbps uplink. For raw ML-DSA-65 the reference run gives a
32.29 MB block, 84.85 TB/year of archive growth, a 20.66 s serialization delay to
8 peers, and 1.06 s with BIP-152 compact blocks; block-level STARK aggregation
brings annual archive growth to 2.66 TB.

## Diagrams

See [`diagrams/`](diagrams/).

## Corrections

See the repository [ERRATA.md](../../ERRATA.md) for scientific corrections and how to report an issue.
