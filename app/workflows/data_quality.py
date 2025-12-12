from __future__ import annotations

from typing import Dict, Any, List

from ..models import Workflow, Node, Edge


def build_workflow(target_quality: int = 80, required_cols: List[str] | None = None) -> Workflow:
    required_cols = required_cols or []
    nodes = [
        Node(id="start", type="action", name="load_csv_basic"),
        Node(id="compute", type="action", name="compute_dq_quality"),
        Node(id="suggest", type="action", name="suggest_dq_fixes"),
        Node(id="branch", type="condition", expression="dq_quality >= target_quality"),
        Node(id="clean", type="action", name="clean_basic", params={"required_cols": required_cols}),
        Node(id="end", type="action", name="load_csv_basic"),
    ]

    edges = [
        Edge(from_id="start", to_id="compute"),
        Edge(from_id="compute", to_id="suggest"),
        Edge(from_id="suggest", to_id="branch"),
        Edge(from_id="branch", to_id="end", condition="true"),
        Edge(from_id="branch", to_id="clean", condition="false"),
        Edge(from_id="clean", to_id="compute"),
    ]

    return Workflow(name="data_quality_pipeline", start_node="start", nodes=nodes, edges=edges)


def initial_state(input_data: Dict[str, Any]) -> Dict[str, Any]:
    # expects {'csv_path': '...'}
    state = {
        "csv_path": input_data.get("csv_path", ""),
        "target_quality": input_data.get("target_quality", 80),
    }
    return state