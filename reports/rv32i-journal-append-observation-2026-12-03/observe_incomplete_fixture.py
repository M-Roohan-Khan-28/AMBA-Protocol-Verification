"""One local observation of the actual incomplete fixture, without changing its decision."""
import inspect
import json
import os
from pathlib import Path
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'amba/scripts'))
import journal_fixture
import run_journal


def main():
    argv = sys.argv[1:]
    if argv[argv.index('--mode') + 1] != 'incomplete':
        raise RuntimeError('ONLY_INCOMPLETE_ALLOWED')
    soc = Path(argv[argv.index('--soc-root') + 1]).resolve()
    sys.path.insert(0, str(soc / 'scripts'))
    import soc_exec
    original_io = soc_exec.bounded_io
    original_bounded = run_journal.RunJournal._bounded
    original_exit = os._exit
    source, first = inspect.getsourcelines(original_io)
    lines = {first + i: line.strip() for i, line in enumerate(source)}
    assert sum(s.startswith('if (not received') for s in lines.values()) == 1
    operations = []
    failure = None

    def observed_bounded(self, phase, operation, path, fn, seconds):
        rec = {'phase':phase, 'operation':operation, 'path':str(path), 'seconds':seconds,
               'original_observations':[], 'trace':[], 'dropped':0, 'decision_inputs':[]}
        operations.append(rec)
        old = self.bounded_io
        # Callback lines describe the original source boundaries; no substituted
        # stream, extra stat, flush, join or acknowledgement is used.
        fn_lines, fn_first = inspect.getsourcelines(fn)
        callback_lines = {fn_first+i:s.strip() for i,s in enumerate(fn_lines)}
        rec['callback_source'] = callback_lines
        rec['caller_enter'] = time.monotonic()
        def note(label, **fields):
            if len(rec['trace']) < 80:
                rec['trace'].append({'event':label,'at':time.monotonic(),**fields})
            else:rec['dropped'] += 1

        def trace_frame(frame,event,arg):
            if frame.f_code is fn.__code__:
                if event=='line':
                    note('callback_before_statement',line=frame.f_lineno,source=callback_lines.get(frame.f_lineno))
                elif event=='exception':
                    note('callback_exception',type=arg[0].__name__,message=str(arg[1]))
                elif event=='return':
                    note('callback_return_boundary')
            elif frame.f_code is original_io.__code__ and event=='line':
                src=lines.get(frame.f_lineno,'')
                if src.startswith(('thread.start()',"note('wait_enter'",'received = event.wait','decision_at =',"note('ack_received'")):
                    note('executor_before_statement',line=frame.f_lineno,source=src)
                if src.startswith('if (not received'):
                    local=frame.f_locals; result=local['result']; deadline=local['deadline']
                    completed=result.get('completed_at');ack=result.get('ack_at')
                    rec['decision_inputs'].append({'observed_at':time.monotonic(),
                        'deadline':deadline,'received':local['received'], 'decision_at':local['decision_at'],
                        'completed_at':completed,'ack_at':ack,'operation_error':result.get('error'),
                        'predicate_snapshot':{'not_received':not local['received'],
                            'completion_missing_or_late':completed is None or completed>deadline,
                            'ack_missing_or_late':ack is None or ack>deadline,
                            'caller_decision_late':local['decision_at']>deadline}})
            return trace_frame

        def trace_calls(frame,event,arg):
            if event=='call' and frame.f_code in (fn.__code__,original_io.__code__):
                return trace_frame
            return None

        def observe_io(callback,bound):
            assert callback is fn
            prev=sys.gettrace();prev_thread=threading.gettrace()
            try:
                threading.settrace(trace_calls);sys.settrace(trace_calls)
                return original_io(callback,bound,rec['original_observations'])
            finally:
                sys.settrace(prev);threading.settrace(prev_thread)
        self.bounded_io=observe_io
        try:
            value=original_bounded(self,phase,operation,path,fn,seconds)
            rec['outcome']='ACCEPTED';return value
        except run_journal.JournalOperationFailure as exc:
            rec['outcome']='REJECTED';rec['operation_context']=exc.operation_context
            raise
        finally:
            self.bounded_io=old
            rec['caller_return_boundary']=time.monotonic()
            rec['original_observations_snapshot']=list(rec['original_observations'])
            rec['original_limit_reached']=len(rec['original_observations'])>=48

    def emit(exit_intent):
        print('JOURNAL_FIXTURE_OBSERVATION '+json.dumps({'exit_intent':exit_intent,
              'operations':operations,'failure':failure,
              'policy':'original executor decision; diagnostic line tracing only; later events are not acceptance'},
              separators=(',',':')),flush=True)

    def abrupt_exit(code):
        try:emit(code)
        finally:original_exit(code)

    run_journal.RunJournal._bounded=observed_bounded
    os._exit=abrupt_exit
    try:
        return journal_fixture.main()
    except run_journal.JournalOperationFailure as exc:
        failure=exc.operation_context
        emit(1)
        raise
    finally:
        os._exit=original_exit
        run_journal.RunJournal._bounded=original_bounded


if __name__=='__main__':
    raise SystemExit(main())
