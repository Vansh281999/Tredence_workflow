from __future__ import annotations

from typing import Dict, Any

from ..models import Workflow, Node, Edge


def build_workflow(threshold: int = 80, max_func_len: int = 50) -> Workflow:
    nodes = [
        Node(id="start", type="action", name="extract_functions"),
        Node(id="check", type="action", name="check_complexity", params={}),
        Node(id="detect", type="action", name="detect_issues", params={"max_func_len": max_func_len}),
        Node(id="suggest", type="action", name="suggest_improvements"),
        Node(id="branch", type="condition", expression="quality_score >= threshold"),
        Node(id="refine", type="action", name="refine_quality", params={"threshold": threshold}),
        Node(id="end", type="action", name="extract_functions"),  # no-op-ish, end marker
    ]

    edges = [
        Edge(from_id="start", to_id="check"),
        Edge(from_id="check", to_id="detect"),
        Edge(from_id="detect", to_id="suggest"),
        Edge(from_id="suggest", to_id="branch"),
        Edge(from_id="branch", to_id="end", condition="true"),
        Edge(from_id="branch", to_id="refine", condition="false"),
        Edge(from_id="refine", to_id="branch"),
    ]

    return Workflow(name="code_review_mini_agent", start_node="start", nodes=nodes, edges=edges)


def initial_state(input_data: Dict[str, Any]) -> Dict[str, Any]:
    # expects {'code': '...'}
    state = {
        "code": input_data.get("code", ""),
        "threshold": input_data.get("threshold", 80),
    }
    return state