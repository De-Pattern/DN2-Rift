# Review of v0.37 SAY

`rc/v0.37` at `c9b4046`, against the last released tag `v0.34`. The eight commits up to `e9fc3a6` were read by
`REVIEW-v0.35.md` and `REVIEW-v0.36.md`. This pass read the four since (`d9171ae` the second read's case,
`640fec0` the browser's words, `2bfc7e8` case 10d, `c9b4046` the manual) **and `4929a12`, v0.36's take-up of the
ROOM review, which no review had read**. Items are **Y-A1, Y-B1 ... Y-B5, Y-C1 ... Y-C6, Y-P1** (the diff) and
**F-B1, F-C1 ... F-C3** (Part 2, FASCIA).

Reviewed 2026-11-30 by a fresh session, fired at 11:42 UTC with no message, a minute after `rc/v0.37` moved; it is
the newest `rc/*` with no review.

**How it was done.** The C by reading. The Python side ran, with the stock OS 1.11 and the Digitakt, Machinedrum
and Monomachine images: the build for its sizes (`dnfw mods apply`, preflight PASS 21/21, **not gated, not booted,
not kept**), and stock's label font read out of the stock image for the new words' widths. **No ColdFire or SHARC
emulator, no ColdFire C compiler, and no access to the bench repository** (a scheduled run cannot add one; ninth
review running), so no feedback report was read, no screen was drawn and nothing was played. Every C finding is
*read*. A number is *measured* only where it says so. Nothing here is a gate result.

## 0. Fired a second time: the same commit

The task fired again at 11:59 UTC with the build session's line: v0.37 SAY, `rc/v0.37`, `c9b404643`, the last
released tag `v0.34`, v0.35 gating, v0.36 queued from `4929a12`, v0.37's diff `4929a12..c9b404643`. `rc/v0.37` has
not moved and is the commit this report is on; that diff and `4929a12` itself are what this pass read. By the
charter (one pass a release, no second pass) nothing was reviewed again. What the line adds is which findings are
also in the two releases ahead of this one (*measured* by `git show` / `git grep` at `065ba3a` and `4929a12`):

| finding | in v0.35 at `065ba3a`? | in v0.36 at `4929a12`? |
|---|---|---|
| Y-A1 (a list's older copy taken when the newer is refused) | yes, as part of K-A1: there a refused list is "no list" altogether | **yes: what K-A1's mend left** (`pools.c:346`) |
| Y-B1 (the words not redrawn), Y-C1 ... Y-C5 | no: v0.37's | no: v0.37's |
| Y-B2 (`pl_wr_held` kept across a project change) | no | the flag yes, with no word to show it: nothing a player meets; the list given up at a switch with no sign, yes |
| Y-B3 (a refused LOAD or power-on with no sign) | no: v0.35 has no refusal path | **yes: it is `4929a12`'s own change** |
| Y-B4 (case 10d) | no | no: v0.37's case |
| Y-B5 (rows missing), Y-P1 (handles: 33 lines in 14 files at both) | yes | yes |
| Y-C6 (SELECT UNUSED clears the ticks first) | yes | yes |
| F-B1, F-C1 ... F-C3 (FASCIA) | yes: `live.py` is the same file | yes |

None is a reason to stop v0.35's gate. Y-A1 and Y-B3 ship in v0.36 as it is queued: its notes should not say more
of a refused list than "no switch when both copies are refused".

## 1. Headline

Nothing found in this release's own four commits that could harm a unit. **One grade A item is in `4929a12`, the
half of K-A1 that the take-up left open (Y-A1):** a project's list has two copies; when the device refuses the
**newer** copy and the older one reads, `list_read` takes the older one as the list and says nothing. At a LOAD
that makes the pool one change older (a recording kept since is no longer in the directory and its frames are no
longer reserved), and the next list write goes over the newer copy. Case 10c refuses both copies, so the gate
does not see it. It is in v0.35 and v0.36 as they stand too, and in every release with the pools.

What a player would meet from this release's changes and v0.36's take-up, all *read*:

- **Y-B1: the new words do not come or go by themselves.** The browser is only redrawn when something sets
  `smp_overlay_dirty`. Nothing sets it when a list write is refused, when it is written at last, or when a word's
  two seconds end. PROJECT LIST NOT SAVED appears at the next key, and **stays after the list is saved** until
  the next key. The manual says the word goes when it is written; a player watching for that never sees it go.
- **Y-B2: PROJECT LIST NOT SAVED can stay up in a project whose list is saved**, after a project change, and the
  list that really was not saved (the one left behind) gets no word at all.
- **Y-B3: a LOAD the device refused (v0.36's K-A1 mend) leaves the OS in the new project with the old project's
  pool, and no page says so.** A recording made then is kept in the other project's list.

**Part 2 (FASCIA, played in its bit-exact model) found F-B1:** from the init patch, one knob (BEND to 127, DAMP
to 0) gives a note that is **cut dead from full level** at 0.48 s or 2.86 s by the voice's own fault guard, which
`live.py` calls "never seen"; any FDBK from 8 up, or XMOD at TRADE, gives a note at full level that **never
ends** (*measured*). Not this release's change: `live.py` and `model.py` are as at the tag `v0.34`.

The image has **998 bytes under the USB limit** (*measured*; v0.36: 1,200): this release took two packets of the
eleven. The DSP's sources are v0.36's (no file differs) and its upload is the same size.

**The repository's rule on testers' handles is still broken in the tree about to be gated (Y-P1), and R-P1 has
no row in `TAKEN-v0.36.md`.**

## 2. Findings

### A

**Y-A1. A list whose newer copy is refused is silently replaced by its older copy (`pools.c:325-365`, v0.36's
take-up `4929a12`; the same fall-back before it).** *Read.* `list_read` reads both headers, then the copies newest
first: `if (r != 0) continue;` goes on to the older copy whether the newer was **wrong** (-1) or **refused** (-2),
and `refused` is only looked at when *no* copy came good. The same when the newer copy's header is refused
(`ok[c] = 0`). So with the newer copy refused once and the older whole, `list_read` answers 0 with the older list.
K-A1's own reasoning (a refusal is not evidence the list is gone) holds for one copy as for two.

What follows at a LOAD (`apply`, `pools.c:648-650`): the image's directory becomes the older list's. The copies
are one write apart, so whatever the last write recorded is gone from the pool: a wiring edit, or **a recording
or a loaded sample, whose entry is no longer in the directory and whose frames are free for the next recording**.
Then `list_write` (`c = 1 - li->copy`, `pools.c:419`) writes over the newer copy, which may have been whole.
No counter moves (`smp_pl_refused` counts only when no copy was taken) and no page says anything.

Not seen on a unit: nobody has shown a +Drive read that refuses and then reads (see "measured or assumed").
It is graded by what it loses, as K-A1 was.

*Proposed, not compiled:* in the second loop, `if (r == -2) { smp_pl_refused++; return -2; }` before `continue`
(and the same when the newer header's read was refused: keep each header's `pl_rd` result and answer -2 if the
copy with the higher sequence, or an unreadable header, was refused). Its case: 10c with `io["refuse"]` set to the
newer copy's span only (`list_sector(7, copy)` for the copy with the higher `h[3]`): no switch, the list
untouched. Its control: today's `list_read`, which switches to the older pool. About 1 h with the case.

### The repository's own rule

**Y-P1 (R-P1 carried, unrecorded). Testers' handles and quoted messages are still in the public tree.**
*Measured:* `git grep -i` for three handle stems (read from the headings of `docs/user-reports.md`) over
`rc/v0.37`: **33 lines in 14 files**: `FIRMWARE.md`, `docs/user-reports.md`, `docs/sampler.md`,
`csrc/sampler/lib.c`, `csrc/sampler/rec.c`, `src/dnfw/perc/program.py`, `src/dnfw/sampler/machines.py`,
`src/dnfw/sampler/program.py`, `scripts/emu_drive_nest.py`, `scripts/emu_fuzz_ui.py`,
`scripts/emu_waverider_menu.py`, `scripts/sharc_waverider_m5.py`, `scripts/ship_gate.py`, `test/test_libtree.py`.
(The v0.36 review counted 27 in 10 with its own three stems; the count is a floor either way.)
`TAKEN-v0.36.md` has no row for R-P1, so it is neither taken, deferred nor declined. As that review said: gate
inputs are among them, so it is done **before** the full gate starts or not in this release. `FIRMWARE.md` is the
`builds` branch's README: it is published with every release.

### B

**Y-B1. The browser's new words are drawn only when something else redraws the page (`smp_page.c:2329-2332`,
`pools.c:988-996`, `page.c:466`).** *Read.* `smp_fb_draw` runs when `smp_overlay_dirty` is set (`page.c:466`;
the 25-a-second redraw at `page.c:473` is the recorder's and SLICE's, not the browser's). `rec.c:2583` sets it
once, when SELECT UNUSED's word goes up. Nothing sets it:

- when `pl_wr_held` becomes 1 (`pools.c:991`): the word is not up until the next key or a long name's marquee step;
- when the write succeeds (`write_owner`, `pools.c:707`): **the word stays on the screen with the list saved**;
- when a word's 3,000 frames end: NOTHING UNUSED stays for as long as nothing is touched, not two seconds.

Case 10d's "the word up ... the word gone" is `smp_pl_unsaved()`'s return, not the title: no step draws it.
*Proposed, not compiled:* `smp_overlay_dirty = 1` wherever `pl_wr_held` changes value, and in `page.c`'s poll
one redraw when a word's time ends (`smp_fb_say` cleared there, `smp_overlay_dirty = 1`). Its case: the title's
pixels (or a `smp_fb_titleword` byte the draw sets, as `smp_fb_titletext` is read by `emu_drive_nest`) after
10d's refusal with no key, and again after the write; control: without the flag, the old title.

**Y-B2. After a project change the word is about the wrong project (`pools.c:968-974`, `686`).** *Read.*
`TAKEN-v0.36.md` says "`pl_wr_held` cleared with `dirty`". It is cleared in `write_owner` only. `apply` clears
`dirty` (`pools.c:686`) and not `pl_wr_held`. So: a list write refused (held, the word up), then a LOAD of another
project. The switch tries the old project's list once more (`pools.c:968`); refused again, it is counted and
**given up: `apply` goes on and the old project's last changes are in no list**. In the new project `dirty` is 0,
so the retry at `pools.c:988` never runs and nothing clears `pl_wr_held`: PROJECT LIST NOT SAVED stays in the
browser's title, over a list that is saved, until some later write of the new project's list succeeds. The
project that did lose something has no word, in any release.
*Proposed:* `pl_wr_held = 0` beside `dirty = 0` in `apply` and at `pools.c:1032`; and for the list given up at
the switch a word of its own for a few seconds (or one more try before `apply`). Its case: 10d's refusal held
across `switch(os_load, 9)`: `smp_pl_unsaved()` 0 after it, `smp_pl_wr_fails` +1; control: today's code answers 1.

**Y-B3. A refused LOAD has no sign on any page (`pools.c:971-981`, v0.36's take-up).** *Read; measured by
`git grep`: `smp_pl_refused`, `smp_pl_boot_case` and `pl_refused_act` are read by no file under `csrc/` but
`pools.c`.* After `apply` answers -2 the OS is in project B (its patterns, its sounds) and the pool, its owner and
its list are project A's, for good: `pl_refused_act` stops the adoption and nothing tries the LOAD's list again.
The player hears B's tracks play A's samples, or NOT LOADED, with nothing to tell him why or that loading the
project again mends it. Whatever he records or loads to the pool then is written to **A's** list
(`write_owner`, owner A); saved with B, B's tracks point at slots that B's own list does not have at its next
LOAD. Nothing is lost, it is in the other project.
The same at power-on (`smp_pl_boot_case = 10`): one refused read of **any** of the 129 lists, a project never
opened among them, turns the pools off for the whole session with no word; if that sector refuses for good, on
every power-on, since with the pools off nothing writes it again.
*Proposed:* a word (the browser's title and the SAMPLE page's line: `POOL NOT SWITCHED: LOAD AGAIN`, `POOLS OFF:
+DRIVE`), and one retry of the list's read some seconds on, as a slot's read now has. Which the owner prefers is
his; a silent state that changes where recordings go is the finding.

**Y-B4. Case 10d cannot fail for the two things its name says (`emu_pools.py:663-685`).** *Read.*
- "no second try inside two seconds": the two `settle()` calls run with the frame counter standing still (its own
  comment says so), so any wait longer than zero frames passes: `>= 1u` in place of `>= 3000u` at `pools.c:988`
  would pass. The counter is then moved by 3,001 in one step. *Proposed:* move it by 2,990, `settle()`, still 1
  failure and nothing written; then by 20 more, written. That is its own control.
- "the word up / gone": see Y-B1.
- the device refuses the whole span, so the write fails at its first sector. A refusal at the header (the last
  of five writes, `pools.c:437-441`) is the case where every try writes the list's body again; not exercised.
No negative control is run for 9c or 10d (`emu_pools.py` has none for them; `git grep -i control` finds nothing in
the file). 9c's control exists in spirit as case 9 (wrong twice: marked).

**Y-B5. Deferred to v0.37, not in v0.37, no record.** `TAKEN-v0.36.md`: R-B4's "ceiling" (v0.37), R-B5 / K-B7,
a FLEX take on PLAY's first step 3.7..4.3 ms late (v0.37, deferred from v0.36 before that), and no row at all for
M-B1, M-B2, M-C1 ... M-C4 (MACHINE SEL, the v0.36 review's Part 2) or R-P1. The retry is still without end:
a list the +Drive refuses for good is written at every two seconds for as long as the unit is on (each try
writes every part of the list before the one that fails, `pools.c:437-441`; the bytes per try were not measured).
Each needs its row in `TAKEN-v0.37.md`: taken, deferred to a named release, or declined with its line.

### C

**Y-C1. LOADING's percent now goes backwards (`link.c:1106-1109`).** *Read.* Before, the percent stood at 99
through a second read (`smp_page.c:1134`). Now `smp_walk_total` grows when the second read starts, so the figure
drops (one long sample in a small pool: from 99 to about half) and climbs again. Neither is wrong; a percent
that falls reads as a fault. Counting the second read's bytes from the start is not possible (it is not known
then); holding the shown figure at its highest so far is two lines. The change has **no fact** in 9c or anywhere:
the release's third line in the manual is untested. The total is also raised when `slot_range` then answers 0.

**Y-C2. SELECT UNUSED's answers have no step.** `640fec0` brought no script change; `smp_fb_say` is not in the
gate's symbols (`coldfire.py:1068`). Neither word is ever drawn or read by a step, and the -1 branch
(CAN'T TELL WHAT'S USED) is not reached by any (`git grep` over `scripts/`: no match for either word).

**Y-C3. The words fit, and the apostrophe exists** (earned, *measured* from stock's label font at `0x40291760`
in the stock image: the width table at `0x40291774`): `CAN'T TELL WHAT'S USED` is 72 columns of glyph, 93 with a
column between letters; `PROJECT LIST NOT SAVED` 75 / 96; of 128. `'` is one column, the top two rows; these are
the first drawn strings in `csrc/` with one. Not drawn here (no emulator): the gap of one column is assumed.
The same table says the title's limit is counted in characters while the font is proportional: 22 `W` are 110
columns, 131 with gaps, behind `%.22s` at `smp_page.c:2351` (a folder's name; older than this release).

**Y-C4. PROJECT LIST NOT SAVED takes the title for as long as it lasts** (`smp_page.c:2331`): over `n SELECTED`,
the folder's path and `ASSIGN SAMPLE > Annn`. With a list refused for good the browser has no title again.
And the word is only in the browser: a list refused after a recording is kept shows on no page the player is on.

**Y-C5. `rec.c:58-60`:** the comment of `smp_combo_opens` ("RIFT v0.36: [+] + [-] opened +DRIVE's menu (the gate
reads it)") is now on `smp_fb_say_at`'s line; `smp_combo_opens` has none.

**Y-C6. SELECT UNUSED clears the player's own ticks before it answers NOTHING UNUSED or CAN'T TELL**
(`smp_page.c:1771`, older): a selection made by hand is gone and the word says nothing was found. Scan first,
clear only when there is something to tick.

**Read and found right:** `copy_read`'s -2 / -1 split, read by read; `apply`'s -2 before anything is written
(`sb_store` comes after); `snapshot()`'s kept sum (R-B1, the review's line); `l_slot <= POOL_SLOTS` for the whole
load (R-B2); 9c's harness (the changed sector is given wrong once, then right, and the fact asks that it was
used); the refused write's hook at `BLK_WRITE + 2` beside the read's; `smp_pl_unsaved` in the symbols.

## 3. Time and memory

No DSP file differs between `rc/v0.36` (`4929a12`) and `rc/v0.37` (`git diff --stat` over
`csrc/waverider/sharc`, `sharc_code.json`, `src/dnfw/fascia`, `perc`, `sampler`: empty), so every machine's block
cost is v0.36's by construction; none was measured (no SHARC emulator).

*Measured* (`dnfw mods apply` on the stock OS 1.11 at `c9b4046`, `safety.preflight`'s lines; not gated, deleted):

| | v0.34 `ac7ad33` | v0.36 `e9fc3a6` | v0.37 `c9b4046` |
|---|---|---|---|
| image under the 2 MiB USB limit | +1,301 (2,095,851) | +1,200 (2,095,952) | **+998 (2,096,154)** |
| DSP upload, unpacked, of 1,048,575 | 1,043,836 (4,739 to spare) | 1,044,034 (4,541) | 1,044,034 (4,541) |
| DSP upload, stored | 670,264 | 670,344 | 670,344 |

Two packets of 101 bytes went on v0.36's take-up and v0.37 together; nine are left. At this rate (a review's
mends and three words) the limit is four or five releases away, and one feature nearer. The v0.36 review's
proposal stands: a preflight line that fails below a floor the owner sets.

## 4. What nobody asked

**The subsystem taken: FASCIA, the first of the engines**, in turn after the v0.36 pass's MACHINE SEL (the
bench's feedback could not be read, so the choice is by turn). **Next in turn: CONTOUR.**

**How.** Played in `live.py`, the float32 model the SHARC code is held to bit for bit (so what follows is what the
unit computes, as far as the runner's proof goes; not heard on a unit): the init patch (`machines.DEFAULTS`,
MACHINE SEL's words) at C4, velocity 127, one voice, then **each of the 32 controls alone at 0 and at 127** (56
renders of up to 6 s), the init patch at seven notes and velocities, and 21 longer traces of the output, both
bodies' states and the level guard. Four of them again in `model.py`, the approved float64 sound. Read:
`docs/fascia.md`, `live.py`'s contract and its voice-end and fault rules, the cost model, FASCIA's call of the
guard (`program.py:3881`), `test_fascia_live.py`'s extremes. **Not read:** the 4,030 lines of the DSP program
itself, FASCIA's pages on the ColdFire, p-locks and LFOs, the guard's own numbers (the reviews of v0.27 to v0.34).

### F-B1. One knob from the init patch: a note cut dead at full level, or a note that never ends

*Measured* (`live.py`, init patch, C4, velocity 127, one control moved):

| the one control | what the voice does |
|---|---|
| (none: the init patch) | output held at -5.7 dB for about a second by the level guard, then decays; ends at 5.35 s |
| **BEND 127** | at -5.7 dB until **0.48 s, then cut to silence in one block** (`faults` 1: body B past `GUARD`) |
| BEND 96 | the same at 1.48 s (BEND 112: still at -6 dB at 6 s, no end) |
| **DAMP 0** | at -5.7 dB until **2.86 s, then cut** (`faults` 1); DAMP 8: at 3.08 s |
| **FDBK 8, 16, 32, 64, 96, 127** | at -6.0 dB at 8 s and not ending; body B's state +57.8 dB (FDBK 8) to +64.4 dB (FDBK 64) and rising 0.4 to 0.7 dB each half second |
| **XMOD at TRADE** (COUP at its default 70, or 32) | at -6.0 dB at 12 s, not ending; body A steady at +39 dB |
| TYPA at TZFM | at -6.0 dB at 12 s, not ending (cause not traced) |

What happens inside: the two bodies feed each other (COUP one way; FDBK, or TRADE, the other) and the loop's
gain is over one, so the states grow without limit. Nothing in the loop saturates. The player does not hear it
grow: the voice's level guard (`LIMIT`, `live.py:1503-1505`) divides the output by the running peak, so the note
sits at -6 dB however large the state is (`lim` 11,508 at BEND 127's last block). Then one of two things:

- the state passes `GUARD` = 1e4 and the voice rests (`live.py:1511-1515`, `program.py:2604`): **silence from
  full level in one block, a click, in the middle of the note.** `live.py`'s own text says of this path "never
  seen". It is one knob from the init patch, inside half a second.
- or the loop settles (TRADE) or grows too slowly to get there soon (FDBK 64: 20 s or more by its slope at 8 s,
  *not measured to the end*), and **the note never ends**. FASCIA reads no note-off (`OFF_WORD` and `RELEASED` are
  PERC's; neither is in `fascia/program.py`), so the voice sounds, and costs its full block, until the next note
  on that track. Whether [STOP] twice, a mute or a pattern change silences it was not checked.

`model.py`, the sound the owner approved, does the same up to the cut (BEND 127, DAMP 0 and FDBK 64 all held at
-5.7 dB to the end of 2 to 4 s; float64 has no `GUARD` to pass). So the endless tone may be wanted for a drone;
the cut is nobody's design. No audition patch was checked for which side of this it is on.

**Why no test saw it.** `test_every_control_at_its_extreme` runs 200 blocks, 0.13 s, with every control at once
at 0 or 127 (DAMP 127 ends that in 0.05 s); the LFO tests run 0.5 s. The first cut found here is at 0.48 s with
one control moved. Nothing on any page shows a voice that rested by fault.

**Proposed (a sound change: the owner's ear first; not done here).** Bound the loop, not the output: where the
level guard finds `lim` over its threshold, scale the bodies' states by the same factor it scales the output by
(or a `tanh_r` on what B gives back to A). A self-sustaining patch is then a steady tone that never reaches
`GUARD`; a patch under the threshold is bit for bit as now. Then the owner's choice for a note that never ends:
leave it (a drone machine), or let a note-off or [STOP] start a release. And a test: each control at 0 and 127
alone on the init patch for 6 s, `faults == 0`; its control, today's BEND 127. Size: about 3 h with the likeness
run and the renders. Three renders of today's behaviour are with the message to the owner.

### F-C1. ATK at 127: the init patch is 37 dB down and half a second late

*Measured:* peak -43.0 dB (init: -5.7), first sound over -80 dB at 500 ms. By design the strike is spread over
the window; at the top of the knob the patch reads as broken. A level make-up with ATK, or a shorter top.

### F-C2. The top of the keyboard is quiet

*Measured,* init patch, velocity 127: C4 -5.7 dB, note 108 -21.5 dB, note 127 -23.0 dB (note 24 and note 0:
-5.6 dB). Modes over 0.45 fs are dropped, and the level guard hides nothing here. For the owner's ear.

### F-C3. A voice is held for about a second after it is under -60 dB

*Measured,* init patch: the output's peak in the half second to 4.0 s is -54.7 dB, to 4.5 s -65.5 dB, to 5.0 s
-77.0 dB; the voice ends at 5.35 s (`IDLE` = 1e-5, -100 dB, on the bodies before the VCA: assumed, never set
against what is heard). The last second or so of 5.35 is under -60 dB and costs a ringing voice's block. DEC 127, POS 127 and TZFM 127 are still on at
6 s with the output at -70.7, -85.4 and -89.5 dB.

### The questions

- **Does stock have this, and is ours weaker?** Not compared in this pass: whether a stock machine can be left
  sounding for good by one knob, and how stock shows a passing word, were not looked up. PERC, ours, reads the
  frame's note-off (`perc/program.py`, `OFF_WORD`); FASCIA does not.
- **Measured or assumed?** Assumed: `GUARD` 1e4 as "never reached"; `IDLE` -100 dB; that 0.13 s at the extremes
  proves a voice bounded; that a +Drive read or write refuses and then works (Part 1, every pools mend since
  v0.35); the two seconds between list writes. Measured here: the table above.
- **The first five minutes with this machine:** the init patch is a sound at once (earned: -5.7 dB, first block,
  ends by itself at 5.35 s; velocity 1 is -31.5 dB). Turning BEND, DAMP, FDBK or XMOD to its end, as
  a player does with a new machine, gives the cut or the endless note.
- **What can never be seen:** a voice rested by fault; a refused LOAD (Y-B3); the pools off for the session; a
  list given up at a project change (Y-B2); a list's older copy taken (Y-A1).
- **Never tested because its author wrote the test:** a control alone at its extreme for longer than 0.13 s; the
  title's pixels; a refusal of one copy of a list; the clock between two list writes; SELECT UNUSED's words.
- **A simpler way:** for the three words, one mechanism (a word, its end, a redraw when either changes) in place
  of two tests in the draw; for the level, a bounded loop in place of a guard at the output and a fault behind it.

### The users' reports

**Not read: no access to the bench repository** (ninth review running). No recurring complaint can be listed
with its cause from here. `docs/user-reports.md` in this tree has no report that names FASCIA (`git grep`).
The build session has the bench: any report of a FASCIA note "stopping", "clicking off" or "hanging" is F-B1.

## 5. Optimizations

None done. No DSP change in this release to cost. Proposed: F-C3 (an end test on what is heard, after the VCA,
at about -80 dB: from the trace above the init patch would end about a quarter of a second sooner; the saving in
the unit's cycles was not measured and needs the SHARC runner).

## 6. For the build session

1. Y-A1: a refused newer copy answers -2, with 10c's one-copy case (about 1 h).
2. Y-P1: the handles, before the gate starts, or a row that says when.
3. Y-B1: `smp_overlay_dirty` where `pl_wr_held` changes and when a word's time ends; a step that reads the title.
4. Y-B2: `pl_wr_held = 0` in `apply` (`pools.c:686`) and at `pools.c:1032`; the list given up at a switch.
5. Y-B4: 10d's clock moved in two steps (2,990, then 20).
6. Y-B5: rows in `TAKEN-v0.37.md` for the ceiling, K-B7, M-B1 ... M-C4, R-P1.
7. Y-C5: the comment back on `smp_combo_opens`. Y-C6: scan before `smp_fb_unmark_all()`.
8. F-B1: a 6 s test of each control alone at 0 and 127 (`faults == 0`) can go in now with its failing cases marked;
   the mend is a sound change and waits for the owner.
9. The manual's v0.37 lines if Y-B1 is not taken: "the word goes at the next key after it is written".

## 7. Not checked

- Nothing was run on a ColdFire or SHARC emulator; no screen was drawn; no gate step was run.
- `gen_waverider_code.py --check` (the C chunk is what `csrc/` compiles to): no compiler here.
- The bench's `feedback/LATEST.md`: no access. No recurring complaint could be named or matched to a cause.
- Whether a +Drive read or write ever refuses on a unit, once or for good (every pools mend since v0.35 assumes
  it can).
- The bytes a refused list's retry writes on each try.
- FASCIA on a unit, its DSP program's text, its pages, p-locks and LFOs; whether [STOP], a mute or a pattern
  change ends a voice that does not end; FDBK's growth past 8 s; the cause of TYPA TZFM's endless note; any
  audition patch against F-B1.
