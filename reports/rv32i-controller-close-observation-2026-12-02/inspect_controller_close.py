"""One ACK-loss observation around the unchanged, locked SoC executor.

Only the qualifier process is instrumented. Its controller child imports the
ordinary locked executor. Timed observations stay in memory until it returns.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import threading
import time


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--amba', type=Path, required=True)
    p.add_argument('--soc', type=Path, required=True)
    p.add_argument('--bundle', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--worker', action='store_true')
    a = p.parse_args()
    sys.path.insert(0, str(a.soc / 'scripts'))
    import soc_exec
    if not a.worker:
        a.output.mkdir(exist_ok=False)
        command = [sys.executable, '-B', str(Path(__file__).resolve()),
                   '--amba', str(a.amba), '--soc', str(a.soc),
                   '--bundle', str(a.bundle), '--output', str(a.output), '--worker']
        receipt = soc_exec.run_owned(command, a.amba,
                                     a.output / 'diagnostic-worker.log', 180)
        soc_exec.save_json(a.output / 'supervision.json', {
            'command': command, 'receipt': receipt,
            'diagnostic_sha256': sha(__file__),
            'executor_sha256': sha(a.soc / 'scripts/soc_exec.py'),
            'outer_bound_seconds': 180, 'recorded_after_return': time.monotonic()})
        code = (receipt.get('exit_code') if receipt.get('status') == 'COMPLETE'
                and receipt.get('process_complete') and not receipt.get('unresolved_owned')
                else 1)
        print('CLOSE_DIAGNOSTIC_OUTER ' + json.dumps({
            'status': receipt['status'], 'exit': receipt['exit_code'],
            'process_complete': receipt['process_complete'],
            'error': receipt['error'], 'wrapper_exit': code}), flush=True)
        return code if isinstance(code, int) else 1

    original_io = soc_exec.bounded_io
    original_run = soc_exec.run_owned
    original_threading = soc_exec.threading
    captures = []
    receipts = []

    def measured_io(fn, seconds=soc_exec.FINALIZE_SECONDS, observations=None, _control=None):
        stream = getattr(fn, '__self__', None)
        if not (getattr(fn, '__name__', None) == 'close' and isinstance(stream, io.FileIO)):
            return original_io(fn, seconds, observations, _control)
        record = {'operation': 'run_owned.output.close', 'path': str(stream.name),
                  'bound_seconds': seconds, 'entered_at': time.monotonic(),
                  'diagnostic_events': [], 'original_observations': [],
                  'dropped_diagnostic_events': 0, 'instrumentation_errors': []}
        captures.append(record)
        owned_threads = []

        def note(phase, **fields):
            at = time.monotonic()
            if len(record['diagnostic_events']) < 96:
                record['diagnostic_events'].append({'phase': phase, 'at': at, **fields})
            else:
                record['dropped_diagnostic_events'] += 1

        class Event:
            def __init__(self):
                self.real = threading.Event()
            def set(self):
                note('event_set_enter')
                value = self.real.set()
                note('event_set_return')
                return value
            def wait(self, timeout=None):
                note('event_wait_enter', timeout=timeout)
                value = self.real.wait(timeout)
                note('event_wait_return', received=value)
                return value

        class Thread(threading.Thread):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                owned_threads.append(self)
            def start(self):
                note('thread_start_enter')
                value = super().start()
                note('thread_start_return', ident=self.ident, native_id=self.native_id)
                return value
            def run(self):
                note('helper_thread_entry', ident=threading.get_ident(),
                     native_id=threading.get_native_id())
                try:
                    super().run()
                finally:
                    note('helper_run_return_boundary')

        class ThreadingProxy:
            def __getattr__(self, name):
                if name == 'Event':
                    return Event
                if name == 'Thread':
                    return Thread
                return getattr(original_threading, name)

        def observed_close():
            note('output_close_enter')
            try:
                value = fn()
            except BaseException as exc:
                note('output_close_exception', type=type(exc).__name__, message=str(exc))
                raise
            note('output_close_return')
            return value

        normal_observations = [] if observations is None else observations
        soc_exec.threading = ThreadingProxy()
        try:
            value = original_io(observed_close, seconds, normal_observations, _control)
            note('bounded_io_return')
            record['outcome'] = 'ACCEPTED'
            return value
        except BaseException as exc:
            note('bounded_io_raise', type=type(exc).__name__, message=str(exc))
            record['outcome'] = 'REJECTED'
            record['exception_type'] = type(exc).__name__
            record['exception_message'] = str(exc)
            record['exception_observations'] = list(getattr(exc, 'observations', []))
            raise
        finally:
            soc_exec.threading = original_threading
            record['original_observations'] = list(normal_observations)
            record['original_observation_limit'] = 48
            record['original_observation_limit_reached'] = len(normal_observations) >= 48
            record['post_decision_observations'] = [
                {'at': time.monotonic(), 'ident': t.ident, 'native_id': t.native_id,
                 'is_alive': t.is_alive(), 'authority': 'LATER_NONBLOCKING_ONLY'}
                for t in owned_threads]
            record['wrapper_return_boundary_at'] = time.monotonic()

    def measured_run(*args, **kwargs):
        receipt = original_run(*args, **kwargs)
        receipts.append(receipt)
        # No additional wait, join, deadline, or acceptance decision.
        return receipt

    soc_exec.bounded_io = measured_io
    soc_exec.run_owned = measured_run
    target = a.amba / 'scripts/qualify_rv32_controller_controls.py'
    sys.path.insert(0, str(target.parent))
    sys.argv = [str(target), '--soc-root', str(a.soc),
                '--qualification-dir', str(a.bundle), '--output',
                str(a.output / 'selected-control'), '--only',
                'expected_failure_finalization_ack_loss']
    worker_exit = 1
    exception = None
    try:
        runpy.run_path(str(target), run_name='__main__')
        worker_exit = 0
    except SystemExit as exc:
        worker_exit = exc.code if isinstance(exc.code, int) else 1
    except BaseException as exc:
        exception = {'type': type(exc).__name__, 'message': str(exc)}
    finally:
        soc_exec.bounded_io = original_io
        soc_exec.run_owned = original_run
        soc_exec.threading = original_threading
    record = {'schema': 'rv32-controller-close-observation-v1',
              'qualifier_exit': worker_exit, 'exception': exception,
              'close_calls': captures, 'controller_receipts': receipts,
              'executor_sha256': sha(a.soc / 'scripts/soc_exec.py'),
              'diagnostic_sha256': sha(__file__),
              'acceptance_algorithm': 'original locked bounded_io; unchanged',
              'fixture_invocations_selected': 1, 'simulator_launches': 0}
    soc_exec.save_json(a.output / 'close-observation.json', record)
    print('CLOSE_DIAGNOSTIC_RESULT ' + json.dumps({
        'qualifier_exit': worker_exit, 'close_calls': len(captures),
        'outcomes': [c['outcome'] for c in captures]}), flush=True)
    return worker_exit


if __name__ == '__main__':
    raise SystemExit(main())
