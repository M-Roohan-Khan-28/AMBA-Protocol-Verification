# Measured waveforms

These figures use exact captured simulator bytes. The raw VCDs and figure metadata are covered by the scoped `-text` policy and `CAPTURE_MANIFEST.json`. No newline difference is attributed to simulation behavior. The renderer is not a checker.

## coherence

![Measured coherence](figures/coherence.svg)

[Raw VCD](full/worker/coherence/capture.vcd) · [Figure metadata](figures/coherence.json). Source: original capture / identical committed representation; SHA-256 `8d7bc57bd9998ea0dc7b0484a93a78e9b783f0199d9cbac7e2a35776cfbaafdc`. Window 330000–600000 ticks, timescale 1ps.

## strobes

![Measured strobes](figures/strobes.svg)

[Raw VCD](full/worker/strobes/capture.vcd) · [Figure metadata](figures/strobes.json). Source: original capture / identical committed representation; SHA-256 `9688275d3b21f2775dac121fd797cf169b21944d39660cdd8625c770f91129e8`. Window 2100000–2390000 ticks, timescale 1ps.

## reset_edges

![Measured reset_edges](figures/reset_edges.svg)

[Raw VCD](full/worker/reset_edges/capture.vcd) · [Figure metadata](figures/reset_edges.json). Source: original capture / identical committed representation; SHA-256 `300cfece46e9b447bd258adf038d03298469faeedfe5a14f46ea4ad4516152a4`. Window 400000–740000 ticks, timescale 1ps.

## core_stores

![Measured core_stores](figures/core_stores.svg)

[Raw VCD](full/worker/core_stores/capture.vcd) · [Figure metadata](figures/core_stores.json). Source: original capture / identical committed representation; SHA-256 `91c337f40f0e383c8737bbe77629553b8a0ffd89c537f9425f8b3d245c55e2aa`. Window 30000–225000 ticks, timescale 1ps.

