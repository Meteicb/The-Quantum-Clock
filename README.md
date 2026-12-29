# The Quantum Clock

Companion repository for ***The Quantum Clock: Next-Generation Post-Quantum Blockchains*** by **Mete Altinkaya**.

This repository holds the executable models, captured outputs, figure manifests, change history, and scientific errata that accompany the book. Each chapter of the book carries a QR code that opens the matching folder below.

Data snapshot: 27 December 2026.

> **Living Updates & Scientific Errata:** annual updates and confirmed corrections are published on the [Living Updates & Scientific Errata](LIVING-UPDATES.md) page.

## How to run the scripts

All scripts use Python 3 and only the standard library.

```bash
git clone https://github.com/Meteicb/The-Quantum-Clock.git
cd The-Quantum-Clock/chapters/ch31
python3 ch31_quantum_repricing_model.py
```

Each script folder also contains `sample_output.txt`, the captured output of the reference run, so results can be compared without re-running.

The Chapter 31 scenario model is an illustrative stress-test and risk-budgeting tool. Its shock multipliers and weights are scenario assumptions, not econometric estimates, and it is not a price forecast or investment advice.

## Chapter index

| Chapter | Title | Part | Code |
|---|---|---|---|
| [1](chapters/ch01/) | What Is Quantum Physics and the Quantum Itself? | Part I - Understanding the Quantum World | - |
| [2](chapters/ch02/) | What Is Quantum Computing? | Part I - Understanding the Quantum World | - |
| [3](chapters/ch03/) | Benefits and Risks of Quantum Computing | Part I - Understanding the Quantum World | - |
| [4](chapters/ch04/) | The Quantum Moment | Part II - The Quantum Threat to Blockchain Cryptography | - |
| [5](chapters/ch05/) | The Cryptography Blockchains Rely On | Part II - The Quantum Threat to Blockchain Cryptography | - |
| [6](chapters/ch06/) | Keys, Addresses, and Exposure | Part II - The Quantum Threat to Blockchain Cryptography | - |
| [7](chapters/ch07/) | How Quantum Computers Break It | Part II - The Quantum Threat to Blockchain Cryptography | - |
| [8](chapters/ch08/) | Families of Post-Quantum Cryptography | Part III - Post-Quantum Cryptography | - |
| [9](chapters/ch09/) | Key Encapsulation with ML-KEM and HQC | Part III - Post-Quantum Cryptography | - |
| [10](chapters/ch10/) | Lattice Signatures: ML-DSA and FN-DSA | Part III - Post-Quantum Cryptography | - |
| [11](chapters/ch11/) | Hash-Based Signatures: SLH-DSA, LMS, and XMSS | Part III - Post-Quantum Cryptography | - |
| [12](chapters/ch12/) | Cryptographic Trade-offs for Blockchains | Part III - Post-Quantum Cryptography | - |
| [13](chapters/ch13/) | Anatomy of a Post-Quantum Layer 1 | Part IV - Building a Post-Quantum Blockchain from Scratch | - |
| [14](chapters/ch14/) | Accounts, Addresses, and Transactions | Part IV - Building a Post-Quantum Blockchain from Scratch | - |
| [15](chapters/ch15/) | Blocks, State, and Network Propagation | Part IV - Building a Post-Quantum Blockchain from Scratch | `ch15_block_propagation_budget.py` |
| [16](chapters/ch16/) | Consensus, Validators, and Randomness | Part IV - Building a Post-Quantum Blockchain from Scratch | `ch16_consensus_guard.py` |
| [17](chapters/ch17/) | Smart Contracts, Precompiles, and Layer 2 | Part IV - Building a Post-Quantum Blockchain from Scratch | - |
| [18](chapters/ch18/) | Bridges, Oracles, Custody Infrastructure, and Wallets | Part IV - Building a Post-Quantum Blockchain from Scratch | `ch18_pq_wallet_hd_envelope.py` |
| [19](chapters/ch19/) | Crypto-Agility and Hybrid Signatures | Part V - Migration Strategies and Playbooks | `ch19_hybrid_combiner.py` |
| [20](chapters/ch20/) | Wallets, Custody, and Key Rotation | Part V - Migration Strategies and Playbooks | `ch20_custody_sweep_planner.py` |
| [21](chapters/ch21/) | Forks, Dormant Coins, and Governance | Part V - Migration Strategies and Playbooks | `ch21_sunset_fork_simulator.py` |
| [22](chapters/ch22/) | State Size, Bandwidth, and Throughput Trade-offs | Part V - Migration Strategies and Playbooks | `ch22_tps_migration_model.py` |
| [23](chapters/ch23/) | Operational Migration Playbooks | Part V - Migration Strategies and Playbooks | `ch23_cbom_migration_gate.py` |
| [24](chapters/ch24/) | A Chain Readiness Assessment Rubric | Part VI - Case Studies: The Blockchain Industry, Chain by Chain | `ch24_readiness_rubric.py` |
| [25](chapters/ch25/) | Case Study: Bitcoin | Part VI - Case Studies: The Blockchain Industry, Chain by Chain | `ch25_bitcoin_p2mr_inspector.py` |
| [26](chapters/ch26/) | Case Study: Ethereum | Part VI - Case Studies: The Blockchain Industry, Chain by Chain | `ch26_ethereum_pq_model.py` |
| [27](chapters/ch27/) | Case Study: Chains with Post-Quantum Capabilities | Part VI - Case Studies: The Blockchain Industry, Chain by Chain | `ch27_pq_chains_audit.py` |
| [28](chapters/ch28/) | Case Study: Custody, Exchanges, and Institutions | Part VI - Case Studies: The Blockchain Industry, Chain by Chain | `ch28_institutional_custody_model.py` |
| [29](chapters/ch29/) | A Practical Builder's Guide | Part VII - Action, Strategy, and Roadmap | `ch29_builder_stack_selector.py` |
| [30](chapters/ch30/) | Checklists for Protocols and Developers | Part VII - Action, Strategy, and Roadmap | `ch30_pq_release_gate.py` |
| [31](chapters/ch31/) | The Investor and Strategist View (2026-2030) | Part VII - Action, Strategy, and Roadmap | `ch31_quantum_repricing_model.py` |
| [32](chapters/ch32/) | Roadmap to 2030 and Beyond | Part VII - Action, Strategy, and Roadmap | `ch32_roadmap_critical_path.py` |

## Repository layout

- `chapters/ch01` ... `chapters/ch32`: per-chapter README, scripts, sample outputs, and diagram manifests
- `CHANGELOG.md`: release history
- `LIVING-UPDATES.md`: Living Updates & Scientific Errata page (baseline snapshot, annual updates, update log)
- `ERRATA.md`: scientific corrections and how to submit one
- `LICENSE`: MIT license for the code

## License

The code in this repository is released under the MIT License. The text and figures of the book remain the copyright of the author.
