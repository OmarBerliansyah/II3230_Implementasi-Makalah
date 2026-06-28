## Executive cryptanalysis readout
Analyzed 600 recent runs with overall success rate 88.33%. Level 3 is running in fallback mode because the local Ollama endpoint/model did not return a response.

## Per-profile scaling analysis
- `toy_hard` / `bandit`: success=100.00%, median=30.073394s, p95=32.344822s, backend=lll.
- `toy_hard` / `grid`: success=100.00%, median=27.270107s, p95=112.634533s, backend=lll_fallback.
- `toy_hard` / `rule_based`: success=100.00%, median=112.630346s, p95=119.173001s, backend=lll_fallback.
- `toy_medium` / `bandit`: success=100.00%, median=7.615743s, p95=8.36934s, backend=lll.
- `toy_medium` / `grid`: success=100.00%, median=4.780437s, p95=25.483835s, backend=lll_fallback.
- `toy_medium` / `rule_based`: success=100.00%, median=6.18862s, p95=7.028315s, backend=lll_fallback.
- `toy_weak` / `bandit`: success=100.00%, median=0.974857s, p95=1.142863s, backend=lll.
- `toy_weak` / `grid`: success=100.00%, median=0.602909s, p95=2.752545s, backend=lll.
- `toy_weak` / `rule_based`: success=100.00%, median=1.168051s, p95=1.433632s, backend=lll_fallback.
- `uniform_probe` / `bandit`: success=0.00%, median=1.611981s, p95=1.775441s, backend=lll.
- `uniform_probe` / `grid`: success=62.00%, median=1.081086s, p95=4.944395s, backend=lll.
- `uniform_probe` / `rule_based`: success=98.00%, median=1.184888s, p95=1.402712s, backend=lll_fallback.

## Policy and action-space diagnosis
- Compare trained `bandit` against `grid` and `rule_based` on identical evaluation seeds.
- Inspect whether BKZ arms improve `toy_medium` or only add runtime cost under the current fallback implementation.

## Lattice-reduction interpretation
- The current `toy_hard` profile does not reduce success rate, but it sharply increases runtime; frame the scaling evidence as cost growth, not attack failure.
- Uniform secrets should be treated as a contrast case because they remove the small-secret shortcut used by weak Toy-LWE profiles.

## Next experiment matrix
- The 600-run evidence matrix is complete; move to plots/tables and targeted follow-up runs.
- If runtime is acceptable, repeat with `-Seeds 100` for 1,200 evaluation runs.

## Paper-ready claims
- Agent-assisted policy selection maps the practical boundary of local LLL/BKZ attacks on Toy-LWE profiles.

## Claims to avoid
- Do not state that a failed `toy_hard` attack proves NIST ML-KEM is secure.

