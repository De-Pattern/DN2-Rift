/* Multitone (stock OS 1.12 port): RIFT's MTFW descriptor, the Multitone repository's spec/identity.md 3.4.
 *
 * Its bytes are made at build time by dnfw.multitone.mtfw (registry line 4, w0ts . RIFT, the build's VERSION, the
 * machine types the build runs, the +Drive ranges it writes, the projects it opens) and passed here as MT_FW_DESC
 * by dnfw.waverider.cpage. Nothing reads it on the unit yet; the conformance kit finds it in the build
 * (conformance/check.py BUILD --registry). */

typedef unsigned char u8;

#ifndef MT_FW_DESC
#error "MT_FW_DESC: dnfw.multitone.mtfw's descriptor bytes, passed by dnfw.waverider.cpage"
#endif

const u8 rift_mt_desc[] __attribute__((used, aligned(4))) = MT_FW_DESC;

/* (Multitone, 2026-12-10: its length, for mt_desc_self in mtrift.c) */
const unsigned int rift_mt_desc_bytes = sizeof rift_mt_desc;
