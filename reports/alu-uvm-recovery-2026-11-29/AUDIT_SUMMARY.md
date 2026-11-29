# Corrected-source ALU recovery: exact-byte audit

Byte audit PASS for content commit `4d8fc62b5075079e5576f7dfe1bad31499db3999` and failed selected-smoke revision
`57c86c379966760fc05d56f8123c05625ef04943`. This is byte provenance, not a new simulation run.

All 314 tracked report files matched their Git blobs and a new
clean detached checkout with `core.autocrlf=false`. All
0 capture-manifest entries and
0 current measured figure metadata files matched.
The report's `** -text` policy preserves original capture bytes; no newline
difference is attributed to simulation behavior.

Exactly 18 public HTTPS readbacks matched, including the
summary, reproduction command, source locks, actual selected results, outer
receipt, and the diagnostic/control paths enumerated in
[BYTE_AUDIT.json](BYTE_AUDIT.json). TLS certificate verification stayed enabled.
This is not an all-file public-download claim. Attempts are retained.
No current VCD or measured waveform exists for this diagnostic, which stopped before UVM startup.

Simulation status remains exactly as recorded in [SUMMARY.md](SUMMARY.md) and
the underlying results. Coverage, randomization and the original advanced
ALU/APB environments remain NOT RUN. Existing releases and historical evidence
are unchanged. This audit metadata was added after the content commit and does
not hash itself.
