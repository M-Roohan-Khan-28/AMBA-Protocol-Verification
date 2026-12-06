# Measured waveforms

These figures use exact captured simulator bytes. The raw VCDs and figure metadata are covered by the scoped `-text` policy and `CAPTURE_MANIFEST.json`. No newline difference is attributed to simulation behavior. The renderer is not a checker.

## coherence

![Measured coherence](figures/coherence.svg)

[Raw VCD](full/worker/coherence/capture.vcd) · [Figure metadata](figures/coherence.json). Source: original capture / identical committed representation; SHA-256 `da9bd93b68f0c105b06c507542a1b080d9870b00a9599230dfae53ca21a5c5a3`. Window 330000–600000 ticks, timescale 1ps.

## strobes

![Measured strobes](figures/strobes.svg)

[Raw VCD](full/worker/strobes/capture.vcd) · [Figure metadata](figures/strobes.json). Source: original capture / identical committed representation; SHA-256 `097a33ecb9e730e70ce30bb45ce0076e9b99825995e7df3e8b1b7a7f47a372bd`. Window 2100000–2390000 ticks, timescale 1ps.

## reset_edges

![Measured reset_edges](figures/reset_edges.svg)

[Raw VCD](full/worker/reset_edges/capture.vcd) · [Figure metadata](figures/reset_edges.json). Source: original capture / identical committed representation; SHA-256 `68ffd4099d6531ee6223a2fd15a88529fb8a2004253020af2a43181a9e95216f`. Window 400000–740000 ticks, timescale 1ps.

## core_stores

![Measured core_stores](figures/core_stores.svg)

[Raw VCD](full/worker/core_stores/capture.vcd) · [Figure metadata](figures/core_stores.json). Source: original capture / identical committed representation; SHA-256 `cb9629b1d488294b334d57729a601389f57c7c8a06fb735a51ebf9973e764baf`. Window 30000–225000 ticks, timescale 1ps.

