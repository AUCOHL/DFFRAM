PATTERN = tb_RAM32x32

PDK_ROOT ?= ../pdks
PDK ?= sky130A
SCL ?= sky130_fd_sc_hd
BYTE_WRITE_WORDS ?= 32
BYTE_WRITE_CIRCUITS = $(if $(filter 8,$(BYTE_WRITE_WORDS)),standard,standard inverting)
export PDK_ROOT

INCLUDE_PATHS=../platforms/${PDK}/${SCL}
DEFINITIONS_FILE=../platforms/${PDK}/${SCL}/block_definitions.v

IVL_FLAGS= -DFUNCTIONAL $(addprefix -I ,$(INCLUDE_PATHS))

.SUFFIXES:
.PRECIOUS: %.v %.vvp
all:  ${PATTERN:=.vcd}

%.vcd: %.vvp
	vvp $<

%.vvp: %.v
	iverilog -o $@ $(IVL_FLAGS) $(DEFINITIONS_FILE) $< 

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
	@echo  'clean           - Remove generated files'
	@echo  ''

clean:
	rm -f *.vvp *.vcd *.out *.v *.log *.rpt
