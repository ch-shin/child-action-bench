# ChildPlay Stationary Core v2b

Status **frozen**. Qualified **28/28** scenarios (8/8 inherited and 20/20 added).

NullRHI recorded 11,188/11,200 expert successes and 560/560 matching action replays.
The negative controls recorded 0/876 false positives.
The H200 audit checked 592 start configurations in both views and found 0 configurations with a failed view.
The smallest measurements were 57 visible target pixels, 2596 visible place receiver pixels, and a 0.059 target–surface luma gap.

The added scenarios use a steeper fixed view and darker surfaces where the audit found low contrast. The expert uses collision-hull contact points for specific scanned rattles and the held-out animal with failed bounding-box approaches.

| Scenario | Train | Dev | Instance test | Category test | Vulkan start failures |
|---|---:|---:|---:|---:|---:|
| floor/reach | 100/100 | 100/100 | 100/100 | 100/100 | Inherited |
| floor/lift | 100/100 | 100/100 | 100/100 | 100/100 | Inherited |
| floor/push | 100/100 | 100/100 | 100/100 | 100/100 | Inherited |
| floor/place | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| floor/open | 100/100 | 100/100 | 100/100 | 100/100 | Inherited |
| highchair/reach | 100/100 | 100/100 | 99/100 | 100/100 | Inherited |
| highchair/lift | 100/100 | 100/100 | 100/100 | 100/100 | Inherited |
| highchair/push | 99/100 | 100/100 | 100/100 | 100/100 | Inherited |
| highchair/place | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| highchair/open | 100/100 | 100/100 | 100/100 | 100/100 | Inherited |
| table/reach | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| table/lift | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| table/push | 100/100 | 100/100 | 100/100 | 96/100 | 0 |
| table/place | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| table/open | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| shelf/reach | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| shelf/lift | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| shelf/place | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| shelf/open | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| book_nook/reach | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| book_nook/lift | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| book_nook/place | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| patio/reach | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| patio/lift | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| patio/push | 100/100 | 100/100 | 97/100 | 97/100 | 0 |
| patio/place | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| stroller/reach | 100/100 | 100/100 | 100/100 | 100/100 | 0 |
| stroller/lift | 100/100 | 100/100 | 100/100 | 100/100 | 0 |

Each split requires 95/100 expert successes and all five matching replays. The eight inherited scenarios use the frozen v2a eligible asset pairs.
Visibility uses 224 × 168 depth masks and Rec. 709 luma from 384 × 288 RGB. The surface sample is limited to depth-verified support pixels near the visible target.

[Paired views](stationary_28_overview.png) · [Visibility report](visibility_report.json) · [Negative controls](negative_controls.json)
