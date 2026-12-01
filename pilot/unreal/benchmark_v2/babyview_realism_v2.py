"""Capture Homes Pro HD and publish a matched aggregate realism audit."""

import argparse
import os
from pathlib import Path

from . import babyview_realism_audit as audit
from .catalog import PROJECT

OUT = PROJECT / "results/v2b_realism_v2"
GENERATIONS = (*audit.GENERATIONS[:3], "Homes Pro HD")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("capture").add_argument("core", type=Path)
    commands.add_parser("measure")
    args = parser.parse_args()
    runtime = Path(os.environ["AUDIT_RUNTIME"])
    if args.command == "capture":
        audit.capture(args.core, runtime, hd=True)
    else:
        from .babyview_realism_v2_release import publish

        audit.measure(runtime, generations=GENERATIONS, release=publish)


if __name__ == "__main__":
    main()
