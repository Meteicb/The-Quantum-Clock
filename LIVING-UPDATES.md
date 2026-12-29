# Living Updates & Scientific Errata

Official update page for ***The Quantum Clock: Next-Generation Post-Quantum Blockchains*** by **Mete Altinkaya**.

The book describes standards, networks, and roadmaps as they stood on a fixed date. This page keeps that record usable over time: it states the baseline, lists later changes, and explains how readers can report mistakes.

## Baseline snapshot

- **Snapshot date:** 27 December 2026.
- **Standards baseline:** NIST FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA), NIST SP 800-208 (LMS/XMSS), and the final NIST IR 8547, *Transition to Post-Quantum Cryptography Standards* (27 October 2026).
- **NIST IR 8547 timeline used throughout the book:** all quantum-vulnerable public-key algorithms (RSA, ECDSA, EdDSA, and Diffie-Hellman/MQV key establishment), at every key size and security strength, are deprecated after 2030 and disallowed after 2035. The November 2024 initial public draft had deprecated only the 112-bit strength after 2030; the final report removed that distinction. Separately, a few NIST symmetric standards at the 112-bit level are disallowed in 2030.
- **Chain readiness scores (Chapter 24):** dated 27 December 2026. Each score is backed by at least two independent sources, recorded in `chapters/ch24/ch24_readiness_rubric.py`.
- **Companion code:** every script in `chapters/` runs with Python 3 and the standard library only; each script folder includes the captured `sample_output.txt` of the reference run.

## How updates are published

1. **Annual review.** Once a year, and sooner if a major standard or network milestone changes, the baseline above is reviewed against primary sources.
2. **Update log.** Each review adds a dated entry to the log below, listing what changed, which chapter and section it affects, and the primary source.
3. **Scientific errata.** Confirmed corrections are also recorded in [ERRATA.md](ERRATA.md), and code or repository changes are noted in [CHANGELOG.md](CHANGELOG.md).
4. **Versioning.** Entries are tagged with the repository release in which they were published.

## Update log

| Date | Release | Chapter / section | Change | Primary source |
|---|---|---|---|---|
| 29 December 2026 | v1.1 | Chapters 28 and 32 | Clarified that the final NIST IR 8547 deprecates quantum-vulnerable public-key algorithms at all key sizes after 2030, consistent with Chapter 19. | [NIST IR 8547 (Final)](https://csrc.nist.gov/pubs/ir/8547/final) |
| 29 December 2026 | v1.1 | Chapters 15 and 18 | Added the runnable Python scripts printed in these chapters, with captured sample output. | This repository |
| 29 December 2026 | v1.1 | Chapter 24 | Recorded two independent sources for every scored chain in the scoring script. | Chapter 24 references |

## Reporting an issue

Readers, reviewers, and researchers can report a suspected error or an outdated statement by opening an issue at <https://github.com/Meteicb/The-Quantum-Clock/issues>. Please include:

- the chapter number and section heading,
- the sentence, table, figure, or script concerned,
- the proposed correction or update,
- a primary source link, where applicable.

Reports are reviewed against primary sources. Confirmed items are added to the update log above and to [ERRATA.md](ERRATA.md).
