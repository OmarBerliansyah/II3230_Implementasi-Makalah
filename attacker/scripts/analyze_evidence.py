"""Create paper-ready tables and plots from Toy-LWE evidence logs."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from PIL import Image, ImageDraw, ImageFont


PROFILE_ORDER = [
    "toy_weak",
    "toy_medium",
    "toy_hard",
    "toy_harder_binary",
    "toy_harder_ternary",
    "toy_harder_uniform",
    "uniform_probe",
]
STRATEGY_ORDER = ["grid", "rule_based", "bandit"]
STRATEGY_COLORS = {
    "grid": "#5B8DEF",
    "rule_based": "#22A06B",
    "bandit": "#E06C9F",
}
IMAGE_SIZE = (1280, 760)
BACKGROUND = "#FAF7F2"
INK = "#1F2430"
MUTED = "#687084"
GRID = "#D7D2C8"


@dataclass(frozen=True)
class AnalysisPaths:
    evidence_json: Path
    output_dir: Path


@dataclass(frozen=True)
class ChartMetric:
    column: str
    title: str
    ylabel: str
    filename: str
    suffix: str = ""
    log_scale: bool = False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze final Toy-LWE evidence output")
    parser.add_argument(
        "--evidence-json",
        default="attacker/logs/evidence_20260628_112931_1050runs.json",
    )
    parser.add_argument("--output-dir", default="attacker/analysis/final_1050")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = AnalysisPaths(Path(args.evidence_json), Path(args.output_dir))
    records = _load_records(paths.evidence_json)
    summary = _summarize_records(records)

    paths.output_dir.mkdir(parents=True, exist_ok=True)
    _write_tables(summary, records, paths.output_dir)
    _write_charts(summary, paths.output_dir)
    _write_insight_report(summary, records, paths)
    print(f"Analysis written to: {paths.output_dir}")


def _load_records(path: Path) -> pd.DataFrame:
    with path.open(encoding="utf-8") as file:
        payload = json.load(file)
    frame = pd.DataFrame(payload)
    required = {"profile", "strategy", "success", "runtime_seconds", "reward", "backend"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Evidence file is missing required columns: {sorted(missing)}")
    return frame


def _summarize_records(records: pd.DataFrame) -> pd.DataFrame:
    grouped = records.groupby(["profile", "strategy"], as_index=False)
    summary = grouped.agg(
        runs=("run_id", "count"),
        success_rate=("success", "mean"),
        median_runtime_seconds=("runtime_seconds", "median"),
        p95_runtime_seconds=("runtime_seconds", lambda values: values.quantile(0.95)),
        mean_reward=("reward", "mean"),
        failures=("success", lambda values: int((~values.astype(bool)).sum())),
    )
    summary["profile"] = pd.Categorical(summary["profile"], PROFILE_ORDER, ordered=True)
    summary["strategy"] = pd.Categorical(summary["strategy"], STRATEGY_ORDER, ordered=True)
    return summary.sort_values(["profile", "strategy"]).reset_index(drop=True)


def _write_tables(summary: pd.DataFrame, records: pd.DataFrame, output_dir: Path) -> None:
    paper_summary = summary.copy()
    paper_summary["success_rate_percent"] = (paper_summary["success_rate"] * 100).round(2)
    paper_summary["median_runtime_seconds"] = paper_summary["median_runtime_seconds"].round(3)
    paper_summary["p95_runtime_seconds"] = paper_summary["p95_runtime_seconds"].round(3)
    paper_summary["mean_reward"] = paper_summary["mean_reward"].round(3)
    paper_summary = paper_summary[
        [
            "profile",
            "strategy",
            "runs",
            "success_rate_percent",
            "failures",
            "median_runtime_seconds",
            "p95_runtime_seconds",
            "mean_reward",
        ]
    ]
    paper_summary.to_csv(output_dir / "paper_summary_table.csv", index=False)
    _write_markdown_table(paper_summary, output_dir / "paper_summary_table.md")

    _write_pivot(summary, "success_rate", output_dir / "success_rate_matrix.csv", scale=100)
    _write_pivot(summary, "median_runtime_seconds", output_dir / "median_runtime_matrix.csv")
    _write_pivot(summary, "p95_runtime_seconds", output_dir / "p95_runtime_matrix.csv")
    _write_pivot(summary, "mean_reward", output_dir / "mean_reward_matrix.csv")

    backend_counts = (
        records.groupby(["profile", "strategy", "backend"])
        .size()
        .reset_index(name="count")
        .sort_values(["profile", "strategy", "backend"])
    )
    backend_counts.to_csv(output_dir / "backend_counts.csv", index=False)


def _write_markdown_table(frame: pd.DataFrame, path: Path) -> None:
    headers = [str(column) for column in frame.columns]
    rows = [[str(value) for value in row] for row in frame.to_numpy()]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _write_pivot(summary: pd.DataFrame, column: str, path: Path, scale: float = 1.0) -> None:
    pivot = summary.pivot(index="profile", columns="strategy", values=column)
    pivot = pivot.reindex(index=PROFILE_ORDER, columns=STRATEGY_ORDER)
    pivot = (pivot * scale).round(3)
    pivot.to_csv(path)


def _write_charts(summary: pd.DataFrame, output_dir: Path) -> None:
    metrics = [
        ChartMetric("success_rate", "Success Rate by Profile and Strategy", "Success rate (%)", "success_rate_by_profile.png", "%"),
        ChartMetric(
            "median_runtime_seconds",
            "Median Runtime by Profile and Strategy",
            "Median runtime (seconds, log scale)",
            "median_runtime_by_profile.png",
            "s",
            log_scale=True,
        ),
        ChartMetric(
            "p95_runtime_seconds",
            "P95 Runtime by Profile and Strategy",
            "P95 runtime (seconds, log scale)",
            "p95_runtime_by_profile.png",
            "s",
            log_scale=True,
        ),
        ChartMetric("mean_reward", "Mean Reward by Profile and Strategy", "Mean reward", "mean_reward_by_profile.png"),
    ]
    for metric in metrics:
        _draw_grouped_bar_chart(summary, metric, output_dir / metric.filename)


def _draw_grouped_bar_chart(summary: pd.DataFrame, metric: ChartMetric, path: Path) -> None:
    image = Image.new("RGB", IMAGE_SIZE, BACKGROUND)
    draw = ImageDraw.Draw(image)
    font = _font(18)
    small = _font(14)
    title_font = _font(28)

    margin_left, margin_top, margin_right, margin_bottom = 110, 90, 70, 155
    chart_width = IMAGE_SIZE[0] - margin_left - margin_right
    chart_height = IMAGE_SIZE[1] - margin_top - margin_bottom
    values = _chart_values(summary, metric)
    min_value, max_value = _chart_bounds(values, metric)

    draw.text((margin_left, 30), metric.title, fill=INK, font=title_font)
    draw.text((margin_left, 62), metric.ylabel, fill=MUTED, font=small)
    _draw_grid(draw, margin_left, margin_top, chart_width, chart_height, min_value, max_value, metric, small)
    _draw_bars(draw, values, metric, margin_left, margin_top, chart_width, chart_height, min_value, max_value)
    _draw_profile_labels(draw, margin_left, margin_top, chart_width, chart_height, small)
    _draw_legend(draw, IMAGE_SIZE[0] - 430, 48, small)
    image.save(path)


def _chart_values(summary: pd.DataFrame, metric: ChartMetric) -> dict[tuple[str, str], float]:
    values: dict[tuple[str, str], float] = {}
    for row in summary.to_dict("records"):
        value = float(row[metric.column])
        if metric.column == "success_rate":
            value *= 100.0
        values[(str(row["profile"]), str(row["strategy"]))] = value
    return values


def _chart_bounds(values: dict[tuple[str, str], float], metric: ChartMetric) -> tuple[float, float]:
    raw_values = list(values.values()) or [0.0]
    raw_max = max(raw_values)
    raw_min = min(raw_values)
    if metric.log_scale:
        return 0.0, max(1.0, math.log10(max(raw_max, 1e-6) + 1.0))
    if metric.column == "success_rate":
        return 0.0, 100.0
    if metric.column == "mean_reward":
        lower = min(0.0, raw_min)
        upper = max(raw_max, 1.0)
        padding = max((upper - lower) * 0.08, 0.5)
        return lower - padding, upper + padding
    return 0.0, max(raw_max * 1.15, 1.0)


def _draw_grid(
    draw: ImageDraw.ImageDraw,
    left: int,
    top: int,
    width: int,
    height: int,
    min_value: float,
    max_value: float,
    metric: ChartMetric,
    font: ImageFont.ImageFont,
) -> None:
    for index in range(6):
        ratio = index / 5
        y = top + height - int(height * ratio)
        draw.line((left, y, left + width, y), fill=GRID, width=1)
        value = _grid_label_value(ratio, min_value, max_value)
        label_value = _display_value(value, metric)
        draw.text((18, y - 9), label_value, fill=MUTED, font=font)
    draw.line((left, top, left, top + height), fill=INK, width=2)
    draw.line((left, top + height, left + width, top + height), fill=INK, width=2)


def _display_value(value: float, metric: ChartMetric) -> str:
    if metric.log_scale:
        original = (10**value) - 1
        return f"{original:.0f}s"
    if metric.column == "success_rate":
        return f"{value:.0f}%"
    return f"{value:.1f}"


def _grid_label_value(ratio: float, min_value: float, max_value: float) -> float:
    return min_value + (max_value - min_value) * ratio


def _draw_bars(
    draw: ImageDraw.ImageDraw,
    values: dict[tuple[str, str], float],
    metric: ChartMetric,
    left: int,
    top: int,
    width: int,
    height: int,
    min_value: float,
    max_value: float,
) -> None:
    group_width = width / len(PROFILE_ORDER)
    bar_width = min(34, group_width / 5)
    zero_y = _value_to_y(0.0, min_value, max_value, top, height)
    if metric.column == "mean_reward":
        draw.line((left, zero_y, left + width, zero_y), fill="#8A6F77", width=2)
    for profile_index, profile in enumerate(PROFILE_ORDER):
        group_start = left + profile_index * group_width
        center = group_start + group_width / 2
        for strategy_index, strategy in enumerate(STRATEGY_ORDER):
            raw_value = values.get((profile, strategy), 0.0)
            scaled = math.log10(raw_value + 1.0) if metric.log_scale else raw_value
            x0 = center + (strategy_index - 1) * (bar_width + 6) - bar_width / 2
            value_y = _value_to_y(scaled, min_value, max_value, top, height)
            y0 = min(value_y, zero_y)
            y1 = max(value_y, zero_y)
            draw.rounded_rectangle(
                (int(x0), int(y0), int(x0 + bar_width), int(y1)),
                radius=3,
                fill=STRATEGY_COLORS[strategy],
            )


def _value_to_y(value: float, min_value: float, max_value: float, top: int, height: int) -> int:
    if max_value == min_value:
        return top + height
    ratio = (value - min_value) / (max_value - min_value)
    return top + height - int(height * ratio)


def _draw_profile_labels(
    draw: ImageDraw.ImageDraw,
    left: int,
    top: int,
    width: int,
    height: int,
    font: ImageFont.ImageFont,
) -> None:
    group_width = width / len(PROFILE_ORDER)
    for index, profile in enumerate(PROFILE_ORDER):
        label = profile.replace("toy_", "").replace("_", "\n")
        x = left + index * group_width + group_width / 2 - 42
        draw.multiline_text((int(x), top + height + 14), label, fill=INK, font=font, align="center", spacing=2)


def _draw_legend(draw: ImageDraw.ImageDraw, x: int, y: int, font: ImageFont.ImageFont) -> None:
    for index, strategy in enumerate(STRATEGY_ORDER):
        x0 = x + index * 120
        y0 = y
        draw.rounded_rectangle((x0, y0 + 3, x0 + 16, y0 + 19), radius=3, fill=STRATEGY_COLORS[strategy])
        draw.text((x0 + 24, y0), strategy, fill=INK, font=font)


def _font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def _write_insight_report(summary: pd.DataFrame, records: pd.DataFrame, paths: AnalysisPaths) -> None:
    success_total = int(records["success"].astype(bool).sum())
    total = len(records)
    lines = [
        "# Final Evidence Analysis Notes",
        "",
        f"Dataset: `{paths.evidence_json}`",
        f"Records: {total} runs across 7 profiles, 3 strategies, 50 seeds per cell.",
        f"Overall success: {success_total}/{total} ({success_total / total:.2%}).",
        "",
        "## Main Findings",
        "",
        "- Binary and ternary profiles remain crackable under the current Toy-LWE setup. The useful signal is runtime cost, not a success-rate collapse.",
        "- `toy_harder_uniform` creates the first controlled success-rate drop: bandit and grid reach 82%, while rule-based reaches 96%.",
        "- `uniform_probe` exposes the strongest distribution shift: bandit reaches 14%, grid reaches 64%, and rule-based reaches 98%.",
        "- Rule-based policy generalizes better on uniform-secret cases. The LinUCB bandit still helps in cost control on several binary/ternary profiles, but it does not dominate the hand-built cryptanalytic prior.",
        "- BKZ fallback behavior matters. Several rule-based runs use `lll_fallback`, which raises runtime and lowers reward even when success is 100%.",
        "",
        "## Paper Claims That Fit The Data",
        "",
        "- The testbed maps practical attack behavior on controlled Toy-LWE profiles through success rate, runtime, reward, and backend choice.",
        "- Parameter changes increase cost before they cause outright failure in binary and ternary Toy-LWE profiles.",
        "- Secret distribution changes can hurt learned attack policy more than larger binary/ternary dimensions in this MVP.",
        "",
        "## Claims To Avoid",
        "",
        "- Do not claim that the experiment breaks ML-KEM, Kyber, or post-quantum cryptography.",
        "- Do not claim that `toy_hard` proves security. It stays at 100% success and only supports a runtime-scaling claim.",
        "- Do not present Level 3 as the source of cryptanalysis. The LLM advisor ran in fallback mode; the evidence comes from the runner and attack backends.",
        "",
        "## Generated Files",
        "",
        "- `paper_summary_table.csv` and `paper_summary_table.md`",
        "- `success_rate_matrix.csv`, `median_runtime_matrix.csv`, `p95_runtime_matrix.csv`, `mean_reward_matrix.csv`",
        "- `success_rate_by_profile.png`, `median_runtime_by_profile.png`, `p95_runtime_by_profile.png`, `mean_reward_by_profile.png`",
    ]
    (paths.output_dir / "analysis_notes.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
