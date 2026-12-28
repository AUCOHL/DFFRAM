PATTERN ?= tb_RAM32x32

PDK_ROOT ?= ../pdks
PDK ?= sky130A
SCL ?= sky130_fd_sc_hd
BYTE_WRITE_WORDS ?= 32
BYTE_WRITE_CIRCUITS = $(if $(filter 8,$(BYTE_WRITE_WORDS)),standard strong,standard inverting)
WORDS ?= 128
USE_LATCH ?= 1
MASK_PASSES ?= 16
VARIANT ?= DEFAULT
BANKED_DUAL_READ ?= 0
LOCAL_DUAL_READ ?= 0
GATE_NETLIST ?= $(ROUTED_NETLIST)
CELL_MODELS = $(PDK_ROOT)/$(PDK)/libs.ref/$(SCL)/verilog
ifeq ($(VARIANT),1RW1R)
X32_TOP = RAM$(WORDS)_1RW1R
X32_BENCHES = dual_port_reads
ifeq ($(BANKED_DUAL_READ),1)
X32_RTL_FLAGS = -DDFFRAM_COMPACT_READ -DDFFRAM_BANKED_DUAL_READ
endif
ifeq ($(LOCAL_DUAL_READ),1)
ifeq ($(filter sky130A sky130B,$(PDK)),)
$(error LOCAL_DUAL_READ requires a SKY130 PDK)
endif
ifneq ($(SCL)/$(USE_LATCH)/$(BANKED_DUAL_READ),sky130_fd_sc_hd/1/0)
$(error LOCAL_DUAL_READ requires SKY130 HD latches without BANKED_DUAL_READ)
endif
ifeq ($(filter 128 256,$(WORDS)),)
$(error LOCAL_DUAL_READ requires WORDS=128 or 256)
endif
X32_RTL_FLAGS += -DDFFRAM_LOCAL_DUAL_READ
X32_TEST_ARGS = +all_masks
X32_LOCAL_SOURCE = ../platforms/$(PDK)/sky130_fd_sc_hd/local_dual_read.v
endif
ifeq ($(PDK)/$(SCL)/$(WORDS)/$(USE_LATCH),ihp-sg13g2/sg13g2_stdcell/256/1)
X32_RTL_FLAGS += -DDFFRAM_IHP_BANK_CONTROL_DIODES
endif
else ifeq ($(VARIANT),DEFAULT)
X32_TOP = RAM$(WORDS)
X32_BENCHES = read_bank_select byte_writes
ifeq ($(SCL),sky130_fd_sc_hd)
ifeq ($(WORDS),8)
ifeq ($(RAM8_SLEW_REPAIR),1)
X32_RTL_FLAGS = -DDFFRAM_RAM8_SLEW_REPAIR
endif
else
X32_RTL_FLAGS = -DDFFRAM_COMPACT_READ
endif
endif
endif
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
	        if [ "$$circuit" = strong ]; then defines=-DDFFRAM_RAM8_SLEW_REPAIR; fi; \
	        compiled="build/tests/byte-writes-$(BYTE_WRITE_WORDS)-$$storage-$$circuit.vvp"; \
	        iverilog -g2005 $(IVL_FLAGS) $$defines -s byte_writes \
	            -DDFFRAM_TEST_RAM=RAM$(BYTE_WRITE_WORDS) -Pbyte_writes.WORDS=$(BYTE_WRITE_WORDS) \
	            -Pbyte_writes.USE_LATCH=$$storage -o "$$compiled" \
	            tests/byte_writes.v $(DEFINITIONS_FILE) ../models/ram/model.v; \
	        vvp "$$compiled"; \
	    done; \
	done

.PHONY: read-interface
read-interface:
	@set -eu; image=$$(mktemp); trap 'rm -f "$$image"' EXIT; \
	for words in 8 32; do for storage in 0 1; do for port in single dual; do \
	    top=RAM$$words; dual=""; \
	    if [ "$$port" = dual ]; then top=$${top}_1RW1R; dual=-DDFFRAM_TEST_DUAL; fi; \
	    iverilog -g2012 $(IVL_FLAGS) -DDFFRAM_TEST_RAM=$$top $$dual \
	        -s read_interface -Pread_interface.WORDS=$$words -Pread_interface.USE_LATCH=$$storage \
	        -o "$$image" tests/read_interface.v $(DEFINITIONS_FILE) ../models/ram/model.v; \
	    vvp "$$image"; \
	done; done; done

.PHONY: rtl-x32 gate-level
rtl-x32: DUT_FLAGS = $(X32_RTL_FLAGS)
rtl-x32: DUT_SOURCES = "$(DEFINITIONS_FILE)" ../models/ram/model.v $(X32_LOCAL_SOURCE)
gate-level: DUT_FLAGS = -DDFFRAM_GATE_LEVEL
gate-level: DUT_SOURCES = "$(GATE_NETLIST)"
rtl-x32 gate-level:
	@set -eu; \
	if [ -z "$(X32_TOP)" ]; then echo "Use VARIANT=DEFAULT or VARIANT=1RW1R." >&2; exit 2; fi; \
	if [ "$@" = gate-level ] && [ ! -f "$(GATE_NETLIST)" ]; then \
	    echo "Set GATE_NETLIST to the $(X32_TOP) gate-level Verilog netlist." >&2; exit 2; \
	fi; \
	work=$$(mktemp -d "$${TMPDIR:-/tmp}/dffram-x32.XXXXXX"); \
	trap 'rm -rf -- "$$work"' EXIT; \
	image="$$work/test.vvp"; model_dir="$(CELL_MODELS)"; \
	set -- "$$model_dir/primitives.v"; \
	if [ "$(PDK)" = ihp-sg13g2 ]; then \
	    python3 ihp_functional.py "$$model_dir/$(SCL).v" "$$work/$(SCL).v"; \
	    set --; \
	    if [ -f "$$model_dir/sg13g2_udp.v" ]; then set -- "$$model_dir/sg13g2_udp.v"; fi; \
	    model_dir="$$work"; \
	fi; \
	for bench in $(X32_BENCHES); do \
	    mask_param=""; \
	    if [ "$$bench" = byte_writes ]; then mask_param="-Pbyte_writes.MASK_PASSES=$(MASK_PASSES)"; fi; \
	    iverilog -g2005 -DFUNCTIONAL $(DUT_FLAGS) '-DDFFRAM_CELL_MODEL="$(SCL).v"' \
	        -I "$$model_dir" -s "$$bench" \
	        -DDFFRAM_TEST_RAM=$(X32_TOP) "-P$$bench.WORDS=$(WORDS)" \
	        "-P$$bench.USE_LATCH=$(USE_LATCH)" $$mask_param -o "$$image" \
	        "$$@" "tests/$$bench.v" $(DUT_SOURCES); \
	    vvp "$$image" $(X32_TEST_ARGS); \
	done

.PHONY: gf180-foundry-x32
gf180-foundry-x32:
	@set -eu; \
	image=$$(mktemp "$${TMPDIR:-/tmp}/gf180-foundry-x32.XXXXXX"); \
	trap 'rm -f "$$image"' EXIT; \
	iverilog -g2012 -Ttyp -DUSE_POWER_PINS -s x32_mask_test "-Px32_mask_test.WORDS=$(WORDS)" \
	    -y "$(PDK_ROOT)/gf180mcuD/libs.ref/gf180mcu_fd_ip_sram/verilog" \
	    -o "$$image" ../benchmarks/gf180/foundry_x32.v ../benchmarks/x32_mask_test.v; \
	vvp "$$image"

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
	@echo  'rtl-x32         - Check x32 RTL with WORDS, USE_LATCH, PDK, SCL and PDK_ROOT'
	@echo  'gate-level      - Simulate x32 gates with WORDS, GATE_NETLIST, PDK, SCL and PDK_ROOT'
	@echo  '                  Set VARIANT=1RW1R to check simultaneous reads on the dual-port macro'
	@echo  '                  Add LOCAL_DUAL_READ=1 for the SKY130 128/256-word latch read trees'
	@echo  'gf180-foundry-x32 - Check foundry SRAM at WORDS=128, 256 or 1024 with PDK_ROOT'
	@echo  'clean           - Remove generated files'
	@echo  ''

clean:
	rm -f *.vvp *.vcd *.out *.v *.log *.rpt
