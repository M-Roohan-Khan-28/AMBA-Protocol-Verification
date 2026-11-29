# Immutable ALU evidence byte audit

PASS at content commit `89c8fc3ccfd788e10c97acc1ea85727ee426c5ed`. All 284 report files match their Git
blobs and a new clean detached checkout with `core.autocrlf=false`.
All 257 captured-artifact entries match their original byte manifests;
2 VCDs and three current figure metadata files were checked.
All 14 selected public HTTPS readbacks match byte-for-byte, including
every published VCD. TLS certificate verification stayed enabled. Any failed
attempt is retained with its later successful readback in BYTE_AUDIT.json.

Report-scoped `** -text` preserves exact capture bytes. Captured and committed
hashes agree; no newline conversion is attributed to simulation behavior.
Outer-wrapper receipts and generated figures are included in the all-file
Git/checkout audit, in addition to individual capture manifests. This audit
is new metadata added after the content commit; it does not hash itself.

No HDL rerun occurred for the byte audit. Prior reports and locks are unchanged.
