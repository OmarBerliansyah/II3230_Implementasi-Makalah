"""Optional local LLM advisor for Toy-LWE experiment analysis."""

from __future__ import annotations

import json
import statistics
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_ANALYSIS_SECTIONS = [
    "Executive cryptanalysis readout",
    "Per-profile scaling analysis",
    "Policy and action-space diagnosis",
    "Lattice-reduction interpretation",
    "Next experiment matrix",
    "Paper-ready claims",
    "Claims to avoid",
]

PHASE_TRANSITION_PROFILES = [
    "toy_harder_binary",
    "toy_harder_ternary",
    "toy_harder_uniform",
]


@dataclass(frozen=True)
class AdviceRequest:
    logs_dir: Path
    model: str
    ollama_url: str
    max_records: int


def build_advice(request: AdviceRequest) -> str:
    records = _load_recent_records(request.logs_dir, request.max_records)
    summary = _summarize_records(records)
    prompt = _build_prompt(summary)
    llm_response = _request_ollama(prompt, request)
    if llm_response:
        return llm_response
    return _build_fallback_advice(summary)


def _load_recent_records(logs_dir: Path, max_records: int) -> list[dict[str, Any]]:
    if not logs_dir.exists():
        return []

    records: list[dict[str, Any]] = []
    for path in sorted(logs_dir.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True):
        if path.name.endswith("_summary.json"):
            continue
        with path.open(encoding="utf-8") as file:
            payload = json.load(file)
        if isinstance(payload, list):
            records.extend(item for item in payload if _is_run_record(item))
        if len(records) >= max_records:
            break
    return records[:max_records]


def _is_run_record(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    required_fields = {"run_id", "strategy", "profile", "success", "runtime_seconds", "backend"}
    return required_fields.issubset(value.keys())


def _summarize_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    if not records:
        return {
            "total": 0,
            "overall_success_rate": 0.0,
            "by_profile_and_strategy": [],
            "hardest_success": None,
            "recent_failures": [],
        }

    successes = [record for record in records if record.get("success")]
    return {
        "total": len(records),
        "overall_success_rate": round(len(successes) / len(records), 4),
        "by_profile_and_strategy": _profile_strategy_summary(records),
        "hardest_success": _hardest_success(successes),
        "recent_failures": _recent_failures(records),
    }


def _profile_strategy_summary(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for record in records:
        profile = str(record.get("profile", _profile_from_record(record)))
        strategy = str(record.get("strategy", "unknown"))
        groups.setdefault((profile, strategy), []).append(record)

    summaries = []
    for (profile, strategy), group in sorted(groups.items()):
        runtimes = [_float_value(record, "runtime_seconds") for record in group]
        rewards = [_float_value(record, "reward") for record in group]
        summaries.append(
            {
                "profile": profile,
                "strategy": strategy,
                "runs": len(group),
                "success_rate": round(sum(bool(record.get("success")) for record in group) / len(group), 4),
                "median_runtime_seconds": round(statistics.median(runtimes), 6),
                "p95_runtime_seconds": round(_percentile(runtimes, 0.95), 6),
                "mean_reward": round(statistics.fmean(rewards), 4),
                "dominant_backend": _most_common_backend(group),
                "parameters": _representative_parameters(group),
            }
        )
    return summaries


def _profile_from_record(record: dict[str, Any]) -> str:
    secret_distribution = str(record.get("secret_distribution", "unknown"))
    n = int(record.get("n", 0))
    q = int(record.get("q", 0))
    if secret_distribution == "uniform":
        return "uniform_probe"
    if n <= 8 and q <= 97:
        return "toy_weak"
    if n <= 12 and q <= 257:
        return "toy_medium"
    return "toy_hard"


def _hardest_success(successes: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not successes:
        return None
    record = max(
        successes,
        key=lambda item: (
            int(item.get("n", 0)),
            int(item.get("q", 0)),
            int(item.get("noise_bound", 0)),
        ),
    )
    return {
        "profile": record.get("profile", _profile_from_record(record)),
        "strategy": record.get("strategy"),
        "backend": record.get("backend"),
        "n": record.get("n"),
        "q": record.get("q"),
        "m": record.get("m"),
        "noise_bound": record.get("noise_bound"),
        "secret_distribution": record.get("secret_distribution"),
        "runtime_seconds": record.get("runtime_seconds"),
        "reward": record.get("reward"),
    }


def _recent_failures(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    failures = [record for record in records if not record.get("success")]
    return [
        {
            "profile": record.get("profile", _profile_from_record(record)),
            "strategy": record.get("strategy"),
            "backend": record.get("backend"),
            "n": record.get("n"),
            "q": record.get("q"),
            "m": record.get("m"),
            "secret_distribution": record.get("secret_distribution"),
            "runtime_seconds": record.get("runtime_seconds"),
            "error": record.get("error"),
        }
        for record in failures[:8]
    ]


def _most_common_backend(records: list[dict[str, Any]]) -> str:
    counts: dict[str, int] = {}
    for record in records:
        backend = str(record.get("backend", "unknown"))
        counts[backend] = counts.get(backend, 0) + 1
    return max(counts, key=counts.get)


def _representative_parameters(records: list[dict[str, Any]]) -> dict[str, Any]:
    record = records[0]
    return {
        "n": record.get("n"),
        "q": record.get("q"),
        "m": record.get("m"),
        "noise_bound": record.get("noise_bound"),
        "secret_distribution": record.get("secret_distribution"),
    }


def _float_value(record: dict[str, Any], key: str) -> float:
    return float(record.get(key) or 0.0)


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, round((len(ordered) - 1) * percentile))
    return ordered[index]


def _build_prompt(summary: dict[str, Any]) -> str:
    sections = "\n".join(f"{index + 1}. {section}" for index, section in enumerate(DEFAULT_ANALYSIS_SECTIONS))
    return (
        "You are a rigorous cryptanalysis experiment advisor for a Toy-LWE research testbed.\n"
        "Analyze only the provided experiment summary. Do not invent missing measurements.\n"
        "Treat Level 2 as the trained LinUCB policy and Level 3 as a local LLM advisor.\n"
        "Do not claim that Toy-LWE results prove ML-KEM or NIST parameter security.\n"
        "Explain scaling through n, q, m, secret distribution, lattice-reduction backend, runtime, "
        "success rate, reward, and failure patterns.\n"
        "Return a technically dense Markdown report with these exact sections:\n"
        f"{sections}\n\n"
        "For the next experiment matrix, include concrete commands or parameter tuples where possible.\n\n"
        f"Experiment summary JSON:\n{json.dumps(summary, indent=2)}"
    )


def _request_ollama(prompt: str, request: AdviceRequest) -> str | None:
    endpoint = f"{request.ollama_url.rstrip('/')}/api/generate"
    payload = {
        "model": request.model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.15, "num_ctx": 8192},
    }
    body = json.dumps(payload).encode("utf-8")
    http_request = urllib.request.Request(
        endpoint,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(http_request, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (OSError, urllib.error.URLError, json.JSONDecodeError):
        return None

    generated = str(data.get("response", "")).strip()
    return generated or None


def _build_fallback_advice(summary: dict[str, Any]) -> str:
    if summary["total"] == 0:
        return _fallback_without_records()
    return _fallback_with_records(summary)


def _fallback_without_records() -> str:
    return (
        "## Executive cryptanalysis readout\n"
        "No experiment records were found. Start with the evidence workflow so Level 3 can analyze real data.\n\n"
        "## Next experiment matrix\n"
        "- Run `powershell -ExecutionPolicy Bypass -File .\\scripts\\run_evidence.ps1 -Seeds 50`.\n"
        "- Keep `toy_hard` and `uniform_probe` in the matrix even if they fail; those failures support scaling analysis.\n\n"
        "## Claims to avoid\n"
        "- Do not claim ML-KEM is broken or proven secure from Toy-LWE results.\n"
    )


def _fallback_with_records(summary: dict[str, Any]) -> str:
    completed_evidence_note = (
        "- The 600-run evidence matrix is complete; move to plots/tables and targeted follow-up runs."
        if summary["total"] >= 600
        else "- Continue until the 600-run evidence matrix is complete."
    )
    scaling_note = _build_scaling_note(summary)
    phase_transition_note = _build_phase_transition_note(summary)
    profile_lines = [
        (
            f"- `{item['profile']}` / `{item['strategy']}`: "
            f"success={item['success_rate']:.2%}, "
            f"median={item['median_runtime_seconds']}s, "
            f"p95={item['p95_runtime_seconds']}s, "
            f"backend={item['dominant_backend']}."
        )
        for item in summary["by_profile_and_strategy"]
    ]
    return (
        "## Executive cryptanalysis readout\n"
        f"Analyzed {summary['total']} recent runs with overall success rate "
        f"{summary['overall_success_rate']:.2%}. Level 3 is running in fallback mode because the local "
        "Ollama endpoint/model did not return a response.\n\n"
        "## Per-profile scaling analysis\n"
        + "\n".join(profile_lines)
        + "\n\n## Policy and action-space diagnosis\n"
        "- Compare trained `bandit` against `grid` and `rule_based` on identical evaluation seeds.\n"
        "- Inspect whether BKZ arms improve `toy_medium` or only add runtime cost under the current fallback implementation.\n\n"
        "## Lattice-reduction interpretation\n"
        f"- {scaling_note}\n"
        "- Uniform secrets should be treated as a contrast case because they remove the small-secret shortcut used by weak Toy-LWE profiles.\n\n"
        "## Next experiment matrix\n"
        f"{completed_evidence_note}\n"
        f"{phase_transition_note}\n"
        "- If runtime is acceptable, repeat with `-Seeds 100` for 1,200 evaluation runs.\n\n"
        "## Paper-ready claims\n"
        "- Agent-assisted policy selection maps the practical boundary of local LLL/BKZ attacks on Toy-LWE profiles.\n\n"
        "## Claims to avoid\n"
        "- Do not state that a failed `toy_hard` attack proves NIST ML-KEM is secure.\n"
    )


def _build_scaling_note(summary: dict[str, Any]) -> str:
    items = summary["by_profile_and_strategy"]
    weak = _profile_items(items, "toy_weak")
    hard = _phase_transition_items(items) or _profile_items(items, "toy_hard")
    if not weak or not hard:
        return "Use success rate and runtime together when discussing difficulty scaling."

    weak_success = statistics.fmean(item["success_rate"] for item in weak)
    hard_success = statistics.fmean(item["success_rate"] for item in hard)
    weak_runtime = statistics.fmean(item["median_runtime_seconds"] for item in weak)
    hard_runtime = statistics.fmean(item["median_runtime_seconds"] for item in hard)

    if hard_success >= weak_success * 0.95 and hard_runtime > weak_runtime:
        return (
            "The hardest observed profiles do not reduce success rate, but they increase runtime; "
            "frame the scaling evidence as cost growth, not attack failure."
        )
    if hard_success < weak_success:
        return (
            "Success rate decreases as profile difficulty increases; frame this as Toy-LWE difficulty scaling, "
            "not as proof about production ML-KEM."
        )
    return "The current profile ladder needs harder parameters if the paper needs a visible success-rate drop."


def _build_phase_transition_note(summary: dict[str, Any]) -> str:
    observed_profiles = {item["profile"] for item in summary["by_profile_and_strategy"]}
    if observed_profiles.intersection(PHASE_TRANSITION_PROFILES):
        return "- Analyze phase-transition profiles before adding larger parameters; prioritize success-rate drop and p95 runtime."
    return (
        "- Run phase-transition probe: "
        "`powershell -ExecutionPolicy Bypass -File .\\scripts\\run_evidence.ps1 "
        "-ProfileSet phase_transition -Seeds 20`."
    )


def _phase_transition_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [item for item in items if item["profile"] in PHASE_TRANSITION_PROFILES]


def _profile_items(items: list[dict[str, Any]], profile: str) -> list[dict[str, Any]]:
    return [item for item in items if item["profile"] == profile]
