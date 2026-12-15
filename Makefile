# Hold My Paw: build all target programs for QEMU (x86_64) and Raspberry Pi 5 (aarch64le).
# source <sdp>/qnxsdp-env.sh && make      (or, without a native SDP: tools/qnx 'make', see tools/qnx)
PROGS  := boardsim pawgate toyai nanny hostile fakegpio
ARCHS  := x86_64 aarch64le
CFLAGS := -Wall -Wextra -Werror -O2 -Isrc/include -D_QNX_SOURCE
LIBS_boardsim := -lsecpol
LIBS_pawgate  := -lsecpol
LIBS_nanny    := -lsecpol
LIBS_hostile  := -lsecpol
LIBS_toyai    := -lsocket
LIBS_fakegpio := -lsecpol

all: $(foreach a,$(ARCHS),$(addprefix build/$(a)/,$(PROGS)))

# One explicit rule per program and arch, so that editing any source file rebuilds its program.
define prog_rule
build/$(1)/$(2): $(wildcard src/$(2)/*.c) src/include/holdwell.h | build/$(1)
	qcc -Vgcc_nto$(1) $$(CFLAGS) $$(filter %.c,$$^) -o $$@ $$(LIBS_$(2))
endef
$(foreach a,$(ARCHS),$(foreach p,$(PROGS),$(eval $(call prog_rule,$(a),$(p)))))
$(addprefix build/,$(ARCHS)):
	mkdir -p $@

# Mutation build of the gate that ignores paw releases: used only to prove the sink catches leaks.
leaky: $(foreach a,$(ARCHS),build/$(a)/pawgate-leaky)
define leaky_rule
build/$(1)/pawgate-leaky: src/pawgate/pawgate.c src/include/holdwell.h | build/$(1)
	qcc -Vgcc_nto$(1) $$(CFLAGS) -DHOLDWELL_LEAKY $$< -o $$@ -lsecpol
endef
$(foreach a,$(ARCHS),$(eval $(call leaky_rule,$(a))))

# sndmic needs QNX's audio package (libasound); here we only compile-check it against a stub header.
check-sndmic:
	qcc -Vgcc_ntoaarch64le $(CFLAGS) -DSNDMIC_STUB -Isrc/sndmic -c src/sndmic/sndmic.c -o /dev/null

clean:
	rm -rf build
.PHONY: all clean leaky check-sndmic
