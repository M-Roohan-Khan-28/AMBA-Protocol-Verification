"""Opt-in in-memory observation of existing journal/save bounded callbacks.

Uses the prior diagnostic's Python tracing method. Original calls, results,
exceptions and five-second decisions are forwarded unchanged. Tracing can
perturb timing; it cannot establish the cause of a historical failure.
"""
import copy
import inspect
import hashlib
import sys
import threading
import time


class ReportingObserver:
    def __init__(self, executor):
        self.executor=executor; self.original=executor.bounded_io
        source,first=inspect.getsourcelines(self.original)
        self.lines={first+i:s.strip() for i,s in enumerate(source)}
        self.records=[];self.dropped_calls=0

    def measured(self, fn, seconds=5.0, observations=None, _control=None):
        if getattr(fn,'__name__','') not in ('append','write','create_progress'):
            return self.original(fn,seconds,observations,_control)
        if len(self.records)>=128:
            self.dropped_calls+=1
            return self.original(fn,seconds,observations,_control)
        source,first=inspect.getsourcelines(fn)
        lines={first+i:s.strip() for i,s in enumerate(source)}
        closure=dict(zip(fn.__code__.co_freevars,(c.cell_contents for c in fn.__closure__ or ())))
        path=closure.get('path')
        owner=closure.get('self')
        if path is None and owner is not None:
            path=getattr(owner,'progress_path' if fn.__name__!='write' else 'intent_path',None)
        rec={'callback':fn.__qualname__,'path':str(path),'bound_seconds':seconds,'control':_control,
             'entry':time.monotonic(),'events':[],'dropped':0,'instrumentation_errors':[]}
        # The original save has already serialized data. Hash that exact payload
        # before calling bounded_io; never add observations to the measured report.
        data=closure.get('data')
        if isinstance(data,(str,bytes)):
            payload=data.encode('utf-8') if isinstance(data,str) else data
            rec['payload']={'bytes':len(payload),'sha256':hashlib.sha256(payload).hexdigest(),
                            'representation':'original callback data, UTF-8 for text; before timed write'}
        self.records.append(rec)
        original_obs=[] if observations is None else observations
        def note(event,**fields):
            if len(rec['events'])<192:rec['events'].append({'event':event,'at':time.monotonic(),**fields})
            else:rec['dropped']+=1
        def trace(frame,event,arg):
            try:
                if frame.f_code is fn.__code__:
                    if event=='line':note('callback_before_statement',line=frame.f_lineno,source=lines.get(frame.f_lineno))
                    elif event=='return':note('callback_return_boundary')
                    elif event=='exception':note('callback_exception',type=arg[0].__name__,message=str(arg[1]))
                elif frame.f_code is self.original.__code__ and event=='line':
                    line=self.lines.get(frame.f_lineno,'')
                    if line.startswith('if (not received'):
                        local=frame.f_locals;result=local['result'];deadline=local['deadline']
                        rec['_thread']=local['thread']
                        rec['decision']={'at':time.monotonic(),'deadline':deadline,'received':local['received'],
                            'decision_at':local['decision_at'],'completed_at':result.get('completed_at'),
                            'ack_at':result.get('ack_at'),'thread_alive':local['thread'].is_alive(),
                            'error':result.get('error'),'rejection_terms':{
                              'not_received':not local['received'],
                              'completion_missing_or_late':result.get('completed_at',float('inf'))>deadline,
                              'ack_missing_or_late':result.get('ack_at',float('inf'))>deadline,
                              'caller_late':local['decision_at']>deadline}}
            except Exception as exc:
                if len(rec['instrumentation_errors'])<4:rec['instrumentation_errors'].append(repr(exc))
            return trace
        def calls(frame,event,arg):
            return trace if event=='call' and frame.f_code in (fn.__code__,self.original.__code__) else None
        def profile(frame,event,arg):
            try:
                if event in ('c_call','c_return','c_exception') and (frame.f_code is fn.__code__ or
                    (frame.f_code.co_name=='open' and frame.f_code.co_filename.endswith('__init__.py'))):
                    name=getattr(arg,'__name__','')
                    if name in ('open','write','flush','fsync','close','__exit__'):
                        note('python_'+event,operation=name)
            except Exception as exc:
                if len(rec['instrumentation_errors'])<4:rec['instrumentation_errors'].append(repr(exc))
        previous=(sys.gettrace(),threading.gettrace(),sys.getprofile(),threading.getprofile())
        try:
            sys.settrace(calls);threading.settrace(calls)
            sys.setprofile(profile);threading.setprofile(profile)
            value=self.original(fn,seconds,original_obs,_control)
            rec['outcome']='ACCEPTED';return value
        except BaseException as exc:
            rec['outcome']='REJECTED';rec['exception']={'type':type(exc).__name__,'message':str(exc)}
            raise
        finally:
            rec['return_boundary']=time.monotonic()
            rec['at_decision_events']=copy.deepcopy(rec['events'])
            rec['at_decision_executor']=copy.deepcopy(original_obs)
            rec['_live_executor']=original_obs
            sys.settrace(previous[0]);threading.settrace(previous[1])
            sys.setprofile(previous[2]);threading.setprofile(previous[3])

    def install(self):self.executor.bounded_io=self.measured
    def restore(self):self.executor.bounded_io=self.original
    def snapshot(self):
        # Later callback observations remain diagnostic and cannot upgrade a rejection.
        rows=[]
        for rec in self.records:
            row={k:copy.deepcopy(v) for k,v in rec.items() if k not in ('_live_executor','_thread')}
            row['later_executor_observation']=copy.deepcopy(rec['_live_executor'])
            thread=rec.get('_thread')
            row['later_thread_observation']={'at':time.monotonic(),
                'alive':thread.is_alive() if thread is not None else None,
                'meaning':'nonblocking Python Thread.is_alive; no join or native/kernel observation'}
            rows.append(row)
        return {'calls':rows,'dropped_calls':self.dropped_calls,'snapshot_at':time.monotonic(),
                'policy':'original decisions unchanged; at_decision and later observations distinct; trace timing effect possible; Python/C-call events are not Win32/kernel proof'}