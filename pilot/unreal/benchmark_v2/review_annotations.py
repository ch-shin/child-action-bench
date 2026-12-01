"""Build two private, independently shuffled 40-clip-per-situation review packets."""

import argparse, csv, hashlib, os, random, re, json
from collections import defaultdict
from pathlib import Path
import pyarrow.compute as pc
import pyarrow.parquet as pq
from .catalog import PROJECT

WHO = r"\b(?:infant|baby|toddler|camera[- ]wearer|wearer|the child)\s+(?:(?:is seen|is shown|appears to be|seems to be|can be seen|is|was|remains)\s+)?(?:standing|stands)\b"
FLAGS = {
    "floor": (
        r"\b(?:floor|carpet|rug|play ?mat|foam mat)\b",
        r"\b(?:toy|toys|block|blocks|rattle|doll)\b",
    ),
    "highchair": (
        r"\b(?:high[ -]?chair|feeding chair|booster seat)\b",
        r"\b(?:cup|bowl|plate|spoon|fork|bottle|utensil)\b",
    ),
    "table": (WHO, r"\b(?:table|tabletop|desk|counter|countertop)\b"),
    "shelf": (
        WHO,
        r"\b(?:shelf|shelves|bookshelf|cabinet|cupboard|toy bin|storage bin|toy box|basket)\b",
    ),
    "book_nook": (
        r"\b(?:sofa|couch|bed|armchair)\b",
        r"\b(?:book|books|picture book|reading)\b",
    ),
    "patio": (
        r"\b(?:outdoors?|outside|garden|backyard|front yard|playground|patio|sandbox|sandpit|park)\b",
        r"\b(?:toy|toys|block|blocks|rattle|doll)\b",
    ),
    "stroller": (
        r"\b(?:stroller|pushchair|pram)\b",
        r"\b(?:toy|toys|block|blocks|rattle|doll)\b",
    ),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--aggregate-only",
        action="store_true",
        help="write aggregate situation counts to output without producing private review forms",
    )
    args = parser.parse_args()
    out = args.output.resolve()
    if not args.aggregate_only and out.is_relative_to(PROJECT.parents[1]):
        parser.error("Choose a private directory outside the benchmark")
    if not args.aggregate_only:
        os.umask(0o077)
        out.mkdir(mode=0o700, parents=True, exist_ok=False)
    totals = defaultdict(int)
    hits = {k: defaultdict(int) for k in FLAGS}
    base = Path("/scratch/gpfs/BRENDEN")
    groups = {k: defaultdict(dict) for k in FLAGS}
    rx = {k: tuple(re.compile(s, re.I) for s in v) for k, v in FLAGS.items()}
    for path in sorted(
        (base / "BabyViewAnnotations/HydrogenTouchSocial").glob("prod_*.parquet")
    ):
        for batch in pq.ParquetFile(path).iter_batches(
            batch_size=16000,
            columns=[
                "status",
                "touch",
                "checkbox_q2",
                "checkbox_q4",
                "child_id",
                "video_stem",
                "t_start",
                "scene_description",
            ],
        ):

            def column(k):
                return batch.column(batch.schema.get_field_index(k))

            def joined(k):
                return pc.binary_join(column(k), "|")

            mask = pc.and_(
                pc.and_(column("touch"), pc.equal(column("status"), "ok")),
                pc.and_(
                    pc.match_substring_regex(
                        joined("checkbox_q2"), "Holding/manipulating|Grasping|Grabbing"
                    ),
                    pc.match_substring(joined("checkbox_q4"), "hand (default)"),
                ),
            )
            for row in batch.filter(mask).to_pylist():
                desc = row["scene_description"] or ""
                child, vid, t = row["child_id"], row["video_stem"], row["t_start"]
                totals[child] += 1
                rank = hashlib.sha256(f"v2/{vid}/{t}".encode()).hexdigest()
                for k, (a, b) in rx.items():
                    if a.search(desc) and b.search(desc):
                        hits[k][child] += 1
                        if args.aggregate_only:
                            continue
                        pool = groups[k][child]
                        if vid not in pool or rank < pool[vid][0]:
                            pool[vid] = (rank, vid, t)
    if args.aggregate_only:
        if not totals:
            raise RuntimeError("No active-hand annotations found")
        summaries = {
            k: dict(
                matches=sum(counts.values()),
                children=len(counts),
                child_balanced_fraction=sum(
                    counts.get(c, 0) / n for c, n in totals.items()
                )
                / len(totals),
            )
            for k, counts in hits.items()
        }
        out.write_text(
            json.dumps(
                dict(
                    active_hand_clips=sum(totals.values()),
                    children=len(totals),
                    situations=summaries,
                ),
                indent=2,
            )
            + "\n"
        )
        return
    rows = []
    for k, children in groups.items():
        lists = []
        for child, vids in sorted(children.items()):
            candidates = []
            for _, vid, t in sorted(vids.values()):
                frame = (
                    base
                    / "BabyViewImages/BV"
                    / child
                    / f"{vid}_t{round((t + 1) * 1000):012d}ms.jpg"
                )
                if frame.is_file():
                    candidates.append((vid, t, str(frame)))
                if len(candidates) >= 4:
                    break
            if candidates:
                lists.append(candidates)
        random.Random(k).shuffle(lists)
        chosen = [items[i] for i in range(4) for items in lists if i < len(items)][:40]
        if len(chosen) < 40:
            raise ValueError(f"{k}: only {len(chosen)} videos")
        rows.extend([(k, *item) for item in chosen])
    for reviewer in (1, 2):
        order = rows.copy()
        random.Random(934 + reviewer).shuffle(order)
        with (out / f"reviewer_{reviewer}.csv").open("x") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "candidate_situation",
                    "video",
                    "start_seconds",
                    "middle_frame",
                    "wearer_acting",
                    "support_posture",
                    "reachable_object",
                    "camera_visibility",
                    "accept",
                    "notes",
                ]
            )
            for row in order:
                w.writerow(row + ("",) * 6)
    print(f"{len(rows)} candidates per reviewer in {out}")


if __name__ == "__main__":
    main()
