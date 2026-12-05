"""Bounded no-HDL qualification of the RV32I progress journal."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from run_journal import RunJournal, read_events, reconcile


def require(ok, diagnostic):
    if not ok:
        raise RuntimeError(diagnostic)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--soc-root", type=Path, required=True)
    p.add_argument("--fixture", type=Path, default=HERE / "journal_fixture.py")
    args = p.parse_args()
    args.output = args.output.resolve()
    args.soc_root = args.soc_root.resolve()
    args.fixture = args.fixture.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(args.soc_root / "scripts"))
    from soc_exec import run_owned, save_json, read_log, bounded_io
    records = {mode: {"status": "NOT RUN", "receipt": None} for mode in ("normal", "failure", "interrupt", "incomplete")}
    overall = {"schema": "rv32i-run-journal-qualification-v1", "status": "FAIL",
               "fixture_sha256": __import__("hashlib").sha256(args.fixture.read_bytes()).hexdigest(),
               "journal_sha256": __import__("hashlib").sha256((HERE / "run_journal.py").read_bytes()).hexdigest(),
               "fixtures": records, "failures": [], "simulator_launches": 0}
    current_mode = None
    try:
        for mode in records:
            current_mode = mode
            out = args.output / mode
            argv = [sys.executable, "-B", str(args.fixture), "--mode", mode,
                    "--output", str(out), "--soc-root", str(args.soc_root)]
            receipt = run_owned(argv, ROOT, args.output / (mode + ".log"), 8)
            rec = records[mode]
            rec["receipt"] = receipt
            text = read_log(args.output / (mode + ".log")).decode("utf-8", errors="replace")
            rec["log_sha256"] = __import__("hashlib").sha256((args.output / (mode + ".log")).read_bytes()).hexdigest()
            require(receipt.get("process_complete") is True and receipt.get("status") == "COMPLETE" and
                    not receipt.get("unresolved_owned"), mode + ":OWNED_PROCESS_COMPLETION")
            require("TraceRpt" not in text and "vlog.exe" not in text and "vsim.exe" not in text,
                    mode + ":UNEXPECTED_TOOL_LAUNCH")
            events = read_events(out / "progress.jsonl")
            intent = json.loads((out / "run-intent.json").read_text(encoding="utf-8"))
            require(intent.get("authority") == "NON_AUTHORITATIVE_PROGRESS_ONLY", mode + ":INTENT_AUTHORITY")
            rows = reconcile(intent, events)
            rec["reconciliation"] = rows
            if mode == "normal":
                result = json.loads((out / "fixture-result.json").read_text(encoding="utf-8"))
                require(receipt["exit_code"] == 0 and result["status"] == "PASS_CANDIDATE" and
                        rows["cases"][0]["reconciliation"] == "PASS_CANDIDATE_NOT_ACCEPTED" and
                        not rows["cases"][0]["accepted_completed_result"] and "FIXTURE_NORMAL_COMPLETE" in text,
                        "NORMAL_CONTROL_MISMATCH")
                accepted_journal = RunJournal(out, bounded_io)
                accepted_journal.emit("case_result_accepted", case="fixture_case",
                                      basis="VALIDATED_FINAL_RESULT_BUNDLE")
                rows = reconcile(intent, read_events(out / "progress.jsonl"), {"fixture_case"})
                rec["reconciliation"] = rows
                require(rows["cases"][0]["reconciliation"] == "ACCEPTED_COMPLETED_RESULT",
                        "NORMAL_ACCEPTANCE_RECONCILIATION_MISMATCH")
            elif mode == "failure":
                result = json.loads((out / "fixture-result.json").read_text(encoding="utf-8"))
                diagnostics = re.findall(r"^FIXTURE_EXPECTED_FAILURE exact=(.*?)\r?$", text, re.M)
                require(receipt["exit_code"] == 23 and result.get("diagnostic") == "JOURNAL_FIXTURE_FAILURE" and
                        diagnostics == ["JOURNAL_FIXTURE_FAILURE"] and
                        rows["cases"][0]["reconciliation"] == "TERMINAL_FAIL_NOT_ACCEPTED",
                        "INTENDED_FAILURE_CONTROL_MISMATCH")
            elif mode == "interrupt":
                result = json.loads((out / "fixture-result.json").read_text(encoding="utf-8"))
                require(receipt["exit_code"] == 130 and result.get("status") == "INCOMPLETE" and
                        result.get("exit_code") is None and result.get("diagnostic") == "CONTROLLED_JOURNAL_INTERRUPTION" and
                        rows["cases"][0]["reconciliation"] == "TERMINAL_INCOMPLETE_NOT_ACCEPTED" and
                        "FIXTURE_CONTROLLED_INTERRUPTION" in text,
                        "INTERRUPTION_CONTROL_MISMATCH")
            else:
                require(receipt["exit_code"] == 75 and not (out / "fixture-result.json").exists() and
                        rows["cases"][0]["reconciliation"] == "INCOMPLETE_NO_TERMINAL" and
                        rows["cases"][0]["accepted_completed_result"] is False and
                        "FIXTURE_ABRUPT_STOP_AFTER_DURABLE_START" in text,
                        "INCOMPLETE_RECONCILIATION_MISMATCH")
            rec["status"] = "PASS"
        overall["status"] = "PASS"
    except Exception as exc:
        if current_mode is not None and records[current_mode]["status"] == "NOT RUN":
            records[current_mode]["status"] = "FAIL"
            records[current_mode]["diagnostic"] = str(exc)
        overall["failures"].append({"diagnostic": str(exc), "type": type(exc).__name__, "case": current_mode})
    overall["counts"] = {s: sum(v["status"] == s for v in records.values()) for s in ("PASS", "FAIL", "NOT RUN")}
    overall["qualifier_exit"] = 0 if overall["status"] == "PASS" and overall["counts"] == {"PASS": 4, "FAIL": 0, "NOT RUN": 0} else 1
    save_json(args.output / "qualification.json", overall)
    print("JOURNAL_QUALIFICATION_" + overall["status"] + " " + json.dumps(overall["counts"], sort_keys=True), flush=True)
    return overall["qualifier_exit"]


if __name__ == "__main__":
    raise SystemExit(main())