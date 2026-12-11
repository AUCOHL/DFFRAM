PATTERN ?= tb_RAM32x32

PDK_ROOT ?= ../pdks
PDK ?= sky130A
SCL ?= sky130_fd_sc_hd
BYTE_WRITE_WORDS ?= 32
BYTE_WRITE_CIRCUITS = $(if $(filter 8,$(BYTE_WRITE_WORDS)),standard,standard inverting)
WORDS ?= 128
USE_LATCH ?= 1
MASK_PASSES ?= 16
CELL_MODELS = $(PDK_ROOT)/$(PDK)/libs.ref/$(SCL)/verilog
export PDK_ROOT

INCLUDE_PATHS=../platforms/${PDK}/${SCL}
DEFINITIONS_FILE=../platforms/${PDK}/${SCL}/block_definitions.v

IVL_FLAGS= -DFUNCTIONAL $(addprefix -I ,$(INCLUDE_PATHS))

.SUFFIXES:
.DELETE_ON_ERROR:
.PRECIOUS: %.v %.vvp
all:  ${PATTERN:=.vcd}

%.vcd: %.vvp
	vvp $<

%.vvp: %.v $(DEFINITIONS_FILE) ../models/ram/model.v
	iverilog -s $* -o $@ $(IVL_FLAGS) $(DEFINITIONS_FILE) $<

.PHONY: byte-writes
byte-writes:
	@mkdir -p build/tests
	@set -e; for storage in 0 1; do \
	    for circuit in $(BYTE_WRITE_CIRCUITS); do \
	        defines=""; if [ "$$circuit" = inverting ]; then defines=-DDFFRAM_COMPACT_READ; fi; \
	        compiled="build/tests/byte-writes-$(BYTE_WRITE_WORDS)-$$storage-$$circuit.vvp"; \
	        iverilog -g2005 $(IVL_FLAGS) $$defines -s byte_writes \
	            -DDFFRAM_TEST_RAM=RAM$(BYTE_WRITE_WORDS) -Pbyte_writes.WORDS=$(BYTE_WRITE_WORDS) \
	            -Pbyte_writes.USE_LATCH=$$storage -o "$$compiled" \
	            tests/byte_writes.v $(DEFINITIONS_FILE) ../models/ram/model.v; \
	        vvp "$$compiled"; \
	    done; \
	done

.PHONY: rtl-x32 gate-level
rtl-x32: DUT_FLAGS = -DDFFRAM_COMPACT_READ
rtl-x32: DUT_SOURCES = "$(DEFINITIONS_FILE)" ../models/ram/model.v
gate-level: DUT_FLAGS = -DDFFRAM_GATE_LEVEL
gate-level: DUT_SOURCES = "$(ROUTED_NETLIST)"
rtl-x32 gate-level:
	@set -eu; \
	if [ "$@" = gate-level ] && [ ! -f "$(ROUTED_NETLIST)" ]; then \
	    echo "Set ROUTED_NETLIST to the final routed RAM$(WORDS).nl.v file." >&2; exit 2; \
	fi; \
	image=$$(mktemp "$${TMPDIR:-/tmp}/dffram-x32.XXXXXX"); \
	trap 'rm -f "$$image"' EXIT; \
	for bench in read_bank_select byte_writes; do \
	    mask_param=""; \
	    if [ "$$bench" = byte_writes ]; then mask_param="-Pbyte_writes.MASK_PASSES=$(MASK_PASSES)"; fi; \
	    iverilog -g2005 -DFUNCTIONAL $(DUT_FLAGS) -I "$(CELL_MODELS)" -s "$$bench" \
	        -DDFFRAM_TEST_RAM=RAM$(WORDS) "-P$$bench.WORDS=$(WORDS)" \
	        "-P$$bench.USE_LATCH=$(USE_LATCH)" $$mask_param -o "$$image" \
	        "$(CELL_MODELS)/primitives.v" "tests/$$bench.v" $(DUT_SOURCES); \
	    vvp "$$image"; \
	done

# $$ = delayed evaluation
lint: ${PATTERN}.v
	iverilog -Wall -s $(PATTERN) -DUNIT_DELAY="#1" $(IVL_FLAGS) $(PATTERN).v 2> lint.rpt
	@exit $$(grep -cv timescale lint.rpt)

%.v: gen_tb.py tb_template.py
	@echo 'Generating TB from template...'
	python3 gen_tb.py ${PATTERN}
	@echo 'Done.'

.PHONY: help clean
help:
	@echo  'Usage: make [PATTERN=tb_RAM<WORDNUM>x32] '
	@echo  'WORDNUM is 8, 32, 128, 256, 512, 1024, 2048. (Default: 32)'
	@echo  'rtl-x32         - Check compact SKY130 RTL with WORDS, USE_LATCH and PDK_ROOT'
	@echo  'gate-level      - Check a routed SKY130 x32 macro with WORDS, ROUTED_NETLIST and PDK_ROOT'
	@echo  'clean           - Remove generated files'
	@echo  ''

clean:
	rm -f *.vvp *.vcd *.out *.v *.log *.rpt
