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
| 3E-B1: at the ECO default every strike is asked 1.5 to 2 times its cost | taken | `perc.guard.STRIKE_EXPECT`: gafters keeps a JUNCTION slot's strike, measured, with its TYPE record (`STRIKE`, 16 words, zeros at load; not when the deadline met it); the next strike of the same record is expected at it x 1.25, no less than half the table; none kept or another record, the table. The runner at the ECO default: CYMBAL 53,509 (table 113,000), CLAP 45,128 (91,000), SNARE 40,028 (76,000), HAT 39,082 (70,000); the floor (53,000) still holds. Step `dstrike`: with the walk started between the measure and the table the strike plays; its controls (STRIKE cleared, another record) are left out. v0.53's table alone stays behind the switch. |
| 3E-C1: HAT's 70,000 is arithmetic | taken (measured), the gate step deferred | rprof, the heavy panel at NORM (rcost's units): KICK 52,467 (table 53,000), SNARE 72,257 (76,000), HAT 67,141 (70,000), CLAP 80,356 (91,000), CYMBAL 102,560 (113,000), TOM 58,297 (61,000). Every table value covers the heaviest strike measured; KICK's by 1%. With 3E-B1 the table speaks only for a slot's first strike of a record. A gate step holding the table to rprof: next release (rprof is a probe of about 30 minutes). |

## Room in the DSP image

- A leaf subroutine's return address now goes straight into I12 (`I12 = data32`, as the routines' own calls), not through R12: one instruction a call, 476 bytes back (1,048,022 of 1,048,575). Bit-exact: SHARC stock, smp, fascia, fchords, fsilence, fkeep and silt steps pass.

## REVIEW-v0.54 (qa/v0.54 at da306220, before the gate)

| item | verdict | why |
|---|---|---|
| P-B1: the init patches of FASCIA and STRATA fade with the key held (STRATA's DETH 70, 1.9 s; FASCIA's vibraphone) | deferred, to the owner | A default sound is the owner's to set (STRATA's DETH 127, or a line in the quick guide). The likeliest cause of Q-R-13's fade half; the reporter is asked whether the fade is on the patch as selected. |
| S-B1: a strike after a lighter panel of the same TYPE record is under-expected (up to 1.55 x) | taken | The tag is now the TYPE record and a hash of QUAL, TOPO, O4, PULS and O2, the knobs that moved the run mode's strike most (QUAL +25 %, TOPO -15 %, O4 +13 %, O2 +11 % on CLAP, PULS +6 %, each at 0 or 127 from the defaults); the cost is held to 18 bits. A changed panel on them is expected at the table once, then at its own measure. dstrike's new control: the heavy NORM panel on the same record at block 16 is left out (v0.54 as reviewed let it in). Other knobs move a strike by under 10 %, inside the 1.25. |
| D-C1: SAVE AS can leave the project's MSTR DRIVE behind | taken | `tn_drive_own` now means the project has its own: set by `clip_set` and by a record that holds it; `is_default()` tests it. |
| D-C2: the SETTINGS page shows a project's value among unit settings | deferred | A screen change under the owner's rules; the manual and quick guide say "per project" now. |
| D-C3: a later write of a pre-v0.54 record pinned the unit's choice | taken | The three bytes are written only when the project has its own. Fact 8b's project 13 (a tuning edit, no choice) follows the unit both ways. |
| D-C4: a first-moments choice in a project with its own lost the unit's last choice | taken | `touched & 4`: the unit's last choice is the player's; the project's value is kept. |
| G-C1: what the gate does not exercise | partly taken | 8b by `clip_set`'s effects (all three bytes and the record), and a record with no choice. Deferred: SAVE AS, the sector not rewritten by a project's value, and a negative control for 8b. |
| G-C2: HEAPTRAP's unused `live`; a second malloc exit | taken (tidy); the exit noted | It fails safe; the image's malloc read with Ghidra once the shared install is current. |
| §6: the span's assert, `dsp.py`'s comment, the doubled extern | taken | |
