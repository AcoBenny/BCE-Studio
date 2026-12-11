# BCE Master Roadmap | BCE-022 hosted result

Original R01-R10 retained in ../CHECKPOINT.md and ../BCE-007_CHECKPOINT.md. Previous roadmap BCE-022/ROADMAP.md remains immutable.

- BCE-017–021: reference candidates preserved.
- BCE-022: actual locked Rust build and 3 runtime unit tests on both hosts. Linux full lifecycle parity PASS: 1024 cells, logical transfer 1024, 12 new entity queries, simulation, cascade, restoration and pre/postcommit recovery. Windows build and recovery PASS; native lifecycle HOLD at capacity expansion because supervisor returned incomplete job accounting. Exact sample missing, underlying cause unconfirmed. No claim Windows parity or capacity PASS. Linux native median 17.146 ms vs reference 5.029 ms; whole lifecycle 120.320 s vs 4.124 s on same runner. Native startup/IPC and repeated staging are plausible overhead, not isolated measurements. Optimize only against matched evidence, do not relax safety.
- Next: targeted Windows accounting diagnostics and validated correction, preserve Linux evidence. No new job without explicit budget approval. Historical R1 convergence adapter is a candidate reference, not already a product fix. Physical Windows/live browser and independent review remain HOLD.
- BCE-023: installer candidate after relevant Windows evidence; no promotion or JARVIS integration without owner approval. Separate BCE-016 gates and conversion research unchanged.
- Owner-reported monthly allocation $12, used $4.87, available $7.13; whether BCE-022 included unknown, conservative reserve leaves $6.89. Actual run billing not retrieved.
