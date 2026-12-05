"""Task-local observation of the actual five-group qualifier, not a new executor."""
import argparse
import hashlib
import inspect
import io
import json
from pathlib import Path
import sys
import time


class CloseObserver:
    def __init__(self, executor):
        self.executor = executor
        self.original_io = executor.bounded_io
        self.original_run = executor.run_owned
        source, first = inspect.getsourcelines(self.original_io)
        self.lines = {first+i: line.strip() for i, line in enumerate(source)}
        matches = [n for n, line in self.lines.items() if line.startswith('if (not received')]
        if len(matches) != 1:
            raise RuntimeError('OBSERVER_SOURCE_DECISION_NOT_UNIQUE')
        self.decision_line = matches[0]
        self.captures = []
        self.commands = []
        self.current = None
        self.dropped = 0

    def measured_run(self, argv, cwd, log_path, seconds, absolute_deadline=None):
        old = self.current
        current = {'argv': list(map(str, argv)), 'cwd': str(cwd), 'log': str(log_path),
                   'seconds': seconds, 'absolute_deadline': absolute_deadline}
        self.current = current
        try:
            receipt = self.original_run(argv, cwd, log_path, seconds, absolute_deadline)
            if len(self.commands) < 8:
                self.commands.append(receipt)
            else:
                self.dropped += 1
            return receipt
        finally:
            self.current = old

    def measured_io(self, fn, seconds=5.0, observations=None, _control=None):
        stream = getattr(fn, '__self__', None)
        if not (getattr(fn, '__name__', None) == 'close' and isinstance(stream, io.FileIO)):
            return self.original_io(fn, seconds, observations, _control)
        if len(self.captures) >= 8:
            self.dropped += 1
            return self.original_io(fn, seconds, observations, _control)
        record = {'operation':'run_owned.output.close', 'path':str(stream.name),
                  'command':self.current, 'bound_seconds':seconds, 'control':_control,
                  'entered_at':time.monotonic(), 'events':[], 'decision_inputs':[],
                  'dropped':0, 'instrumentation_errors':[]}
        self.captures.append(record)
        original_observations = [] if observations is None else observations

        def error(exc):
            if len(record['instrumentation_errors']) < 8:
                record['instrumentation_errors'].append({'type':type(exc).__name__, 'message':str(exc)})
            else:
                record['dropped'] += 1

        def note(phase, **fields):
            try:
                if len(record['events']) < 80:
                    record['events'].append({'phase':phase,'at':time.monotonic(),**fields})
                else:
                    record['dropped'] += 1
            except Exception as exc:
                error(exc)

        def observed_close():
            note('native_bound_close_enter')
            try:
                value = fn()
            except BaseException as exc:
                note('native_bound_close_exception',type=type(exc).__name__,message=str(exc))
                raise
            note('native_bound_close_return')
            return value

        def trace_frame(frame, event, arg):
            try:
                if event == 'line':
                    source = self.lines.get(frame.f_lineno, '')
                    if source.startswith(('thread.start()',"note('wait_enter'",'received = event.wait','decision_at =',"note('ack_received'")):
                        note('original_executor_before_statement',line=frame.f_lineno,source=source)
                    if frame.f_lineno == self.decision_line:
                        local = frame.f_locals
                        result = local['result']; deadline = local['deadline']
                        completed = result.get('completed_at'); ack = result.get('ack_at')
                        record['decision_inputs'].append({
                            'observed_at':time.monotonic(), 'deadline':deadline,
                            'received':local['received'], 'decision_at':local['decision_at'],
                            'completed_at':completed, 'ack_at':ack, 'operation_error':result.get('error'),
                            'predicate_snapshot':{'not_received':not local['received'],
                                'completion_missing_or_late':completed is None or completed>deadline,
                                'ack_missing_or_late':ack is None or ack>deadline,
                                'caller_decision_late':local['decision_at']>deadline}})
            except Exception as exc:
                error(exc)
            return trace_frame

        def trace_calls(frame,event,arg):
            if event == 'call' and frame.f_code is self.original_io.__code__:
                return trace_frame
            return None

        previous_trace = sys.gettrace()
        try:
            sys.settrace(trace_calls)
            value = self.original_io(observed_close, seconds, original_observations, _control)
            record['outcome'] = 'ACCEPTED'
            return value
        except BaseException as exc:
            record['outcome'] = 'REJECTED'
            record['exception'] = {'type':type(exc).__name__, 'message':str(exc),
                                   'observations':list(getattr(exc,'observations',[]))}
            raise
        finally:
            sys.settrace(previous_trace)
            record['original_observations'] = list(original_observations)
            record['original_observation_limit_reached'] = len(original_observations) >= 48
            record['caller_return_boundary'] = time.monotonic()

    def install(self):
        self.executor.bounded_io = self.measured_io
        self.executor.run_owned = self.measured_run

    def restore(self):
        self.executor.bounded_io = self.original_io
        self.executor.run_owned = self.original_run

    def snapshot(self):
        return {'close_calls':self.captures, 'command_receipts':self.commands,
                'dropped_calls':self.dropped,
                'authority':'original bounded_io decision; decision snapshot at original predicate line entry; later events do not change it'}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--amba',type=Path,required=True)
    p.add_argument('--soc-root',type=Path,required=True)
    p.add_argument('--qualification-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--self-check',action='store_true')
    a = p.parse_args()
    sys.path.insert(0,str(a.soc_root/'scripts'))
    sys.path.insert(0,str(a.amba/'scripts'))
    import soc_exec
    import qualify_rv32_controller as qualifier
    observer = CloseObserver(soc_exec)
    observed_exit = 1
    err = None
    observer.install()
    try:
        if a.self_check:
            a.output.mkdir(exist_ok=False)
            for name, control in [('accepted',None),('missing_ack','missing_ack')]:
                f = open(a.output/(name+'.log'),'xb',buffering=0)
                try:
                    ret = soc_exec.bounded_io(f.close, 5.0, _control=control)
                    if control is not None or ret is not None:
                        raise RuntimeError('SELF_CHECK_RETURN_MISMATCH')
                except soc_exec.FinalizationError as exc:
                    if control != 'missing_ack' or str(exc) != 'FINALIZATION_UNCONFIRMED':
                        raise
            acc, rej = observer.captures
            if (acc['outcome']!='ACCEPTED' or any(acc['decision_inputs'][0]['predicate_snapshot'].values()) or
                rej['outcome']!='REJECTED' or not rej['decision_inputs'][0]['predicate_snapshot']['not_received'] or
                rej['exception']['message']!='FINALIZATION_UNCONFIRMED' or observer.dropped or
                any(rec['dropped'] or rec['instrumentation_errors'] for rec in observer.captures)):
                raise RuntimeError('SELF_CHECK_OBSERVATIONS_MISMATCH')
            observed_exit = 0
        else:
            target = a.amba/'scripts/qualify_rv32_controller.py'
            sys.argv = [str(target),'--soc-root',str(a.soc_root),'--qualification-dir',str(a.qualification_dir),
                        '--output',str(a.output)]
            observed_exit = qualifier.main()
    except Exception as exc:
        err = {'type':type(exc).__name__,'message':str(exc)}
        observed_exit = 1
    finally:
        observer.restore()
    # Outside measured decisions, in the original owned command log. Do not
    # use another bounded operation to report a failed bounded operation.
    result = {**observer.snapshot(),'schema':'rv32-enclosing-close-observation-v1',
              'qualifier_exit':observed_exit,'exception':err,'self_check':a.self_check,
              'observer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'executor_sha256':hashlib.sha256((a.soc_root/'scripts/soc_exec.py').read_bytes()).hexdigest(),
              'qualifier_sha256':hashlib.sha256((a.amba/'scripts/qualify_rv32_controller.py').read_bytes()).hexdigest()}
    try:
        print('ENCLOSING_CLOSE_OBSERVATIONS '+json.dumps(result,separators=(',',':')),flush=True)
    except Exception as exc:
        try:
            print('ENCLOSING_CLOSE_OBSERVATION_PUBLICATION_FAILED '+repr(exc),file=sys.stderr,flush=True)
        except Exception:
            pass
    return observed_exit


if __name__ == '__main__':
    raise SystemExit(main())
