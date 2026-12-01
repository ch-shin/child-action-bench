# BabyView-to-ChildPlay distributional realism

Homes Pro reduced BabyView-encoder FDD by **7.0% from BabyView Envs** and **7.1% from Core v2a**. Web-encoder FDD moved from 1.39569 in Core to 1.41988 in Homes Pro. Forcing maximum clutter left **79/100** matched head views pixel-identical and moved BabyView-encoder FDD from 1.07069 to 1.07867.

The reference contains 800 frames (400 frames from 34 subjects in BV, 400 frames from 24 subjects in BVPreschool). Each cohort targeted 400 frames, allocated as evenly as possible across subjects. Sampling drew one frame per equal-count interval of the sorted within-subject frame inventory.

Slurm job 18782260 rendered offscreen Vulkan head views on an NVIDIA H200. We used 20 matched development resets per situation at 384 × 288. Core alternates plain and everyday. Legacy cycles through its four homes per supported situation. Homes Pro cycles through five homes per situation with their assigned lighting presets and default clutter. Homes Pro + Cluttered forces maximum clutter and keeps the paired home and lighting fixed. Some default Pro homes already use maximum clutter.

The main comparison uses 100 resets per generation across the five shared situations. The legacy catalog has no shelf or stroller homes. The per-situation table uses the same pooled, unlabeled real reference for every row. Differences can reflect the prevalence of scene types, objects and activities in the real sample as well as rendering quality. Frames represent reset views. Texture and edge gaps are whole-image measurements and cannot identify hand or skin realism independently.

## Frozen encoder distances

| Generation | BabyView FDD [95% CI] | Web FDD [95% CI] | BabyView MMD² [95% CI] | Web MMD² [95% CI] |
|---|---:|---:|---:|---:|
| Core v2a | 1.15202 [1.16110, 1.18577] | 1.39569 [1.41855, 1.45162] | 0.14533 [0.14388, 0.15344] | 0.20639 [0.20395, 0.21335] |
| BabyView Envs | 1.15102 [1.16112, 1.18897] | 1.41978 [1.44900, 1.47924] | 0.20747 [0.20338, 0.21428] | 0.20808 [0.20604, 0.21407] |
| Homes Pro | 1.07069 [1.08737, 1.12237] | 1.41988 [1.45027, 1.48257] | 0.15250 [0.14917, 0.16016] | 0.20810 [0.20455, 0.21605] |
| Homes Pro + Cluttered | 1.07867 [1.09432, 1.12718] | 1.42222 [1.45268, 1.48472] | 0.15387 [0.15042, 0.16169] | 0.20954 [0.20607, 0.21770] |

Images were center-cropped to 4:3, resampled to 224 × 168, ImageNet-normalized and zero-padded to 224 × 224 for the encoders. FDD uses unit-normalized CLS embeddings and the squared Gaussian Wasserstein distance with empirical covariances. MMD² uses the biased RBF estimator with squared bandwidth fixed at the median squared distance between reference embeddings. Both estimators depend on sample size. Percentile intervals use 200 bootstrap draws of subjects within cohort and paired resets within situation. Resampling can shift FDD upward through covariance rank loss, which explains the separation between points and percentile intervals in panel A. The paired change intervals in the JSON are the relevant intervals for generation contrasts.

- babyview, Core v2a → BabyView Envs. FDD changed -0.00100 (paired 95% interval -0.01065 to +0.01136).
- babyview, BabyView Envs → Homes Pro. FDD changed -0.08033 (paired 95% interval -0.08475 to -0.05229).
- babyview, Homes Pro → Homes Pro + Cluttered. FDD changed +0.00797 (paired 95% interval +0.00072 to +0.01038).
- web-dinov3, Core v2a → BabyView Envs. FDD changed +0.02409 (paired 95% interval +0.01824 to +0.03620).
- web-dinov3, BabyView Envs → Homes Pro. FDD changed +0.00010 (paired 95% interval -0.00711 to +0.01486).
- web-dinov3, Homes Pro → Homes Pro + Cluttered. FDD changed +0.00234 (paired 95% interval -0.00040 to +0.00450).

## Photometric distances

Lower values indicate closer distributions. Lab uses D65 sRGB. Pixel EMD uses fixed histogram bins, including 32 fixed 1D projections for sliced Lab. Scalar EMD uses the empirical distributions of frame statistics. Luminance metrics use gamma-encoded Rec. 709 luma on a 0–1 scale. Warmth uses mean Lab b* as a blue–yellow proxy. Canny uses Gaussian sigma 1 and normalized gradient thresholds 0.025 and 0.065. Sobel density uses threshold 0.04. Spatial clutter is the fraction of 7 × 8 image tiles with at least 2% Canny edge pixels.

| Metric | Core v2a | BabyView Envs | Homes Pro | Homes Pro + Cluttered |
|---|---:|---:|---:|---:|
| L* | 19.67156 | 10.69093 | 10.39140 | 10.38781 |
| a* | 3.88817 | 3.10059 | 3.06154 | 3.06086 |
| b* | 7.49860 | 5.35658 | 5.54757 | 5.54552 |
| chroma | 3.60678 | 5.28538 | 6.18720 | 6.18674 |
| luminance | 0.19214 | 0.10156 | 0.09844 | 0.09842 |
| sliced_lab | 12.55255 | 7.55587 | 7.49571 | 7.49424 |
| dynamic_range | 0.22095 | 0.28024 | 0.30178 | 0.30140 |
| rms_contrast | 0.06257 | 0.07770 | 0.08910 | 0.08905 |
| luminance_entropy | 1.19338 | 1.29445 | 1.01579 | 1.00984 |
| canny_density | 0.05081 | 0.04567 | 0.04474 | 0.04477 |
| sobel_density | 0.12083 | 0.10865 | 0.10427 | 0.10429 |
| spatial_clutter | 0.35145 | 0.28900 | 0.27520 | 0.27538 |
| spectrum_slope | 0.36155 | 0.17028 | 0.29676 | 0.29634 |
| high_frequency_fraction | 0.01827 | 0.01713 | 0.01321 | 0.01313 |
| saturation | 0.07963 | 0.06861 | 0.11457 | 0.11450 |
| warmth | 6.36965 | 4.87875 | 3.28040 | 3.27769 |

**Core v2a → BabyView Envs.** EMD decreased for L*, a*, b*, luminance, sliced_lab, canny_density, sobel_density, spatial_clutter, spectrum_slope, high_frequency_fraction, saturation, warmth. EMD was flat or increased for chroma, dynamic_range, rms_contrast, luminance_entropy.

**BabyView Envs → Homes Pro.** EMD decreased for L*, a*, luminance, sliced_lab, luminance_entropy, canny_density, sobel_density, spatial_clutter, high_frequency_fraction, warmth. EMD was flat or increased for b*, chroma, dynamic_range, rms_contrast, spectrum_slope, saturation.

**Homes Pro → Homes Pro + Cluttered.** EMD decreased for L*, a*, b*, chroma, luminance, sliced_lab, dynamic_range, rms_contrast, luminance_entropy, spectrum_slope, high_frequency_fraction, saturation, warmth. EMD was flat or increased for canny_density, sobel_density, spatial_clutter.

FFT uses mean-subtracted luma, a separable Hann window, window-energy normalization and radial bins of width 1/224 cycles per pixel. Curves average per-frame log₁₀ power. Slope is fitted from 0.03 to 0.25 cycles/pixel. High-frequency energy is the fraction of non-DC windowed power at radii ≥ 45/224 cycles/pixel.

| Population | Mean FFT slope | Mean high-frequency fraction | Mean Canny density |
|---|---:|---:|---:|
| Real BabyView | -2.55782 | 0.05398 | 0.07260 |
| Core v2a | -2.24287 | 0.05935 | 0.02234 |
| BabyView Envs | -2.52932 | 0.03710 | 0.02722 |
| Homes Pro | -2.73133 | 0.05642 | 0.02876 |
| Homes Pro + Cluttered | -2.73076 | 0.05661 | 0.02879 |

## Situation-level gaps

Situation FDD uses 20 simulator resets per row and the same pooled real reference. These scores are descriptive. Compare generations within a situation and rank situations within this table using the same sample size. The final column lists the two largest Homes Pro photometric gaps among the eight heatmap metrics, expressed as EMD divided by the reference interquartile range.

Across all seven situations, 105/140 clutter pairs produced identical native RGB buffers. The figure shows the shared-situation reset with the largest mean absolute native RGB change from the clutter override.

| Situation | Core FDD | Legacy FDD | Pro FDD | Cluttered FDD | Largest Pro gaps (reference IQR) |
|---|---:|---:|---:|---:|---|
| floor | 1.37350 | 1.39658 | 1.38696 | 1.40532 | dynamic_range (2.49), spatial_clutter (1.31) |
| highchair | 1.29715 | 1.22757 | 1.22224 | 1.22194 | dynamic_range (1.05), canny_density (0.65) |
| book_nook | 1.30659 | 1.26520 | 1.22771 | 1.23466 | spectrum_slope (0.99), dynamic_range (0.94) |
| patio | 1.36707 | 1.39074 | 1.39193 | 1.39193 | dynamic_range (2.35), spatial_clutter (1.19) |
| table | 1.26680 | 1.26787 | 1.27897 | 1.27897 | dynamic_range (1.84), canny_density (0.86) |
| shelf | 1.28291 | — | 1.26307 | 1.26464 | dynamic_range (1.83), spatial_clutter (0.88) |
| stroller | 1.38158 | — | 1.27796 | 1.27806 | dynamic_range (1.06), spectrum_slope (0.79) |

Homes Pro has its lowest BabyView-encoder FDD at **highchair** and its highest at **patio**. The ranked gaps identify dimensions to target, while the scalar means and quantiles in the JSON show the direction of the pooled mismatches.
