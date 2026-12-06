# Preserved development failures

- [Initial compile](development-failures/failed-compile/worker/build-uvm/compile.log), source `8d4d2a2bf58e8885372f52c737d5e4676d49d995`: the scoreboard method `check` collided with UVM's method. Compile exited nonzero, no simulation ran; 0 PASS / 1 FAIL / 15 NOT RUN, enclosing exit 1. Renamed to `verify` in `cca5b0d1cc28384fe3e19b5dfa79aef4f2ac1b20`.
- [Initial portable invocation](development-failures/failed-modelsim-option/worker/baseline_subsystem/simulation.log), source `e0d7c63cd5350a446a7c8b235b03acff38cdd3c3`: compilation passed, but ModelSim 2020.1 rejected `-ini` before design load. 0 PASS / 1 FAIL / 6 NOT RUN, enclosing exit 1. The portable-only `-modelsimini` correction is `3d4e90ebea527d7df63bec65eb74be8f50458167`.

Both original failed bundles remain unchanged. The new full fresh-source passing bundle is separate; neither earlier attempt is relabelled PASS. Targeted development successes remain in the task-local records, and the full published run reexecutes every declared control. No production RTL correction was required.
