"""Generate local LLM planning advice from experiment logs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.llm import AdviceRequest, build_advice


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Read Toy-LWE logs and suggest next experiments")
    parser.add_argument("--logs-dir", default="attacker/logs")
    parser.add_argument("--model", default="qwen2.5-coder:7b")
    parser.add_argument("--ollama-url", default="http://localhost:11434")
    parser.add_argument("--max-records", type=int, default=240)
    parser.add_argument("--output", default="attacker/logs/llm_advice.md")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    request = AdviceRequest(
        logs_dir=Path(args.logs_dir),
        model=args.model,
        ollama_url=args.ollama_url,
        max_records=args.max_records,
    )
    advice = build_advice(request)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(advice + "\n", encoding="utf-8")
    print(advice)
    print(f"Advice saved to: {output_path}")


if __name__ == "__main__":
    main()
