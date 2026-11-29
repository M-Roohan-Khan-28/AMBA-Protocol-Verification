#!/usr/bin/env python3
"""Render short actual ALU captures; never synthesize expected waveform values."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import vcd_to_svg


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--vcd', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--source-revision', required=True)
    args = ap.parse_args()
    if args.output.exists():
        ap.error('Use a fresh figure directory')
    trace = vcd_to_svg.parse_vcd(args.vcd)
    if trace.timescale != '1ps' or trace.last_tick <= 0:
        raise ValueError('Require a nonempty 1ps simulator capture')
    names = ['a', 'b', 'op', 'y', 'carry', 'zero', 'sample', 'serial_id']
    signals = ['alu_uvm_top.bus.' + n for n in names]
    for n in signals:
        if n not in trace.signals:
            raise ValueError('Missing actual public signal: ' + n)
    raw = args.vcd.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    args.output.mkdir(parents=True)
    # Choose windows from recorded operation transitions. 24 ns spans six
    # vectors; no values/timestamps are invented by the renderer.
    op_signal = trace.signals['alu_uvm_top.bus.op']
    changes = trace.events[op_signal.code]
    shift_tick = next(t for t, v in changes if set(v) <= {'0', '1'} and int(v, 2) in (5, 6))
    windows = [('arithmetic-flags', 0, min(trace.last_tick, 48000)),
               ('shift-aliases', max(0, shift_tick - 4000), min(trace.last_tick, shift_tick + 48000))]
    manifest = dict(origin='simulator', source_revision=args.source_revision,
                    capture_filename=args.vcd.name, captured_sha256=digest,
                    committed_sha256=digest, byte_policy='Exact captured bytes; report-scoped Git -text',
                    bytes=len(raw), crlf_count=raw.count(b'\r\n'), lf_count=raw.count(b'\n'),
                    renderer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), figures=[])
    for label, start, end in windows:
        output = args.output / (label + '.svg')
        if vcd_to_svg.main(['--vcd', str(args.vcd), '--output', str(output), '--signals', *signals,
                           '--start', str(start), '--end', str(end), '--origin', 'simulator',
                           '--title', 'Measured ALU ' + label + ' (exact captured bytes)']):
            raise RuntimeError('Actual capture rendering failed')
        metadata = output.with_suffix('.json')
        obj = json.loads(metadata.read_text())
        obj.update(source_representation='Original simulator VCD, committed byte-for-byte with -text',
                   captured_sha256=digest, committed_sha256=digest, source_revision=args.source_revision)
        metadata.write_text(json.dumps(obj, indent=2) + '\n', encoding='utf-8')
        manifest['figures'].append(dict(figure=output.name, metadata=metadata.name, start_tick=start, end_tick=end))
    (args.output / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
