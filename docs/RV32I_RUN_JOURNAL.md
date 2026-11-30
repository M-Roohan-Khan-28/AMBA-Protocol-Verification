# RV32I run intent and progress records

`scripts/run_rv32_soc.py` writes two bounded records before launching its worker.
`run-intent.json` contains the exact runner and worker arguments, working
folders, global inventory, requested selection, actual selected inventory in
execution order, full source/input SHA-256 maps, configured command and
aggregate limits, and intended output paths. Its presence means only that the
plan was durably recorded; it does not prove a worker or simulator started.

`progress.jsonl` is append-only, sequence- and run-ID-checked, capped at 256
events and 512 KiB, with each event capped at 8 KiB. Each append is flushed and
fsynced through the existing five-second bounded I/O helper. It records worker
start, command launch requests and returned receipts, case start and terminal
candidates, and the controller's acceptance observation. `PASS_CANDIDATE` is
not an accepted result. A selected case without a start is
`PLANNED_NOT_OBSERVED`; a start without a terminal event is incomplete. If a
process and all its observers are forcibly terminated, a later final receipt
cannot be promised.

The authoritative acceptance path is unchanged: the ordinary runner validates
its actual source locks, required markers, native process completion, selected
case list, result counts and exit codes; the enclosing observer validates the
final candidate/controller/observation bundle. Progress records cannot create
or repair a PASS. Functional coverage, constrained randomization and the
original advanced ALU/APB suites remain separate and are not claimed by this
runner.

The configured SoC compile, simulation, advanced, portable and enclosing
budgets remain the values in `verification/rv32_uvm/inventory.json`. No timeout
was extended by the journal.

The no-HDL journal controls are in `scripts/qualify_run_journal.py`,
`scripts/journal_fixture.py` and `scripts/journal_qualification_controller.py`.
They exercise normal completion, an exact intended nonzero failure, a handled
`KeyboardInterrupt`, and an abrupt incomplete record. They do not launch Questa,
ModelSim, or any other simulator.