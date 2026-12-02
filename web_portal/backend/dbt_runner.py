"""
Health360 Background dbt Pipeline Runner
Executes `dbt build --profiles-dir .` locally after data ingestion or CSV upload.
"""

import os
import subprocess
import threading
from datetime import datetime
from typing import Dict, Any

DBT_PROJECT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "dbt_health360")
)

_lock = threading.Lock()
_pipeline_state: Dict[str, Any] = {
    "status": "idle",  # idle | running | success | failed
    "last_run_time": None,
    "last_duration_seconds": 0.0,
    "last_exit_code": 0,
    "trigger_source": "manual",
    "recent_logs": "dbt Pipeline is ready. No background build currently running.",
    "models_passed": 0,
    "tests_passed": 0
}


def get_pipeline_status() -> Dict[str, Any]:
    with _lock:
        return dict(_pipeline_state)


def _run_dbt_worker(trigger_source: str):
    global _pipeline_state
    start_time = datetime.now()

    with _lock:
        _pipeline_state["status"] = "running"
        _pipeline_state["last_run_time"] = start_time.isoformat()
        _pipeline_state["trigger_source"] = trigger_source
        _pipeline_state["recent_logs"] = f"[{start_time.strftime('%H:%M:%S')}] Launching dbt build in {DBT_PROJECT_DIR}..."

    try:
        # Execute dbt build with profiles-dir pointing to dbt_health360
        process = subprocess.Popen(
            ["dbt", "build", "--profiles-dir", "."],
            cwd=DBT_PROJECT_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            shell=True
        )

        stdout, _ = process.communicate(timeout=300)
        end_time = datetime.now()
        duration = round((end_time - start_time).total_seconds(), 2)

        with _lock:
            _pipeline_state["last_duration_seconds"] = duration
            _pipeline_state["last_exit_code"] = process.returncode
            _pipeline_state["recent_logs"] = stdout[-3000:] if stdout else "No output"

            if process.returncode == 0:
                _pipeline_state["status"] = "success"
            else:
                _pipeline_state["status"] = "failed"

    except Exception as e:
        end_time = datetime.now()
        duration = round((end_time - start_time).total_seconds(), 2)
        with _lock:
            _pipeline_state["status"] = "failed"
            _pipeline_state["last_duration_seconds"] = duration
            _pipeline_state["last_exit_code"] = -1
            _pipeline_state["recent_logs"] = f"Pipeline execution error: {str(e)}"


def trigger_dbt_build_async(trigger_source: str = "data_upload") -> bool:
    """Launches dbt build in a background thread if not already running."""
    with _lock:
        if _pipeline_state["status"] == "running":
            return False  # Already in progress

    thread = threading.Thread(target=_run_dbt_worker, args=(trigger_source,), daemon=True)
    thread.start()
    return True
