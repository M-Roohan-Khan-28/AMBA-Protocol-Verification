"""Render crops selected from actual RV32I simulator VCD edges, never expected data."""
import argparse
import bisect
import hashlib
import json
from pathlib import Path
import vcd_to_svg


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    result = json.loads((a.run / 'results.json').read_text(encoding='utf-8'))
    if result['status'] != 'PASS' or not result['input_hashes_unchanged']:
        raise RuntimeError('Require completed passing source-checked run')
    a.output.mkdir(parents=True, exist_ok=False)
    figures = []
    for case, event in [('isa_aw_first', 'write'), ('isa_w_first', 'write'),
                        ('isa_simultaneous', 'write'), ('isa_varying_stalls', 'read'),
                        ('reset_b_held', 'reset'), ('reset_r_held', 'reset')]:
        path = a.run / (case + '.vcd')
        trace = vcd_to_svg.parse_vcd(path)
        assert trace.timescale == '1ps'
        def seq(n):
            return trace.events[trace.signals['rv32_soc_uvm.' + n].code]
        def before(n, t):
            values = seq(n)
            i = bisect.bisect_left([x[0] for x in values], t) - 1
            return values[i][1] if i >= 0 else 'x'
        edges = [t for t, value in seq('clk') if value == '1' and before('v.reset_n', t) == '1']
        if event == 'write':
            aw = next(t for t in edges if before('m.awvalid', t) == before('m.awready', t) == '1')
            w = next(t for t in edges if before('m.wvalid', t) == before('m.wready', t) == '1')
            if case == 'isa_aw_first': assert aw < w
            elif case == 'isa_w_first': assert w < aw
            else: assert aw == w
            start, end = min(aw, w) - 25000, max(aw, w) + 85000
            measured = {'aw_accept_tick': aw, 'w_accept_tick': w}
        elif event == 'read':
            tick = next(t for t in edges if before('m.arvalid', t) == '1' and before('m.arready', t) == '0')
            start, end = tick - 25000, tick + 200000
            measured = {'ar_stall_tick': tick}
        else:
            tick = next(t for t, value in seq('v.reset_n') if t > 0 and value == '0')
            start, end = tick - 65000, tick + 85000
            measured = {'reset_assert_tick': tick}
        signals = ['clk', 'v.reset_n', 'req', 'ready', 'done', 'm.awvalid', 'm.awready',
                   'm.awaddr', 'm.wvalid', 'm.wready', 'm.wdata', 's.bvalid', 's.bready']
        if event == 'read' or case == 'reset_r_held':
            signals = ['clk', 'v.reset_n', 'req', 'ready', 'done', 'addr', 'load',
                       'm.arvalid', 'm.arready', 'm.araddr', 's.rvalid', 's.rready', 's.rdata']
        output = a.output / (case + '.svg')
        assert vcd_to_svg.main(['--vcd', str(path), '--signals', *['rv32_soc_uvm.' + s for s in signals],
            '--start', str(max(0, start)), '--end', str(min(trace.last_tick, end)), '--output', str(output),
            '--origin', 'simulator', '--title', 'Measured RV32I AXI4-Lite: ' + case]) == 0
        raw = path.read_bytes()
        meta_path = output.with_suffix('.json')
        meta = json.loads(meta_path.read_text(encoding='utf-8'))
        meta.update(source_revision=result['amba_revision'], dut_revision=result['source_lock'],
            capture_path='../' + a.run.name + '/' + path.name,
            source_representation='Original simulator bytes; committed with scoped -text, no conversion',
            captured_sha256=hashlib.sha256(raw).hexdigest(), committed_sha256_expected=hashlib.sha256(raw).hexdigest(),
            crlf_count=raw.count(b'\r\n'), lf_count=raw.count(b'\n'), measured_event=measured)
        meta_path.write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
        figures.append({'figure': output.name, 'metadata': meta_path.name, **meta})
    manifest = {'renderer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'parser_sha256': hashlib.sha256(Path(vcd_to_svg.__file__).read_bytes()).hexdigest(),
                'figures': figures, 'note': 'VCD final values per tick; crops illustrate, scoreboards decide acceptance.'}
    (a.output / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
