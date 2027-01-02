# SPDX-License-Identifier: Apache-2.0
"""Run with PYTHONPATH=librelane_plugin_dffram python3 verification/tests/local_read_repair.py."""

import tempfile
import unittest
from pathlib import Path

from scripts.local_read_repair import (
    antenna_failures,
    check_timing,
    repair_antennas,
    repair_contacts,
)
from scripts.read_pair_routes import path_between, route_metrics, shorten_pairs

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


DETOUR = """UNITS DISTANCE MICRONS 1000 ;
SPECIALNETS 0 ;
END SPECIALNETS
NETS 3 ;
    - ARRAY.pair_n0 ( a.READ Y ) ( b.GROUP A ) + USE SIGNAL
      + ROUTED li1 ( 101430 102170 ) L1M1_PR_MR
      NEW met1 ( 101430 102170 ) M1M2_PR
      NEW met2 ( 101430 102170 ) ( * 136170 )
      NEW met2 ( 101430 136170 ) ( 106030 * )
      NEW met2 ( 106030 102170 ) ( * 136170 )
      NEW met1 ( 106030 102170 ) M1M2_PR
      NEW li1 ( 106030 102170 ) L1M1_PR_MR ;
    - ARRAY.Do1 ( reg.OUT Q ) ( PIN Do1 ) + USE SIGNAL
      + ROUTED met3 ( 98000 102340 ) ( 110000 * ) ;
    - neighbor ( x.X A ) ( y.Y A ) + USE SIGNAL
      + ROUTED met2 ( 103730 90000 ) ( * 122000 ) ;
END NETS
"""


class RepairTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.report = self.directory / "antenna.rpt"
        self.report.write_text(FLAGGED)
        self.metrics = {"antenna__violating__nets": 1, "antenna__violating__pins": 1}

    def test_electrical_violations_and_missing_results_are_fatal(self):
        metrics = {
            "timing__setup_vio__count__corner:ss": 0,
            "timing__hold_vio__count__corner:ss": 0,
            "design__max_cap_violation__count__corner:ss": 0,
            "design__max_fanout_violation__count__corner:ss": 0,
            "design__max_slew_violation__count__corner:ss": 0,
        }
        check_timing(metrics, ["ss"])
        with self.assertRaisesRegex(ValueError, "No configured timing corners"):
            check_timing(metrics, [])
        with self.assertRaisesRegex(ValueError, "at ff"):
            check_timing(metrics, ["ss", "ff"])
        metrics["design__max_slew_violation__count__corner:ss"] = 2
        with self.assertRaisesRegex(ValueError, "max_slew"):
            check_timing(metrics, ["ss"])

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

    def test_read_contact_checks_neighboring_enclosures(self):
        self.report.write_text(MARKER)
        blocked = DESIGN.replace(
            "+ ROUTED met3 ( 30820 5100 0 ) ( 1380 * 0 )",
            "+ ROUTED li1 ( 18170 35750 ) L1M1_PR_MR",
        )
        result, _ = repair_contacts(blocked, self.report)
        self.assertIn("li1 ( 18725 36090 ) L1M1_PR_MR", result)
        both = blocked.replace(
            "18170 35750 ) L1M1_PR_MR",
            "18170 35750 ) L1M1_PR_MR\n      NEW li1 ( 19090 35750 ) L1M1_PR_MR",
        )
        with self.assertRaisesRegex(ValueError, "Blocked READ"):
            repair_contacts(both, self.report)

    def test_select_contact_on_flipped_row(self):
        self.report.write_text(
            MARKER.split("bbox")[0]
            + "bbox = ( 18.550, 36.174 ) - ( 18.715, 36.176 ) on Layer li1\n"
        )
        result, _ = repair_contacts(DESIGN.replace(".READ Y", ".SEL1 X"), self.report)
        self.assertIn("li1 ( 18640 36090 ) L1M1_PR_MR", result)

    def test_exchange_keeps_endpoints_and_shortens_pair(self):
        result, count = shorten_pairs(DETOUR, self.directory)
        self.assertEqual(count, 1)
        self.assertIn("NEW li1 ( 101430 102170 ) L1M1_PR_MR", result)
        self.assertIn("NEW li1 ( 106030 102170 ) L1M1_PR_MR", result)
        self.assertNotIn("136170", result)
        self.assertNotIn("met5", result)
        self.assertIn("98000 102340", result)
        self.assertIn("110000", result)
        self.assertEqual(
            result.split("    - neighbor")[1], DETOUR.split("    - neighbor")[1]
        )
        self.assertIn(
            "ARRAY.pair_n0,72600,", (self.directory / "detours.csv").read_text()
        )
        self.assertEqual(shorten_pairs(result, self.directory), (result, 0))
        metrics = route_metrics(result)
        self.assertEqual(metrics["route__vias"], result.count("_PR"))
        self.assertLess(
            metrics["route__wirelength"], route_metrics(DETOUR)["route__wirelength"]
        )

    def test_no_legal_detour(self):
        self.assertEqual(
            path_between(
                (230, 170, 2),
                (1610, 170, 2),
                [(2, (160, 100, 300, 240))],
                margin=920,
                bottom=2,
                via_cost=1400,
            ),
            [],
        )
        with self.assertRaisesRegex(ValueError, "No legal alternative"):
            shorten_pairs(DETOUR.replace("reg.OUT Q", "reg.IN D"), self.directory)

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
