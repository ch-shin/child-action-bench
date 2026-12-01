# ChildPlay Studio

## Zero-GPU Explorer Mode

On Della, use the commands below. On a laptop, copy the repository with its
`benchmark_data/v2a/demos` and results artifacts, then use your local path and
Python 3.12 with NumPy and Pillow installed.

```bash
cd /scratch/gpfs/BRENDEN/changho/child-action-bench
/home/cs1095/.conda/envs/dinov3/bin/python -B -m pilot.unreal.benchmark_v2.interactive_demo --replay-only
```

Open [the studio](http://127.0.0.1:8765). For a server running on the Della login
node, run `ssh -N -L 8765:127.0.0.1:8765 "$USER"@della.princeton.edu` from your
laptop, substituting your Princeton username if it differs from the local one.
The Explorer opens on the paired scrubber. The results tab has the five videos,
five report figures, and tables filterable by study, group, encoder and condition.

## Live H200 Unreal Mode

From the repository root on Della, submit the job and wait for its log.

```bash
job=$(sbatch --parsable pilot/unreal/benchmark_v2/launch_interactive_demo.sbatch)
tail -F "slurm-${job}.out"
```

Run the SSH command printed in the log **on your laptop**, then open
[the studio](http://127.0.0.1:8765). The printed command has this form.

```bash
ssh -N -L 8765:<node>:8765 <user>@della.princeton.edu
```

Select a preset or configure a controller, then use **Reset** and **Step** or
**Auto-Play**. Human controls use WASD and Q/E for translation, I/J/K/L for wrist
rotation, and Space for grip. The appearance buttons retain the current tick.
Attention overlays follow the checkpoint camera. The frozen inventory determines
which budget, camera, appearance and cue combinations can be reset. In-scene crops
require a target covered by the training-only exemplar bank. End the server with
`scancel "$job"`.
