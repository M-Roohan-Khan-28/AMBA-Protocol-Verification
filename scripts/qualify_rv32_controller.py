"""No-HDL integration qualification for the production RV32I controller path."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNNER = HERE / "run_rv32_soc.py"
JOURNAL_QUALIFIER = HERE / "qualify_run_journal.py"
MODES = ("normal", "failure", "bookkeeping", "unconfirmed")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, diagnostic):
    if not condition:
        raise RuntimeError(diagnostic)


def parse_events(path):
    raw = Path(path).read_bytes().splitlines()
    return [json.loads(line) for line in raw]


def validate_finalization_marker(out, outer, controller_log):
    marker_path = Path(out) / "finalization-complete.json"
    require(marker_path.is_file(), "FINALIZATION_ACK_MISSING")
    raw = (Path(out) / "outer.json").read_bytes()
    marker_raw = marker_path.read_bytes()
    marker = json.loads(marker_raw.decode("utf-8"))
    text = Path(controller_log).read_text(encoding="utf-8", errors="replace")
    lines = [line for line in text.splitlines() if line.startswith("CONTROLLER_FINALIZATION_COMPLETE ")]
    require(len(lines) == 1, "FINALIZATION_ACK_LOG_COUNT_MISMATCH")
    logged = json.loads(lines[0].split(" ", 1)[1])
    expected = {
        "schema": "rv32-controller-finalization-v1",
        "controller_run_id": outer.get("controller_run_id"),
        "output_identity": str(Path(out).resolve()),
        "outer_path": str((Path(out) / "outer.json").resolve()),
        "outer_sha256": sha(Path(out) / "outer.json"),
        "outer_size_bytes": len(raw),
        "outer_status": outer.get("status"),
        "outer_exit": outer.get("outer_exit"),
    }
    for key, value in expected.items():
        require(marker.get(key) == value and logged.get(key) == value,
                "FINALIZATION_ACK_FIELD_MISMATCH:" + key)
    require(marker.get("finalizer_return_observed_monotonic") ==
            logged.get("finalizer_return_observed_monotonic") and
            isinstance(marker.get("finalizer_return_observed_monotonic"), (int, float)),
            "FINALIZATION_ACK_TIMESTAMP_MISMATCH")
    require(marker_raw.endswith(b"\n"), "FINALIZATION_ACK_ENCODING_INVALID")
    return {"marker": marker, "marker_sha256": hashlib.sha256(marker_raw).hexdigest(),
            "marker_log_count": len(lines), "outer_sha256": expected["outer_sha256"]}


def classify_controller_attempt(receipt, launch_attempted=True):
    if not launch_attempted:
        return "NOT RUN"
    if (receipt and receipt.get("status") == "COMPLETE" and
            receipt.get("process_complete") is True and not receipt.get("unresolved_owned")):
        return "FAIL"
    return "INCOMPLETE"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--soc-root", type=Path, required=True)
    parser.add_argument("--qualification-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.soc_root = args.soc_root.resolve()
    args.qualification_dir = args.qualification_dir.resolve()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(args.soc_root / "scripts"))
    from soc_exec import run_owned, read_log, save_json

    records = {"existing_journal_controls": {"status": "NOT RUN"}}
    for mode in MODES:
        records[mode] = {"status": "NOT RUN", "controller_receipt": None}
    report = {"schema": "rv32i-controller-qualification-v1", "status": "FAIL",
              "simulator_launches": 0, "modes": records, "failures": []}
    python = sys.executable
    mode = None
    try:
        journal_out = args.output / "existing-journal-controls"
        journal_log = args.output / "existing-journal-controls.outer.log"
        journal_cmd = [python, "-B", str(JOURNAL_QUALIFIER), "--output", str(journal_out),
                       "--soc-root", str(args.soc_root)]
        mode = "existing_journal_controls"
        records[mode].update({"status": "INCOMPLETE", "command": journal_cmd,
                              "controller_log": str(journal_log)})
        journal_receipt = run_owned(journal_cmd, ROOT, journal_log, 90)
        report["existing_journal_controls_receipt"] = journal_receipt
        records[mode].update({"controller_receipt": journal_receipt,
                              "status": classify_controller_attempt(journal_receipt)})
        journal_text = read_log(journal_log).decode("utf-8", errors="replace")
        journal_result = json.loads((journal_out / "qualification.json").read_text(encoding="utf-8"))
        require(journal_receipt.get("status") == "COMPLETE" and
                journal_receipt.get("process_complete") is True and journal_receipt.get("exit_code") == 0 and
                not journal_receipt.get("unresolved_owned") and journal_result.get("qualifier_exit") == 0 and
                journal_result.get("counts") == {"PASS": 4, "FAIL": 0, "NOT RUN": 0} and
                journal_text.count("JOURNAL_QUALIFICATION_PASS") == 1,
                "EXISTING_JOURNAL_CONTROLS_FAILED")
        records[mode].update({"status": "PASS", "counts": journal_result["counts"],
                              "receipt": journal_receipt,
                              "qualification_sha256": sha(journal_out / "qualification.json")})

        for mode in MODES:
            out = args.output / mode
            log = args.output / (mode + ".controller.log")
            command = [python, "-B", str(RUNNER), "--soc-root", str(args.soc_root),
                       "--output", str(out), "--qualification-json", str(args.qualification_dir / "results.json"),
                       "--controller-fixture-mode", mode]
            # Once the controlled process launch is attempted, this mode cannot be NOT RUN.
            records[mode]["status"] = "INCOMPLETE"
            controller_receipt = run_owned(command, ROOT, log, 120)
            records[mode]["controller_receipt"] = controller_receipt
            process_complete = controller_receipt.get("process_complete") is True
            unresolved_owned = controller_receipt.get("unresolved_owned") or []
            log_finalization_complete = controller_receipt.get("status") == "COMPLETE"
            records[mode]["completion_observations"] = {
                "process_complete": process_complete,
                "unresolved_owned": unresolved_owned,
                "log_finalization_complete": log_finalization_complete,
                "receipt_status": controller_receipt.get("status"),
                "receipt_error": controller_receipt.get("error")}
            records[mode]["status"] = classify_controller_attempt(controller_receipt)
            if process_complete and not unresolved_owned and not log_finalization_complete:
                raise RuntimeError(mode + ":CONTROLLER_PROCESS_COMPLETE_LOG_FINALIZATION_INCOMPLETE:" +
                                   str(controller_receipt.get("error")))
            require(process_complete and not unresolved_owned,
                    mode + ":CONTROLLER_PROCESS_OWNERSHIP_INCOMPLETE")
            require(log_finalization_complete,
                    mode + ":CONTROLLER_LOG_FINALIZATION_INCOMPLETE:" + str(controller_receipt.get("error")))
            text = read_log(log).decode("utf-8", errors="replace")
            outer_path = out / "outer.json"
            receipt_path = out / "worker-receipt.json"
            require(not re.search(r"(?:vlog|vopt|vsim|vlib)\.exe|TraceRpt\.exe", text, re.I),
                    mode + ":UNEXPECTED_SIMULATOR_OR_DECODER_LAUNCH")
            require(outer_path.is_file(), mode + ":OUTER_REPORT_MISSING")
            outer = json.loads(outer_path.read_text(encoding="utf-8"))
            records[mode].update({"outer": outer, "outer_sha256": sha(outer_path),
                                 "controller_log_sha256": sha(log), "status": "FAIL"})
            records[mode]["finalization"] = validate_finalization_marker(out, outer, log)
            if mode in ("normal", "failure", "bookkeeping"):
                require(receipt_path.is_file() and outer.get("worker_receipt_persisted") is True,
                        mode + ":WORKER_RECEIPT_NOT_PERSISTED")
                worker = json.loads(receipt_path.read_text(encoding="utf-8"))
                require(worker.get("process_complete") is True and worker.get("status") == "COMPLETE" and
                        not worker.get("unresolved_owned"), mode + ":WORKER_OWNERSHIP_NOT_COMPLETE")
                require(outer.get("worker_exit") == worker.get("exit_code"), mode + ":WORKER_EXIT_NOT_RETAINED")
            else:
                require(receipt_path.is_file() and outer.get("worker_receipt_persisted") is True,
                        "unconfirmed:WORKER_RECEIPT_NOT_PERSISTED")
                worker = json.loads(receipt_path.read_text(encoding="utf-8"))
                require(worker.get("status") == "FAIL" and worker.get("error") == "COMMAND_DEADLINE" and
                        outer.get("secondary_reporting_error") == "WORKER_COMPLETION_NOT_CONFIRMED",
                        "UNCONFIRMED_WORKER_NOT_REJECTED")
                launch = outer.get("worker_launch", {})
                require(launch.get("requested") is True and launch.get("observed") is True,
                        "UNCONFIRMED_WORKER_LAUNCH_NOT_RECORDED")
            events = parse_events(out / "progress.jsonl")
            if mode in ("normal", "failure", "unconfirmed"):
                require([event.get("sequence") for event in events] == list(range(1, len(events) + 1)),
                        mode + ":PROGRESS_SEQUENCE_NOT_UNIQUE")
            if mode == "normal":
                require(controller_receipt.get("exit_code") == 0 and outer.get("outer_exit") == 0 and
                        outer.get("status") == "PASS" and outer.get("primary_worker_error") is None and
                        outer.get("secondary_reporting_error") is None and
                        any(e.get("event") == "case_result_accepted" for e in events) and
                        outer.get("progress_reconciliation", {}).get("cases", [{}])[0].get("reconciliation") ==
                        "ACCEPTED_COMPLETED_RESULT", "NORMAL_CONTROLLER_REOPEN_RECONCILE_FAILED")
                records[mode]["status"] = "PASS"
            elif mode == "failure":
                require(controller_receipt.get("exit_code") == 1 and outer.get("outer_exit") == 1 and
                        outer.get("worker_exit") == 23 and outer.get("primary_worker_error") ==
                        "CONTROLLED_WORKER_FAILURE" and outer.get("secondary_reporting_error") is None and
                        not any(e.get("event") == "case_result_accepted" for e in events) and
                        outer.get("progress_reconciliation", {}).get("cases", [{}])[0].get("reconciliation") ==
                        "TERMINAL_FAIL_NOT_ACCEPTED", "INTENDED_WORKER_FAILURE_NOT_RECONCILED")
                records[mode]["status"] = "PASS"
            elif mode == "bookkeeping":
                require(controller_receipt.get("exit_code") == 1 and outer.get("outer_exit") == 1 and
                        outer.get("worker_exit") == 0 and outer.get("primary_worker_error") is None and
                        "JOURNAL_SEQUENCE_INVALID" in str(outer.get("secondary_reporting_error")) and
                        events[-1].get("event") == "fixture_invalid_duplicate_sequence" and
                        not any(e.get("event") in ("worker_receipt_observed", "outer_failed", "case_result_accepted")
                                for e in events), "POST_RECEIPT_FAILURE_USED_STALE_JOURNAL")
                records[mode]["status"] = "PASS"
            else:
                reconciliation = outer.get("progress_reconciliation", {}).get("cases", [{}])[0].get("reconciliation")
                require(controller_receipt.get("exit_code") == 1 and outer.get("outer_exit") == 1 and
                        not any(e.get("event") in ("worker_receipt_observed", "outer_failed", "case_result_accepted")
                                for e in events) and
                        reconciliation in ("INCOMPLETE_NO_TERMINAL", "PLANNED_NOT_OBSERVED"),
                        "UNCONFIRMED_PROGRESS_STATE_NOT_INCOMPLETE")
                records[mode]["worker_start_observed"] = reconciliation == "INCOMPLETE_NO_TERMINAL"
                records[mode]["progress_reconciliation"] = reconciliation
                records[mode]["status"] = "PASS"

        report["status"] = "PASS"
    except Exception as exc:
        report["failures"].append({"diagnostic": str(exc), "type": type(exc).__name__})
        for key, row in records.items():
            if key == mode and row.get("status") == "INCOMPLETE":
                receipt = row.get("controller_receipt") or {}
                if receipt.get("status") == "COMPLETE" and receipt.get("process_complete") is True:
                    row["status"] = "FAIL"
        report["status"] = "FAIL"
    report["counts"] = {status: sum(row.get("status") == status for row in records.values())
                        for status in ("PASS", "FAIL", "INCOMPLETE", "NOT RUN")}
    report["source_sha256"] = {str(path.relative_to(ROOT)): sha(path) for path in (
        RUNNER, HERE / "run_journal.py", HERE / "controller_fixture_worker.py",
        HERE / "qualify_run_journal.py", HERE / "qualify_rv32_controller.py",
        HERE / "qualify_rv32_controller_controls.py",
        ROOT / "verification/rv32_uvm/rv32_soc_uvm.sv")}
    report["soc_revision"] = __import__("subprocess").check_output(
        ["git", "--no-optional-locks", "-C", str(args.soc_root), "rev-parse", "HEAD"], text=True).strip()
    report["amba_revision"] = __import__("subprocess").check_output(
        ["git", "--no-optional-locks", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    required_counts = {"PASS": 5, "FAIL": 0, "INCOMPLETE": 0, "NOT RUN": 0}
    report["qualifier_exit"] = 0 if report["status"] == "PASS" and report["counts"] == required_counts else 1
    save_json(args.output / "qualification.json", report)
    print("RV32_CONTROLLER_QUALIFICATION_" + report["status"] + " " +
          json.dumps(report["counts"], sort_keys=True), flush=True)
    return report["qualifier_exit"]


if __name__ == "__main__":
    raise SystemExit(main())
