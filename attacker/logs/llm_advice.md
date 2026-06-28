## Executive cryptanalysis readout
Analyzed 1050 recent runs with overall success rate 92.19%. Level 3 is running in fallback mode because the local Ollama endpoint/model did not return a response.

## Per-profile scaling analysis
- `toy_hard` / `bandit`: success=100.00%, median=29.906874s, p95=32.287987s, backend=lll.
- `toy_hard` / `grid`: success=100.00%, median=27.570261s, p95=113.973013s, backend=lll_fallback.
- `toy_hard` / `rule_based`: success=100.00%, median=113.255432s, p95=119.053528s, backend=lll_fallback.
- `toy_harder_binary` / `bandit`: success=100.00%, median=24.725066s, p95=26.516475s, backend=lll.
- `toy_harder_binary` / `grid`: success=100.00%, median=20.438073s, p95=87.524204s, backend=lll.
- `toy_harder_binary` / `rule_based`: success=100.00%, median=85.77333s, p95=89.542716s, backend=lll_fallback.
- `toy_harder_ternary` / `bandit`: success=100.00%, median=25.571205s, p95=29.24611s, backend=lll.
- `toy_harder_ternary` / `grid`: success=100.00%, median=21.464766s, p95=88.604314s, backend=lll_fallback.
- `toy_harder_ternary` / `rule_based`: success=100.00%, median=85.664251s, p95=93.442291s, backend=lll_fallback.
- `toy_harder_uniform` / `bandit`: success=82.00%, median=14.157381s, p95=16.402947s, backend=lll.
- `toy_harder_uniform` / `grid`: success=82.00%, median=3.230965s, p95=13.651771s, backend=lll.
- `toy_harder_uniform` / `rule_based`: success=96.00%, median=3.451293s, p95=3.942135s, backend=lll_fallback.
- `toy_medium` / `bandit`: success=100.00%, median=7.680501s, p95=8.43519s, backend=lll.
- `toy_medium` / `grid`: success=100.00%, median=4.891197s, p95=25.175914s, backend=lll_fallback.
- `toy_medium` / `rule_based`: success=100.00%, median=6.301713s, p95=6.990814s, backend=lll_fallback.
- `toy_weak` / `bandit`: success=100.00%, median=0.98863s, p95=1.184313s, backend=lll.
- `toy_weak` / `grid`: success=100.00%, median=0.79523s, p95=2.786976s, backend=lll.
- `toy_weak` / `rule_based`: success=100.00%, median=1.159706s, p95=1.351225s, backend=lll_fallback.
- `uniform_probe` / `bandit`: success=14.00%, median=5.019637s, p95=5.968311s, backend=lll.
- `uniform_probe` / `grid`: success=64.00%, median=0.961929s, p95=4.504221s, backend=lll_fallback.
- `uniform_probe` / `rule_based`: success=98.00%, median=1.216748s, p95=1.449011s, backend=lll_fallback.

## Policy and action-space diagnosis
- Compare trained `bandit` against `grid` and `rule_based` on identical evaluation seeds.
- Inspect whether BKZ arms improve `toy_medium` or only add runtime cost under the current fallback implementation.

## Lattice-reduction interpretation
- The hardest observed profiles do not reduce success rate, but they increase runtime; frame the scaling evidence as cost growth, not attack failure.
- Uniform secrets should be treated as a contrast case because they remove the small-secret shortcut used by weak Toy-LWE profiles.

## Next experiment matrix
- The 1050-record evidence matrix is complete; move to plots/tables and paper analysis.
- Analyze phase-transition profiles before adding larger parameters; prioritize success-rate drop and p95 runtime.
- Optional only: repeat selected profiles with more seeds if confidence intervals are too wide.

## Paper-ready claims
- Agent-assisted policy selection maps the practical boundary of local LLL/BKZ attacks on Toy-LWE profiles.

## Claims to avoid
- Do not state that a failed `toy_hard` attack proves NIST ML-KEM is secure.

