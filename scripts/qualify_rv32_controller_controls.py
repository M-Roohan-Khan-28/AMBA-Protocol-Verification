"""Targeted no-HDL controls for controller context and finalization acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RUNNER = HERE / "run_rv32_soc.py"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, diagnostic):
    if not condition:
        raise RuntimeError(diagnostic)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--soc-root", type=Path, required=True)
    parser.add_argument("--qualification-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--only", nargs="+", choices=("prelaunch_journal_failure",
                        "expected_failure_finalization_ack_loss", "launched_controller_outer_missing",
                        "expected_failure_finalized"))
    args = parser.parse_args()
    args.soc_root = args.soc_root.resolve()
    args.qualification_dir = args.qualification_dir.resolve()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(args.soc_root / "scripts"))
    from soc_exec import run_owned, read_log, save_json
    from qualify_rv32_controller import validate_finalization_marker, classify_controller_attempt

    cases = (
        ("prelaunch_journal_failure", "normal", "prelaunch-journal"),
        ("expected_failure_finalization_ack_loss", "failure", "finalization-ack"),
        ("launched_controller_outer_missing", "normal", "outer-missing"),
        ("expected_failure_finalized", "failure", None),
    )
    selected = set(args.only or [name for name, _, _ in cases])
    report = {"schema": "rv32-controller-acceptance-controls-v1", "status": "FAIL",
              "simulator_launches": 0, "selected": [name for name, _, _ in cases if name in selected],
              "expected_inventory": [name for name, _, _ in cases],
              "controls": [{"name": name, "status": "NOT RUN", "fault": fault}
                           for name, _, fault in cases], "failures": [],
              "amba_revision": __import__("subprocess").check_output(
                  ["git", "--no-optional-locks", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip(),
              "soc_revision": __import__("subprocess").check_output(
                  ["git", "--no-optional-locks", "-C", str(args.soc_root), "rev-parse", "HEAD"], text=True).strip()}
    python = sys.executable
    current = None
    try:
        for name, mode, fault in cases:
            if name not in selected:
                continue
            current = name
            row = next(item for item in report["controls"] if item["name"] == name)
            out = args.output / name
            log = args.output / (name + ".controller.log")
            command = [python, "-B", str(RUNNER), "--soc-root", str(args.soc_root),
                       "--output", str(out), "--qualification-json",
                       str(args.qualification_dir / "results.json"),
                       "--controller-fixture-mode", mode]
            if fault:
                command += ["--controller-fixture-fault", fault]
            # A launched controller is an attempt even when it produces no outer report.
            row.update({"status": "INCOMPLETE", "command": command,
                        "output": str(out), "controller_log": str(log)})
            receipt = run_owned(command, ROOT, log, 120)
            row["controller_receipt"] = receipt
            process_complete = receipt.get("process_complete") is True
            unresolved_owned = receipt.get("unresolved_owned") or []
            log_finalization_complete = receipt.get("status") == "COMPLETE"
            row["completion_observations"] = {
                "process_complete": process_complete,
                "unresolved_owned": unresolved_owned,
                "log_finalization_complete": log_finalization_complete,
                "receipt_status": receipt.get("status"),
                "receipt_error": receipt.get("error")}
            row["status"] = classify_controller_attempt(receipt)
            if process_complete and not unresolved_owned and not log_finalization_complete:
                raise RuntimeError(name + ":CONTROLLER_PROCESS_COMPLETE_LOG_FINALIZATION_INCOMPLETE:" +
                                   str(receipt.get("error")))
            require(process_complete and not unresolved_owned,
                    name + ":CONTROLLER_PROCESS_OWNERSHIP_INCOMPLETE")
            require(log_finalization_complete,
                    name + ":CONTROLLER_LOG_FINALIZATION_INCOMPLETE:" + str(receipt.get("error")))
            text = read_log(log).decode("utf-8", errors="replace")
            row["controller_log_sha256"] = sha(log)
            row["simulator_or_decoder_launches"] = 0 if not any(
                token in text.lower() for token in ("vsim.exe", "vlog.exe", "vopt.exe", "vlib.exe", "tracert.exe")) else 1
            require(row["simulator_or_decoder_launches"] == 0, name + ":UNEXPECTED_TOOL_LAUNCH")

            outer_path = out / "outer.json"
            if name == "prelaunch_journal_failure":
                require(receipt.get("exit_code") == 1 and outer_path.is_file(),
                        "PRELAUNCH_FAILURE_OUTER_OR_EXIT")
                outer = json.loads(outer_path.read_text(encoding="utf-8"))
                operation = (outer.get("primary_controller_error") or {}).get("operation_context") or {}
                require(operation.get("phase") == "prelaunch_journal" and
                        operation.get("operation") == "create_progress" and
                        operation.get("path") == str((out / "progress.jsonl").resolve()) and
                        operation.get("status") == "FAILED" and
                        operation.get("exception", {}).get("type") == "OSError" and
                        operation.get("exception", {}).get("message") == "[Errno 5] CONTROLLED_PRELAUNCH_JOURNAL_FAILURE" and
                        "JournalOperationFailure" in (outer.get("primary_controller_error") or {}).get("type", ""),
                        "PRELAUNCH_OPERATION_CONTEXT_MISSING_OR_INEXACT")
                require(outer.get("worker_launch", {}).get("requested") is False and
                        outer.get("worker_launch", {}).get("observed") is False and
                        not (out / "worker.log").exists() and not (out / "worker-receipt.json").exists(),
                        "PRELAUNCH_FAILURE_LAUNCHED_WORKER")
                row.update({"outer_sha256": sha(outer_path),
                            "operation_context": operation,
                            "finalization": validate_finalization_marker(out, outer, log)})
                row["status"] = "PASS"

            elif name == "expected_failure_finalization_ack_loss":
                require(receipt.get("exit_code") == 1 and outer_path.is_file(),
                        "ACK_LOSS_CONTROL_OUTER_OR_EXIT")
                outer_bytes = outer_path.read_bytes()
                outer = json.loads(outer_bytes.decode("utf-8"))
                receipt_path = out / "worker-receipt.json"
                worker = json.loads(receipt_path.read_text(encoding="utf-8"))
                events = [json.loads(line) for line in (out / "progress.jsonl").read_text(encoding="utf-8").splitlines()]
                require(worker.get("status") == "COMPLETE" and worker.get("process_complete") is True and
                        worker.get("exit_code") == 23 and not worker.get("unresolved_owned") and
                        outer.get("worker_exit") == 23 and
                        outer.get("primary_worker_error") == "CONTROLLED_WORKER_FAILURE" and
                        isinstance(outer.get("candidate_sha256"), str) and
                        outer.get("candidate_sha256") == sha(args.qualification_dir / "results.json"),
                        "ACK_LOSS_NATIVE_FAILURE_OR_CANDIDATE_READ_HASH_INVALID")
                scope_lines = [line for line in text.splitlines()
                               if line.startswith("CONTROLLER_ACK_FAULT_SCOPE ")]
                require(len(scope_lines) == 1, "ACK_LOSS_FAULT_SCOPE_RECORD_MISSING")
                scope = json.loads(scope_lines[0].split(" ", 1)[1])
                require(scope.get("target_path") == str(outer_path.resolve()) and
                        scope.get("outer_save_calls") == 1 and
                        scope.get("bounded_ack_fault_calls") == 1,
                        "ACK_LOSS_FAULT_SCOPE_NOT_OUTER_ONLY")
                legacy_predicate = (outer.get("outer_exit") == 1 and outer.get("worker_exit") == 23 and
                    outer.get("primary_worker_error") == "CONTROLLED_WORKER_FAILURE" and
                    outer.get("secondary_reporting_error") is None and
                    worker.get("status") == "COMPLETE" and worker.get("process_complete") is True and
                    not worker.get("unresolved_owned") and
                    outer.get("progress_reconciliation", {}).get("cases", [{}])[0].get("reconciliation") ==
                    "TERMINAL_FAIL_NOT_ACCEPTED" and
                    not any(event.get("event") == "case_result_accepted" for event in events))
                require(legacy_predicate, "OLD_FAILURE_ACCEPTANCE_PREDICATE_DID_NOT_REPRODUCE")
                require(not (out / "finalization-complete.json").exists(), "ACK_LOSS_UNEXPECTEDLY_MARKED_COMPLETE")
                final_error = next((line for line in text.splitlines()
                                    if line.startswith("CONTROLLER_FINALIZATION_ERROR ")), None)
                require(final_error is not None and "FINALIZATION_UNCONFIRMED" in final_error,
                        "ACK_LOSS_FAILURE_NOT_RECORDED")
                try:
                    validate_finalization_marker(out, outer, log)
                except RuntimeError as exc:
                    corrected_diagnostic = str(exc)
                else:
                    raise RuntimeError("CORRECTED_QUALIFIER_ACCEPTED_MISSING_FINALIZATION_ACK")
                require(corrected_diagnostic == "FINALIZATION_ACK_MISSING",
                        "ACK_LOSS_REJECTED_FOR_UNEXPECTED_REASON:" + corrected_diagnostic)
                row.update({"outer_sha256": sha(outer_path), "outer_size_bytes": len(outer_bytes),
                            "worker_receipt_sha256": sha(receipt_path),
                            "candidate_result_sha256": outer.get("candidate_sha256"),
                            "fault_scope": scope,
                            "legacy_predicate_would_accept": True,
                            "corrected_qualifier": "REJECTED:" + corrected_diagnostic,
                            "finalization_error_line": final_error,
                            "finalization_complete_marker": False,
                            "parent_validator_executed": True,
                            "enclosing_process_and_log_finalization_complete": True})
                row["status"] = "PASS"

            elif name == "launched_controller_outer_missing":
                require(receipt.get("exit_code") == 1 and not outer_path.exists(),
                        "OUTER_MISSING_CONTROL_NOT_REPRODUCED")
                require(row["status"] == "FAIL", "LAUNCHED_MISSING_OUTER_MISCLASSIFIED:" + row["status"])
                require((out / "worker-receipt.json").is_file() and
                        json.loads((out / "worker-receipt.json").read_text(encoding="utf-8")).get("process_complete") is True,
                        "OUTER_MISSING_WORKER_COMPLETION_NOT_PRESERVED")
                row.update({"outer_report": "MISSING_BY_CONTROL", "accounting_classification": row["status"]})
                row["status"] = "PASS"

            else:
                require(receipt.get("exit_code") == 1 and outer_path.is_file(),
                        "FINALIZED_FAILURE_OUTER_OR_EXIT")
                outer = json.loads(outer_path.read_text(encoding="utf-8"))
                require(outer.get("worker_exit") == 23 and
                        outer.get("primary_worker_error") == "CONTROLLED_WORKER_FAILURE" and
                        outer.get("outer_exit") == 1 and outer.get("status") == "FAIL",
                        "EXPECTED_WORKER_FAILURE_NOT_RETAINED")
                row.update({"outer_sha256": sha(outer_path),
                            "finalization": validate_finalization_marker(out, outer, log)})
                row["status"] = "PASS"

        report["status"] = "PASS"
    except Exception as exc:
        report["failures"].append({"case": current, "type": type(exc).__name__, "diagnostic": str(exc)})
        report["status"] = "FAIL"
    report["counts"] = {status: sum(row.get("status") == status for row in report["controls"])
                        for status in ("PASS", "FAIL", "INCOMPLETE", "NOT RUN")}
    report["source_sha256"] = {str(path.relative_to(ROOT)): sha(path) for path in
        (RUNNER, HERE / "run_journal.py", HERE / "qualify_rv32_controller.py",
         HERE / "qualify_rv32_controller_controls.py", HERE / "controller_fixture_worker.py")}
    expected_counts = {"PASS": len(selected), "FAIL": 0, "INCOMPLETE": 0,
                       "NOT RUN": 4 - len(selected)}
    report["qualifier_exit"] = 0 if report["status"] == "PASS" and report["counts"] == expected_counts else 1
    save_json(args.output / "controls.json", report)
    print("RV32_CONTROLLER_ACCEPTANCE_CONTROLS_" + report["status"] + " " +
          json.dumps(report["counts"], sort_keys=True), flush=True)
    return report["qualifier_exit"]


if __name__ == "__main__":
    raise SystemExit(main())
