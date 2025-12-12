# Dockerization Guide

This project includes Docker support to run the FastAPI workflow engine in a container.

## Prerequisites
- Docker Desktop installed and running
- (Optional) Docker Compose v2 for one-command startup

## Build and Run (Docker)

```bash
# From the project root
docker build -t workflow-api .

# Run the container (maps host 8000 to container 8000)
docker run --rm -p 8000:8000 workflow-api

# Open in browser
# http://localhost:8000/docs
```

## Build and Run (Compose)

```bash
# From the project root
docker compose up --build

# Open in browser
# http://localhost:8000/docs
```

## Developer Tips
- To enable auto-reload during development:
  - Uncomment the `volumes` section in `compose.yaml` to mount `./app` into the container.
  - Change the command to include `--reload`:
    ```yaml
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    ```
- If port `8000` is in use locally, map to another port:
  ```bash
  docker run --rm -p 8001:8000 workflow-api
  # then open http://localhost:8001/docs
  ```

## Image Contents
- Base: `python:3.11-slim`
- Installs dependencies from `requirements.txt`
- Copies `app/`, `sample.csv`, and `README.md`
- Exposes port `8000`
- Starts server via `uvicorn app.main:app --host 0.0.0.0 --port 8000`

## Troubleshooting
- "docker: command not found" → Install Docker Desktop and restart your shell.
- Port conflicts → Use a different host port (`-p 8001:8000`).
- Slow installs on first build → subsequent builds are cached and faster.