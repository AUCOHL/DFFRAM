# SPDX-License-Identifier: Apache-2.0
namespace eval dffram {}

proc dffram::unescape {text} {return [string map [list "\\" ""] $text]}

proc dffram::repeated_input {name pin} {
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

proc dffram::antenna_targets {path multiple} {
    if {![string is double -strict $multiple] || !($multiple >= 1.0 && $multiple < Inf)} {
        error "The antenna multiple must be finite and at least 1"
    }
    set flagged {}
    set targets {}
    set peak 0
    set report [open $path r]
    set net {}
    set pin {}
    set measured {}
    set rules 0
    try {
        while {[gets $report line] >= 0} {
            if {[regexp {^\s*Net:\s+(\S+)} $line -> name]} {
                set net [unescape $name]
                set pin {}
                set measured {}
            } elseif {[regexp {^\s*Pin:\s+(\S+)} $line -> name]} {
                set pin [unescape $name]
                set measured {}
            } elseif {[regexp {^\s*Layer:} $line]} {
                set measured {}
            } elseif {[regexp {^\s*(?:Partial|Cumulative) area ratio:\s+(\S+)} $line -> measured]} {
                continue
            } elseif {[regexp {^\s*Required ratio:\s+(\S+)} $line -> allowed]} {
                if {$net eq {} || $pin eq {} || ![string is double -strict $measured]
                    || ![string is double -strict $allowed]} {
                    error "Incomplete antenna rule for $net $pin in $path"
                }
                incr rules
                if {[string match {*(VIOLATED)*} $line]} {
                    if {$allowed <= 0} {error "Invalid antenna limit for $net $pin in $path"}
                    dict set flagged $pin $net
                    set ratio [expr {double($measured) / $allowed}]
                    set peak [expr {max($peak, $ratio)}]
                    if {$ratio > $multiple} {dict set targets $pin $net}
                }
                set measured {}
            } elseif {[string match {*(VIOLATED)*} $line]} {
                error "Unrecognized flagged antenna rule in $path: $line"
            }
        }
    } finally {
        close $report
    }
    # OpenROAD emits an empty report when no pin violates a rule.
    if {!$rules && [file size $path]} {error "No antenna rules recognized in $path"}
    return [dict create targets $targets peak $peak \
        nominal_nets [llength [lsort -unique [dict values $flagged]]] nominal_pins [dict size $flagged] \
        above_nets [llength [lsort -unique [dict values $targets]]] above_pins [dict size $targets]]
}

proc dffram::write_receivers {output entries} {
    set fp [open $output w]
    try {
        puts $fp "net,pin"
        foreach pin [lsort [dict keys $entries]] {
            set net [dict get $entries $pin]
            if {[regexp {[,\n"]} "$net$pin"]} {error "Unsupported character in receiver $pin or net $net"}
            puts $fp "$net,$pin"
        }
    } finally {
        close $fp
    }
}

# The word-row placer can reserve diodes beside bank-control inputs. Keep other
# flagged terminals visible to the compiler caller in a separate CSV.
proc dffram::receiver_map {block output targets selective expand {unplaced_file {}}} {
    set entries {}
    set unplaced {}
    set target_cells {}
    foreach pin [dict keys $targets] {
        dict set target_cells [string range $pin 0 [expr {[string last / $pin] - 1}]] 1
    }
    foreach inst [$block getInsts] {
        set name [unescape [$inst getName]]
        set has_target [dict exists $target_cells $name]
        if {$selective && !$expand && !$has_target} {continue}
        set diode [expr {[[$inst getMaster] getName] eq "sky130_fd_sc_hd__diode_2"}]
        set word [regexp {\mWORD\[[0-9]+\]\.W\.} $name]
        if {($diode || $word) && !$has_target} {continue}
        foreach term [$inst getITerms] {
            set port [$term getMTerm]
            set pin "$name/[$port getName]"
            set selected [dict exists $targets $pin]
            if {!$selected && ($selective || $expand)} {
                if {!$expand || ![repeated_input $name [$port getName]]} {continue}
            }
            set net [$term getNet]
            if {$selected && ($net eq "NULL" || [dict get $targets $pin] ne [unescape [$net getName]])} {
                error "Antenna report and database disagree on $pin"
            }
            set eligible [expr {!$diode && !$word && [$port getIoType] eq "INPUT" && [$port getSigType] in {SIGNAL CLOCK}}]
            if {$selected} {
                dict unset targets $pin
                if {!$eligible} {
                    if {$unplaced_file eq {} && !$diode} {error "Receiver $pin is outside the bank controls"}
                    dict set unplaced $pin [unescape [$net getName]]
                }
            }
            if {$eligible && $net ne "NULL"} {dict set entries $pin [unescape [$net getName]]}
        }
    }
    if {[dict size $targets]} {error "Antenna receivers missing from the database: [dict keys $targets]"}
    write_receivers $output $entries
    if {$unplaced_file ne {}} {write_receivers $unplaced_file $unplaced}
    puts "Wrote [dict size $entries] receiver connections. Excluded [dict size $unplaced] non-bank-control terminals."
    return [dict size $entries]
}
