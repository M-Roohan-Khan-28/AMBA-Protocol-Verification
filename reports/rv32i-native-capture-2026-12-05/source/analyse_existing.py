"""Read only the existing XML/capture records; emit two task-scoped extracts.

No process launches, decoding, recording, workload execution or production edits.
Raw pointers stay in the private extract. Output creation is exclusive.
"""
from pathlib import Path
import collections
import ctypes
import datetime
import hashlib
import json
import re
import xml.etree.ElementTree as ET

r = Path(__file__).resolve().parent.parent
p = r / 'analysis/events-raw.xml'
ns = {'e': 'http://schemas.microsoft.com/win/2004/08/events/event'}

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

w = json.loads((r / 'worker-result.json').read_text())
c = json.loads((r / 'capture-result.json').read_text())
counts = collections.Counter()
errors, headers, procs, threads, io = [], [], [], [], []
n, lo, hi, target = 0, None, None, None
for _, e in ET.iterparse(p, events=('end',)):
    if e.tag.rsplit('}', 1)[-1] != 'Event':
        continue
    s = e.find('e:System', ns)
    pv = s.find('e:Provider', ns).attrib
    name = pv.get('Name', pv.get('Guid', 'UNNAMED'))
    counts[name] += 1
    n += 1
    t = int(s.find('e:TimeCreated', ns).attrib['RawTime'])
    lo = t if lo is None else min(lo, t)
    hi = t if hi is None else max(hi, t)
    eid = int(s.findtext('e:EventID', namespaces=ns))
    ver = int(s.findtext('e:Version', namespaces=ns))
    op = int(s.findtext('e:Opcode', namespaces=ns))
    ex = s.find('e:Execution', ns).attrib
    pid, tid = int(ex['ProcessID']), int(ex['ThreadID'])
    data = {d.attrib['Name']: (d.text or '').strip()
            for d in e.findall('e:EventData/e:Data', ns)}
    err = e.find('e:ProcessingErrorData', ns)
    if err is not None:
        errors.append(dict(provider=name, event_id=eid, version=ver,
                           opcode=op, raw_qpc=t,
                           error_code=err.findtext('e:ErrorCode', namespaces=ns)))
    if 'PerfFreq' in data:
        headers.append({k: data.get(k) for k in
                        ['PerfFreq', 'EventsLost', 'BuffersLost', 'BuffersWritten',
                         'LogFileMode', 'StartTime', 'EndTime']})
    if name == 'Microsoft-Windows-Kernel-Process':
        if eid in (1, 2) and data.get('ProcessID') in ('24188', '22696'):
            fields = {k: data.get(k) for k in
                      ['ProcessID', 'CreateTime', 'ExitTime', 'ParentProcessID',
                       'ProcessSequenceNumber', 'ProcessTokenIsElevated',
                       'MandatoryLabel', 'ImageName']}
            if fields.get('ImageName'):
                fields['ImageName'] = fields['ImageName'].rsplit('\\', 1)[-1]
            procs.append(dict(event_id=eid, version=ver, raw_qpc=t, data=fields))
        if (eid in (3, 4) and data.get('ProcessID') == '24188'
                and data.get('ThreadID') == '24316'):
            threads.append(dict(event_id=eid, version=ver, raw_qpc=t,
                                pid=24188, tid=24316))
    if name == 'Microsoft-Windows-Kernel-File' and pid == 24188 and tid == 24316:
        io.append(dict(event_id=eid, version=ver, raw_qpc=t,
                       pid=pid, tid=tid, data=data))
        if eid == 12 and data.get('FileName', '').endswith('\\focused-01\\controls.json'):
            target = io[-1]
    e.clear()
assert target is not None
pending, pairs = {}, []
for row in sorted(io, key=lambda x: x['raw_qpc']):
    irp = row['data'].get('Irp')
    if not irp:
        continue
    if row['event_id'] == 24:
        start = pending.pop(irp, None)
        if (start and start['event_id'] in (16, 21)
                and start['data'].get('FileObject') == target['data']['FileObject']):
            pairs.append(dict(start=start, end=row,
                              seconds=(row['raw_qpc'] - start['raw_qpc']) / 10_000_000))
    else:
        pending[irp] = row
assert len(pairs) == 2
ident = []
for pid, ft in {24188: 134409249003672591, 22696: 134409249003913142}.items():
    row = next(x for x in procs if x['event_id'] == 1
               and x['data']['ProcessID'] == str(pid))
    m = re.search(r'(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\.(\d+)Z',
                  row['data']['CreateTime'])
    assert m
    fraction = m.group(2)
    assert len(fraction) >= 7 and not fraction[7:].strip('0')
    delta = (datetime.datetime.strptime(m.group(1), '%Y-%m-%dT%H:%M:%S')
             - datetime.datetime(1601, 1, 1))
    actual = (delta.days * 86400 + delta.seconds) * 10_000_000 + int(fraction[:7])
    assert actual == ft and row['data']['ProcessTokenIsElevated'] == '0'
    ident.append(dict(pid=pid, receipt_creation_filetime=ft,
                      etl_creation_filetime=actual, match=True, elevated=False,
                      process_start_qpc=row['raw_qpc']))
clocks = []
for label, x in [('controller_before', c['clock_before']),
                 ('controller_after', c['clock_after']),
                 ('worker_before_qualifier', w['clock_before_qualifier']),
                 ('worker_before_decode', w['clock_before_decode']),
                 ('worker_final', w['clock_final'])]:
    ok = (x['qpc_frequency'] == 10_000_000
          and x['monotonic_before_ns'] <= x['qpc'] * 100 <= x['monotonic_after_ns'])
    assert ok
    clocks.append(dict(label=label, **x, qpc_inside_monotonic_bracket=ok))
py = w['python_observation'][0]['calls'][0]
comparison = []
for pair, op in zip(pairs, ['write', 'fsync']):
    assert pair['end']['data']['Status'] == '0x0'
    a = next(e['at'] for e in py['events'] if e['event'] == 'python_c_call'
             and e.get('operation') == op)
    b = next(e['at'] for e in py['events'] if e['event'] == 'python_c_return'
             and e.get('operation') == op)
    assert a <= pair['start']['raw_qpc'] / 1e7 <= pair['end']['raw_qpc'] / 1e7 <= b
    comparison.append(dict(operation=op, pid=24188, tid=24316,
                           python_start=a, python_return=b, python_seconds=b-a,
                           native_start_qpc=pair['start']['raw_qpc'],
                           native_completion_qpc=pair['end']['raw_qpc'],
                           native_seconds=pair['seconds'], native_status='0x0',
                           start_event_id=pair['start']['event_id'], end_event_id=24,
                           bytes=int(pair['start']['data']['IOSize'], 0) if op == 'write' else None))
buf = ctypes.create_unicode_buffer(32768)
fn = ctypes.windll.kernel32.QueryDosDeviceW
fn.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32]
fn.restype = ctypes.c_uint32
assert fn('D:', buf, len(buf))
assert target['data']['FileName'].startswith(buf.value + '\\')
summary = dict(schema='rv32-scoped-native-correlation-v1',
               scope='Existing XML analysis only; no new decode or workload',
               analyser_sha256=sha(Path(__file__)),
               xml_bytes=p.stat().st_size, xml_sha256=sha(p),
               etl_bytes=(r / 'trace/focused.etl').stat().st_size,
               etl_sha256=sha(r / 'trace/focused.etl'), event_count=n,
               raw_qpc_range=[lo, hi], provider_counts=dict(counts), trace_headers=headers,
               schema_errors=errors, task_identity_matches=ident,
               task_process_events=procs, target_thread_lifetime=threads,
               clock_alignment=clocks, target=str(r / 'focused-01/controls.json'),
               python_native_comparison=comparison,
               limitations=[
                   'Header reports 2 lost events and 0 lost buffers. Missing events do not establish absence.',
                   '7 processing errors affect system metadata; none observed for the two required manifest providers.',
                   'No scheduler/context-switch, kernel stack or device-service attribution; no USB/fsync/scheduler cause established.',
                   'Later three-control failure occurred after capture; this trace does not explain it.',
                   'Historical rejected persistence boundary NOT REPRODUCED; no fix or general repeatability claim.'])
private = dict(target_create=target, target_io_pairs=pairs, drive_device=buf.value,
               scope='Task file/thread only; keep raw pointers private')
for name, obj in [('scoped-native-analysis.private.json', private),
                  ('scoped-native-summary.json', summary)]:
    with (r / 'analysis' / name).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, indent=2, ensure_ascii=True)
        f.write('\n')
print(json.dumps(dict(events=n, headers=headers, schema_errors=len(errors),
                      identities=ident, comparison=comparison)))
