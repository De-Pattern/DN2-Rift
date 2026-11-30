# Review of v0.36 ROOM

`rc/v0.36` at `e9fc3a6`, against the last released tag `v0.34` (`rc/v0.34` at `ac7ad33`): eight commits. Five are
v0.35 KEEP's, read by `REVIEW-v0.35.md`. This pass read the three since (`68901b5` the tables kept once, `bc1f2bd`
K-B6 / K-C5 / K-P1, `e9fc3a6` the manual) **and `065ba3a`, v0.35's take-up of the KEEP review, which no review had
read**. Items are **R-A1, R-P1, R-B1 ... R-B5, R-C1 ... R-C5** (the diff) and **M-B1, M-B2, M-C1 ... M-C4** (Part 2).

Reviewed 2026-11-30 by a fresh session, fired at 06:13 UTC with no message, one minute after `rc/v0.36` moved; it
is the newest `rc/*` with no review.

**How it was done.** The first part (pushed at 06:18 UTC, `41c1ecb`) was by reading alone. For the second the
Python side ran with the stock OS 1.11 and the Digitakt, Machinedrum and Monomachine images: the generated header
through `one_copy`, and the build for its sizes at three commits (`dnfw mods apply`, preflight PASS 21/21 each,
**not gated, not booted, deleted after**). **No ColdFire or SHARC emulator, no C compiler for the ColdFire, and no
access to the bench repository** (no tool to add one; eighth review running), so no feedback report was read, no
screen was drawn and nothing was played. Every C finding is *read*. A number is *measured* only where it says so.
Nothing here is a gate result.

## 0. Fired a second time: the same commit

The task fired again at 06:30 UTC with the build session's line: v0.36 ROOM, `rc/v0.36`, `e9fc3a6a3`, the last
released tag `v0.34`, v0.35 gating on the laptop from `065ba3a`, v0.36's diff `065ba3a..e9fc3a6a3`. `rc/v0.36` has
not moved and is the commit this report is on; those three commits and `065ba3a` itself are what this pass read.
By the charter (one pass a release, no second pass) nothing was reviewed again. What the line adds is which
findings are also in v0.35 as it is being gated:

| finding | in v0.35 at `065ba3a`? |
|---|---|
| R-A1 (K-A1, a list not read is a list not there) | yes, and in every release with the pools |
| R-P1 (handles and quoted messages) | yes: the same ten files (*measured*, `git grep` at `065ba3a`) |
| R-B2 (a give-up inside a whole load retried as a push) | **yes: it is `065ba3a`'s own change** |
| R-B1 (a list written during the second read) | no, v0.36's; its older form (a list written before a slot's first read at power-on) yes |
| R-B3, R-B4, R-C1, R-C2, R-C4, R-C5 | no: v0.36's (v0.35 tries a refused list on every pass, K-P1) |
| M-B1, M-B2, M-C1 ... M-C4 (MACHINE SEL) | yes: none is this diff's |
| the image's room | +796 at `065ba3a` (*measured*) |

None could harm a unit, so none is a reason to stop v0.35's gate. R-B2 is the one that ships in v0.35 as it is:
its notes say a push given up is tried again; they should not promise that a project's load is.

## 1. Headline

Nothing found that could harm a unit. **One grade A item is carried and has no record: K-A1 of the v0.35 review**
(a project's list the +Drive refuses to read once is taken for "no list": the project gets another pool, its
frames stop being reserved, and the next change writes the wrong pool as its list). It came in that review's
second commit; `TAKEN-v0.35.md` records K-P1 from the same commit but not K-A1, and `pools.c`'s `copy_read` /
`list_read` are as they were (R-A1).

Two of this release's own changes can leave a player worse off than v0.34 in a narrow case each, both *read*:

- **R-B1**: while a slot is being read the second time (v0.36) it is not marked, so a list written in that time
  records **no sum** for it; if the second read fails too, the next power-on plays its changed frames as the
  sample and then records their sum as right. K-B2's promise ("silent, never wrong") is open again for that window.
- **R-B2**: v0.35's "a push given up is that push again" does not ask whether the push was **inside a whole
  load**. A project's load sends the settings and the wirings before the first slot; a give-up there is retried
  as the pushes alone and **no slot is loaded** (v0.35's first form reloaded the pool).

The tables kept once (`one_copy`) are right (*read*, and *measured* on the real header: 216 tables moved, none
named twice, applying it twice changes nothing). **But the release named ROOM has less room than v0.34**
(*measured*): 1,200 bytes under the USB limit at `e9fc3a6`, against 1,301 for v0.34 and 796 for v0.35. The limit
is on the packed image, and 15,616 bytes of repeated tables pack to almost nothing (R-C3).

**A rule of this repository is still broken in the tree that is about to be gated (R-P1): 27 lines in 10 files
of `rc/v0.36` still carry testers' Discord handles, some with their messages quoted**, four of them gate inputs
(`ship_gate.py` among them), though `TAKEN-v0.35.md` records K-C3 as taken.

## 2. Findings

### A

**R-A1 (carried, unrecorded). K-A1 of `REVIEW-v0.35.md` is neither taken, deferred nor declined.**
`pools.c:290-345` at `e9fc3a6` is unchanged: `copy_read` answers -1 alike for a failed check and a refused read,
`list_read` then sets `valid = 0`. `TAKEN-v0.35.md` has no row for it and no file under `docs/` names it. It is
not new in v0.36 and is no reason to hold this gate; it needs its row (the charter's rule 5), and v0.36 has just
added a third mend one layer down (a slot's bad read read again) while the list's own read still has none.
The proposal stands as written there (about 1 h with an `emu_pools` case).

### The repository's own rule

**R-P1. Testers' handles and quoted messages are still in the public tree; K-C3 is recorded as taken.**
*Measured:* `git grep -i` for three handles' stems over `rc/v0.36` finds **27 lines in 10 files**:
`docs/user-reports.md` (most of them, with section headings that are a handle and "Discord", and messages in
quotation marks), `docs/sampler.md`, `csrc/sampler/rec.c`, `src/dnfw/perc/program.py`,
`src/dnfw/sampler/machines.py`, `src/dnfw/sampler/program.py`, `scripts/emu_fuzz_ui.py`,
`scripts/emu_waverider_menu.py`, `scripts/sharc_waverider_m5.py`, `scripts/ship_gate.py`. `main` has the same ten
files. `CLAUDE.md`: Discord names and messages stay in the bench, never in this repository. This pass searched
for three stems it met; it has no list of the handles, so the count is a floor (the bench's reports have the
list). **It has to be done before the gate starts, not after:** `ship_gate.py`, the two `emu_*` scripts and the
SHARC runner are gate inputs, so a comment changed there after the full run voids the reuse cache and the
record. The history keeps the old lines whatever is done now; that is the owner's to weigh. (Not judged here:
credits to other developers by name in `rec.c` and `page.c`; they read as attributions, not reports.)

### B

**R-B1. A list written during the second read loses the slot's sum (v0.36, `link.c:1100-1108`,
`pools.c:368-371`).** *Read.* `next_range` clears the slot's `pl_bad` bit before the second read, so for as long
as that read runs `smp_pl_is_bad(k)` is 0. `snapshot()` then takes `smp_pl_slot_sum(k)`, which is 0 after a
power-on (`smp_boot` zeroes every `SSUM`, `link.c:2696-2697`; `slot_done` did not set it, the first read failed).
`smp_pl_list_ok()` (`link.c:2816`) does not look at the loader, so a list is written during a load whenever
`dirty` is set: a wiring edited (`smp_pl_wire_changed`), the slot byte moved, and now K-P1's own retry every two
seconds. If the second read then fails (the frames really did change), the slot is marked again, but nothing
writes the list again: `fill_list` (`pools.c:849-865`) only answers for a slot that **has** a sum. The list on the
+Drive says 0 for the slot. Next power-on: `pl_boot` sets `EXPECT[k] = 0`, `slot_done` accepts whatever is there,
the changed frames play as the sample, and `fill_list` writes their sum as the list's. That is K-B2 again, and a
persistently changed slot now opens the window on **every** load, for as long as its frames take to read.
The same hole exists, older and wider, before the slot's *first* read at power-on (not yet marked, `SSUM` zero).

*One change closes both, and is simpler than the mark (proposed, not compiled):* in `snapshot()`,

    u32 s = smp_pl_slot_sum(k);
    W_SUMS[k] = k >= POOL_SLOTS ? 0 : s ? s : smp_pl_expect(k, dir + 8 + 16 * k);

a slot with no sum of its own keeps the sum its list asked for (`smp_pl_expect` already answers 0 unless the
entry is the one the sum was for), marked or not. Then `pl_bad` need not be read by `snapshot()` at all. Its case
for `emu_pools`: case 9 with a wiring change (or any `dirty`) made while `smp_pl_again` has just counted, a power
cycle, and the slot still silent; its control, today's `snapshot()`, plays it.

**R-B2. A give-up on the settings, the wirings or the slice area inside a whole load is retried as a push; the
pool is not loaded (v0.35's take-up `065ba3a`, `link.c:1440-1451`, `1295-1309`).** *Read.* The give-up sorts by
`l_kind` alone. But a whole load meets the same kinds: `smp_wire_push(-1)` at a project's load sets `smp_sets_due`
and `wire_all` (`link.c:786-789`), and `next_range` sends them **before the first slot** (`link.c:1045-1076`, the
slots start at `1095`); the slice area is read whole just before the directory page (`link.c:1109-1117`, and
`l_chunk_off >= SLICE_AREA` is true for it). A give-up at any of these sets `l_retry_due = 2`; ten seconds on the
retry sets `l_slot = POOL_SLOTS + 1` and sends the pushes only. After a give-up at the settings or wirings **no
slot is read at all**: every sample NOT LOADED until the next load, with the retry spent and counted as done.
After a give-up in the whole area read, one slot's table is sent, the others are not, and the directory page
(`K_FULL`, which carries the magic and the count after the load's blank) never goes: the pages show waveforms the
DSP may have no directory for. v0.35's first form (`647f217`) reloaded the pool in all three. `TAKEN-v0.35.md`
says of K-B5 "the retry of a push has no gate case yet": this is in that gap.

*Proposed, not compiled:* the push's retry only when the loader was not inside a whole load,
`if (l_slot <= POOL_SLOTS) l_retry_due = 1; else if (l_kind == K_SETS) ...` (a whole load ends with
`l_slot == POOL_SLOTS + 1`; every push-only path sets that). Its case: the dead-link step's give-up moved to the
wirings' range of a project load, and the slots in after the retry; its control, today's sort.

**R-B3. The second read's only gate case is the one where it changes nothing (`emu_pools.py:598-601`).** *Read.*
Case 9 corrupts the sector for good, so the slot fails twice and ends as v0.35 left it. The case K-B6 exists for
(the first read wrong, the second right: the sample **plays**, its entry reaches the DSP, its overview is drawn,
its sum is recorded) has no case. A second read that never sent the entry, or carried `l_sa` / `l_sb` over, would
pass the gate. Proposed step: the disk hook answers the changed sector once, then the true one; the slot is in
`dsp_pool()`, `smp_pl_mismatch` +1, `smp_pl_again` +1, `is_bad` 0; control: the hook answering wrong twice (today's
case 9).

Two things the player meets with it, *read*, neither measured:
- a slot whose frames have really changed (the only case seen so far in the pools' cases) is now read **twice on
  every load and every power-on, for good**, since v0.35 keeps it. The load is longer by that slot's whole read
  each time. Is a +Drive read that is wrong once and right the next ever seen on the unit? The link's own errors
  are caught per chunk before this sum (`L_VERIFY`, `link.c:1405-1410`); this sum only differs when the +Drive
  gives other bytes than it did. If that is never transient, the second read is a cost with no case. A count kept
  across loads (`smp_pl_again` against second reads that passed) would answer it from the testers' units.
- `smp_walk` goes on counting during the second read while `smp_walk_total` does not (`link.c:1412`, `1269-1275`),
  so every named slot not yet in says **LOADING 99%** for the whole second read (`smp_page.c:1132-1133`).

**R-B4. K-P1 as taken: a backoff, but still no word, no case, no end (`pools.c:948-956`).** *Read.*
- `TAKEN-v0.35.md` deferred it as "a backoff and a word on the page, with a pools case". The backoff is in. No page
  reads `smp_pl_wr_fails`; it is not in `coldfire.py`'s list of symbols the gate reads (only `smp_pl_again` was
  added); `emu_pools.py` and `ship_gate.py` do not name it. A list that cannot be written still fails with no sign,
  and the change has no gate case and no negative control (the charter's Part 1, item 3).
- It retries for ever: 43,200 times a day (1,500 frames a second, every 3,000). Each try is `snapshot()` (the
  slice area read from the +Drive when a slot uses it, `pools.c:383`) and `list_write`, which writes the sums and
  directory, the meta block, the area and the wirings **before** the header (`pools.c:414-418`); if it is the
  header's write that fails, every try writes the rest again. How long one try holds the UI pass, and what the
  writes cost the +Drive, were not measured. A ceiling (the wait doubling to a minute or so, or a stop after N with
  the word on the page) costs a few lines.
- The switch's path still calls `write_owner()` and goes on whatever it answers (`pools.c:930-933`): the old
  project's last changes are dropped with no count and no word. Count it in `smp_pl_wr_fails` at least.
- `pl_wr_held` outlives its cause (a switch, `smp_pl_reset`): harmless as read (the two seconds have passed by
  the next write), but clear it where `dirty` is cleared.

**R-B5. K-B7 (a FLEX take on PLAY's first step starts 3.7..4.3 ms late) was deferred to v0.36 and is not in it.**
Nothing in `ac7ad33..e9fc3a6` touches it and the manual's v0.36 entry does not list it under Known (it lists
SELECT UNUSED). It needs its row in `TAKEN-v0.36.md` (deferred again, to which release) and its Known line.

### C

**R-C1. K-C5 leaves two short NOT LOADED before a load (`smp_page.c:1126`).** *Read.* `smp_booted` becomes 2
**before** `smp_pl_boot()` (`link.c:2712-2716`); when that starts a switch (boot cases 3, 4, 5, 7) the loader is
idle until the switch's `apply`, so the word is NOT LOADED again for those passes. And in the ten seconds before a
retry (`l_retry_due`, loader idle) a named slot says NOT LOADED though a load is owed. `loading ||= smp_pl_busy()
|| a retry is due` covers both. No case in the gate draws this word before the first load.

**R-C2. The tables kept once (`coldfire.py:690-711`, `page.c:24`): read, found right.** Only one-line `static
const` arrays outside any `#if` move; scalars and multi-line tables stay per file. A table with empty brackets
would become an `extern` of unknown size and any `sizeof` on it would stop the compile, and a table no file
defines would stop the link, so both fail loudly, not on the unit. What changes for the code: a lookup the
compiler folded at compile time is now a load from the one copy. *Measured on the real header* (59,981 bytes without the slides' part): 238 `static const` lines, **216 moved**,
no name twice, `one_copy(one_copy(h)) == one_copy(h)`. One moved table has empty brackets
(`smp_glyph_chars[]`): it is now an `extern` of unknown size outside `page.c`, which compiles only because no
other file takes its `sizeof`; give it its length. Twenty stay a copy per file: the multi-line ones (`wr_ids`,
`wr_labels`, `perc_short`, `perc_long`, `smp_ids`, `smp_q`, `smp_qs`), the `wr_mach_t` descriptors, and
`wr_named_long` / `wr_named_short`, one-liners the pattern misses (`const char *const *const`). Worth a unit
test of three lines: twice is the same text, a table inside `#if` is left alone, the count moved.

**R-C3. ROOM has 1,200 bytes, one packet less than v0.34 (*measured*).** `safety.preflight`'s line on this
pass's builds: v0.34 (`ac7ad33`) +1,301, v0.35 (`065ba3a`) +796, **v0.36 (`e9fc3a6`) +1,200**. The count moves in
packets of 101 bytes (`safety.usb_upgrade_bytes`): 12, 7 and 11 packets to spare. `68901b5`'s "+1,402" was true at
that commit; `bc1f2bd` (about thirty lines of C) took two packets back. MAIN OS unpacked fell 15,616 bytes
(3,496,480 to 3,480,864) and **stored fell 420** (1,273,336 to 1,272,916): the limit is on the packed image and a
repeated table packs to nearly nothing. So the twenty tables still copied (R-C2) are not worth chasing for room,
and a size figure quoted unpacked says little. What RIFT adds to MAIN OS is 288,672 bytes; packed in 16 KB windows
with zlib as a stand-in for aPLib (a proxy, not the image's packer), the 201,872-byte C chunk packs to about 60 %
and the tables that follow to 1..25 %. **The room is in the code, and at about 100 packed bytes for fifteen lines
of C there are roughly five changes of `bc1f2bd`'s size left.** The chunk is already `-Os` with
`--gc-sections` (`patch/cbuild.py:47-50`). See the proposal in section 5.

**R-C4. `pl_again` is cleared only by `smp_load` (`link.c:1280-1283`).** Right for the whole load. A single slot's
load (`one_due`, `link.c:2474`) and the push-only paths never reach the second read (`l_slot == POOL_SLOTS + 1`),
so a slot loaded on its own that fails its sum is not read again: say so in the comment or bring it under the
same rule.

**R-C5. The manual's v0.36 entry says "tried again every two seconds instead of on every pass".** That is the
mechanism, not what a player meets. If the word on the page comes (R-B4), the line should name the word.

## 3. Time and memory

No SHARC file differs between `rc/v0.35` and `rc/v0.36` (`git diff --stat` over `csrc/waverider/sharc` and
`sharc_code.json`: empty), so every machine's block cost is v0.35's by construction; none was measured (no SHARC
emulator). Against v0.34 the DSP differs by v0.35's CONTOUR rescue, which the v0.35 review costed in the DSL's
steps.

*Measured* (`dnfw mods apply` on the stock OS 1.11, `safety.preflight`'s lines; builds not gated, deleted):

| | v0.34 `ac7ad33` | v0.35 `065ba3a` | v0.36 `e9fc3a6` |
|---|---|---|---|
| image under the 2 MiB USB limit | +1,301 (2,095,851) | +796 (2,096,356) | **+1,200 (2,095,952)** |
| DSP upload, unpacked, of 1,048,575 | 1,043,836 (4,739 to spare) | 1,044,034 (4,541) | 1,044,034 (4,541) |
| DSP upload, stored | 670,264 | 670,344 | 670,344 |
| MAIN OS unpacked / stored | not read | 3,496,480 / 1,273,336 | 3,480,864 / 1,272,916 |

The ledger's rows are in `docs/qa/LEDGER.md` on this branch.

## 4. What nobody asked

**The subsystem taken: MACHINE SEL and the machine pages**, in turn after the v0.35 pass's saved data and project
changes (with no bench access the choice could not follow the users' reports). Read from the player's seat: the
list and its sections (`coldfire.py:91-160`), the logos drawn over stock's picture (`page.c:272-410`), and what
picking a machine does to the track (`rec.c:1155-1262` `smp_machine_commit`, the defaults' writers
`rec.c:1012-1067`, TRK + CLEAR's hook `hooks.S:154-173`). Not read whole: `fmt.c`'s formatters, `md_page.c`, the
page layouts in `pages.py`. Not played: no emulator. **Next in turn: the engines, FASCIA first.**

**M-B1 (B, *read*). TRK + CLEAR on a sample or FLEX track leaves it at the shared records' stock defaults.**
`fsc_cleared` (`rec.c:1060-1067`) puts a machine's own defaults back after stock's clear only for the
`wr_mach_t` machines and SMEAR. Everything else `smp_machine_commit` does for a fresh track is tied to
`was != type` and has no part in the clear: ONESHOT / STRETCH / REPITCH / FLEX's LEN back to 120.00
(`rec.c:1176-1186`: stock's default for the shared record is 0x7f00), FLEX's BUF back to 01 (`rec.c:1189-1193`:
the shared default "read BUF 06"), FLEX REC's settings and the trig LEN at INF (`rec.c:1194-1205`). The clear's
hook was added because "a cleared FASCIA track started from WaveTone's and FM Tone's defaults"; a cleared FLEX
track is in the same place, pointing at another buffer. To run on the emulator: FLEX on a track, TRK + CLEAR,
read BUF and LEN. If it shows, the fix is one routine both paths call ("this track is now a fresh TYPE").

**M-B2 (B, a question to run; *read*). YES on the machine the track already has.** Every writer of our own
defaults in `smp_machine_commit` is guarded by `was != type`. If stock's commit resets the sound when the same
machine is picked again (the comment at `rec.c:1003` says the commit "resets the sound to the machine's
defaults"), a FASCIA, SMEAR or FLEX track re-picked in MACHINE SEL gets stock's records' defaults and none of
ours: M-B1's state by another door, and the first thing a player does to "reset" a sound. If stock does nothing
for the same type, this is nothing. One emulator case decides it; no gate step picks the same machine twice
that this pass could find by name.

**M-C1 (C, *read*). Between two of the one-voice machines the player's VOICES is put back to 1.** `rec.c:1229-1236`
sets VOICES 1 whenever one of FASCIA, LIGATURE or DIGIDRUM is picked and the type changed. From FASCIA raised to
4 voices to LIGATURE: 1 again. The branch below it keeps "a count the player chose" when leaving the three; the
branch above does not when moving inside them. And leaving the three with VOICES 1 the player chose themselves
returns it to DYN (it cannot tell whose 1 it was): harmless, said here once.

**M-C2 (C, *read*). VOICES 1 has no sign where the player is.** The owner's decision (2026-11-28) stands; the
question is the first five minutes: FASCIA picked, a chord played, one note sounds. Nothing on the machine's page
or in MACHINE SEL says VOICES 1; the setting is in VOICE SETUP. One line in the quick guide is the cheapest sign:
`scripts/gen_rift_quick.py` has none (searched for VOICES; its two "one voice a track" lines are SMEAR's MONO and
the keyboard slices).

**M-C3 (C, *read*). The gate never sees a RIFT logo at the cursor's own row.** `lg_force` (`page.c:280-283`)
exists because the emulator's snapshot holds MACHINE SEL's rows from before RIFT's synth machines were listed;
the gate sets the type to draw. So `LG_TYPE_AT(view)` on a list that has RIFT's rows and its divider rows, the
path every player uses, is drawn by no step. A wrong row-to-type map would pass. A snapshot taken on a current
build (or MACHINE SEL opened after `emu_boot_engine`'s boot) closes it.

**M-C4 (C, a question). RIFT lists no Machinedrum or Monomachine machine and still carries their pages.**
`GONE_TYPES` (`coldfire.py:103`) takes them out of the list; `fmt.c:275`, `413`, `813` and `rec.c:1209-1217` still
test `mnm_index`, `md_page.c` (526 lines) still names their families, and the header still generates `perc_short`
and `perc_long`. What does a player meet who loads a DN2 mk2 project with a PERC or Monomachine track into RIFT:
a page for a machine the DSP has no engine for? If RIFT cannot sound them, their pages, formatters and defaults
are the largest piece of code this pass can name that no RIFT player can reach, and R-C3 says code is where the
room is.

**The questions, for the subsystem and the diff.**
- **Does stock have this, and is ours weaker?** MACHINE SEL is stock's own view with a longer list; the logos are
  drawn over stock's picture; VOICES is set through stock's setter; the defaults go through stock's `setValue`
  (undo, the kit and the DSP's frame all see them). That is the right way round. The exceptions are FLEX's BUF,
  REC word and trig LEN, written straight into the kit and the pattern (`rec.c:1192-1205`): no undo, and whether
  the DSP's frame sees BUF before the next change was not checked. A second read of a sample, a list's retry:
  stock keeps no sum and no list, nothing of stock's to use.
- **Measured or assumed?** Assumed: that a +Drive read can be wrong once and right the next (R-B3); the two
  seconds (R-B4); the ten seconds and three tries of the load's retry. Measured this pass: the image's room.
- **The first five minutes?** M-C2 (one voice), M-B2 (the same machine again), M-B1 (a cleared track).
- **What fails with no sign?** A list that cannot be written (R-B4); a pool not loaded after a push's retry
  (R-B2); a list not read (R-A1); a cleared FLEX track on another buffer (M-B1).
- **Never tested because its author wrote the test?** The second read that succeeds (R-B3); the push's retry
  (R-B2); K-C5's word; K-P1's backoff; a logo at the cursor's row (M-C3); the same machine picked twice (M-B2).
- **A simpler way?** R-B1's one line in `snapshot()`; one "fresh track" routine for commit and clear (M-B1).

**The users' reports.** The bench's `feedback/LATEST.md` could not be read (no access), so **no recurring
complaint from it is named with a cause here, and none is cleared**. The only reports in this repository are
`docs/user-reports.md`, the DN2 mk2 line's, last added to for v0.40 of the mod; most are about machines RIFT does
not list. Three touch what RIFT ships, by that file's own IDs:
- **U2 / O5 and the third report (the freeze on the sample list while a pattern plays).** Three reports. The file
  says "the paths found closed ... not reproduced exactly, open until a tester confirms", and separately that
  DELTA-07's heap corruption was found and fixed in the mod's v0.38. No line says which of the two was the cause
  or that a tester confirmed. **Unexplained by the file as it stands: grade B by the charter**, until the bench's
  reports show it stopped.
- **T4 (FUNC + YES "never plays" after recording).** Cause named there: the preview plays only while both keys
  are held; the request (one shot without holding, as the DT2's) is open.
- **S1 (CANNOT READ IT).** Cause named and reproduced there (an unsigned wait test in `slc_poll`); the same shape
  was looked for in this diff: `pools.c:948` and `link.c:1297` do not have it (the first compares against a time
  already past, the second is signed).

## 5. Optimizations

None done. No DSP time was looked for: nothing on the SHARC changed and there was no emulator to cost it.

**Proposed, for room (not started; about 2 h with a compiler):** a size pass measured **packed**, since that is
the limit (R-C3). Each step is judged by `safety.preflight`'s image line before and after, never by the chunk's
unpacked bytes: (1) M-C4, the Machinedrum and Monomachine pages, formatters and defaults, if RIFT cannot sound
them; (2) the linker's map of the C chunk sorted by size, for the ten largest routines; (3) a line in the gate's
preflight that prints the packets to spare, and fails below a floor the owner sets, so the next feature meets
the limit as a number and not as a build that stops.

## 6. For the build session

1. R-B1: `snapshot()` keeps the list's sum for a slot with none of its own (`pools.c:368-371`), with its case.
2. R-B2: a give-up inside a whole load is the whole load again whatever the kind (`link.c:1440-1451`), with its case.
3. R-B3: the pools case where the second read succeeds; LOADING's percent during the second read.
4. R-B4: `smp_pl_wr_fails` in the gate's symbols, a case with the list's write refused (and its control), a
   ceiling on the retries, the count in the switch's path, a word on the page.
5. R-A1: K-A1's row, and the change if taken.
6. R-P1: the handles and quoted messages out of the ten files, **before the full gate** (four are its inputs).
7. R-B5: K-B7's row and its Known line.
8. M-B1, M-B2: the two emulator cases (TRK + CLEAR on FLEX; the same machine picked twice), and the one routine.
9. R-C1, R-C2 (`smp_glyph_chars`' length, `one_copy`'s test), R-C4, R-C5, M-C1, M-C3.
10. The commit message of `68901b5` and any note that says 1,402: the release's figure is 1,200 (R-C3).

## 7. Not checked

- Nothing of the C was compiled, booted or played: no emulator, no ColdFire compiler. The builds made for their
  sizes used the committed `waverider_code.json`; that it is fresh for `csrc` is the gate's `code-fresh` step.
- No screen was drawn: the words LOADING / NOT LOADED and the logos were read in the source, not seen.
- The bench repository and its feedback reports: no access. Section 4's list of reports is from this repository's
  own file and is not the charter's list.
- The unit's cycles for any machine: no SHARC emulator; the ledger's time row says so.
- MACHINE SEL's stock side (what the commit does for the same type, what TRK + CLEAR keeps): M-B1 and M-B2 are
  read from our side only and are marked as cases to run.
- `fmt.c`, `md_page.c` and the page layouts: not read whole.
- The packed sizes by window used zlib, not the image's aPLib packer: a proxy for where the room is, not a figure.
- `065ba3a`'s CONTOUR constants (2^-20, 512): the v0.35 review's cases were not run again here.
- The SHARC side of the loader (what the DSP does with a directory that has entries and no head, R-B2).
- Old projects loading: nothing in this diff touches a saved format; not exercised.
