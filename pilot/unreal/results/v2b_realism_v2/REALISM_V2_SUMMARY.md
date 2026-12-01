# Homes Pro HD realism audit

Slurm job 18783881 used NVIDIA H200 Vulkan. The pooled comparison uses 100 matched head resets per generation across five shared situations. Shelf and stroller results use 20 resets per supported generation and the same pooled real reference. The gallery includes all seven situations.

Exact native state replay held for **35/35 scenes**. **35/35 scenes** passed complete reset target projection in both views, no new target or goal occlusion loss at sampled events, and the reset contrast guard of 30. The minimum measured absolute luma delta was 35.81.

Full occlusion was shared by the plain and HD replays at 10 sampled scene/view events. See the event-level target masks in the JSON.

| Generation | BabyView FDD | Web FDD | L* EMD | Chroma EMD | Mean dynamic range | Mean Canny edge pixels | FFT slope |
|---|---:|---:|---:|---:|---:|---:|---:|
| Core v2a | 1.14617 | 1.42000 | 9.72017 | 4.10975 | 0.29537 | 2.115% | -2.65464 |
| BabyView Envs | 1.14364 | 1.42730 | 12.11153 | 3.76094 | 0.24103 | 2.633% | -2.78059 |
| Homes Pro | 1.07116 | 1.41225 | 10.49708 | 6.25566 | 0.29474 | 2.783% | -2.72731 |
| Homes Pro HD | 1.11598 | 1.45601 | 16.47542 | 3.24810 | 0.57420 | 7.376% | -2.46741 |
| Real BabyView | — | — | — | — | 0.60066 | 7.260% | -2.55782 |

| Situation | Dynamic-range EMD / real IQR (Pro → HD) | Canny EMD / real IQR (Pro → HD) | Chroma EMD (Pro → HD) |
|---|---:|---:|---:|
| floor | 2.475 → 0.895 | 1.010 → 0.416 | 8.465 → 4.233 |
| highchair | 1.054 → 0.642 | 0.648 → 0.516 | 3.900 → 3.124 |
| book nook | 0.939 → 0.662 | 0.625 → 0.525 | 4.465 → 3.162 |
| patio | 2.544 → 0.650 | 1.050 → 0.447 | 8.321 → 3.254 |
| table | 1.833 → 0.620 | 0.857 → 0.458 | 7.075 → 3.449 |
| shelf | 1.836 → 0.621 | 0.848 → 0.456 | 6.864 → 3.447 |
| stroller | 1.060 → 0.625 | 0.547 → 0.494 | 3.765 → 3.112 |

- BabyView DINOv3 FDD changed +0.04482 from Pro to HD (paired 95% interval +0.02081 to +0.04914).
- Web DINOv3 FDD changed +0.04376 from Pro to HD (paired 95% interval +0.02241 to +0.05211).

The baselines above were rerendered in the same allocation and paired by reset seed with HD. Historical figures from the first realism audit used a different build.

Encoder preprocessing, estimators, reference sampling, and paired bootstrap match the original audit. The JSON includes both encoder intervals, the full radial FFT curves, and per-scene replay and visibility results.

- [Matched head and fixed views](realism_v2_before_after.png)
- [Distributional diagnostics](realism_v2_metrics.png)
- [Machine-readable audit](realism_v2_report.json)
