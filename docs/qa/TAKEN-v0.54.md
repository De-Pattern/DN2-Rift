# v0.54: what was taken from QA

Input from the release review and QA's replies, each judged in this tree. Taken, deferred or declined, with why.

## QA-REPLY-rift-v054-checks (2026-12-08, on rc/v0.53 at abee7dbd)

| item | verdict | why |
|---|---|---|
| 2. A held note alone at K 1 (FASCIA pad, STRATA) sounds every block, 0 left out, 0 kills | taken (as evidence) | The DSP side of Q-R-13's "fade on its own" is cleared for a lone held note. The next place to look is the ColdFire side of a selection (the frame sent while a machine page opens): v0.54 work item. |
| 3. The 2026-12-08 scene: hats whole at K 1.5 and K 2; at K 2 the FASCIA pad is left out one block in three (a 500 Hz chop with CLICKLESS) | deferred, to the owner's ears | Break-even is K 1.82, so on the modelled cost the scene fits with room; the chop needs a frame 1.82 x dearer than modelled. A different cadence (hold a voice out N blocks, then one fade back) changes what is heard under load; renders of both go to the owner before any change. STEAL_SHORT not showing on rc/v0.53 is noted. |
| 1. Master VOLUME and MSTR DRIVE order | deferred, to a hardware test | The block runner never reaches the pvmix site. The owner's one test on a unit settles it: record MAIN over USB while turning VOLUME. On his to-do. |
| 4.1 The guard wrapper as one copy (about 13,000 bytes) | declined | Measured in fascia.asm: the guard is already one copy (`wr_fs_sub_gbefore2`, `wr_fs_sub_gafters`, the walk's one `gskipped`). What each machine has inline is the stamp, the floor, two calls, the OFF raise and the limit test: 16 instructions, about 100 bytes. The 1,864 bytes a copy counted the machine's voice, emitted inside `around()`'s call. |
| 4.2 SILT's chain as a routine (up to 11,000 bytes) | deferred | Real duplication, but a call per stage per sample in the dearest machine. v0.54 adds nothing on the DSP and needs no room; taken when a release does, measured on rprof first. |
| 4.3 LIGATURE's samples and one | deferred | As 4.2. |
| 4.4, 4.5 ORGAN's inline voice; dead code | declined | Nothing duplicated; CHORUS and CONTACT are selectable in RIFT. |

## From REVIEW-v0.53-2 and -3, deferred to v0.54

| item | verdict | what |
|---|---|---|
| 3G-C1: no case fails for the kept cost's new place | taken | Step `dkept`: a JUNCTION KICK struck again at block 16 on SAFE; a first run at K 1 measures where the walk starts (27,071 steps) and the strike (23,641); block 16 then runs at K 11 and 12 from the walk's start with the frame already busy, so the strike is admitted and the deadline meets it (KILLS counts it). The slot's cost word is unchanged across the block (0x5004556). The control is arithmetic: the old order's word (three quarters of the kept cost) differs. |
| 2T-C1: dtail's SAFE and LOOSE cases cannot fail | taken | Their K 3 throughout ran no kill (the walk leaves the voices out first). They now run one block at K 8 from the walk's start, and assert KILLS on all three settings; every drum is checked silent from a fade to its next note, with a control (a voice back after its fade fails it). |

## Room in the DSP image

- A leaf subroutine's return address now goes straight into I12 (`I12 = data32`, as the routines' own calls), not through R12: one instruction a call, 476 bytes back (1,048,022 of 1,048,575). Bit-exact: SHARC stock, smp, fascia, fchords, fsilence, fkeep and silt steps pass.
| 3E-B1: at the ECO default every strike is asked 1.5 to 2 times its cost | taken | `perc.guard.STRIKE_EXPECT`: gafters keeps a JUNCTION slot's strike, measured, with its TYPE record (`STRIKE`, 16 words, zeros at load; not when the deadline met it); the next strike of the same record is expected at it x 1.25, no less than half the table; none kept or another record, the table. The runner at the ECO default: CYMBAL 53,509 (table 113,000), CLAP 45,128 (91,000), SNARE 40,028 (76,000), HAT 39,082 (70,000); the floor (53,000) still holds. Step `dstrike`: with the walk started between the measure and the table the strike plays; its controls (STRIKE cleared, another record) are left out. v0.53's table alone stays behind the switch. |
| 3E-C1: HAT's 70,000 is arithmetic | taken (measured), the gate step deferred | rprof, the heavy panel at NORM (rcost's units): KICK 52,467 (table 53,000), SNARE 72,257 (76,000), HAT 67,141 (70,000), CLAP 80,356 (91,000), CYMBAL 102,560 (113,000), TOM 58,297 (61,000). Every table value covers the heaviest strike measured; KICK's by 1%. With 3E-B1 the table speaks only for a slot's first strike of a record. A gate step holding the table to rprof: next release (rprof is a probe of about 30 minutes). |
