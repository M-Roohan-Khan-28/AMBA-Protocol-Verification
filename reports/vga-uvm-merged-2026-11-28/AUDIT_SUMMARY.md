# VGA capture byte verification

**PASS; actual audit process exit 0.**

Audited immutable evidence content: `215f7e3958b46eb36dfd7fde09f0d607d35ee400`.
Executed implementation source: `cfa22d34d5a14caf25c6ffc0e613c6d6264f1fbd`.
Runner and inventory last-change revision: `20c9eaa4d79209fb46323451be0783f1d8fe6df2`.
Retained executable DUT: `8e257d11b1964fe82d4d4f3c3192b6a315d3b93d`.

- 470 report Git blobs matched the publication worktree and an independent clean detached checkout with `core.autocrlf=false`.
- 450 original capture files matched those blobs and the recorded staging hashes. Packaging had separately re-read staging; this audit did not re-read the staging directory.
- 66/66 certificate-verified public raw downloads matched, including all 25 nonempty VCDs, current figures/frame, receipts and the exact subset listed in `public_raw_scope`.
- Five current waveform metadata records and the reconstructed-frame provenance passed. All 14 execution inputs matched at both the tested merge and evidence content revisions.
- Report-scoped `** -text` preserves exact original bytes. No newline-only simulation-behavior change is claimed.

Whole report Git tree: `9fcc36621caf33d971b1cd109a86ebc502c7a490`.
Canonical report inventory SHA-256: `0bd1585047144433e74b97f6fb20fcb45df03a44abaa0104b8a54cebfc7849c0`.
Auditor helper SHA-256: `496ef4c5350a20d1ec1783c8683fc109b88e0b86a202c3f68225a7ca211d6574`.

[Raw audit receipt](BYTE_AUDIT.json) includes the actual command, bounds, times,
per-file hashes, original/copy/blob representation distinctions, public URLs and
TLS-verification status. Public raw checks cover its explicit subset, not all
470 files by HTTP. All 470 were checked against Git and the fresh checkout.

This receipt and status documentation were added after the immutable content
commit to avoid self-reference. The later metadata-only delta preserves all raw
captures, source locks, production inputs and historical reports. The original
content commit retains its initial PENDING audit wording as historical context.
The [executed regression summary](SUMMARY.md) and [reproduction](REPRODUCE.md)
retain the same actual 37/37 result and exact tested implementation revision.

Functional coverage, constrained randomization and original advanced ALU/APB
remain NOT RUN. No synthesis, timing, FPGA, physical display or hardware result
is established by this byte audit or the bounded simulator regression.
