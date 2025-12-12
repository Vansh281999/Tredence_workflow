from __future__ import annotations

import asyncio
from typing import Dict, Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, RedirectResponse

from .models import SubmitRequest, RunStatus
from .engine.executor import RunManager
from .workflows.code_review import build_workflow as build_code_review, initial_state as initial_code_state
from .workflows.summarization import build_workflow as build_summarization, initial_state as initial_sum_state
from .workflows.data_quality import build_workflow as build_data_quality, initial_state as initial_dq_state


app = FastAPI(title="Minimal Agent Workflow Engine")
manager = RunManager()


@app.post("/workflows", response_model=RunStatus)
async def submit_workflow(req: SubmitRequest):
    wf = req.workflow
    # Best-effort initial state: try recognized workflows, else passthrough
    state: Dict[str, Any]
    if wf.name == "code_review_mini_agent":
        state = dict(initial_code_state(req.input))
    elif wf.name == "summarization_refinement":
        state = dict(initial_sum_state(req.input))
    elif wf.name == "data_quality_pipeline":
        state = dict(initial_dq_state(req.input))
    else:
        state = dict(req.input)
    # allow explicit params to be merged
    state.update(req.params)
    run_id = manager.submit(workflow=wf, initial_state=state)
    # brief wait to ensure state updates begin
    await asyncio.sleep(0.05)
    return manager.status(run_id)


@app.get("/workflows/{run_id}", response_model=RunStatus)
async def get_status(run_id: str):
    if run_id not in manager.runs:
        raise HTTPException(status_code=404, detail="Run not found")
    return manager.status(run_id)


@app.get("/workflows/{run_id}/logs")
async def get_logs(run_id: str):
    if run_id not in manager.runs:
        raise HTTPException(status_code=404, detail="Run not found")
    return JSONResponse(manager.logs(run_id))


@app.get("/")
async def root():
    # Helpful redirect so visiting the base URL lands on interactive docs
    return RedirectResponse(url="/docs")


@app.get("/example/code-review")
async def example_workflow(threshold: int = 80, max_func_len: int = 50):
    wf = build_code_review(threshold=threshold, max_func_len=max_func_len)
    return wf.dict()


@app.get("/example/summarization")
async def example_summarization(target_quality: int = 80, max_sentences: int = 3, max_words: int = 80):
    wf = build_summarization(target_quality=target_quality, max_sentences=max_sentences, max_words=max_words)
    return wf.dict()


@app.get("/example/data-quality")
async def example_data_quality(target_quality: int = 80):
    wf = build_data_quality(target_quality=target_quality, required_cols=[])
    return wf.dict()