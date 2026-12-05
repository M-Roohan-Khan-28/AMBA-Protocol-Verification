"""Run the no-HDL journal qualification under the existing execution bundle contract."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--soc-root", type=Path, required=True)
    args = p.parse_args()
    args.output = args.output.resolve()
    args.soc_root = args.soc_root.resolve()
    sys.path.insert(0, str(args.soc_root / "scripts"))
    from soc_exec import run_owned, save_json
    from execution_evidence import finalize_controller
    qualification_dir = args.output / "qualification"
    cmd = [sys.executable, "-B", str(HERE / "qualify_run_journal.py"),
           "--output", str(qualification_dir), "--soc-root", str(args.soc_root)]
    receipt = run_owned(cmd, ROOT, args.output / "qualification-worker.log", 180)
    qualification = None
    detail = None
    try:
        qualification = json.loads((qualification_dir / "qualification.json").read_text(encoding="utf-8"))
    except Exception as exc:
        detail = type(exc).__name__ + ":" + str(exc)
    passed = (receipt.get("status") == "COMPLETE" and receipt.get("process_complete") is True and
              receipt.get("exit_code") == 0 and not receipt.get("unresolved_owned") and
              qualification is not None and qualification.get("status") == "PASS" and
              qualification.get("qualifier_exit") == 0 and
              qualification.get("counts") == {"PASS":4,"FAIL":0,"NOT RUN":0} and
              all(row.get("status") == "PASS" for row in qualification.get("fixtures",{}).values()))
    candidate = {"schema":"rv32i-run-journal-qualification-bundle-v1",
                 "status":"PASS" if passed else "FAIL", "acceptance":"CANDIDATE_ONLY",
                 "suites":[{"name":name,"status":row.get("status","NOT RUN"),
                            "diagnostic":row.get("diagnostic")}
                           for name,row in (qualification or {}).get("fixtures",{}).items()],
                 "counts":(qualification or {}).get("counts",{"PASS":0,"FAIL":0,"NOT RUN":4}),
                 "simulator_launches":0,"qualification_sha256":None if qualification is None else
                   __import__("hashlib").sha256((qualification_dir/"qualification.json").read_bytes()).hexdigest(),
                 "qualification":qualification,"error":detail}
    report = {"acceptance":"CANDIDATE_ONLY","outer_exit":0 if passed else 1,
              "worker_exit":receipt.get("exit_code"),"worker":receipt,
              "error":None if passed else (detail or "JOURNAL_QUALIFICATION_FAILED")}
    save_json(args.output / "results.json", candidate)
    finalize_controller(args.output, report, args.output / "results.json")
    print("JOURNAL_QUALIFICATION_CONTROLLER_" + ("PASS" if passed else "FAIL"), flush=True)
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())