# Stationary Core v2a visual factorial

**33,600 verified rollouts** included 28,800 primary visual rollouts. All conditions shared 50 qualified novel starts per scenario and policy seeds 0–2. Each policy used the same 50 paired demos for its scenario and 1,600 updates. SHA-256 verification covered every rollout, checkpoint, and file in the 800-episode demo manifest.

## Success by visual cell

| Room / finish / camera | BabyView | Web DINOv2 | Random | RGB |
| :--- | ---: | ---: | ---: | ---: |
| plain / neutral / head | 35.0% | 30.7% | 20.8% | — |
| plain / neutral / fixed | 49.7% | 51.6% | 28.0% | — |
| plain / familiar / head | 36.8% | 31.8% | 22.9% | — |
| plain / familiar / fixed | 50.5% | 52.4% | 30.3% | — |
| playroom / neutral / head | 33.2% | 32.8% | 26.1% | — |
| playroom / neutral / fixed | 50.2% | 47.8% | 41.0% | — |
| playroom / familiar / head | 31.3% | 32.9% | 24.4% | 30.8% |
| playroom / familiar / fixed | 48.6% | 50.5% | 44.7% | 31.6% |

## Macro, skill, and situation success

BabyView, Web DINOv2, and Random average all eight cells. RGB averages both playroom/familiar cameras. State and Blind each use one CPU baseline per scenario.

| Group | State | BabyView | Web DINOv2 | Random | RGB | Blind |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Macro | 84.7% | 41.9% | 41.3% | 29.8% | 31.2% | 4.0% |
| Reach | 95.0% | 47.0% | 51.2% | 40.6% | 63.0% | 14.7% |
| Lift | 87.7% | 46.2% | 48.4% | 32.8% | 42.8% | 0.3% |
| Push | 82.7% | 52.8% | 42.1% | 31.9% | 9.3% | 0.7% |
| Open | 73.3% | 21.6% | 23.5% | 13.9% | 9.5% | 0.3% |
| Floor | 85.2% | 44.8% | 44.1% | 27.2% | 30.3% | 2.2% |
| Highchair | 84.2% | 39.0% | 38.5% | 32.4% | 32.0% | 5.8% |

## Signed encoder interactions

Entries are percentage-point changes in the encoder advantage with 95% paired bootstrap intervals. Each contrast averages all eight scenarios and the other two factors. The 5,000 crossed bootstrap draws share policy and reset indices across paired conditions.

| Factor | BabyView − Web DINOv2 | BabyView − Random | Web DINOv2 − Random |
| :--- | ---: | ---: | ---: |
| Camera (head − fixed) | +2.9 [-2.6, +8.4] | -3.2 [-6.7, +0.4] | -6.1 [-10.9, -1.1] |
| Finish (familiar − neutral) | -1.4 [-4.6, +1.5] | -1.8 [-4.7, +1.1] | -0.4 [-3.6, +2.7] |
| Room (playroom − plain) | -1.5 [-4.9, +1.7] | -10.7 [-13.9, -7.7] | -9.1 [-13.1, -5.1] |

## Compute and provenance

New visual jobs used Della H200s on `ailab`, account `ailab-c-brenden`, and Unreal 5.8.3 Vulkan. The playroom/familiar/head visual runs came from Task 6d. State and Blind came from the verified Della CPU sanity runs. **Lambda spend was $0.**

Slurm jobs included fit `18728531`, rollouts `18738925`, videos `18728489`, analysis `18738926`, cache `18728337`, render_device_loss_retry `18731892`. SHA-256 receipts and historical job IDs are in `rollout_manifest.json`.

Initial frame hashes varied in 3 same-cell comparisons with the first recorded frame for that reset. All verified reset pairs were retained.
