# SPDX-License-Identifier: Apache-2.0
# INPUT_ODB and OUTPUT_MAP are required. ANTENNA_REPORT selects only reported pins.
# ANTENNA_MULTIPLE selects measured/allowed ratios strictly above the given value.
# EXPAND_BANK_CONTROLS adds the same mux, enable and clock receiver in every bank.
# With neither option, emit every bank-control signal input.
read_db $::env(INPUT_ODB)
proc unescape {text} { return [string map [list "\\" ""] $text] }
proc repeated_input {name pin} {
    if {[regexp {\mDo[01]MUX\.M\[[0-9]+\]\.MUX\[[0-9]+\]$} $name]} {
        return [expr {$pin in {A0 A1 A2 A3}}]
    }
    if {[string match "*.ENABLE.__cell__" $name]} {return [expr {$pin in {A B}}]}
    if {$pin ne "A"} {return 0}
    return [expr {
        [regexp {(Do_CLKBUF\[[0-9]+\]|FBUFENBUF[01]\[[0-9]+\]\.__cell__)$} $name]
        || [regexp {(^|\.RAM128\.)(WEBUF\[[0-9]+\]|EN1BUF|A1BUF\[[0-9]+\])\.__cell__$} $name]
    }]
}
set selective [info exists ::env(ANTENNA_REPORT)]
set expand [expr {[info exists ::env(EXPAND_BANK_CONTROLS)] && $::env(EXPAND_BANK_CONTROLS)}]
set multiple 1.0
if {[info exists ::env(ANTENNA_MULTIPLE)]} {
    set multiple $::env(ANTENNA_MULTIPLE)
    if {!$selective || ![string is double -strict $multiple] || !($multiple >= 1.0 && $multiple < Inf)} {
        error "ANTENNA_MULTIPLE requires an antenna report and a finite limit of 1.0 or greater"
    }
}
set targets [dict create]
if {$selective} {
    set report [open $::env(ANTENNA_REPORT) r]
    set net {}
    set pin {}
    set measured {}
    while {[gets $report line] >= 0} {
        if {[regexp {^\s*Net:\s+(\S+)} $line -> name]} {
            set net [unescape $name]
            set pin {}
        } elseif {[regexp {^\s*Pin:\s+(\S+)} $line -> name]} {
            set pin [unescape $name]
        } elseif {[regexp {^\s*(?:Partial|Cumulative) area ratio:\s+(\S+)} $line -> measured]} {
            continue
        } elseif {[string match {*(VIOLATED)*} $line]} {
            if {$pin eq {} || $net eq {} || $measured eq {} ||
                ![regexp {^\s*Required ratio:\s+(\S+)} $line -> allowed] || $allowed <= 0.0} {
                error "Incomplete antenna rule for $net $pin"
            }
            if {$measured > $multiple * $allowed} {dict set targets $pin $net}
        }
    }
    close $report
}
set entries [dict create]
set matched 0
set diode_pins 0
foreach inst [[ord::get_db_block] getInsts] {
    set name [unescape [$inst getName]]
    if {[[$inst getMaster] getName] eq "sky130_fd_sc_hd__diode_2"} {
        set pin "$name/DIODE"
        if {[dict exists $targets $pin]} {
            set net [[$inst findITerm DIODE] getNet]
            if {$net eq "NULL" || [dict get $targets $pin] ne [unescape [$net getName]]} {
                error "Antenna report and database disagree on $pin"
            }
            dict unset targets $pin
            incr diode_pins
        }
        continue
    }
    if {[regexp {\mWORD\[[0-9]+\]\.W\.} $name]} {continue}
    foreach term [$inst getITerms] {
        set port [$term getMTerm]
        if {[$port getIoType] ne "INPUT" || [$port getSigType] ni {SIGNAL CLOCK}} {continue}
        set net [$term getNet]
        if {$net eq "NULL"} {continue}
        set pin "$name/[$port getName]"
        set net_name [unescape [$net getName]]
        if {[dict exists $targets $pin]} {
            if {[dict get $targets $pin] ne $net_name} {error "Antenna report and database disagree on $pin"}
            incr matched
        } elseif {($selective || $expand) && !($expand && [repeated_input $name [$port getName]])} {
            continue
        }
        dict set entries $pin $net_name
    }
}
if {$matched != [dict size $targets]} {
    error "The report contains receivers outside the bank controls in this database"
}
set fp [open $::env(OUTPUT_MAP) w]
puts $fp "net,pin"
foreach pin [lsort [dict keys $entries]] {
    set net [dict get $entries $pin]
    if {[regexp {[,\n"]} "$net$pin"]} {error "Unsupported character in receiver $pin or net $net"}
    puts $fp "$net,$pin"
}
close $fp
puts "Wrote [dict size $entries] receiver connections."
if {$diode_pins} {puts "Excluded $diode_pins reported diode terminals from the logic receiver map."}
