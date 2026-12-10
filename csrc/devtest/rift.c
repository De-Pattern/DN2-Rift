/* What Wishes' test channel (csrc/devtest, its files unchanged) takes from Wishes, as RIFT has it (Multitone, 2026-12-10;
 * the User: "add to our rift fork the stuff you need to be able to debug it"). The rest it takes from RIFT itself:
 * set_remote (csrc/jump/jump.c: REMOTE CONTROL, RIFT SETTINGS' third row), smp_dsp_load, put32 and get32
 * (csrc/sampler/link.c), MOD_VERSION (wr_gen.h).
 *
 * Differences from Wishes, for the host: REMOTE CONTROL lives in RIFT SETTINGS (+DRIVE > SETTINGS), not in USB CONFIG
 * (no USB CONFIG row: BUILDINFO's last byte is still its state); the debug monitor's DSP peek is not built (MBX_ON 0:
 * monitor.c answers status 2, CAPS says so); the switches HOLD, LABELS and OBCACHE are words nothing in RIFT reads. */
#include "devtest.h"

u8 ins_sel[16][2] __attribute__((section(".data")));    /* no per-track inserts in RIFT: STATE's 32 bytes are zero */
