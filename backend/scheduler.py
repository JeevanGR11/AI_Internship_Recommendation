"""
InternAI - Phase 13 Background Notification & Reminder Scheduler
Manages background polling for deadline reminders, interview countdowns,
and learning roadmap milestones with duplicate prevention and safe reloader isolation.
"""

import os
import sys
import time
import threading
from datetime import datetime, timezone
from typing import Dict, Any, Optional

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from services import NotificationService

_scheduler_thread: Optional[threading.Thread] = None
_stop_event = threading.Event()
_scheduler_lock = threading.Lock()


def run_manual_checks(app=None) -> Dict[str, Any]:
    """
    Executes a synchronous notification scan across all active users.
    Can be invoked programmatically, from an admin API, or via CLI.
    """
    if app:
        with app.app_context():
            service = NotificationService()
            stats = service.run_all_scheduled_checks()
    else:
        from app import create_app
        temp_app = create_app()
        with temp_app.app_context():
            service = NotificationService()
            stats = service.run_all_scheduled_checks()

    return {
        'status': 'Completed',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'results': stats
    }


def _scheduler_loop(app, interval_seconds: int):
    """Internal loop running in a daemon thread."""
    print(f"[InternAI Scheduler] Background reminder thread started (Interval: {interval_seconds}s).")
    
    # Initial run after slight startup delay
    time.sleep(5)

    while not _stop_event.is_set():
        try:
            with app.app_context():
                service = NotificationService()
                stats = service.run_all_scheduled_checks()
                dispatched = stats.get('total_alerts_dispatched', 0)
                if dispatched > 0:
                    print(f"[InternAI Scheduler] Check completed: {dispatched} new notification(s) dispatched. Details: {stats}")
        except Exception as e:
            print(f"[InternAI Scheduler] Warning: Scheduled check encountered an error: {e}")

        # Sleep with periodic check for stop event
        for _ in range(interval_seconds):
            if _stop_event.is_set():
                break
            time.sleep(1)

    print("[InternAI Scheduler] Background thread stopped gracefully.")


def start_scheduler(app, interval_seconds: int = 300) -> bool:
    """
    Starts the background scheduler thread safely.
    Guards against Flask reloader double-execution.
    """
    global _scheduler_thread, _stop_event

    # Configuration check
    enabled = os.environ.get('ENABLE_NOTIFICATION_SCHEDULER', 'true').strip().lower() in ('true', '1', 'yes')
    if not enabled:
        print("[InternAI Scheduler] Background scheduler disabled by configuration (ENABLE_NOTIFICATION_SCHEDULER=false).")
        return False

    # Check for Flask debug reloader parent process
    # Werkzeug sets WERKZEUG_RUN_MAIN='true' in the child process where the actual app runs.
    if app.debug and os.environ.get('WERKZEUG_RUN_MAIN') != 'true':
        return False

    with _scheduler_lock:
        if _scheduler_thread and _scheduler_thread.is_alive():
            return True

        _stop_event.clear()
        _scheduler_thread = threading.Thread(
            target=_scheduler_loop,
            args=(app, interval_seconds),
            name="InternAI-Scheduler-Thread",
            daemon=True
        )
        _scheduler_thread.start()
        return True


def stop_scheduler(timeout: float = 3.0):
    """Signals the scheduler thread to terminate."""
    global _scheduler_thread, _stop_event
    with _scheduler_lock:
        if _scheduler_thread and _scheduler_thread.is_alive():
            _stop_event.set()
            _scheduler_thread.join(timeout=timeout)
            _scheduler_thread = None


if __name__ == '__main__':
    args = sys.argv[1:]
    if '--run-now' in args or '-r' in args:
        print("[InternAI Scheduler] Running manual notification check immediately...")
        result = run_manual_checks()
        print(f"[InternAI Scheduler] Result: {result}")
    else:
        print("[InternAI Scheduler] Starting standalone foreground scheduler daemon...")
        from app import create_app
        app = create_app()
        start_scheduler(app, interval_seconds=60)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[InternAI Scheduler] Interrupted. Stopping...")
            stop_scheduler()
