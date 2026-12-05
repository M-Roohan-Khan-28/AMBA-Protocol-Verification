"""Disposable subprocess fixtures for run_journal.py qualification; no HDL is launched."""
import argparse
import json
import os
from pathlib import Path
import sys
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_journal import RunJournal


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("normal", "failure", "interrupt", "incomplete"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--soc-root", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(args.soc_root.resolve() / "scripts"))
    from soc_exec import bounded_io, save_json
    intent = {"run_id": uuid.uuid4().hex, "parent_argv": [sys.executable, *sys.argv],
              "parent_cwd": os.getcwd(), "selected_inventory": ["fixture_case"],
              "requested_selection": ["fixture_case"], "global_inventory": ["fixture_case"],
              "budgets": {"fixture_seconds": 8}, "outputs": {"directory": str(args.output)},
              "source_locks": {"fixture": "task-owned-disposable"}}
    journal = RunJournal(args.output, bounded_io, create=True)
    journal.write_intent(intent)
    journal.emit("run_planned", selected_inventory=intent["selected_inventory"])
    journal.emit("worker_started", pid=os.getpid(), argv=[sys.executable, *sys.argv], cwd=os.getcwd())
    journal.emit("case_start", case="fixture_case", kind="journal_control")
    if args.mode == "normal":
        journal.emit("command_launch_requested", case="fixture_case", argv=["fixture-normal"], cwd=os.getcwd(), budget_seconds=1)
        journal.emit("command_receipt_observed", case="fixture_case", status="COMPLETE", exit_code=0, process_complete=True)
        journal.emit("case_terminal", case="fixture_case", outcome="PASS_CANDIDATE")
        save_json(args.output / "fixture-result.json", {"status": "PASS_CANDIDATE", "case": "fixture_case"})
        print("FIXTURE_NORMAL_COMPLETE", flush=True)
        return 0
    if args.mode == "failure":
        journal.emit("case_terminal", case="fixture_case", outcome="FAIL", diagnostic="JOURNAL_FIXTURE_FAILURE")
        save_json(args.output / "fixture-result.json", {"status": "FAIL", "diagnostic": "JOURNAL_FIXTURE_FAILURE"})
        print("FIXTURE_EXPECTED_FAILURE exact=JOURNAL_FIXTURE_FAILURE", flush=True)
        return 23
    if args.mode == "interrupt":
        try:
            raise KeyboardInterrupt("CONTROLLED_JOURNAL_INTERRUPTION")
        except KeyboardInterrupt:
            journal.emit("case_terminal", case="fixture_case", outcome="INCOMPLETE", diagnostic="CONTROLLED_JOURNAL_INTERRUPTION")
            save_json(args.output / "fixture-result.json", {"status": "INCOMPLETE", "exit_code": None,
                                                              "diagnostic": "CONTROLLED_JOURNAL_INTERRUPTION"})
            print("FIXTURE_CONTROLLED_INTERRUPTION", flush=True)
            return 130
    journal.emit("command_launch_requested", case="fixture_case", argv=["fixture-abrupt-stop"], cwd=os.getcwd(), budget_seconds=1)
    print("FIXTURE_ABRUPT_STOP_AFTER_DURABLE_START", flush=True)
    os._exit(75)


if __name__ == "__main__":
    raise SystemExit(main())