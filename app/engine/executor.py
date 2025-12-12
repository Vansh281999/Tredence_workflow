from __future__ import annotations

import asyncio
import uuid
from typing import Dict, Any

from .graph import ExecutionRun
from ..models import Workflow, RunStatus, LogEntry


class RunManager:
    def __init__(self):
        self.runs: Dict[str, ExecutionRun] = {}
        self.tasks: Dict[str, asyncio.Task] = {}

    def submit(self, workflow: Workflow, initial_state: Dict[str, Any]) -> str:
        run_id = str(uuid.uuid4())
        run = ExecutionRun(workflow=workflow, run_id=run_id, initial_state=initial_state)
        self.runs[run_id] = run
        # schedule async execution
        task = asyncio.create_task(self._execute(run_id))
        self.tasks[run_id] = task
        return run_id

    async def _execute(self, run_id: str):
        run = self.runs[run_id]
        await asyncio.to_thread(run.run)

    def status(self, run_id: str) -> RunStatus:
        run = self.runs[run_id]
        return run.status

    def logs(self, run_id: str) -> Dict[str, Any]:
        run = self.runs[run_id]
        return {"logs": [le.dict() for le in run.logs], "state": run.state}