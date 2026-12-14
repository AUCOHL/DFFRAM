# SPDX-License-Identifier: Apache-2.0
"""Produce the zero-delay view of the pinned SG13G2 models for Icarus Verilog."""

import argparse
import re
from pathlib import Path


def zero_delay_model(verilog):
    # Icarus leaves the optional delayed signals of $setuphold and $recrem undriven.
    # In zero-delay simulation each such output follows its corresponding input.
    timing_check = re.compile(
        r"""
        \$(?:setuphold|recrem)\s*\(\s*(?:posedge|negedge)\s+(\w+),
        \s*(?:posedge|negedge)\s+(\w+),\s*0,\s*0,\s*notifier\s*,\s*,\s*,
        \s*(delayed_\w+)\s*,\s*(delayed_\w+)\s*\);
        """,
        re.VERBOSE,
    )

    def connect_inputs(match):
        module = match.group()
        connections = {}
        for first, second, delayed_first, delayed_second in timing_check.findall(
            module
        ):
            for port, delayed in ((first, delayed_first), (second, delayed_second)):
                if connections.setdefault(delayed, port) != port:
                    raise ValueError(f"Inconsistent timing-check mapping for {delayed}")
        delayed_ports = set(re.findall(r"\bdelayed_\w+\b", module))
        if delayed_ports != connections.keys():
            raise ValueError(
                "Unrecognized delayed-signal model in " + module.split("(")[0]
            )
        module = re.sub(r"(?ms)^\s*specify\b.*?^\s*endspecify\b", "", module)
        return (
            module.removesuffix("endmodule")
            + "".join(
                f"    assign {delayed} = {port};\n"
                for delayed, port in connections.items()
            )
            + "endmodule"
        )

    return re.sub(r"(?ms)^module\s+\w+\b.*?^endmodule", connect_inputs, verilog)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("foundry_model", type=Path)
    parser.add_argument("functional_model", type=Path)
    args = parser.parse_args()
    args.functional_model.write_text(zero_delay_model(args.foundry_model.read_text()))
