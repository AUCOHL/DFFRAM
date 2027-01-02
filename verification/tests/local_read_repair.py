# SPDX-License-Identifier: Apache-2.0
"""Run with PYTHONPATH=librelane_plugin_dffram python3 verification/tests/local_read_repair.py."""

import tempfile
import unittest
from pathlib import Path

from scripts.local_read_repair import (
    antenna_failures,
    repair_antennas,
    repair_contacts,
)

DESIGN = """UNITS DISTANCE MICRONS 1000 ;
TRACKS X 230 DO 100 STEP 460 LAYER met2 ;
TRACKS Y 230 DO 100 STEP 460 LAYER met2 ;
TRACKS X 340 DO 100 STEP 680 LAYER met3 ;
TRACKS Y 340 DO 100 STEP 680 LAYER met3 ;
TRACKS X 460 DO 100 STEP 920 LAYER met4 ;
TRACKS Y 460 DO 100 STEP 920 LAYER met4 ;
COMPONENTS 1 ;
    - sink sky130_fd_sc_hd__buf_1 + PLACED ( 2000 5100 ) N ;
END COMPONENTS
SPECIALNETS 0 ;
END SPECIALNETS
NETS 2 ;
    - tree ( sink A ) + USE SIGNAL
      + ROUTED met3 ( 30820 5100 0 ) ( 1380 * 0 ) ;
    - other ( pair.READ Y ) + USE SIGNAL
      + ROUTED met1 ( 18630 36090 ) ( * 36430 )
      NEW li1 ( 18630 36090 ) L1M1_PR_MR ;
END NETS
"""

FLAGGED = """Net: tree
  Pin: sink/A (sky130_fd_sc_hd__buf_1)
    Layer: met3
      Partial area ratio: 400.00
      Required ratio: 400.00 (Side area) (VIOLATED)
"""

MARKER = """  violation type: NS Metal
    srcs: net:other
    bbox = ( 18.635, 36.055 ) - ( 18.715, 36.185 ) on Layer li1
"""


class RepairTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.report = self.directory / "antenna.rpt"
        self.report.write_text(FLAGGED)
        self.metrics = {"antenna__violating__nets": 1, "antenna__violating__pins": 1}

    def test_require_consistent_native_counts(self):
        self.report.write_text("")
        with self.assertRaises(ValueError):
            antenna_failures(self.report, self.metrics)
        zeros = dict.fromkeys(self.metrics, 0)
        self.assertFalse(antenna_failures(self.report, zeros))
        self.report.write_text("truncated\n")
        with self.assertRaises(ValueError):
            antenna_failures(self.report, zeros)

    def test_flagged_even_when_rounded_to_limit(self):
        failures = antenna_failures(self.report, self.metrics)
        self.assertEqual(set(failures), {"tree"})
        repaired, count = repair_antennas(
            DESIGN, failures, self.directory, "met4", True
        )
        self.assertEqual(count, 1)
        self.assertEqual(repaired.count("M3M4_PR"), 2)
        self.assertIn("+ ROUTED met3 ( 30820 5100 0 )", repaired)
        self.assertIn("( 1380 5100 0 ) ;", repaired)
        self.assertEqual(
            repaired.split("    - other")[1], DESIGN.split("    - other")[1]
        )
        retry, count = repair_antennas(
            repaired, failures, self.directory, "met4", False
        )
        self.assertEqual(count, 1)
        self.assertEqual(retry.count("M3M4_PR"), 4)
        with self.assertRaisesRegex(ValueError, "No legal jumper"):
            repair_antennas(DESIGN, failures, self.directory, "met3", True)

    def test_contact_move_is_relative_and_preserves_met1(self):
        self.report.write_text(MARKER)
        repaired, count = repair_contacts(DESIGN, self.report)
        self.assertEqual(count, 1)
        self.assertIn("li1 ( 18545 36090 ) L1M1_PR_MR", repaired)
        self.assertIn("met1 ( 18545 36090 ) ( 18630 36090 ) ;", repaired)
        self.assertEqual(
            repaired.split("    - other")[0], DESIGN.split("    - other")[0]
        )

    def test_unrelated_or_ambiguous_drc_stops_the_build(self):
        for marker in (
            MARKER.replace("li1", "met2"),
            MARKER * 2,
            MARKER.replace("18.635", "19.635"),
        ):
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                self.report.write_text(marker)
                repair_contacts(DESIGN, self.report)


if __name__ == "__main__":
    unittest.main()
