"""Bounded, non-authoritative launch and progress journal for RV32I runs."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import threading
import time
import traceback

SCHEMA = "rv32i-run-journal-v1"
MAX_EVENTS = 256
MAX_PROGRESS_BYTES = 512 * 1024
MAX_EVENT_BYTES = 8192
MAX_INTENT_BYTES = 2 * 1024 * 1024
WRITE_SECONDS = 5.0


class JournalError(RuntimeError):
    pass


class JournalOperationFailure(JournalError):
    """A bounded journal operation failed with its original context retained."""
    def __init__(self, context: dict):
        self.operation_context = context
        error = context["exception"]
        super().__init__("JOURNAL_OPERATION_FAILED:{}:{}:{}:{}".format(
            context["operation"], context["path"], error["type"], error["message"]))


def _exception_context(exc: Exception) -> dict:
    chain = []
    current = exc.__cause__ or exc.__context__
    while current is not None and len(chain) < 8:
        chain.append({"type": type(current).__name__, "message": str(current), "repr": repr(current)})
        current = current.__cause__ or current.__context__
    observations = getattr(exc, "observations", None)
    return {
        "type": type(exc).__name__, "message": str(exc), "repr": repr(exc),
        "traceback": "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))[-8192:],
        "cause_chain": chain,
        "structured_observations": observations if isinstance(observations, list) else None,
    }


class RunJournal:
    """Append-only records. These records describe progress; they never authorize PASS."""
    def __init__(self, output: Path, bounded_io, create: bool = False, test_fault=None):
        self.output = Path(output)
        self.intent_path = self.output / "run-intent.json"
        self.progress_path = self.output / "progress.jsonl"
        self.bounded_io = bounded_io
        self._lock = threading.Lock()
        self._broken = False
        self.run_id = None
        self.operation_observations = []
        self._test_fault = test_fault
        if create:
            self._seq = 0
            self._bytes = 0
            self._events = []
            def create_progress():
                with self.progress_path.open("xb", buffering=0) as stream:
                    stream.flush()
                    os.fsync(stream.fileno())
            self._bounded("prelaunch_journal", "create_progress", self.progress_path,
                          create_progress, WRITE_SECONDS)
        else:
            data = self._bounded("journal_reopen", "read_progress", self.progress_path,
                                 lambda: self.progress_path.read_bytes(), WRITE_SECONDS)
            if len(data) > MAX_PROGRESS_BYTES:
                raise JournalError("JOURNAL_SIZE_LIMIT")
            self._bytes = len(data)
            self._events = []
            expected = 1
            for raw in data.splitlines():
                if not raw or len(raw) > MAX_EVENT_BYTES:
                    raise JournalError("JOURNAL_LINE_INVALID")
                event = json.loads(raw)
                if event.get("schema") != SCHEMA or event.get("sequence") != expected:
                    raise JournalError("JOURNAL_SEQUENCE_INVALID")
                self._events.append(event)
                expected += 1
            if len(self._events) > MAX_EVENTS:
                raise JournalError("JOURNAL_EVENT_LIMIT")
            self._seq = expected - 1
            intent = json.loads(self._bounded("journal_reopen", "read_intent", self.intent_path,
                                              lambda: self.intent_path.read_text(encoding="utf-8"), WRITE_SECONDS))
            if intent.get("schema") != SCHEMA or not intent.get("run_id"):
                raise JournalError("INTENT_IDENTITY_INVALID")
            self.run_id = intent["run_id"]

    @property
    def broken(self):
        return self._broken

    def _bounded(self, phase: str, operation: str, path: Path, fn, seconds: float):
        started = time.monotonic()
        try:
            if self._test_fault == operation:
                self._test_fault = None
                raise OSError(5, "CONTROLLED_PRELAUNCH_JOURNAL_FAILURE")
            value = self.bounded_io(fn, seconds)
        except Exception as exc:
            completed = time.monotonic()
            context = {
                "phase": phase, "operation": operation, "path": str(path),
                "timeout_seconds": seconds, "started_monotonic": started,
                "completed_monotonic": completed, "elapsed_seconds": completed - started,
                "status": "FAILED", "exception": _exception_context(exc),
            }
            if len(self.operation_observations) < 16:
                self.operation_observations.append(context)
            raise JournalOperationFailure(context) from exc
        completed = time.monotonic()
        if len(self.operation_observations) < 16:
            self.operation_observations.append({
                "phase": phase, "operation": operation, "path": str(path),
                "timeout_seconds": seconds, "started_monotonic": started,
                "completed_monotonic": completed, "elapsed_seconds": completed - started,
                "status": "COMPLETE",
            })
        return value

    def write_intent(self, intent: dict) -> None:
        record = {"schema": SCHEMA, "authority": "NON_AUTHORITATIVE_PROGRESS_ONLY", **intent}
        data = (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
        if len(data) > MAX_INTENT_BYTES:
            raise JournalError("INTENT_SIZE_LIMIT")
        def write():
            with self.intent_path.open("xb", buffering=0) as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        self._bounded("prelaunch_journal", "write_intent", self.intent_path, write, WRITE_SECONDS)
        self.run_id = record.get("run_id")

    def emit(self, event: str, **fields) -> dict:
        with self._lock:
            if self._broken:
                raise JournalError("JOURNAL_WRITE_PREVIOUSLY_FAILED")
            if self._seq >= MAX_EVENTS:
                self._broken = True
                raise JournalError("JOURNAL_EVENT_LIMIT")
            record = {"schema": SCHEMA, "run_id": self.run_id, "sequence": self._seq + 1,
                      "event": event, "monotonic": time.monotonic(),
                      "utc": datetime.now(timezone.utc).isoformat(), **fields}
            data = (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
            if len(data) > MAX_EVENT_BYTES or self._bytes + len(data) > MAX_PROGRESS_BYTES:
                self._broken = True
                raise JournalError("JOURNAL_SIZE_LIMIT")
            def append():
                with self.progress_path.open("ab", buffering=0) as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
            try:
                self._bounded("progress_journal", "append_event", self.progress_path,
                              append, WRITE_SECONDS)
            except BaseException:
                self._broken = True
                raise
            self._seq += 1
            self._bytes += len(data)
            self._events.append(record)
            return record


def reconcile(intent: dict, events: list[dict], accepted_case_names=()) -> dict:
    """Reconcile observed starts/terminals. Accepted results must come from the caller's validator."""
    names = intent.get("selected_inventory", [])
    accepted = set(accepted_case_names)
    by_name = {name: {"planned": True, "execution_observed": False,
                      "terminal": None, "accepted_completed_result": False}
               for name in names}
    for event in events:
        if event.get("run_id") != intent.get("run_id"):
            raise JournalError("JOURNAL_RUN_ID_MISMATCH")
        name = event.get("case")
        if name not in by_name:
            continue
        state = by_name[name]
        if event.get("event") == "case_start":
            state["execution_observed"] = True
        elif event.get("event") == "case_terminal":
            state["terminal"] = event.get("outcome")
        elif event.get("event") == "case_result_accepted":
            if event.get("basis") == "VALIDATED_FINAL_RESULT_BUNDLE":
                state["accepted_completed_result"] = True
    rows = []
    for name in names:
        state = by_name[name]
        if not state["execution_observed"]:
            status = "PLANNED_NOT_OBSERVED"
        elif state["terminal"] is None:
            status = "INCOMPLETE_NO_TERMINAL"
        elif state["terminal"] == "FAIL":
            status = "TERMINAL_FAIL_NOT_ACCEPTED"
        elif state["terminal"] == "INCOMPLETE":
            status = "TERMINAL_INCOMPLETE_NOT_ACCEPTED"
        elif state["terminal"] == "PASS_CANDIDATE" and name in accepted and state["accepted_completed_result"]:
            status = "ACCEPTED_COMPLETED_RESULT"
        else:
            status = "PASS_CANDIDATE_NOT_ACCEPTED"
        rows.append({"case": name, **state, "reconciliation": status})
    return {"schema": SCHEMA, "authority": "NON_AUTHORITATIVE_PROGRESS_ONLY",
            "selected_inventory": names, "cases": rows,
            "pass_authorized_by_journal": False}


def read_events(path: Path) -> list[dict]:
    data = Path(path).read_bytes()
    if len(data) > MAX_PROGRESS_BYTES:
        raise JournalError("JOURNAL_SIZE_LIMIT")
    events = []
    for index, raw in enumerate(data.splitlines(), 1):
        if not raw or len(raw) > MAX_EVENT_BYTES:
            raise JournalError("JOURNAL_LINE_INVALID")
        event = json.loads(raw)
        if event.get("schema") != SCHEMA or event.get("sequence") != index:
            raise JournalError("JOURNAL_SEQUENCE_INVALID")
        events.append(event)
    if len(events) > MAX_EVENTS:
        raise JournalError("JOURNAL_EVENT_LIMIT")
    return events
