# Minimal Agent Workflow Engine (FastAPI)

This project implements a minimal graph-based workflow engine with FastAPI.

It supports:
- Nodes (action, condition), edges, a start node.
- Built-in primitives: action steps, conditional branches, loops, error edges.
- In-memory state and step-by-step logs.
- Web API endpoints: submit workflow, get status, get logs.
- Async execution of workflow runs.

Includes a sample workflow: Code Review Mini-Agent.

## Running

1. Create a virtual environment and install deps:

```
python -m venv .venv
.\.venv\Scripts\python -m pip install fastapi uvicorn pydantic
```

2. Start the API server:

```
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

3. Open interactive docs at `http://localhost:8000/docs`.

## Example Workflows

- Code Review Mini-Agent: `GET http://localhost:8000/example/code-review`
- Summarization + Refinement: `GET http://localhost:8000/example/summarization`
- Data Quality Pipeline: `GET http://localhost:8000/example/data-quality`

POST `/workflows` with a body like (Code Review):

```
{
  "workflow": { ... from /example/code-review ... },
  "input": {
    "code": "def foo():\n    print('hi')\n"
  },
  "params": {
    "threshold": 80
  }
}
```

Then poll `GET /workflows/{run_id}` and fetch `GET /workflows/{run_id}/logs`.

POST `/workflows` for Summarization:

```
{
  "workflow": { ... from /example/summarization ... },
  "input": {
    "text": "Your long text here"
  },
  "params": {
    "target_quality": 85
  }
}
```

POST `/workflows` for Data Quality (provide a CSV path accessible to the server):

```
{
  "workflow": { ... from /example/data-quality ... },
  "input": {
    "csv_path": "./sample.csv"
  },
  "params": {
    "target_quality": 90
  }
}
```

## Structure

- `app/models.py` – Pydantic models for workflow, nodes, edges, runs.
- `app/engine/graph.py` – Graph executor, safe expression evaluation.
- `app/engine/registry.py` – Action registry for the sample workflow.
- `app/engine/executor.py` – Async run manager and background execution.
- `app/workflows/code_review.py` – Sample Code Review Mini-Agent workflow.
- `app/main.py` – FastAPI endpoints.

## Notes and Future Improvements

- Add persistent storage (SQLite/Postgres) for runs/logs.
- Add WebSocket endpoint to stream logs in real-time.
- Add timeouts per node using actual async cancellation.
- Extend action registry and add more sample workflows.