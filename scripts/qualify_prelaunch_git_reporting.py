"""No-HDL controls for prelaunch Git receipt retention and parent reporting.

All prelaunch receipts and command outputs are synthetic dependency results.
The parent runner is called in-process. One read-only native ``git show``
subprocess loads the baseline runner for the old/new evidence-retention
comparison; no native prelaunch Git operation, worker, simulator, or decoder
is launched by these controls.
"""
import argparse
import contextlib
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import types

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BASE = "477c9c3af99367da8e4d8fd7d1cadbb823cfc1f0"
LABELS = ("prelaunch-soc-head", "prelaunch-soc-clean",
          "prelaunch-amba-head", "prelaunch-amba-clean")


def require(value, message):
    if not value:
        raise RuntimeError(message)


def receipt(log_path, **overrides):
    value = {
        "status": "COMPLETE", "process_complete": True, "exit_code": 0,
        "unresolved_owned": [], "log": str(log_path), "error": None,
        "cleanup": {"attempted": False, "result": "not-needed"},
        "owned": [{"pid": 424242, "creation_filetime": 0, "wait": 0,
                   "wait_error": 0, "exit_api_success": True, "exit_value": 0}],
        "events": [{"event": "controlled-receipt"}],
    }
    value.update(overrides)
    return value


def expected_outputs(soc_revision):
    return {
        "prelaunch-soc-head": soc_revision + "\n",
        "prelaunch-soc-clean": "",
        "prelaunch-amba-head": "synthetic-amba-revision\n",
        "prelaunch-amba-clean": "",
    }


def fixture_args(out, soc, qualification_json):
    return types.SimpleNamespace(output=out, soc_root=soc, select=[],
                                 qualification_json=qualification_json,
                                 controller_fixture_mode="normal")


def run_direct(runner, name, soc, qualification_json, root, *, fail_index=None,
               receipt_change=None, raise_index=None, read_failure=None,
               output_change=None, sink=None):
    out = root / name
    out.mkdir(parents=True, exist_ok=False)
    args = fixture_args(out, soc, qualification_json)
    outputs = expected_outputs(runner.SPEC["soc_revision"])
    if output_change:
        outputs.update(output_change)
    calls = []
    reads = []
    observations = []
    source_sink = {}

    def controlled_run(argv, cwd, log_path, seconds, absolute_deadline=None):
        index = len(calls)
        calls.append({"argv": list(map(str, argv)), "cwd": str(cwd),
                      "log_path": str(log_path), "seconds": seconds})
        if raise_index == index:
            exc = OSError("CONTROLLED_RUN_OWNED_RAISED_BEFORE_RECEIPT")
            exc.operation_context = {"native_status": "NOT_RETURNED"}
            exc.observations = [{"available": "from original exception"}]
            raise exc
        (log_path.parent).mkdir(parents=True, exist_ok=True)
        log_path.write_bytes(outputs[log_path.stem].encode("utf-8"))
        value = receipt(log_path)
        if fail_index == index and receipt_change:
            value.update(copy.deepcopy(receipt_change))
        return value

    def controlled_read(path):
        reads.append(str(path))
        if read_failure == "log-read":
            raise OSError("CONTROLLED_LOG_READ_FAILURE")
        if read_failure == "decode" and Path(path).name == LABELS[0] + ".log":
            return b"\xff\xfe"
        return Path(path).read_bytes()

    try:
        journal, intent = runner.prelaunch_journal(
            args, 120, controller_run_id="controlled-run-id",
            prelaunch_observations=observations,
            source_validation_sink=source_sink,
            run_owned_fn=controlled_run, read_log_fn=controlled_read)
    except BaseException as exc:
        return {"ok": False, "error": runner.exception_record(exc, "control"),
                "observations": observations, "source_validation": source_sink,
                "calls": calls, "reads": reads,
                "receipt_origin": "synthetic dependency result; no native child"}
    require(journal is not None, name + ":JOURNAL_NOT_CREATED")
    require(intent.get("schema") is None, name + ":UNEXPECTED_RUN_INTENT_SCHEMA_CHANGE")
    return {"ok": True, "observations": observations,
            "source_validation": source_sink, "calls": calls, "reads": reads,
            "intent_keys": sorted(intent),
            "legacy_git_observation_keys": sorted(intent["prelaunch_git_observations"]),
            "legacy_observation_fields": sorted(intent["prelaunch_git_observations"]["soc_head"]),
            "receipt_origin": "synthetic dependency result; no native child"}


def load_baseline_runner():
    raw = subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(ROOT), "show",
         BASE + ":scripts/run_rv32_soc.py"],
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})
    module = types.ModuleType("baseline_run_rv32_soc")
    module.__file__ = str(HERE / "run_rv32_soc.py")
    exec(compile(raw.decode("utf-8"), module.__file__, "exec"), module.__dict__)
    return module


def run_parent(runner, name, soc, qualification_json, root, *, fail_index=0,
               receipt_change=None, finalization_failure=False):
    out = root / name
    old_argv = sys.argv
    sys.argv = [str(HERE / "run_rv32_soc.py"), "--soc-root", str(soc),
                "--output", str(out), "--qualification-json", str(qualification_json),
                "--controller-fixture-mode", "normal"]
    sys.path.insert(0, str(soc / "scripts"))
    import soc_exec
    import execution_evidence

    original_run = soc_exec.run_owned
    original_read = soc_exec.read_log
    original_finalize = execution_evidence.finalize_controller
    outputs = expected_outputs(runner.SPEC["soc_revision"])
    calls = []
    reads = []
    captured_reports = []
    console = io.StringIO()

    def controlled_run(argv, cwd, log_path, seconds, absolute_deadline=None):
        index = len(calls)
        calls.append({"argv": list(map(str, argv)), "cwd": str(cwd),
                      "log_path": str(log_path), "seconds": seconds})
        log_path.parent.mkdir(parents=True, exist_ok=True)
        # The expected SHA is present in the command log even though the
        # rejected receipt must prevent the production path from reading it.
        log_path.write_text(outputs[log_path.stem], encoding="utf-8")
        value = receipt(log_path)
        if index == fail_index:
            value.update(copy.deepcopy(receipt_change or {
                "exit_code": 23, "error": "CONTROLLED_GIT_NONZERO_EXIT",
                "cleanup": {"attempted": True, "result": "confirmed"},
                "owned": [{"pid": 424243, "creation_filetime": 987654,
                           "wait": 0, "exit_api_success": True, "exit_value": 23}],
            }))
        return value

    def controlled_read(path):
        path = Path(path)
        if path.name in (label + ".log" for label in LABELS):
            reads.append(str(path))
            return path.read_bytes()
        return original_read(path)

    def failing_finalize(out_path, report, candidate_path):
        captured_reports.append(report)
        original_finalize(out_path, report, candidate_path)
        raise OSError("CONTROLLED_SECONDARY_FINALIZATION_FAILURE")

    soc_exec.run_owned = controlled_run
    soc_exec.read_log = controlled_read
    if finalization_failure:
        execution_evidence.finalize_controller = failing_finalize
    try:
        with contextlib.redirect_stdout(console):
            in_process_return = runner.main()
    finally:
        soc_exec.run_owned = original_run
        soc_exec.read_log = original_read
        execution_evidence.finalize_controller = original_finalize
        sys.argv = old_argv
        try:
            sys.path.remove(str(soc / "scripts"))
        except ValueError:
            pass

    out_json = out / "outer.json"
    outer = json.loads(out_json.read_text(encoding="utf-8")) if out_json.is_file() else None
    final_line = next((line for line in reversed(console.getvalue().splitlines())
                       if line.startswith("{")), None)
    printed_report = json.loads(final_line) if final_line else None
    return {"in_process_main_return": in_process_return,
            "return_kind": "in-process Python return value; not a child/native exit",
            "receipt_origin": "synthetic dependency result; no native child",
            "calls": calls, "prelaunch_log_reads": reads,
            "outer": outer, "printed_report": printed_report,
            "captured_report": captured_reports[-1] if captured_reports else None,
            "console": console.getvalue(), "worker_launch": (outer or printed_report or {}).get("worker_launch")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--soc-root", type=Path, required=True)
    parser.add_argument("--qualification-json", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.soc_root = args.soc_root.resolve()
    args.qualification_json = args.qualification_json.resolve()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(args.soc_root / "scripts"))
    import run_rv32_soc as corrected

    results = {"schema": "prelaunch-git-reporting-controls-v1", "status": "FAIL",
               "simulator_launches": 0, "native_execution_child_launches": 0,
               "source_baseline_git_show_subprocesses": 1,
               "source_baseline_git_show_argv": ["git", "--no-optional-locks", "-C", str(ROOT),
                                                  "show", BASE + ":scripts/run_rv32_soc.py"],
               "native_prelaunch_run_owned_processes": 0,
               "worker_launches": 0, "decoder_launches": 0,
               "receipts_are_synthetic": True,
               "expected_input_locks": {"amba_base": BASE,
                                         "soc": corrected.SPEC["soc_revision"]},
               "controls": []}

    def add(name, status, **fields):
        results["controls"].append({"name": name, "status": status, **fields})

    # Valid four-operation prelaunch and compatibility of the established intent shape.
    valid = run_direct(corrected, "valid-receipts", args.soc_root,
                       args.qualification_json, args.output)
    require(valid["ok"] and len(valid["observations"]) == 4, "VALID_RECEIPTS_FAILED")
    require(valid["legacy_git_observation_keys"] ==
            ["amba_clean", "amba_head", "soc_clean", "soc_head"], "RUN_INTENT_KEYS_CHANGED")
    require(valid["legacy_observation_fields"] == ["argv", "receipt", "stdout"],
            "RUN_INTENT_OBSERVATION_SHAPE_CHANGED")
    require(valid["source_validation"]["prelaunch_source_validation"]["passed"],
            "VALID_SOURCE_CHECKS_FAILED")
    add("valid_receipts_and_source_outputs", "PASS", result=valid)

    # Each existing receipt predicate fails independently with its actual value retained.
    for name, override, predicate in (
        ("receipt_status", {"status": "FAIL"}, "status_complete"),
        ("process_ownership", {"process_complete": False}, "process_complete"),
        ("nonzero_exit", {"exit_code": 23}, "zero_exit"),
        ("unresolved_identities", {"unresolved_owned": [{"pid": 424244}]}, "owned_processes_resolved"),
    ):
        value = run_direct(corrected, "receipt-" + name, args.soc_root,
                           args.qualification_json, args.output,
                           fail_index=0, receipt_change=override)
        entry = value["observations"][0]
        require(not value["ok"] and entry["receipt_returned"] and
                entry["failed_conditions"] == [predicate] and
                entry["acceptance_conditions"][predicate]["passed"] is False,
                "RECEIPT_PREDICATE_NOT_REJECTED:" + name)
        require(entry["receipt"] == value["observations"][0]["receipt"],
                "RECEIPT_NOT_RETAINED:" + name)
        add("receipt_rejection_" + name, "PASS", result=value)

    # Fail each Git position through the real parent and prove earlier receipts
    # persist, later operations stop, and no worker launch is requested.
    for index, label in enumerate(LABELS):
        control = run_parent(corrected, "parent-failure-position-" + str(index + 1),
                             args.soc_root, args.qualification_json, args.output,
                             fail_index=index,
                             receipt_change={"exit_code": 23, "error": "CONTROLLED_GIT_NONZERO_EXIT"})
        obs = (control["outer"] or {}).get("prelaunch_git_observations", [])
        require(control["in_process_main_return"] == 1 and len(control["calls"]) == index + 1 and
                len(obs) == index + 1 and obs[-1]["operation"] == label and
                all(item["receipt_returned"] for item in obs),
                "GIT_POSITION_RECEIPT_RETENTION_OR_SUPPRESSION_FAILED:" + label)
        require((control["worker_launch"] or {}).get("requested") is False and
                (control["worker_launch"] or {}).get("observed") is False,
                "WORKER_LAUNCH_NOT_SUPPRESSED:" + label)
        require(len(control["prelaunch_log_reads"]) == index,
                "REJECTED_RECEIPT_LOG_WAS_READ:" + label)
        add("parent_failure_at_" + label, "PASS", result=control)

    # Old/new: same expected SHA log and rejected receipt. Old outer loses the
    # receipt; corrected outer retains the entire object and the false condition.
    old_runner = load_baseline_runner()
    old = run_parent(old_runner, "old-receipt-loss", args.soc_root,
                     args.qualification_json, args.output, fail_index=0,
                     receipt_change={"exit_code": 23, "error": "CONTROLLED_GIT_NONZERO_EXIT"})
    new = run_parent(corrected, "new-receipt-retained", args.soc_root,
                     args.qualification_json, args.output, fail_index=0,
                     receipt_change={"exit_code": 23, "error": "CONTROLLED_GIT_NONZERO_EXIT"})
    old_kept_receipt = bool((old["outer"] or {}).get("prelaunch_git_observations"))
    new_ops = (new["outer"] or {}).get("prelaunch_git_observations", [])
    require(not old_kept_receipt and len(new_ops) == 1 and
            new_ops[0]["receipt"].get("error") == "CONTROLLED_GIT_NONZERO_EXIT" and
            new_ops[0]["receipt"]["cleanup"] == {"attempted": False, "result": "not-needed"} and
            new_ops[0]["receipt"]["owned"][0]["pid"] == 424242 and
            new_ops[0]["failed_conditions"] == ["zero_exit"],
            "OLD_NEW_RECEIPT_RETENTION_CONTROL_FAILED")
    require(old["prelaunch_log_reads"] == [] and new["prelaunch_log_reads"] == [],
            "EXPECTED_SHA_READ_AFTER_REJECTED_RECEIPT")
    add("old_loses_new_retains_rejected_receipt", "PASS", old=old, corrected=new,
        description="evidence-retention defect only; old code already rejected the run")

    # A run_owned exception before receipt return retains original structured evidence.
    raised = run_direct(corrected, "run-owned-raised", args.soc_root,
                        args.qualification_json, args.output, raise_index=1)
    raised_entry = raised["observations"][-1]
    require(not raised["ok"] and len(raised["observations"]) == 2 and
            raised_entry["receipt_returned"] is False and raised_entry["receipt"] is None and
            raised_entry["original_exception_operation_context"] == {"native_status": "NOT_RETURNED"} and
            raised_entry["original_exception_observations"] == [{"available": "from original exception"}],
            "RUN_OWNED_EXCEPTION_EVIDENCE_NOT_PRESERVED")
    add("run_owned_raises_before_receipt", "PASS", result=raised)

    for kind in ("log-read", "decode"):
        value = run_direct(corrected, "accepted-receipt-" + kind, args.soc_root,
                           args.qualification_json, args.output, read_failure=kind)
        entry = value["observations"][0]
        require(not value["ok"] and entry["receipt_returned"] and
                entry["phase"] == ("log_read" if kind == "log-read" else "utf8_decode") and
                entry["receipt"]["exit_code"] == 0,
                "POST_RECEIPT_FAILURE_PHASE_NOT_RETAINED:" + kind)
        add("accepted_receipt_" + kind + "_failure", "PASS", result=value)

    for name, change, failed in (
        ("source_lock_mismatch", {"prelaunch-soc-head": "wrong-soc-revision\n"},
         "soc_head_matches_required_revision"),
        ("dirty_worktree", {"prelaunch-soc-clean": " M rtl/example.sv\n"},
         "soc_worktree_clean"),
    ):
        value = run_direct(corrected, name, args.soc_root,
                           args.qualification_json, args.output, output_change=change)
        source = value["source_validation"]["prelaunch_source_validation"]
        require(not value["ok"] and len(value["observations"]) == 4 and
                source["failed_conditions"] == [failed], "SOURCE_VALIDATION_CONTROL_FAILED:" + name)
        add(name, "PASS", result=value)

    # A secondary failure after the candidate outer report was written must
    # remain separate from the primary prelaunch receipt rejection.
    secondary = run_parent(corrected, "primary-plus-secondary-finalization", args.soc_root,
                           args.qualification_json, args.output, fail_index=0,
                           receipt_change={"exit_code": 23, "error": "CONTROLLED_GIT_NONZERO_EXIT"},
                           finalization_failure=True)
    captured = secondary["captured_report"] or {}
    require(secondary["in_process_main_return"] == 1 and
            captured.get("primary_controller_error", {}).get("message") ==
            "PRELAUNCH_GIT_OBSERVATION_FAILED:prelaunch-soc-head" and
            captured.get("finalization_error", {}).get("message") ==
            "CONTROLLED_SECONDARY_FINALIZATION_FAILURE" and
            (secondary["outer"] or {}).get("prelaunch_git_observations"),
            "PRIMARY_ERROR_REPLACED_BY_SECONDARY_FINALIZATION")
    add("secondary_finalization_failure_preserves_primary", "PASS", result=secondary)

    results["counts"] = {status: sum(item["status"] == status for item in results["controls"])
                         for status in ("PASS", "FAIL", "INCOMPLETE", "NOT RUN")}
    results["status"] = "PASS" if results["counts"]["FAIL"] == 0 else "FAIL"
    results["python"] = sys.version
    results["source_sha256"] = {
        "scripts/run_rv32_soc.py": hashlib.sha256((HERE / "run_rv32_soc.py").read_bytes()).hexdigest(),
        "scripts/qualify_prelaunch_git_reporting.py": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    result_path = args.output / "controls.json"
    result_path.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("PRELAUNCH_GIT_REPORTING_CONTROLS_" + results["status"] + " " +
          json.dumps(results["counts"], sort_keys=True), flush=True)
    return 0 if results["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
