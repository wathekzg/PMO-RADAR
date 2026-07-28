"""
Watchdog file monitor.
Watches all phase Excel directories. On any .xlsx change:
  1. Re-parses only that file
  2. Recalculates KPIs
  3. Broadcasts SSE event → frontend refreshes without page reload
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import asyncio
import logging
import threading
from typing import List, Optional

from watchdog.events import FileSystemEventHandler, FileSystemEvent
from watchdog.observers import Observer

from config.settings import PHASE_DIRS, WATCHDOG_DEBOUNCE

log = logging.getLogger(__name__)

# SSE subscriber registry
_sse_subscribers: List[asyncio.Queue] = []
_sse_lock = threading.Lock()


def subscribe_sse() -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue()
    with _sse_lock:
        _sse_subscribers.append(q)
    return q


def unsubscribe_sse(q: asyncio.Queue):
    with _sse_lock:
        try:
            _sse_subscribers.remove(q)
        except ValueError:
            pass


def _broadcast(event_type: str, data: dict):
    import json
    payload = json.dumps({"type": event_type, "data": data})
    with _sse_lock:
        for q in list(_sse_subscribers):
            try:
                q.put_nowait(payload)
            except Exception:
                pass


class _ExcelHandler(FileSystemEventHandler):
    def __init__(self, project_id: int):
        super().__init__()
        self.project_id = project_id
        self._timers: dict = {}
        self._lock = threading.Lock()

    def _is_excel(self, path: str) -> bool:
        p = Path(path)
        return p.suffix.lower() == ".xlsx" and not p.stem.startswith("~$")

    def _schedule(self, src_path: str):
        with self._lock:
            if src_path in self._timers:
                self._timers[src_path].cancel()
            t = threading.Timer(WATCHDOG_DEBOUNCE, self._process, args=(src_path,))
            self._timers[src_path] = t
            t.start()

    def _process(self, src_path: str):
        with self._lock:
            self._timers.pop(src_path, None)
        path = Path(src_path)
        if not path.exists():
            return
        log.info(f"File change detected: {path.name}")
        from backend.database.engine import SessionLocal
        from backend.excel.parser import sync_file
        from backend.kpi.engine import recalculate_kpis_for_file
        from backend.alerts.engine import process_alerts
        db = SessionLocal()
        try:
            synced = sync_file(db, path, self.project_id)
            if synced:
                kpis = recalculate_kpis_for_file(db, path, self.project_id)
                process_alerts(db, kpis, self.project_id)
                db.commit()
                _broadcast("kpi_update", {"file": path.name, "kpi_count": len(kpis)})
                log.info(f"Sync + KPI done for {path.name}")
        except Exception as e:
            log.error(f"Watcher error on {path.name}: {e}", exc_info=True)
        finally:
            db.close()

    def on_modified(self, event: FileSystemEvent):
        if not event.is_directory and self._is_excel(event.src_path):
            self._schedule(event.src_path)

    def on_created(self, event: FileSystemEvent):
        if not event.is_directory and self._is_excel(event.src_path):
            self._schedule(event.src_path)


class ExcelWatcher:
    def __init__(self, project_id: int):
        self.project_id = project_id
        self._observer: Optional[Observer] = None

    def start(self):
        if self._observer and self._observer.is_alive():
            return
        self._observer = Observer()
        handler = _ExcelHandler(self.project_id)
        for phase, directory in PHASE_DIRS.items():
            if directory.exists():
                self._observer.schedule(handler, str(directory), recursive=False)
                log.info(f"Watching {phase}: {directory}")
            else:
                log.warning(f"Phase dir not found: {directory}")
        self._observer.start()
        log.info("ExcelWatcher started")

    def stop(self):
        if self._observer:
            self._observer.stop()
            self._observer.join()
            log.info("ExcelWatcher stopped")


_watcher_instance: Optional[ExcelWatcher] = None


def get_watcher(project_id: int = 1) -> ExcelWatcher:
    global _watcher_instance
    if _watcher_instance is None:
        _watcher_instance = ExcelWatcher(project_id)
    return _watcher_instance
