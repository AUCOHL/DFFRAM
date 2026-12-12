#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Write a slash-delimited copy of an older DFFRAM OpenSTA SDF to stdout."""

import argparse
import re
import sys
from pathlib import Path


def convert(source, target):
    # The native writer stores flat cell names in INSTANCE and puts full pin
    # paths before the first delay tuple in INTERCONNECT.
    paths = re.compile(rb"^(\s*\((?:INSTANCE|INTERCONNECT) )([^()\r\n]+)")
    characters = re.compile(rb"\\.|\.")
    divider = None
    native = False
    for line in source:
        header = line.strip()
        if header == b'(PROGRAM "STA")':
            native = True
        if header.startswith(b"(DIVIDER "):
            if not native or header not in (b"(DIVIDER .)", b"(DIVIDER /)"):
                raise ValueError(
                    "Expected DFFRAM OpenSTA SDF with a dot or slash divider"
                )
            divider = header
            line = line.replace(b"(DIVIDER .)", b"(DIVIDER /)")
        if header == b"(CELL" and divider is None:
            raise ValueError("Missing OpenSTA SDF divider before first cell")
        if divider == b"(DIVIDER .)" and (match := paths.match(line)):
            names = characters.sub(
                lambda token: b"/" if token[0] == b"." else token[0], match[2]
            )
            line = line[: match.start(2)] + names + line[match.end(2) :]
        target.write(line)
    if divider is None:
        raise ValueError("Missing OpenSTA SDF header")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdf", type=Path)
    args = parser.parse_args()
    with args.sdf.open("rb") as source:
        convert(source, sys.stdout.buffer)
