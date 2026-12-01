"""Test stock Chaos ordering settings on the remaining book replay."""

from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
import sys

import verify as verification

audit = verification.audit
OUT = verification.OUT
CANDIDATES = {
    "deterministic": {"p.Chaos.Solver.Deterministic": 1},
    "static_tree": {"p.Chaos.AccelerationStructureUseDynamicTree": 0},
    "deterministic_static_tree": {
        "p.Chaos.Solver.Deterministic": 1,
        "p.Chaos.AccelerationStructureUseDynamicTree": 0,
    },
    "combined_tree": {"p.Chaos.AccelerationStructureSplitStaticDynamic": 0},
    "deterministic_combined_tree": {
        "p.Chaos.Solver.Deterministic": 1,
        "p.Chaos.AccelerationStructureSplitStaticDynamic": 0,
    },
}


def probe(name):
    settings = CANDIDATES[name]
    assignments = ",".join(
        f"[ConsoleVariables]:{variable}={value}" for variable, value in settings.items()
    )
    os.environ["CHILD_BENCH_FLAGS"] = f"'-ini:Engine:{assignments}'"
    os.environ["UE_SKIP_UBT_SDK_SETUP"] = "1"
    cases = {}
    with audit.world(f"stock.{name}.book") as (sim, rec):
        start, actions, _ = audit.episode(
            sim, rec, "original", "table/lift", 64500, "dev", "book_2"
        )
        for index in range(3):
            replay, _, _ = audit.episode(
                sim,
                rec,
                f"immediate_{index}",
                "table/lift",
                64500,
                "dev",
                "book_2",
                actions=actions,
            )
            cases[f"immediate_{index}"] = audit.compare(start, replay)
        log = sim.log.read_text(errors="replace")
        for var, value in settings.items():
            assert f"Set CVar [[{var}:{value}]]" in log, (var, value, sim.log)
        verification.check_cvar(sim.log, 0)
    records = {}
    archive = audit.read_json(audit.ARCHIVE)
    cold, _, _ = audit.matrix_run(records, f"stock.{name}.floor", archive)
    result = {
        "settings": settings,
        "book": cases,
        "floor": audit.compare(archive["states"], cold),
    }
    audit.write_json(OUT / f"stock.{name}.json", result)
    print(
        name,
        [r["same_trajectory"] for r in cases.values()],
        result["floor"]["same_trajectory"],
        result["floor"]["exactly_equal_in_audited_fields"],
        result["floor"]["run_outcome"],
        flush=True,
    )


def run(name):
    return subprocess.run([sys.executable, "-u", __file__, name], check=True)


if __name__ == "__main__":
    if len(sys.argv) == 2:
        probe(sys.argv[1])
    else:
        with ThreadPoolExecutor() as worker:
            list(worker.map(run, CANDIDATES))
