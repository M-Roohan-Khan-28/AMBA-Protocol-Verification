# Blocked ALU evidence: byte audit

Byte verification passed for content commit `6b79f04da54daa9d7c7c14bbda4da33d8030312d`. This does **not** mean
the simulation closeout passed: it remains **BLOCKED / INCOMPLETE**.

All 64 tracked report files matched Git blobs and a fresh clean detached
checkout with `core.autocrlf=false`. All 50 captured-artifact manifest
entries matched their original bytes. The report-scoped `** -text` policy
preserves capture newlines; no byte conversion is attributed to simulation behavior.

Exactly 15 selected public HTTPS readbacks matched Git and local bytes.
The exact paths, hashes and attempts are in [BYTE_AUDIT.json](BYTE_AUDIT.json).
This covers the summary, reproduction, source/merge/status and failure records,
the saved aggregate and outer receipts, timeout logs and independent standalone
results, plus every VCD if present. It is not an all-file public-download claim.

No new completed UVM waveform figures exist. The original review-stage measured
figures remain historical evidence. This audit was added after the immutable
content commit and does not hash itself. No HDL run occurred during this audit.
