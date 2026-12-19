# BCE Master Roadmap | BCE-024 Windows delivery completion

Historical R01–R10, BCE-017–022, BCE-023 A/B and R2/R2.1 evidence remain
immutable. Base `ed771ef6`. This increment builds a product, it does not add
research claims.

| Track | State after BCE-024 | Next observation |
|---|---|---|
| R01–R03 historical research | unchanged, no new evidence | only if a material question reappears |
| R04/R05 RSM/SPARK/HDC | unchanged; approximate association stays non-authoritative | equal-memory baselines remain open |
| R06 addressable memory | 1024-cell store in reference and native engines; navigation pages shipped | general semantic abstraction still not demonstrated |
| R07 composition/imagination | one-step verified composition + bounded what-if, shipped in the interface | search-generated planning remains open |
| R08 plasticity/truth maintenance | macro admission, dependency cascade, restore, logical bundle export/import shipped | nested synthesis, broad generalization open |
| R09 native engine | Rust engine compiled with static CRT for the Windows package, parity self-test in the receipt | long-run and resource-cap evidence on Windows |
| R10 JARVIS | not integrated | separate authorization and fair baselines |
| Product/delivery | **BCE-024**: one-file per-user offline installer, qualified in scope | physical desktop test, independent review, signing |

## What closed

* BCE-023's "exact distribution qualification still required": the installer is
  now built from pinned sources, verified file by file, and exercised on a real
  Windows x64 runner (install, verify, engine self-tests, tamper refusal,
  uninstall/reinstall, workspace preservation).
* The R1 DLL blocker: the setup executable and the Rust engine no longer depend on
  redistributable VCRUNTIME files; the payload still carries the interpreter's own
  official runtime files.

## What remains, explicitly

1. Physical Windows 11 interactive test with real Defender/SmartScreen conditions.
2. Independent review of the installer and the claim set.
3. Code signing and a completed third-party license clearance review.
4. Soak/concurrency/power-loss boundaries, and any performance statement.
5. A decision on public binary distribution, which the repository does not grant
   by publishing source.

Budget: one dispatched Windows job, capped at 15 minutes at the documented
$0.010/min Windows rate (about $0.15 if fully billable); no artifact storage
beyond the run retention plus a small build branch. No retries without a new
approval.
