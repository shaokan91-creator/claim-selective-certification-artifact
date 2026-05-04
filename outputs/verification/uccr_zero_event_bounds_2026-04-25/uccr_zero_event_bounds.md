# UCCR Zero-Event Wilson Bounds

This audit treats every expressed critical claim emitted by the full heuristic system as a Bernoulli trial.
The event is an unsupported expressed critical claim under the current weak-label certificate metric.
A zero point estimate is therefore reported together with the upper end of the two-sided 95% Wilson interval.

| split | n samples | events | expressed critical | UCCR | Wilson 95% upper |
|---|---:|---:|---:|---:|---:|
| Dev | 314 | 0 | 302 | 0.0000 | 0.0126 |
| Test regression | 319 | 0 | 306 | 0.0000 | 0.0124 |

Interpretation: UCCR=0 means no unsupported expressed critical claim was observed in this weak-label audit path.
It should not be phrased as proof that the true unsupported-claim rate is exactly zero.
