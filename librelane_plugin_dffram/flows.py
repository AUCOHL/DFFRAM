# -*- coding: utf8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright ©2020-2025, The American University in Cairo
# Copyright ©2023 Efabless Corporation
from librelane.config import Variable
from librelane.flows import SequentialFlow, Flow
from librelane.steps import Yosys, OpenROAD, Magic, KLayout, Netgen, Odb, Checker, Misc

from . import steps as DFFRAM


@Flow.factory.register()
class DFFRAMFlow(SequentialFlow):
    config_vars = [
        Variable(
            "DFFRAM_REPAIR_LOCAL_READ",
            bool,
            "Close SKY130 HD local read routes before extraction.",
            default=False,
        ),
        Variable(
            "DFFRAM_ANTENNA_FEEDBACK",
            bool,
            "Audit detailed routing and identify inputs for receiver-diode placement.",
            default=False,
        ),
    ]
    gating_config_vars = {
        DFFRAM.RepairLocalRead.id: ["DFFRAM_REPAIR_LOCAL_READ"],
        DFFRAM.AntennaFeedback.id: ["DFFRAM_ANTENNA_FEEDBACK"],
    }
    Steps = [
        Yosys.Synthesis,
        Misc.LoadBaseSDC,
        OpenROAD.STAPrePNR,
        DFFRAM.Floorplan,
        DFFRAM.PlaceRAM,
        DFFRAM.Floorplan,
        DFFRAM.PlaceRAM,
        OpenROAD.IOPlacement,
        Odb.CustomIOPlacement,
        OpenROAD.GeneratePDN,
        OpenROAD.STAMidPNR,
        OpenROAD.GlobalRouting,
        OpenROAD.STAMidPNR,
        OpenROAD.DetailedRouting,
        Checker.TrDRC,
        DFFRAM.RepairLocalRead,
        DFFRAM.AntennaFeedback,
        Odb.ReportDisconnectedPins,
        Checker.DisconnectedPins,
        Odb.ReportWireLength,
        Checker.WireLength,
        OpenROAD.RCX,
        DFFRAM.STAPostPNR,
        OpenROAD.IRDropReport,
        Magic.StreamOut,
        Magic.WriteLEF,
        KLayout.StreamOut,
        KLayout.XOR,
        Checker.XOR,
        Magic.DRC,
        Checker.MagicDRC,
        Magic.SpiceExtraction,
        Checker.IllegalOverlap,
        Netgen.LVS,
        Checker.LVS,
    ]
