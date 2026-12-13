#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Attribute each resolved read-bus transition to its enabled driver."""

import argparse
import re
from collections import defaultdict
from pathlib import Path


def read_buses(netlist, gf180=False):
    # OpenROAD exports a flat netlist. Both libraries name the output Z.
    if gf180:
        master, enable_pin = "gf180mcu_fd_sc_mcu7t5v0__bufz", "EN"
    else:
        master, enable_pin = "sky130_fd_sc_hd__(?:ebufn|einvn)", "TE_B"
    pattern = rf"\b{master}_\d+\s+(\S+)\s*\(([^;]+)\);"
    buses = defaultdict(list)
    for inst, ports in re.findall(pattern, netlist):
        nets = {
            pin: re.sub(r"[\\\s]", "", net)
            for pin, net in re.findall(r"\.(\w+)\s*\(\s*([^()]+?)\s*\)", ports)
        }
        buses[nets["Z"]].append((inst.lstrip("\\"), nets[enable_pin]))
    if not buses:
        raise ValueError(f"No tristate drivers matching {master} found")
    return {net: drivers for net, drivers in buses.items() if len(drivers) > 1}


def read_header(stream):
    variables = {}
    for line in stream:
        fields = line.split()
        if fields[:1] == ["$var"]:
            width, code, name = int(fields[2]), fields[3], fields[4].lstrip("\\")
            if width == 1:
                variables[name] = (code, 0)
            else:
                left, right = map(int, fields[5].strip("[]").split(":"))
                step = 1 if left >= right else -1
                for position in range(width):
                    variables[f"{name}[{right + step * position}]"] = (code, position)
        elif fields[:1] == ["$enddefinitions"]:
            return variables
    raise ValueError("Missing VCD definitions")


def measure(buses, stream, active_level=0):
    variables = read_header(stream)
    groups = {}
    drivers = {}
    sense = defaultdict(list)
    for bus, members in buses.items():
        lookup = variables[bus]
        if lookup in groups:
            raise ValueError(f"Aliased tristate buses at {bus}")
        for inst, control in members:
            drivers[inst] = 0
            sense[variables[control]].append((lookup, inst))
        groups[lookup] = set()

    bus_by_code = defaultdict(list)
    en_by_code = defaultdict(list)
    for code, bit in groups:
        bus_by_code[code].append(bit)
    for code, bit in sense:
        en_by_code[code].append(bit)
    high_time = defaultdict(int)
    last_event = {}
    bus_level = {}
    changes = {}
    clock, _ = variables["CLK" if "CLK" in variables else "clk"]
    clock_level = None
    cycles = 0

    def record(now):
        nonlocal clock_level, cycles
        if clock in changes:
            if clock_level == 0 and changes[clock] == 1:
                cycles += 1
            clock_level = changes[clock]
        for code, value in changes.items():
            for bit in en_by_code.get(code, ()):
                for group, inst in sense[code, bit]:
                    if value is not None and ((value >> bit) & 1) == active_level:
                        groups[group].add(inst)
                    else:
                        groups[group].discard(inst)
        for code, value in changes.items():
            for bit in bus_by_code.get(code, ()):
                group = (code, bit)
                if value is None:
                    raise ValueError(
                        f"Unknown settled read-bus value at {now}, {group}"
                    )
                level = (value >> bit) & 1
                previous = bus_level.get(group)
                if previous == 1:
                    high_time[group] += now - last_event[group]
                if previous is not None and previous != level:
                    enabled = groups[group]
                    if len(enabled) != 1:
                        raise ValueError(
                            f"{len(enabled)} active drivers at {now}, {group}"
                        )
                    drivers[next(iter(enabled))] += 1
                last_event[group] = now
                bus_level[group] = level
        changes.clear()

    start = stamp = None
    used = bus_by_code.keys() | en_by_code.keys() | {clock}
    for line in stream:
        line = line.strip()
        if line.startswith("#"):
            if stamp is not None:
                record(stamp)
            stamp = int(line[1:])
            if start is None:
                start = stamp
        elif line[:1] in ("0", "1", "x", "z"):
            code = line[1:]
            if code in used:
                changes[code] = int(line[0]) if line[0] in "01" else None
        elif line.startswith("b"):
            value, code = line[1:].split()
            if code in used:
                changes[code] = int(value, 2) if re.fullmatch("[01]+", value) else None
    record(stamp)
    duration = stamp - start
    if duration <= 0 or not cycles or len(bus_level) != len(groups):
        raise ValueError("Incomplete VCD measurement")
    for group, level in bus_level.items():
        high_time[group] += level * (stamp - last_event[group])
    return drivers, {net: high_time[variables[net]] / duration for net in buses}, cycles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist", type=Path)
    parser.add_argument("vcd", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--gf180", action="store_true", help="Use active-high GF180 7T bufz enables"
    )
    args = parser.parse_args()
    buses = read_buses(args.netlist.read_text(), gf180=args.gf180)
    with args.vcd.open() as stream:
        counts, duty, cycles = measure(buses, stream, active_level=int(args.gf180))
    with args.output.open("w") as out:
        for net, members in buses.items():
            for inst, _ in members:
                print(inst, counts[inst] / cycles, duty[net], sep="\t", file=out)
    print(
        f"{sum(counts.values())} transitions on {len(buses)} shared buses",
        f"attributed to {len(counts)} drivers in {cycles} cycles",
    )


if __name__ == "__main__":
    main()
