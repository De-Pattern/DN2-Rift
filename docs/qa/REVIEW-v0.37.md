# Review of v0.37 SAY

`rc/v0.37` at `c9b4046`, against the last released tag `v0.34`. The eight commits up to `e9fc3a6` were read by
`REVIEW-v0.35.md` and `REVIEW-v0.36.md`. This pass read the four since (`d9171ae` the second read's case,
`640fec0` the browser's words, `2bfc7e8` case 10d, `c9b4046` the manual) **and `4929a12`, v0.36's take-up of the
ROOM review, which no review had read**. Items are **Y-A1, Y-B1 ... Y-B5, Y-C1 ... Y-C6, Y-P1** (the diff) and
**F-...** (Part 2).

Reviewed 2026-11-30 by a fresh session, fired at 11:42 UTC with no message, a minute after `rc/v0.37` moved; it is
the newest `rc/*` with no review.

**How it was done.** The C by reading. The Python side ran, with the stock OS 1.11 and the Digitakt, Machinedrum
and Monomachine images: the build for its sizes (`dnfw mods apply`, preflight PASS 21/21, **not gated, not booted,
not kept**), and stock's label font read out of the stock image for the new words' widths. **No ColdFire or SHARC
emulator, no ColdFire C compiler, and no access to the bench repository** (a scheduled run cannot add one; ninth
review running), so no feedback report was read, no screen was drawn and nothing was played. Every C finding is
*read*. A number is *measured* only where it says so. Nothing here is a gate result.

## 1. Headline

Nothing found in this release's own four commits that could harm a unit. **One grade A item is in `4929a12`, the
half of K-A1 that the take-up left open (Y-A1):** a project's list has two copies; when the device refuses the
**newer** copy and the older one reads, `list_read` takes the older one as the list and says nothing. At a LOAD
that makes the pool one change older (a recording kept since is no longer in the directory and its frames are no
longer reserved), and the next list write goes over the newer copy. Case 10c refuses both copies, so the gate
does not see it. It is in v0.35 and v0.36 as they stand too, and in every release with the pools.

What a player would meet from this release's own changes, all *read*:

- **Y-B1: the new words do not come or go by themselves.** The browser is only redrawn when something sets
  `smp_overlay_dirty`. Nothing sets it when a list write is refused, when it is written at last, or when a word's
  two seconds end. PROJECT LIST NOT SAVED appears at the next key, and **stays after the list is saved** until
  the next key. The manual says the word goes when it is written; a player watching for that never sees it go.
- **Y-B2: PROJECT LIST NOT SAVED can stay up in a project whose list is saved**, after a project change, and the
  list that really was not saved (the one left behind) gets no word at all.
- **Y-B3: a LOAD the device refused (v0.36's K-A1 mend) leaves the OS in the new project with the old project's
  pool, and no page says so.** A recording made then is kept in the other project's list.

The image has **998 bytes under the USB limit** (*measured*; v0.36: 1,200): this release took two packets of the
eleven. The DSP is v0.36's, byte for byte.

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

**To come in a second commit on this branch** (Part 2: the engines, FASCIA first, in turn after MACHINE SEL; the
bench's feedback could not be read, so the choice is by turn, not by the users' reports).

## 5. Optimizations

None done in the first part. No DSP change in this release to cost.

## 6. For the build session

1. Y-A1: a refused newer copy answers -2, with 10c's one-copy case (about 1 h).
2. Y-P1: the handles, before the gate starts, or a row that says when.
3. Y-B1: `smp_overlay_dirty` where `pl_wr_held` changes and when a word's time ends; a step that reads the title.
4. Y-B2: `pl_wr_held = 0` in `apply` (`pools.c:686`) and at `pools.c:1032`; the list given up at a switch.
5. Y-B4: 10d's clock moved in two steps (2,990, then 20).
6. Y-B5: rows in `TAKEN-v0.37.md` for the ceiling, K-B7, M-B1 ... M-C4, R-P1.
7. Y-C5: the comment back on `smp_combo_opens`. Y-C6: scan before `smp_fb_unmark_all()`.
8. The manual's v0.37 lines if Y-B1 is not taken: "the word goes at the next key after it is written".

## 7. Not checked

- Nothing was run on a ColdFire or SHARC emulator; no screen was drawn; no gate step was run.
- `gen_waverider_code.py --check` (the C chunk is what `csrc/` compiles to): no compiler here.
- The bench's `feedback/LATEST.md`: no access. No recurring complaint could be named or matched to a cause.
- Whether a +Drive read or write ever refuses on a unit, once or for good (every pools mend since v0.35 assumes
  it can).
- The bytes a refused list's retry writes on each try.
