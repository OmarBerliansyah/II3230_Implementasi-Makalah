# Final Evidence Analysis Notes

Dataset: `attacker\logs\evidence_20260628_112931_1050runs.json`
Records: 1050 runs across 7 profiles, 3 strategies, 50 seeds per cell.
Overall success: 968/1050 (92.19%).

## Main Findings

- Binary and ternary profiles remain crackable under the current Toy-LWE setup. The useful signal is runtime cost, not a success-rate collapse.
- `toy_harder_uniform` creates the first controlled success-rate drop: bandit and grid reach 82%, while rule-based reaches 96%.
- `uniform_probe` exposes the strongest distribution shift: bandit reaches 14%, grid reaches 64%, and rule-based reaches 98%.
- Rule-based policy generalizes better on uniform-secret cases. The LinUCB bandit still helps in cost control on several binary/ternary profiles, but it does not dominate the hand-built cryptanalytic prior.
- BKZ fallback behavior matters. Several rule-based runs use `lll_fallback`, which raises runtime and lowers reward even when success is 100%.

## Paper Claims That Fit The Data

- The testbed maps practical attack behavior on controlled Toy-LWE profiles through success rate, runtime, reward, and backend choice.
- Parameter changes increase cost before they cause outright failure in binary and ternary Toy-LWE profiles.
- Secret distribution changes can hurt learned attack policy more than larger binary/ternary dimensions in this MVP.

## Claims To Avoid

- Do not claim that the experiment breaks ML-KEM, Kyber, or post-quantum cryptography.
- Do not claim that `toy_hard` proves security. It stays at 100% success and only supports a runtime-scaling claim.
- Do not present Level 3 as the source of cryptanalysis. The LLM advisor ran in fallback mode; the evidence comes from the runner and attack backends.

## Generated Files

- `paper_summary_table.csv` and `paper_summary_table.md`
- `success_rate_matrix.csv`, `median_runtime_matrix.csv`, `p95_runtime_matrix.csv`, `mean_reward_matrix.csv`
- `success_rate_by_profile.png`, `median_runtime_by_profile.png`, `p95_runtime_by_profile.png`, `mean_reward_by_profile.png`
