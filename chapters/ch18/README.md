# Chapter 18: Bridges, Oracles, Custody Infrastructure, and Wallets

Part IV - Building a Post-Quantum Blockchain from Scratch

Companion material for this chapter of *The Quantum Clock: Next-Generation Post-Quantum Blockchains* by Mete Altinkaya.

## Code

- `ch18_pq_wallet_hd_envelope.py` - Hardened post-quantum HD seed derivation, watch-only address pool, and hardware signing envelope checks printed in Chapter 18.
- Run with `python3 ch18_pq_wallet_hd_envelope.py` (Python 3, standard library only).
- `sample_output.txt` - captured output of the reference run (snapshot date: 27 December 2026).

Expected output: a watch-only pool of 1,000 address hashes (32,000 bytes), followed
by one dictionary per algorithm (ML-DSA-65, FN-DSA-512, SLH-DSA-128s, XMSS-SHA2_20)
with the signed-envelope size, short-APDU chunk count, animated-QR frame count,
whether the streaming implementation fits a 32 KB Secure Element, and warnings.

## Diagrams

See [`diagrams/`](diagrams/).

## Corrections

See the repository [ERRATA.md](../../ERRATA.md) for scientific corrections and how to report an issue.
