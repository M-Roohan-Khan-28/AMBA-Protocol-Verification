#!/usr/bin/env python3
"""Directed monitor qualification; does not replace the existing regression.

Every negative case must log exactly the expected fatal diagnostic. ModelSim
Starter can return process status zero even for $fatal, so the transcript is
authoritative and the actual simulator status is recorded. A timeout, compile
failure, unrelated fatal, or missing marker is a failed qualification.
--baseline-probe requires the reviewed old checker bytes
and demonstrates the old checker blind spots; it is not a DUT PASS.
"""
import argparse, datetime, hashlib, json, os, pathlib, re, shutil, sys
from soc_exec import Session, save_json

REPO_NAME = "RV32I-AXI4-Lite-SoC"
BASELINE_SHA = "f39edbe0d23e28dafced897a7792bfd5be140b0a"
CHECKER_REL = "tb/axi_protocol_checker.sv"
CHECKER_BLOB = "fdb58d3f1f0c253e8f747ba37a6d735b08202e34"
INTERFACE_REL = "tb/axi_lite_if.sv"
CASE_IDS = {
    0: "legal_aw_first_w_first_together_and_read_backpressure",
    1: "b_without_aw_or_w_held",
    2: "b_after_only_aw_held",
    3: "b_after_only_w_held",
    4: "r_without_ar_held",
    5: "same_edge_aw_w_b",
    6: "same_edge_ar_r",
    7: "older_aw_same_edge_w_b",
    8: "older_w_same_edge_aw_b",
}

def blob_hash(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def reconcile_cases(report):
    """An attempted command without an accepted result is FAIL, not suppressed."""
    accepted = {"LEGAL_TRAFFIC_ACCEPTED", "EXPECTED_VIOLATION_DETECTED", "LEGACY_BLIND_SPOT_EXPOSED"}
    results = {row['case']: row for row in report['cases']}
    attempted = {int(row['label'][5:]) for row in report['commands']
                 if re.fullmatch(r'case-[0-8]', row.get('label', ''))}
    report['case_inventory'] = [
        {'case': n, 'name': name,
         'status': ('PASS' if results[n]['result'] in accepted else 'FAIL') if n in results
                   else ('FAIL' if n in attempted else 'NOT RUN')}
        for n, name in CASE_IDS.items()]
    report['suppressed_cases'] = [r['case'] for r in report['case_inventory'] if r['status'] == 'NOT RUN']
    report['failed_cases'] = [r['case'] for r in report['case_inventory'] if r['status'] == 'FAIL']

def executable(name):
    directory = os.environ.get("MODELSIM_BIN")
    for candidate in ([str(pathlib.Path(directory) / (name + ".exe")),
                       str(pathlib.Path(directory) / name)] if directory else [name, name + ".exe"]):
        found = shutil.which(candidate)
        if found:
            return found
    raise RuntimeError("Missing required executable: " + name)

def main(params=None, enclosing_deadline=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parents[1])
    parser.add_argument("--output-dir", type=pathlib.Path, required=True)
    parser.add_argument("--checker-source", type=pathlib.Path)
    parser.add_argument("--baseline-probe", action="store_true")
    parser.add_argument("--timeout-seconds", type=int, default=60)
    parser.add_argument("--existing-output", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(params)
    root = args.repo_root.resolve()
    out = args.output_dir.resolve()
    if out.exists() and not args.existing_output:
        raise RuntimeError("Output directory already exists; choose a new evidence directory")
    out.mkdir(parents=True, exist_ok=args.existing_output)
    report = {
        "schema_version": 1,
        "kind": "monitor_negative_control_qualification",
        "repository": REPO_NAME,
        "reviewed_baseline": BASELINE_SHA,
        "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "baseline_probe": args.baseline_probe,
        "seed": None,
        "seed_note": "Directed cases; no pseudorandom stimulus",
        "commands": [],
        "cases": [],
        "overall": "FAIL",
    }
    session = Session(out, 885)
    if enclosing_deadline is not None: session.deadline = min(session.deadline, enclosing_deadline)
    def run(command, label, timeout=None, allowed=(0,)):
        text = session.command(label, command, out, timeout or args.timeout_seconds, allowed=allowed)
        return session.commands[-1]['exit_code'], text
    try:
        if args.timeout_seconds < 1:
            raise RuntimeError("Timeout must be positive")
        _, head = run(["git", "--no-optional-locks", "-C", str(root), "rev-parse", "HEAD"], "git-head", 15)
        head = head.strip()
        _, dirty = run(["git", "--no-optional-locks", "-C", str(root), "status", "--porcelain"], "git-status", 15)
        report["observed_head"] = head
        report["worktree_status"] = dirty
        checker = (args.checker_source or root / CHECKER_REL).resolve()
        interface = root / INTERFACE_REL
        bench = root / "tb/checker_response_order_test.sv"
        for file in (checker, interface, bench):
            data = file.read_bytes()
            report.setdefault("input_files", []).append({
                "path": str(file), "sha256": hashlib.sha256(data).hexdigest(),
                "raw_git_blob": blob_hash(data), "lf_normalized_git_blob": blob_hash(data.replace(b"\r\n", b"\n"))
            })
        checker_bytes = checker.read_bytes()
        if args.baseline_probe:
            # Accept Windows checkout line-ending conversion but no source edits.
            variants = [checker_bytes, checker_bytes.replace(b"\r\n", b"\n"),
                        checker_bytes.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")]
            if CHECKER_BLOB not in [blob_hash(item) for item in variants]:
                raise RuntimeError("Legacy checker bytes do not match the reviewed Git blob")
        elif b"AXI_CHECKER_B_DEPENDENCY" not in checker_bytes or b"AXI_CHECKER_R_DEPENDENCY" not in checker_bytes:
            raise RuntimeError("Corrected checker dependency diagnostics are absent")
        vlib, vlog, vsim = (executable(tool) for tool in ("vlib", "vlog", "vsim"))
        for tool in (vlog, vsim):
            code, _ = run([tool, "-version"], pathlib.Path(tool).stem + "-version")
            if code:
                raise RuntimeError("Simulator version query failed: " + tool)
        code, _ = run([vlib, "work"], "vlib")
        if code:
            raise RuntimeError("vlib failed")
        code, log = run([vlog, "-sv", str(interface), str(checker), str(bench)], "compile")
        if code or re.search(r"\*\*\s+(?:Error|Fatal):", log):
            raise RuntimeError("Compilation failed")
        for number, name in CASE_IDS.items():
            command = [vsim, "-c", "-onfinish", "exit", "checker_response_order_test",
                       "+CASE=" + str(number), "-do",
                       "onerror {quit -code 1}; onbreak {quit -code 1}; run -all; quit -code 0"]
            code, log = run(command, "case-" + str(number), allowed=(0, 1))
            generic_error = bool(re.search(r"\*\*\s+Error:", log))
            forbidden = bool(re.search(r"CHECKER_ORDER_(?:TIMEOUT|INVALID_CASE|POSITIVE_COUNTS)", log))
            monitor_token = "AXI_CHECKER_R_DEPENDENCY" if number in (4, 6) else "AXI_CHECKER_B_DEPENDENCY"
            fatals = [line for line in log.splitlines() if re.search(r"\*\*\s+Fatal:", line)]
            if number == 0:
                ok = code == 0 and "CHECKER_ORDER_POSITIVE_PASS writes=3 reads=1" in log
                ok = ok and not re.search(r"\*\*\s+(?:Error|Fatal):", log)
                status = "LEGAL_TRAFFIC_ACCEPTED" if ok else "FAIL"
            elif args.baseline_probe:
                expected = "CHECKER_ORDER_UNDETECTED case=" + str(number)
                ok = len(fatals) == 1 and expected in fatals[0] and monitor_token not in log
                ok = ok and not generic_error and not forbidden
                status = "LEGACY_BLIND_SPOT_EXPOSED" if ok else "FAIL"
            else:
                ok = len(fatals) == 1 and monitor_token in fatals[0] and "CHECKER_ORDER_UNDETECTED" not in log
                ok = ok and not generic_error and not forbidden
                # A second fatal or unexpected simulator diagnostic cannot count as detection.
                status = "EXPECTED_VIOLATION_DETECTED" if ok else "FAIL"
            report["cases"].append({"case": number, "name": name, "exit_code": code,
                                    "result": status, "log": "case-" + str(number) + ".log"})
            if not ok:
                raise RuntimeError("Unexpected result in case " + str(number))
        report["overall"] = "BASELINE_BLIND_SPOTS_DEMONSTRATED" if args.baseline_probe else "QUALIFICATION_PASS"
    except Exception as exc:
        report["error"] = str(exc)
    finally:
        report["finished_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        report["commands"] = session.commands
        reconcile_cases(report)
        save_json(out / "RESULTS.json", report)
        summary = [report["overall"], "Repository: " + REPO_NAME, "Reviewed baseline: " + BASELINE_SHA,
                   "Observed HEAD: " + report.get("observed_head", "UNAVAILABLE"),
                   "No random seed: directed monitor qualification."]
        summary += ["case {case}: {name}: {result} (exit {exit_code})".format(**row) for row in report["cases"]]
        if "error" in report:
            summary.append("ERROR: " + report["error"])
        # The outer worker log captures this summary without a second file write.
        print("\n".join(summary))
    return 0 if report["overall"] in ("QUALIFICATION_PASS", "BASELINE_BLIND_SPOTS_DEMONSTRATED") else 1

if __name__ == "__main__":
    from soc_runner import launch
    argv = sys.argv[1:]
    try:
        pos = argv.index('--output-dir'); out = argv[pos+1]
        del argv[pos:pos+2]
        sys.exit(launch('checker', out, argv))
    except Exception as error:
        print('FAIL STARTUP: ' + repr(error), file=sys.stderr)
        sys.exit(1)
