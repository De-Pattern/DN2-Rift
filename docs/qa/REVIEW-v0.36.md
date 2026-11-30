# Review of v0.36 ROOM

`rc/v0.36` at `e9fc3a6`, against the last released tag `v0.34` (`rc/v0.34` at `ac7ad33`): eight commits. Five are
v0.35 KEEP's, read by `REVIEW-v0.35.md`. This pass read the three since (`68901b5` the tables kept once, `bc1f2bd`
K-B6 / K-C5 / K-P1, `e9fc3a6` the manual) **and `065ba3a`, v0.35's take-up of the KEEP review, which no review had
read**. Items are **R-A1, R-B1 ... R-B5, R-C1 ... R-C5**.

Reviewed 2026-11-30 by a fresh session, fired at 06:13 UTC with no message, one minute after `rc/v0.36` moved; it
is the newest `rc/*` with no review.

**How it was done: by reading.** This first part had no ColdFire or SHARC emulator, no C compiler for the
ColdFire, no stock images, and **no access to the bench repository** (no tool to add one; eighth review running),
so no feedback report was read. Every finding below is *read*: nothing was compiled, booted or run, and no number
here is measured unless it says so. Nothing here is a gate result.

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

The tables kept once (`one_copy`) read right.

## 2. Findings

### A

**R-A1 (carried, unrecorded). K-A1 of `REVIEW-v0.35.md` is neither taken, deferred nor declined.**
`pools.c:290-345` at `e9fc3a6` is unchanged: `copy_read` answers -1 alike for a failed check and a refused read,
`list_read` then sets `valid = 0`. `TAKEN-v0.35.md` has no row for it and no file under `docs/` names it. It is
not new in v0.36 and is no reason to hold this gate; it needs its row (the charter's rule 5), and v0.36 has just
added a third mend one layer down (a slot's bad read read again) while the list's own read still has none.
The proposal stands as written there (about 1 h with an `emu_pools` case).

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
compiler folded at compile time is now a load from the one copy. Not built here: the 15.9 KB and the 1,402 bytes
are the commit's figures, not this pass's. Worth one line in a unit test: `one_copy` applied twice is the same
text, and a header with a table inside `#if` leaves it alone.

**R-C3. `one_copy` is the size pass `TAKEN-v0.35.md` asked for, and it bought 606 bytes of the image.** The C
chunk fell 15.9 KB but the image only 606 bytes further under the 2 MiB limit (1,402 to spare by the commit).
Where the rest went (the chunk's cave, alignment, another section that is the binding one) is worth one line in
`docs/rift.md`: the next feature's room is the 1,402, not the 15.9 KB.

**R-C4. `pl_again` is cleared only by `smp_load` (`link.c:1280-1283`).** Right for the whole load. A single slot's
load (`one_due`, `link.c:2474`) and the push-only paths never reach the second read (`l_slot == POOL_SLOTS + 1`),
so a slot loaded on its own that fails its sum is not read again: say so in the comment or bring it under the
same rule.

**R-C5. The manual's v0.36 entry says "tried again every two seconds instead of on every pass".** That is the
mechanism, not what a player meets. If the word on the page comes (R-B4), the line should name the word.

## 3. Time and memory

No SHARC file differs between `rc/v0.35` and `rc/v0.36` (`git diff --stat` over `csrc/waverider/sharc` and
`sharc_code.json`: empty), so every machine's block cost is v0.35's by construction. Against v0.34 the DSP differs
by v0.35's CONTOUR rescue (2^-20, 512 samples), which the v0.35 review costed. The image: 1,402 bytes under the USB
limit by `68901b5`'s message, **not measured here**. No ledger row is written by this pass: it has no number of its
own.

## 4. What nobody asked

**To come in a second commit** (the report was pushed first, for the 45 minutes). The subsystem in turn after
the v0.35 pass's saved data and project changes is **MACHINE SEL and the machine pages**; with no bench access the
choice cannot follow the users' reports. The users' reports and their causes cannot be listed from the bench
this time either; `docs/user-reports.md` in this repository is what will be read.

The questions, for the diff:
- **Does stock have this?** A second read of a sample that fails a sum: stock keeps no sum of a sample's frames,
  so there is nothing of stock's to use. The retry of a list write: not looked for in stock.
- **Measured or assumed?** Assumed: that a +Drive read can be wrong once and right the next (R-B3); the two
  seconds (R-B4); the ten seconds and three tries of the load's retry (v0.35's).
- **What fails with no sign?** A list that cannot be written (R-B4); a pool not loaded after a push's retry
  (R-B2: the pages say NOT LOADED, which is a sign, but nothing says a retry was spent); R-A1.
- **Never tested because its author wrote the test?** The second read that succeeds (R-B3); the push's retry
  (R-B2); K-C5's word; K-P1's backoff.
- **A simpler way?** R-B1's one line in `snapshot()` replaces the mark's part in the list's sums.

## 5. Optimizations

None done, none proposed in this part.

## 6. For the build session

1. R-B1: `snapshot()` keeps the list's sum for a slot with none of its own (`pools.c:368-371`), with its case.
2. R-B2: a give-up inside a whole load is the whole load again whatever the kind (`link.c:1440-1451`), with its case.
3. R-B3: the pools case where the second read succeeds; LOADING's percent during the second read.
4. R-B4: `smp_pl_wr_fails` in the gate's symbols, a case with the list's write refused (and its control), a
   ceiling on the retries, the count in the switch's path, a word on the page.
5. R-A1: K-A1's row, and the change if taken.
6. R-B5: K-B7's row and its Known line.
7. R-C1, R-C4, R-C5: as above.

## 7. Not checked

- Nothing was compiled, booted or played: no emulator, no ColdFire compiler, no stock image in this part.
- No screen was drawn: the words LOADING / NOT LOADED were read in the source, not seen.
- The bench repository and its feedback reports: no access.
- `one_copy`'s output on the real header: the header's generator needs the stock images.
- `065ba3a`'s CONTOUR constants (2^-20, 512): the v0.35 review's cases were not run again here.
- The SHARC side of the loader (what the DSP does with a directory that has entries and no head, R-B2).
- Old projects loading: nothing in this diff touches a saved format; not exercised.
