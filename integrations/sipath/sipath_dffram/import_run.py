# SPDX-License-Identifier: Apache-2.0
"""Create a siPath design for one routed single-port SKY130 HD DFFRAM run."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml


def child_design(run):
    run = run.resolve()
    config = json.loads((run / "resolved.json").read_text())
    top, pdk = config["DESIGN_NAME"], config["PDK"]
    if (
        config["BUILDING_BLOCKS"] != "ram"
        or not re.fullmatch(r"RAM[1-9]\d*", top)
        or pdk not in ("sky130A", "sky130B")
        or config["STD_CELL_LIBRARY"] != "sky130_fd_sc_hd"
    ):
        raise ValueError("the adapter expects a single-port SKY130 HD RAM run")

    final = run / "final"
    metrics = json.loads((final / "metrics.json").read_text())
    if not any(run.glob("*-openroad-detailedrouting/state_out.json")) or (
        "route__drc_errors" not in metrics
    ):
        raise ValueError("the selected snapshot has no detailed-routing result")
    views = {
        "layout": final / "odb" / f"{top}.odb",
        "netlist": final / "nl" / f"{top}.nl.v",
        "sdc": final / "sdc" / f"{top}.sdc",
    }
    for path in views.values():
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"missing or empty DFFRAM view {path}")
    return {
        "name": top,
        "top": top,
        "mode": "macro",
        "pdk": pdk,
        "plugins": ["sipath_dffram"],
        **{key: str(path) for key, path in views.items()},
        "die": [float(x) for x in metrics["design__die__bbox"].split()],
        "max_route_layer": config["RT_MAX_LAYER"],
        "supply_names": {"VDD": config["VDD_PIN"], "VSS": config["GND_PIN"]},
        "flow": [{"step": s} for s in ("dffram_density", "extract", "signoff")],
    }


def build_child(args):
    if not re.fullmatch(r"[1-9]\d*x[1-9]\d*", args.size):
        raise ValueError("expected a size in words x bits, such as 32x32")
    root = args.dffram_root.resolve()
    pdk_root = args.pdk_root.resolve()
    inputs = ("models", "platforms", "librelane_plugin_dffram")
    if not (root / "dffram.py").is_file() or not all(
        (root / name).is_dir() for name in inputs
    ):
        raise ValueError(f"missing DFFRAM compiler sources under {root}")
    if not (pdk_root / args.pdk).is_dir():
        raise ValueError(f"missing {args.pdk} under {pdk_root}")

    # Each compiler job owns its build and products directories. Different
    # widths with the same word count share a master name in the compiler.
    work = args.workdir.resolve()
    work.mkdir(parents=True, exist_ok=False)
    for name in inputs:
        (work / name).symlink_to(root / name, target_is_directory=True)
    scl = "sky130_fd_sc_hd"
    command = [
        args.compiler_python,
        str(root / "dffram.py"),
        "--manual-pdk",
        "--pdk-root",
        str(pdk_root),
        "-p",
        args.pdk,
        "-s",
        scl,
        "--run-tag",
        "child",
        f"--{args.storage}",
    ]
    if args.pack_control_columns:
        command.append("--pack-control-columns")
    if args.compact_read_drivers:
        command.append("--compact-read-drivers")
    subprocess.run([*command, args.size], cwd=work, stdout=sys.stderr, check=True)
    words = args.size.split("x")[0]
    return (
        work
        / "build"
        / f"{args.pdk}-{scl}-{args.storage}"
        / f"RAM{words}"
        / "runs"
        / "child"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    existing = actions.add_parser("import", help="use a routed DFFRAM run")
    existing.add_argument(
        "run", type=Path, help="DFFRAM's build/.../runs/<tag> directory"
    )
    build = actions.add_parser(
        "build", help="compile a RAM and emit its siPath child design"
    )
    build.add_argument("size", help="words x bits, such as 32x32")
    build.add_argument("workdir", type=Path, help="new directory for this compiler job")
    build.add_argument(
        "--dffram-root", type=Path, required=True, help="DFFRAM checkout"
    )
    build.add_argument(
        "--compiler-python",
        default=sys.executable,
        help="Python in the LibreLane environment",
    )
    build.add_argument(
        "--pdk-root",
        type=Path,
        default=os.environ.get("PDK_ROOT"),
        required=not os.environ.get("PDK_ROOT"),
    )
    build.add_argument("--pdk", choices=("sky130A", "sky130B"), default="sky130A")
    build.add_argument("--storage", choices=("latch", "dff"), default="latch")
    build.add_argument("--pack-control-columns", action="store_true")
    build.add_argument("--compact-read-drivers", action="store_true")
    args = parser.parse_args()
    try:
        run = build_child(args) if args.action == "build" else args.run
        design = child_design(run)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as e:
        parser.exit(1, f"{e}\n")
    yaml.safe_dump(design, sys.stdout, sort_keys=False)


if __name__ == "__main__":
    main()
