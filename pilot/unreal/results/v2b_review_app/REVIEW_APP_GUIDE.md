# ChildPlay ecological-validity review

From the repository root on Della, run the app in a Python environment with NumPy.

```bash
cd /scratch/gpfs/BRENDEN/changho/child-action-bench-wt/v2b-review-app
python -m pilot.unreal.benchmark_v2.review_app \
  --review-dir /scratch/gpfs/BRENDEN/changho/.childplay-review-v2/ \
  --babyview-root /scratch/gpfs/BRENDEN/BabyViewImages/BV \
  --port 8766
```

Open [http://127.0.0.1:8766](http://127.0.0.1:8766). For a browser on your workstation, forward port 8766 over SSH to the Della host running the app.

```bash
ssh -N -L 8766:127.0.0.1:8766 YOUR_DELLA_HOST
```

The server binds to loopback. The reviewer selector identifies the CSV to edit and assumes trusted access to the session. Keep the SSH forward local. Omit `--babyview-root` to hide private frames. With the flag enabled, the app serves only individually referenced image files under that root. The candidate cards use the middle frame provided by the review packet. ChildPlay Head and Fixed frames and replay clips are situation references, with their own skill and object labels. Replay availability depends on the locally generated `pilot/unreal/results/benchmark_v2/` gallery.

## Code a packet

Select your assigned **Reviewer 1** or **Reviewer 2** and work independently until both are finished. The situation picker filters each reviewer's own shuffled packet. Start with floor and highchair for the core gate. The app remembers your last reviewer and item in the browser. Ratings live in the CSV and follow the reviewer ID across browser sessions. A custom ID starts an independent packet and writes its own CSV on the first save.

| Key | Action |
| --- | --- |
| `1`–`5` | Select wearer action, support posture, reachable object, camera visibility, or acceptance |
| `Y`, `X`, `U` | Enter yes, no, or unclear and move to the next question |
| `F`, `H`, `S`, `U` | With posture selected, enter floor, highchair, standing, or unclear |
| `N` / `→`, `P` / `←` | Next or previous candidate in the current situation |
| `Space` | Play or pause the ChildPlay replay |

The rubric follows the five fields in the packet generator. Use the BabyView candidate to judge whether the camera wearer is acting, what supports the wearer, whether the object is reachable, whether visibility is sufficient for coding, and whether the candidate supports the proposed situation overall. Agree on a posture vocabulary with the other reviewer before starting. The posture field accepts additional text labels. Use **unclear** where the available evidence is insufficient.

Each answer saves immediately. Text fields save when you leave them. The status line confirms successful saves and offers a retry if a write fails. Progress counts items with all five fields populated. The saved files are `reviewer_1.csv`, `reviewer_2.csv`, and `reviewer_<ID>.csv` in the selected review directory. Keep the source CSVs and BabyView frames in private storage.

## Agreement and export

Open **Agreement & gate** after coding. The gate shows **Pass** for a core situation at 40 paired complete codes and **Pending** while coding is incomplete. The official aggregator defines no numerical kappa or acceptance threshold. The dashboard displays per-field observed agreement and Cohen’s kappa over paired complete codes. The child-balanced acceptance statistic averages each child's share of paired codes where both reviewers answered yes.

**Export Official Summary JSON** downloads `annotation_review.json` in the official CLI format, with aggregate results for all seven situations. It excludes source identifiers and notes. Export before adjudication to preserve independent agreement. The CLI can independently produce the same aggregate from the saved CSVs.

```bash
review_dir=/scratch/gpfs/BRENDEN/changho/.childplay-review-v2
python -m pilot.unreal.benchmark_v2.review_results \
  "$review_dir/reviewer_1.csv" "$review_dir/reviewer_2.csv" \
  /tmp/annotation_review.json
```

## Run a demo

```bash
python -m pilot.unreal.benchmark_v2.review_app \
  --demo-dir "$(mktemp -d /tmp/childplay-review-demo.XXXXXX)" --port 8766
```

Demo mode creates synthetic candidate rows for both reviewers and labels the export as demo data. The smoke test used independently shuffled forms generated from temporary synthetic Parquet and images, verified the CLI export byte for byte, and exercised the app in headless Chromium. See [smoke_receipt.json](smoke_receipt.json) for the checks.
