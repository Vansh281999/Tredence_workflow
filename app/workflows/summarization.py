from __future__ import annotations

from typing import Dict, Any

from ..models import Workflow, Node, Edge


def build_workflow(target_quality: int = 80, max_sentences: int = 3, max_words: int = 80) -> Workflow:
    nodes = [
        Node(id="start", type="action", name="summarize_text", params={"max_sentences": max_sentences}),
        Node(id="critique", type="action", name="critique_summary", params={"max_words": max_words}),
        Node(id="branch", type="condition", expression="summary_quality >= target_quality"),
        Node(id="refine", type="action", name="refine_summary", params={"max_words": max_words}),
        Node(id="end", type="action", name="summarize_text"),  # end marker
    ]

    edges = [
        Edge(from_id="start", to_id="critique"),
        Edge(from_id="critique", to_id="branch"),
        Edge(from_id="branch", to_id="end", condition="true"),
        Edge(from_id="branch", to_id="refine", condition="false"),
        Edge(from_id="refine", to_id="critique"),
    ]

    return Workflow(name="summarization_refinement", start_node="start", nodes=nodes, edges=edges)


def initial_state(input_data: Dict[str, Any]) -> Dict[str, Any]:
    # expects {'text': '...'}
    state = {
        "text": input_data.get("text", ""),
        "target_quality": input_data.get("target_quality", 80),
    }
    return state