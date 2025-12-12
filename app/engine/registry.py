from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple
import csv
import math


def extract_functions(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    """Extract Python function signatures from a code string in state['code']."""
    code = state.get("code", "")
    pattern = r"^\s*def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(.*?\):"  # simple
    functions = re.findall(pattern, code, flags=re.MULTILINE)
    return {"functions": functions}


def check_complexity(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    """
    Basic heuristics:
    - function length by lines
    - count nested blocks by indentation
    """
    code = state.get("code", "")
    lines = code.splitlines()
    func_lines: Dict[str, int] = {}
    current: str | None = None
    current_count = 0
    for line in lines:
        m = re.match(r"^\s*def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\(.*?\):", line)
        if m:
            if current is not None:
                func_lines[current] = current_count
            current = m.group(1)
            current_count = 1
        elif current is not None:
            current_count += 1
    if current is not None:
        func_lines[current] = current_count
    avg_len = int(sum(func_lines.values()) / max(1, len(func_lines))) if func_lines else 0
    max_len = max(func_lines.values()) if func_lines else 0
    return {"complexity": {"avg_len": avg_len, "max_len": max_len, "func_lines": func_lines}}


def detect_issues(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    code = state.get("code", "")
    issues: List[str] = []
    # simplistic rules
    if len(code) > 0 and not re.search(r"^\s*#", code):
        issues.append("No module-level header comment")
    if re.search(r"print\s*\(", code):
        issues.append("Use of print() found; consider logging")
    comp = state.get("complexity", {})
    if comp and comp.get("max_len", 0) > int(params.get("max_func_len", 50)):
        issues.append("Functions exceed recommended length")
    return {"issues": issues}


def suggest_improvements(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    issues: List[str] = state.get("issues", [])
    suggestions: List[str] = []
    for issue in issues:
        if issue == "No module-level header comment":
            suggestions.append("Add a module docstring summarizing purpose and usage")
        elif issue == "Use of print() found; consider logging":
            suggestions.append("Replace print() with a configured logger")
        elif issue == "Functions exceed recommended length":
            suggestions.append("Refactor long functions into smaller units")
        else:
            suggestions.append(f"Review: {issue}")
    # crude quality score
    quality_score = max(0, 100 - 20 * len(issues))
    return {"suggestions": suggestions, "quality_score": quality_score}


def refine_quality(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    # Simple refinement: if score below threshold, add one generic suggestion
    threshold = int(params.get("threshold", 80))
    quality_score = int(state.get("quality_score", 0))
    suggestions = list(state.get("suggestions", []))
    if quality_score < threshold:
        suggestions.append("Run code formatter and static type checker")
        quality_score = min(100, quality_score + 10)
    return {"suggestions": suggestions, "quality_score": quality_score}


ACTIONS: Dict[str, Any] = {
    "extract_functions": extract_functions,
    "check_complexity": check_complexity,
    "detect_issues": detect_issues,
    "suggest_improvements": suggest_improvements,
    "refine_quality": refine_quality,
}


# --- Summarization + Refinement actions ---

def _tokenize(text: str) -> List[str]:
    return [t.lower() for t in re.findall(r"[a-zA-Z]+", text)]


def summarize_text(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    text = state.get("text", "")
    max_sentences = int(params.get("max_sentences", 3))
    sentences = re.split(r"(?<=[\.!?])\s+", text.strip())
    tokens = _tokenize(text)
    freq: Dict[str, int] = {}
    stop = {"the", "a", "an", "and", "or", "in", "of", "to", "is", "it", "that", "this"}
    for t in tokens:
        if t in stop:
            continue
        freq[t] = freq.get(t, 0) + 1
    def score_sentence(s: str) -> int:
        return sum(freq.get(t, 0) for t in _tokenize(s))
    ranked = sorted(((score_sentence(s), i, s) for i, s in enumerate(sentences) if s), reverse=True)
    summary_sents = [s for _, _, s in ranked[:max_sentences]]
    summary = " ".join(summary_sents)
    # capture top keywords
    top_keywords = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:5]
    keywords = [k for k, _ in top_keywords]
    return {"summary": summary, "keywords": keywords}


def critique_summary(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    summary = state.get("summary", "")
    keywords: List[str] = list(state.get("keywords", []))
    max_words = int(params.get("max_words", 80))
    words = _tokenize(summary)
    issues: List[str] = []
    if len(words) > max_words:
        issues.append("Summary too long")
    missing_keywords = [k for k in keywords if k not in words]
    if missing_keywords:
        issues.append(f"Missing key terms: {', '.join(missing_keywords)}")
    # readability: long-word ratio
    long_ratio = (sum(1 for w in words if len(w) >= 12) / max(1, len(words))) if words else 0.0
    if long_ratio > 0.1:
        issues.append("Too many complex words; simplify wording")
    # quality score
    score = 100
    if len(words) > max_words:
        score -= min(40, (len(words) - max_words))
    score -= min(30, 6 * len(missing_keywords))
    score -= int(20 * long_ratio)
    score = max(0, score)
    return {"summary_issues": issues, "summary_quality": score}


def refine_summary(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    summary = state.get("summary", "")
    max_words = int(params.get("max_words", 80))
    words = _tokenize(summary)
    # shorten to max_words
    if len(words) > max_words:
        words = words[:max_words]
    # add missing keywords lightly at end
    keywords: List[str] = list(state.get("keywords", []))
    missing = [k for k in keywords if k not in words]
    refined = " ".join(words + missing[:2])
    quality = int(state.get("summary_quality", 0))
    quality = min(100, quality + 10)
    return {"summary": refined, "summary_quality": quality}


# --- Data Quality Pipeline actions ---

def _infer_type(value: str) -> str:
    try:
        int(value)
        return "int"
    except Exception:
        try:
            float(value)
            return "float"
        except Exception:
            return "str"


def load_csv_basic(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    path = state.get("csv_path") or params.get("path")
    if not path:
        raise ValueError("csv_path not provided")
    rows: List[Dict[str, str]] = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append({k: (v if v != "" else None) for k, v in row.items()})
    cols = list(reader.fieldnames or [])
    # missing counts
    missing = {c: sum(1 for r in rows if r.get(c) in (None, "")) for c in cols}
    # type inference
    types = {c: _infer_type(next((r[c] for r in rows if r.get(c) is not None), "")) for c in cols}
    # numeric stats & outliers
    z_thresh = float(params.get("z_threshold", 3.0))
    numeric_cols = [c for c, t in types.items() if t in {"int", "float"}]
    stats: Dict[str, Dict[str, float]] = {}
    outliers: Dict[str, int] = {}
    for c in numeric_cols:
        vals: List[float] = []
        for r in rows:
            v = r.get(c)
            if v is None:
                continue
            try:
                vals.append(float(v))
            except Exception:
                pass
        if vals:
            mean = sum(vals) / len(vals)
            var = sum((x - mean) ** 2 for x in vals) / max(1, len(vals) - 1)
            std = math.sqrt(var)
            stats[c] = {"mean": mean, "std": std}
            outliers[c] = sum(1 for x in vals if std > 0 and abs((x - mean) / std) > z_thresh)
        else:
            stats[c] = {"mean": 0.0, "std": 0.0}
            outliers[c] = 0
    dq = {
        "rows": rows,
        "cols": cols,
        "missing": missing,
        "types": types,
        "stats": stats,
        "outliers": outliers,
    }
    return {"dq": dq}


def compute_dq_quality(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    dq = state.get("dq", {})
    rows = dq.get("rows", [])
    missing = dq.get("missing", {})
    outliers = dq.get("outliers", {})
    nrows = len(rows)
    # penalties
    miss_total = sum(missing.values())
    miss_ratio = (miss_total / (max(1, nrows * max(1, len(missing)))))
    out_total = sum(outliers.values())
    out_ratio = (out_total / max(1, nrows))
    score = 100
    score -= int(100 * min(0.5, miss_ratio))
    score -= int(60 * min(0.5, out_ratio))
    score = max(0, score)
    return {"dq_quality": score}


def suggest_dq_fixes(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    dq = state.get("dq", {})
    suggestions: List[str] = []
    for c, cnt in dq.get("missing", {}).items():
        if cnt > 0:
            suggestions.append(f"Impute or drop missing values in '{c}'")
    for c, cnt in dq.get("outliers", {}).items():
        if cnt > 0:
            suggestions.append(f"Investigate and winsorize outliers in '{c}'")
    if not suggestions:
        suggestions.append("Dataset looks clean; verify schema and constraints")
    return {"dq_suggestions": suggestions}


def clean_basic(state: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
    dq = dict(state.get("dq", {}))
    required_cols: List[str] = list(params.get("required_cols", []))
    new_rows: List[Dict[str, Any]] = []
    for r in dq.get("rows", []):
        if all(r.get(c) not in (None, "") for c in required_cols):
            new_rows.append(r)
    dq["rows"] = new_rows
    # recompute missing counts for current rows
    cols = dq.get("cols", [])
    dq["missing"] = {c: sum(1 for r in new_rows if r.get(c) in (None, "")) for c in cols}
    return {"dq": dq}


# register new actions
ACTIONS.update({
    "summarize_text": summarize_text,
    "critique_summary": critique_summary,
    "refine_summary": refine_summary,
    "load_csv_basic": load_csv_basic,
    "compute_dq_quality": compute_dq_quality,
    "suggest_dq_fixes": suggest_dq_fixes,
    "clean_basic": clean_basic,
})