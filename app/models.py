from __future__ import annotations

from typing import Any, Dict, List, Optional, Literal
from pydantic import BaseModel, Field


class Node(BaseModel):
    id: str
    type: Literal["action", "condition"]
    name: Optional[str] = None  # for action nodes: action name
    params: Dict[str, Any] = Field(default_factory=dict)
    timeout_ms: Optional[int] = None
    error_to: Optional[str] = None  # node id to jump to on error
    expression: Optional[str] = None  # for condition nodes


class Edge(BaseModel):
    from_id: str
    to_id: str
    condition: Optional[str] = None  # e.g. "true" / "false" for condition nodes


class Workflow(BaseModel):
    name: str
    start_node: str
    nodes: List[Node]
    edges: List[Edge]

    def node_map(self) -> Dict[str, Node]:
        return {n.id: n for n in self.nodes}

    def next_edges(self, from_id: str) -> List[Edge]:
        return [e for e in self.edges if e.from_id == from_id]


class SubmitRequest(BaseModel):
    workflow: Workflow
    input: Dict[str, Any] = Field(default_factory=dict)
    # Arbitrary parameters (e.g., thresholds) for the workflow
    params: Dict[str, Any] = Field(default_factory=dict)


class RunStatus(BaseModel):
    run_id: str
    status: Literal["pending", "running", "completed", "failed"]
    current_node: Optional[str] = None
    error: Optional[str] = None
    result: Optional[Dict[str, Any]] = None


class LogEntry(BaseModel):
    step: str
    level: Literal["info", "error"]
    message: str
    data: Optional[Dict[str, Any]] = None