from __future__ import annotations

import ast
import operator
import time
from typing import Any, Callable, Dict, List, Optional

from .registry import ACTIONS
from ..models import Edge, LogEntry, Node, RunStatus, Workflow


class SafeEvaluator:
    """Minimal safe evaluator for expressions like 'quality_score >= threshold'."""

    allowed_ops = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.BitXor: operator.xor,
        ast.USub: operator.neg,
        ast.Eq: operator.eq,
        ast.NotEq: operator.ne,
        ast.Lt: operator.lt,
        ast.LtE: operator.le,
        ast.Gt: operator.gt,
        ast.GtE: operator.ge,
        ast.And: lambda a, b: a and b,
        ast.Or: lambda a, b: a or b,
    }

    def evaluate(self, expr: str, context: Dict[str, Any]) -> Any:
        node = ast.parse(expr, mode="eval").body
        return self._eval(node, context)

    def _eval(self, node: ast.AST, ctx: Dict[str, Any]) -> Any:
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in ctx:
                return ctx[node.id]
            raise ValueError(f"Unknown variable '{node.id}' in expression")
        if isinstance(node, ast.BinOp):
            left = self._eval(node.left, ctx)
            right = self._eval(node.right, ctx)
            op = self.allowed_ops[type(node.op)]
            return op(left, right)
        if isinstance(node, ast.UnaryOp):
            operand = self._eval(node.operand, ctx)
            op = self.allowed_ops[type(node.op)]
            return op(operand)
        if isinstance(node, ast.BoolOp):
            values = [self._eval(v, ctx) for v in node.values]
            result = values[0]
            for v in values[1:]:
                result = self.allowed_ops[type(node.op)](result, v)
            return result
        if isinstance(node, ast.Compare):
            left = self._eval(node.left, ctx)
            for op, comparator in zip(node.ops, node.comparators):
                right = self._eval(comparator, ctx)
                comp = self.allowed_ops[type(op)](left, right)
                if not comp:
                    return False
                left = right
            return True
        raise ValueError("Unsupported expression")


class ExecutionRun:
    def __init__(self, workflow: Workflow, run_id: str, initial_state: Dict[str, Any]):
        self.workflow = workflow
        self.run_id = run_id
        self.state: Dict[str, Any] = dict(initial_state)
        self.logs: List[LogEntry] = []
        self.status = RunStatus(run_id=run_id, status="pending")
        self._evaluator = SafeEvaluator()

    def log(self, step: str, message: str, level: str = "info", data: Optional[Dict[str, Any]] = None):
        self.logs.append(LogEntry(step=step, level=level, message=message, data=data))

    def _next_node_id(self, current: Node, outcome: Optional[str] = None) -> Optional[str]:
        edges = self.workflow.next_edges(current.id)
        if current.type == "condition":
            for e in edges:
                if e.condition is None:
                    continue
                if outcome is not None and e.condition.lower() == outcome.lower():
                    return e.to_id
            return None
        else:
            # default: first unconditional edge
            for e in edges:
                if e.condition is None:
                    return e.to_id
            return None

    def _execute_action(self, node: Node):
        assert node.name, "Action node must have a name"
        action: Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]] = ACTIONS.get(node.name)  # type: ignore
        if not action:
            raise ValueError(f"Unknown action '{node.name}'")
        start = time.time()
        self.log(node.id, f"Start action '{node.name}'", data={"params": node.params})
        # timeout (coarse, sync): check elapsed
        result = action(self.state, node.params)
        elapsed_ms = int((time.time() - start) * 1000)
        self.log(node.id, f"End action '{node.name}'", data={"elapsed_ms": elapsed_ms, "result_keys": list(result.keys())})
        self.state.update(result)

    def _execute_condition(self, node: Node) -> str:
        assert node.expression, "Condition node must have an expression"
        self.log(node.id, f"Evaluate condition: {node.expression}")
        ok = bool(self._evaluator.evaluate(node.expression, self.state))
        outcome = "true" if ok else "false"
        self.log(node.id, f"Condition outcome: {outcome}")
        return outcome

    def run(self) -> RunStatus:
        self.status.status = "running"
        node_map = self.workflow.node_map()
        current_id = self.workflow.start_node
        visited_guard = 0
        while current_id:
            if current_id not in node_map:
                self.status.status = "failed"
                self.status.error = f"Node '{current_id}' not found"
                break
            node = node_map[current_id]
            self.status.current_node = node.id
            try:
                if node.type == "action":
                    self._execute_action(node)
                    current_id = self._next_node_id(node)
                elif node.type == "condition":
                    outcome = self._execute_condition(node)
                    current_id = self._next_node_id(node, outcome=outcome)
                else:
                    raise ValueError(f"Unsupported node type '{node.type}'")
            except Exception as exc:
                self.log(node.id, f"Step error: {exc}", level="error")
                if node.error_to:
                    current_id = node.error_to
                else:
                    self.status.status = "failed"
                    self.status.error = str(exc)
                    break
            visited_guard += 1
            if visited_guard > 10000:
                self.status.status = "failed"
                self.status.error = "Loop guard triggered (too many steps)"
                break
        if self.status.status != "failed":
            self.status.status = "completed"
            self.status.result = self.state
        return self.status