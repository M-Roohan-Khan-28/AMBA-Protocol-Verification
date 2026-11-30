"""Run the real RV32 verification-only channel link against a focused timed top."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ENV = ROOT / "verification/rv32_uvm"
SIM = Path("C:/MXR/Quartus/25.1/questa_fse/win64")
UVM = SIM.parent / "uvm-1.2"
INC = SIM.parent / "verilog_src/uvm-1.2/src"
BASE = "653e80018aab77fa2cb6bdec04f496e4cff4cf84"
TB = ROOT / "tb/rv32_stall_link_qualification.sv"
BAD = re.compile(r"(?:\*\*\s+(?:Error|Fatal):|^# UVM_(?:ERROR|FATAL).*?|SOC_WATCHDOG)", re.M)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(ok, diagnostic):
    if not ok:
        raise RuntimeError(diagnostic)


def git_bytes(*args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(ROOT), *args])


def compile_and_run(label, soc, output, link_source, run_owned, read_log, seed):
    output.mkdir(parents=True, exist_ok=False)
    build = output / "build"
    build.mkdir()
    files = [soc / token for token in (soc / "scripts/cpu.f").read_text(encoding="utf-8").split()]
    sources = [soc / "tb/axi_lite_if.sv", *files, soc / "rtl/memory/sram.sv",
               soc / "rtl/axi/axi_lite_master.sv", soc / "rtl/axi/axi_lite_slave.sv",
               link_source, ENV / "rv32_soc_assertions.sv", TB]
    source_hashes = {str(path): sha(path) for path in sources}
    receipts = []

    def execute(name, argv, cwd, seconds=120):
        receipt = run_owned(argv, cwd, output / (name + ".log"), seconds)
        receipts.append({"label": name, "receipt": receipt, "argv": list(map(str, argv))})
        require(receipt.get("status") == "COMPLETE" and receipt.get("process_complete") is True and
                not receipt.get("unresolved_owned"), label + ":" + name + ":PROCESS_INCOMPLETE")
        return receipt, read_log(output / (name + ".log")).decode("utf-8", errors="replace")

    lib_receipt, lib_text = execute("vlib", [str(SIM / "vlib.exe"), "work"], build, 30)
    require(lib_receipt.get("exit_code") == 0 and not BAD.search(lib_text), label + ":VLIB_FAILED")
    compile_argv = [str(SIM / "vlog.exe"), "-sv", "-L", str(UVM), "+incdir+" + str(INC),
                    "+incdir+" + str(ENV), *map(str, sources)]
    compile_receipt, compile_text = execute("compile", compile_argv, build)
    require(compile_receipt.get("exit_code") == 0 and not BAD.search(compile_text), label + ":COMPILE_FAILED")
    wave = output / "stall-link.vcd"
    do_script = ("onerror {quit -force -code 1}; run -all; "
                 "if {[examine -radix unsigned /rv32_stall_link_qualification/test_failed] == 1} "
                 "{quit -force -code 1}; "
                 "if {[examine -radix unsigned /rv32_stall_link_qualification/test_passed] != 1} "
                 "{quit -force -code 1}; quit -force -code 0")
    sim_argv = [str(SIM / "vsim.exe"), "-c", "-onfinish", "stop", "-voptargs=+acc", "-sv_seed", str(seed),
                "-L", str(UVM), "work.rv32_stall_link_qualification", "+WAVE=" + str(wave),
                "-do", do_script]
    sim_receipt, sim_text = execute("simulation", sim_argv, build)
    marker_count = sim_text.count("STALL_LINK_PASS ")
    diag_matches = re.findall(r"STALL_LINK_DIAGNOSTIC ([A-Z0-9_]+) ([^\r\n]*)", sim_text)
    return {"label": label, "sources": source_hashes, "commands": receipts,
            "simulator_exit": sim_receipt.get("exit_code"), "simulator_log_sha256": sha(output / "simulation.log"),
            "pass_marker_count": marker_count, "diagnostics": diag_matches,
            "waveform": {"path": str(wave), "exists": wave.is_file(),
                         "size_bytes": wave.stat().st_size if wave.is_file() else None,
                         "sha256": sha(wave) if wave.is_file() else None},
            "simulator_text_has_fatal": bool(BAD.search(sim_text)), "simulator_text": sim_text}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--soc-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=682016495)
    args = parser.parse_args()
    args.soc_root = args.soc_root.resolve()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    sys.path.insert(0, str(args.soc_root / "scripts"))
    from soc_exec import run_owned, read_log, save_json
    from run_rv32_soc import mutation

    report = {"schema": "rv32-stall-link-qualification-v1", "status": "FAIL",
              "seed": args.seed, "soc_revision": subprocess.check_output(
                  ["git", "--no-optional-locks", "-C", str(args.soc_root), "rev-parse", "HEAD"], text=True).strip(),
              "amba_revision": subprocess.check_output(["git", "--no-optional-locks", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip(),
              "simulator_version": None, "old_control": None, "corrected_control": None,
              "progress_mutation_anchor": None, "failures": []}
    try:
        version_receipt = run_owned([str(SIM / "vsim.exe"), "-version"], ROOT, args.output / "version.log", 30)
        version_text = read_log(args.output / "version.log").decode("utf-8", errors="replace")
        require(version_receipt.get("status") == "COMPLETE" and version_receipt.get("exit_code") == 0,
                "SIMULATOR_VERSION_PROBE_FAILED")
        report["simulator_version"] = version_text.strip()
        require((UVM / "uvm-1.2" / "uvm_pkg.sv").exists() or
                (UVM / "src" / "uvm_pkg.sv").exists() or INC.exists(), "QUALIFIED_UVM_INCLUDE_MISSING")

        old_path = args.output / "old-rv32_soc_uvm.sv"
        old_path.write_bytes(git_bytes("show", BASE + ":verification/rv32_uvm/rv32_soc_uvm.sv"))
        old_blob = subprocess.check_output(["git", "--no-optional-locks", "-C", str(ROOT), "rev-parse",
                                            BASE + ":verification/rv32_uvm/rv32_soc_uvm.sv"], text=True).strip()
        report["old_source"] = {"revision": BASE, "blob": old_blob, "sha256": sha(old_path)}

        mutation_dir = args.output / "progress-mutation-anchor"
        mutation_dir.mkdir()
        mutation_out = mutation_dir / "generated"
        mutation_out.mkdir()
        replacements, mutation_info = mutation(args.soc_root, mutation_out, "progress")
        generated = next(iter(replacements.values()))
        require(mutation_info["path"] == "verification/rv32_uvm/rv32_soc_uvm.sv" and
                generated.read_text(encoding="utf-8").count("wire ro=1'b0;") == 1,
                "PROGRESS_MUTATION_ANCHOR_NOT_UNIQUELY_UPDATED")
        report["progress_mutation_anchor"] = {**mutation_info, "generated_sha256": sha(generated),
                                               "generated_path": str(generated),
                                               "anchor_count_before": 1, "replacement_count": 1}

        old = compile_and_run("old", args.soc_root, args.output / "old", old_path,
                              run_owned, read_log, args.seed)
        if old["simulator_exit"] == 0 and old["pass_marker_count"] == 1 and not old["simulator_text_has_fatal"]:
            old_status = "PASS_NOT_REPRODUCED"
        elif (old["simulator_exit"] != 0 and old["pass_marker_count"] == 0 and old["simulator_text_has_fatal"] and old["diagnostics"] and
              old["diagnostics"][0][0] == "MODE4_GATE_DID_NOT_REEVALUATE"):
            old_status = "EXPECTED_OLD_CONTROL_FAILURE"
        else:
            old_status = "UNEXPECTED_OLD_CONTROL_RESULT"
        old["status"] = old_status
        report["old_control"] = old

        corrected = compile_and_run("corrected", args.soc_root, args.output / "corrected", ENV / "rv32_soc_uvm.sv",
                                    run_owned, read_log, args.seed)
        require(corrected["simulator_exit"] == 0 and corrected["pass_marker_count"] == 1 and
                not corrected["simulator_text_has_fatal"] and corrected["waveform"]["exists"],
                "CORRECTED_LINK_CONTROL_FAILED")
        corrected["status"] = "PASS"
        report["corrected_control"] = corrected
        require(old_status in ("PASS_NOT_REPRODUCED", "EXPECTED_OLD_CONTROL_FAILURE"),
                "OLD_CONTROL_RESULT_UNCLASSIFIED")
        report["status"] = "PASS"
    except Exception as exc:
        report["failures"].append({"type": type(exc).__name__, "diagnostic": str(exc)})
        report["status"] = "FAIL"
    report["qualifier_exit"] = 0 if report["status"] == "PASS" else 1
    save_json(args.output / "qualification.json", report)
    print("RV32_STALL_LINK_QUALIFICATION_" + report["status"], flush=True)
    return report["qualifier_exit"]


if __name__ == "__main__":
    raise SystemExit(main())
