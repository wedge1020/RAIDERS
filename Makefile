# RAIDERS: the cartridge, the art, and the proof that every level can be won
#
#   make            bin/RAIDERS.v32 (and bin/RAIDERSOpt.v32 when v32opt is there,
#                   and that one compressed, bin/RAIDERS.v32z, when v32pack is there too)
#   make check      play every level's solution in v32sim
#   make art        paint assets/*.png again   (python3 with cairocffi)
#   make levels     write assets/level*.csv and src/level_data.lua from tools/levels.py
#   make music      check the .tone file and render the songs to obj/*.wav
#   make clean
#   make archive    zip the repository to ../RAIDERS-project-YYYYMMDD.zip (today; ARCHDATE= for another date),
#                   and remove the older ones of that name once the new one is written
#
# Needs v32lua, v32opt and v32sim, and the Vircon32 DevTools (packrom, png2vircon) on
# the PATH.  Any assembler will do: make ASSEMBLE=v32as

V32LUA     ?= v32lua
V32OPT     ?= v32opt
OPTFLAGS   ?= -O3
ASSEMBLE   ?= assemble
PACKROM    ?= packrom
PNG2V      ?= png2vircon
V32PACK    ?= v32pack
PACKFLAGS  ?= --lossy=vorbis
PYTHON     ?= python3
GAME       := RAIDERS
ARCHDATE   ?= $(shell date '+%Y%m%d')
ARCHIVE    ?= ../$(GAME)-project-$(ARCHDATE).zip
# the archives to replace: only files of exactly this name, eight digits for the date, in the folder above (none with an ARCHIVE= of your own)
DATED      := ../$(GAME)-project-$(ARCHDATE).zip
OLDARCH     = $(if $(filter $(DATED),$(ARCHIVE)),$(wildcard ../$(GAME)-project-[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].zip))

SOURCES := RAIDERS.lua $(wildcard src/*.lua) $(wildcard assets/*.csv) music/raiders.tone
PNGS    := figures_black figures_white props backs backwall deco ground
VTEX    := $(PNGS:%=obj/%.vtex)
HAVE_OPT := $(shell command -v $(V32OPT) 2>/dev/null)
HAVE_PACK := $(shell command -v $(V32PACK) 2>/dev/null)

all: bin/$(GAME).v32 $(if $(HAVE_OPT),bin/$(GAME)Opt.v32 $(if $(HAVE_PACK),bin/$(GAME).v32z))

obj bin:
	mkdir -p $@

obj/%.vtex: assets/%.png | obj
	$(PNG2V) $< -o $@

obj/$(GAME).asm: $(SOURCES) | obj
	$(V32LUA) --no-build-scripts -o $@ $(GAME).lua

obj/$(GAME)Opt.asm: obj/$(GAME).asm
	$(V32OPT) -L lua $(OPTFLAGS) -o $@ $<

obj/%.vbin: obj/%.asm
	$(ASSEMBLE) $< -o $@

bin/%.v32: obj/%.vbin $(VTEX) | bin
	$(PACKROM) obj/$*.xml -o $@

# long sounds as Ogg Vorbis, the rest without loss.  Where neither oggenc nor an ffmpeg with
# libvorbis is found, everything without loss
bin/$(GAME).v32z: bin/$(GAME)Opt.v32
	$(V32PACK) pack $(PACKFLAGS) $< $@ || $(V32PACK) pack $< $@

levels:
	$(PYTHON) tools/levels.py

art: levels
	$(PYTHON) tools/gen_art.py

music: | obj
	v32tone check music/raiders.tone
	for s in title march sneak castle battle night dungeon relay win lose; do v32tone render music/raiders.tone $$s obj/$$s.wav; done

check: $(VTEX)
	$(PYTHON) tools/check.py
	$(PYTHON) tools/check_rules.py

clean:
	rm -rf obj bin

# what .gitignore leaves out is left out here too; the cartridge in bin/ is not touched
archive:
	@rm -f "$(ARCHIVE).new"
	@zip -qr "$(ARCHIVE).new" . -x '.git' '.git/*' 'obj/*' 'bin/*' '__pycache__/*' '*/__pycache__/*' \
	                         '*.pyc' '*.zip' '*.patch' '*.v32' '*.v32z' '*.vbin' '*.vtex' '*.vsnd' \
							 '*.asm' '*.memc' '*~' '.*.sw[op]' '*.DS_Store' '*.tmp'
	@mv -f "$(ARCHIVE).new" "$(ARCHIVE)"
	@echo "wrote $(ARCHIVE)"
	@for old in $(OLDARCH); do [ "$$old" = "$(ARCHIVE)" ] || { rm -f "$$old" && echo "removed $$old"; }; done

.PHONY: all levels art music check clean
