"""Controlled Python worker for the production RV32I controller's no-HDL qualification."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run_journal import RunJournal, read_events


def save(path, record):
    data = (json.dumps(record, sort_keys=True, indent=2) + "\n").encode("utf-8")
    with Path(path).open("xb", buffering=0) as stream:
        stream.write(data)
        stream.flush()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", required=True,
                        choices=("normal", "failure", "bookkeeping", "unconfirmed"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    journal = RunJournal(args.output, lambda fn, seconds=5: fn())
    intent = json.loads((args.output / "run-intent.json").read_text(encoding="utf-8"))
    case = "controller_fixture_case"
    journal.emit("worker_started", pid=__import__("os").getpid(),
                 selected_inventory=[case], fixture_mode=args.mode)
    journal.emit("case_start", case=case, kind="controller_fixture", selected_index=1,
                 selected_count=1)
    if args.mode == "unconfirmed":
        print("CONTROLLER_FIXTURE_READY_TO_EXCEED_TEST_BOUND", flush=True)
        time.sleep(30)
        return 75

    failing = args.mode == "failure"
    result = {
        "status": "FAIL" if failing else "PASS",
        "acceptance": "CANDIDATE_ONLY",
        "selected_inventory": [case],
        "complete_inventory": False,
        "suites": [{"name": case, "status": "FAIL" if failing else "PASS",
                    **({"error": "CONTROLLED_WORKER_FAILURE"} if failing else {})}],
        "counts": {"PASS": 0 if failing else 1, "FAIL": 1 if failing else 0,
                   "INCOMPLETE": 0, "NOT RUN": 0},
        "error": "CONTROLLED_WORKER_FAILURE" if failing else None,
        "simulator_launches": 0,
    }
    journal.emit("case_terminal", case=case, outcome="FAIL" if failing else "PASS_CANDIDATE",
                 **({"diagnostic": "CONTROLLED_WORKER_FAILURE"} if failing else {}))
    journal.emit("worker_failed" if failing else "worker_candidate_complete",
                 diagnostic="CONTROLLED_WORKER_FAILURE" if failing else None,
                 input_hashes_unchanged=True)
    result_path = args.output / "results.json"
    save(result_path, result)
    journal.emit("worker_result_candidate_written", status=result["status"],
                 counts=result["counts"], results_sha256=hashlib.sha256(result_path.read_bytes()).hexdigest())
    if args.mode == "bookkeeping":
        events = read_events(args.output / "progress.jsonl")
        malformed = {"schema": events[-1]["schema"], "run_id": intent["run_id"],
                     "sequence": events[-1]["sequence"], "event": "fixture_invalid_duplicate_sequence"}
        with (args.output / "progress.jsonl").open("ab", buffering=0) as stream:
            stream.write((json.dumps(malformed, sort_keys=True, separators=(",", ":")) + "\n").encode())
            stream.flush()
        print("CONTROLLER_FIXTURE_INJECTED_POST_RECEIPT_JOURNAL_CORRUPTION", flush=True)
        return 0
    if failing:
        print("CONTROLLER_FIXTURE_EXPECTED_FAILURE CONTROLLED_WORKER_FAILURE", flush=True)
        return 23
    print("CONTROLLER_FIXTURE_COMPLETE mode=normal", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
