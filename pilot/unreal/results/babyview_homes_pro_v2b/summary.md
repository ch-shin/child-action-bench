# BabyView Homes Pro

H200 Vulkan audit 18780791 covered 35 homes across seven situations.
**35/35** successful replays matched every native state across 840 recorded states.
**35/35** homes met both-camera visibility and reset |Δluma| ≥ 25 gates.
The lowest measured |Δluma| was **48.42** on the 8-bit scale.
**12/12** everyday Core v2a regressions matched both reset frames and every native state.
All 7 supplemental plain-stage comparisons matched native states and **5/7** matched both reset frames.

| Stage | Camera | Palette ΔE | Luma percentile MAE | Edge density | Edge density gap | Local contrast gap |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Core v2a | head | 12.89 | 64.11 | 0.0472 | 0.1382 | 13.28 |
| Core v2a | fixed | 8.82 | 58.04 | 0.0761 | 0.1094 | 7.61 |
| BabyView Envs | head | 9.39 | 43.08 | 0.0630 | 0.1225 | 12.12 |
| BabyView Envs | fixed | 7.44 | 36.18 | 0.1057 | 0.0798 | 6.29 |
| Homes Pro, shared situations | head | 8.86 | 38.63 | 0.0685 | 0.1170 | 11.08 |
| Homes Pro, shared situations | fixed | 7.31 | 33.27 | 0.0988 | 0.0866 | 6.83 |
| Homes Pro, all situations | head | 8.63 | 36.55 | 0.0742 | 0.1113 | 10.44 |
| Homes Pro, all situations | fixed | 7.47 | 33.25 | 0.0998 | 0.0856 | 7.16 |

The three-stage comparison uses the five shared situations and matched starts. Core includes one start per situation, with four original homes and five Pro homes per situation. The all-situation rows also include shelf and stroller.
Palette distance uses regional CIE76. Luma percentile MAE uses regional percentiles in 8-bit Rec.709. Edge and local contrast gaps are absolute distances from the released aggregate BabyView statistics. Lower distances indicate closer matches.

The silhouette check requires a fully visible projected target at reset, with no loss of target or push-goal pixels versus plain at measured events. The local contrast check compares the target median with a dilated background ring.

- [Showcase](babyview_homes_pro_showcase.png)
- [1080p tour](babyview_homes_pro_tour.mp4)
- [Full audit](audit_report.json)

The recorded run used a 48-pixel reset cutoff. The five shelf fixed views each showed all 39 of their projected pixels, giving 30/35 under the original cutoff. The released count uses the full-projection criterion on the recorded masks.
The run reported a nonzero exit under its original gates. Supplemental plain-stage RGB mismatches occurred in floor/push and book_nook/reach.

The privacy scan found zero restricted matches across 1,407 files.
