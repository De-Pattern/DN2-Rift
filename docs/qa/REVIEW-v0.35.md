# Review of v0.35 KEEP

**This part is the review of `rc/v0.35` at `c012075`** (v0.35 KEEP, cut on top of v0.34 STEADY), against the
last released tag `v0.33` (`56a02d4`): fourteen commits. The first six had
`REVIEW-v0.34.md` (the STEADY pass, at `b81eee8`); this pass read the eight since: LIGHTER's two skips
(`8634e91`), the STEADY review's items taken (`1deeb59`), CONTOUR's rescue (`c733df7`), the manual (`ac7ad33`),
a slot whose frames fail their sum kept and NOT LOADED (`0821a59`), a load given up tried again (`647f217`), the
browser's unread +Drive and the handles (`9d4798f`), the manual's KEEP entry (`c012075`). The first review of
`rc/v0.35` (at `1fb1870`, the CHORUS tree that was released inside v0.33) is kept below, unchanged. This pass's
items are **K-A1, K-B1 ... K-B7, K-C1 ... K-C8, K-P1**, so they do not collide with it.

Reviewed 2026-11-30 by a fresh session, started at 01:34 UTC with no message, one minute after `rc/v0.35` moved.
By the task's rule the newest `rc/*` with no review is `rc/v0.31`, which is inside `REVIEW-v0.32.md`; `rc/v0.35`
had a review of another tree and nothing had read its last eight commits, so this pass took those (as the v0.33
re-cut's pass did).

**How it was done.** The Python side ran, with the stock OS 1.11, the Digitakt, Machinedrum and Monomachine
images: CONTOUR's unit tests (60 passed), the model (`contour/live.py`) and the DSP's program in the DSL's run
mode for the cases in `docs/qa/v0.35/keep_*.py`, and the build for its sizes (`dnfw mods apply`, preflight PASS
21/21, sha256 1d6ec425..., **not gated, not booted, deleted after**). **No SHARC emulator, no ColdFire emulator,
no C compiler for the ColdFire, no access to the bench repository** (this session has no tool to add a
repository; seventh review running): no gate or runner step, no cycle count, no screen, no feedback report.
Every C finding is *read*. Each item says *read*, *run* (the model) or *measured*. Steps are the DSL's, never the
unit's cycles. Nothing here is a gate result.

## K0. Fired a second time: the same commit

The task fired again at about 01:56 UTC with the build session's line: v0.35 KEEP, `rc/v0.35`, `c01207513`, the last
released tag `v0.33`, v0.34 gating on the laptop from `ac7ad33`, v0.35's diff `ac7ad33..c01207513`. `rc/v0.35`
has not moved and is the commit this report is on, and those four commits are inside the eight this pass read,
so there is no second pass (the charter: one pass a release). One thing follows from the line, *read*: which of
this report's findings are also in the v0.34 file now in its gate (`ac7ad33` has CONTOUR's rescue, LIGHTER and
the STEADY items; it has not the kept slot, the retry, the browser's words or `bootpoison`).

| finding | in v0.34 (`ac7ad33`) as well? |
|---|---|
| K-A1 (a list not read is a list not there), K-P1 (a list write that fails, unseen) | yes, and in every release that has the pools |
| K-B1, K-B3, K-C1 (the rescue: sounding voices taken at RATIO 0, the slow start, the watch's steps) | **yes**: `c733df7` is in v0.34 |
| K-C7, K-C8 (LIGHTER, ASSIGN's [YES], the combo) | yes; nothing found there |
| K-C3 (the handles left) | yes, the same nine lines |
| K-B2, K-B6, K-C2, K-C5 (the kept slot: its sum, no second read, the dead routines, NOT LOADED before the first load) | no: v0.35's (`0821a59`) |
| K-B4, K-B5 (the load tried again) | no: v0.35's (`647f217`) |
| K-C6 (the browser's words), K-C4 (`bootpoison`) | no: v0.35's |
| K-B7 (a take on PLAY's first step, 176 to 208 samples late) | the comment is v0.35's; the lag itself was not run here in either |
| the image's 1,099 bytes | v0.35's figure; v0.34 at `ac7ad33` was not built here |

None could harm a unit, so none is a reason to stop v0.34's gate. K-B1 is the one that ships in v0.34 as it is:
its notes and the manual say only a silent voice changes.

## K1. Headline

Nothing found that could harm a unit. **One thing could lose saved work, and is not new (K-A1, *read*, second
commit of this pass): a project's sample list that cannot be read once (the +Drive refusing, at power-on or at
LOAD) is treated as a list that does not exist.** The project gets the legacy pool or an empty one with no word,
its samples' frames stop being kept from new recordings, and the next change writes the wrong pool as its list.
It is in every release since the pools (v0.38 of the mod; every RIFT), so it is no reason to hold v0.35's gate;
it is the same mistake v0.35 has just mended twice one layer down (a slot's bad read, an unreadable +Drive
shown as empty). v0.35's two loader changes make a lost take less likely than v0.34 did, and one of them undoes
a promise the pools' design makes (K-B2: a slot whose frames changed plays silent once, then **as whatever is
there**).

What a player would meet, most important first:

1. **CONTOUR's rescue also takes voices that are sounding** (K-B1, *run*): with RATIO at 0, 33 of 48 low notes
   that v0.30's model plays are "rescued" 5 to 103 ms into the note; seven change by more than 10 dB (-33.7 to +15.5). The claim it ships
   on ("only a voice already silent changes") does not hold.
2. **The rescued note is there, and comes up slowly, every note** (K-B3, *run*, for the owner's ear): 47 to 80 ms
   into the note the median rescued voice is 28 dB under the same patch at FDBK 0. C1 with FDBK 80 is still
   silent after two seconds on four surfaces of four tried.
3. **A load tried again blanks every sample for the reload, ten seconds after a hiccup the player may not have
   noticed**, does not wait for a recording or a project change, and does not send again the one push that was
   in flight (K-B4, K-B5, *read*).

## K2. Findings

### A: could lose data

**K-A1. One failed read of a project's list is taken for "no list".** *Read*, not reproduced (no emulator), and
not v0.35's: `pools.c` as it has been since the pools came. `list_read()` (`pools.c:316-345`) tries both copies;
`copy_read()` (`pools.c:290-314`) answers -1 alike for a copy whose check fails and for a read the device
refused (`pl_rd() != 0`, `pools.c:198-201`, which is also what `BLK_READY` being 0 at that moment gives). When
neither copy comes back, `list_read` sets `valid = 0` (`pools.c:341`). From there, with nothing on the screen:
- at power-on every list is read once (`pools.c:756-757`); a list marked invalid there is no longer in
  `res_build()` (`pools.c:449-450`), so **its samples' frames are free room** for this session's recordings and
  LOAD TO PROJ;
- at a LOAD of that project `apply()` (`pools.c:598-609`) takes the legacy list instead, or, failing that, an
  **empty pool**, makes the project its owner (`pools.c:649`) and loads it. The player sees other samples in the
  project's slots, or none;
- the next change to the pool (an assign, a rename, a kept take) writes that wrong pool as the project's list
  (`write_owner`, `pools.c:663-669`), into copy 0 (`list_write`, `pools.c:394`: `valid` is 0), with a sequence
  above both (`pools.c:342`): whichever copy was good is now the older one, or is the one written over.
The superblock's read does tell the two apart (`sb_load`, "-1 the device refused": the pools are then switched
off for the session, nothing is written). The lists' read does not. Whether a +Drive read can fail once and work
the next time on the unit is not known here; S-B7 and C7 (both taken in this release) were taken on the footing
that it can. *Proposed, not compiled (about 1 h with an `emu_pools` case: one read refused at LOAD, the list
still there after):* `copy_read` returns -2 for a refused read; `list_read` leaves `valid` and `seq` as they
were on -2 and returns -2; `apply()` on -2 does not switch (the old pool stays, as when the OS did not keep the
project) and the page says so; power-on on -2 switches the pools off for the session, as a refused superblock
does.

### B: a player would meet it

**K-B1. The rescue takes moving voices at low notes with RATIO 0.** *Run*
(`docs/qa/v0.35/keep_contour_false_rescue2.py`: RESCUE off against on, 300 blocks): `live.py:73-74` calls a
voice stopped when z has moved less than 2^-12 a sample for 256 samples. A slow orbit does that near its crests
without having stopped. At the defaults it never happened (`keep_contour_false_rescue.py`: 160 cases, C0 to C2,
every surface, none; nor with SIZX and SIZY at 10, nor with GRIT full: 48 cases each, none). With RATIO 0 (a
quarter), notes 0, 12 and 24, FDBK 6 and 40: **33 of the 48 cases are voices that sound with RESCUE off and are
rescued all the same**, on every surface, at sample 256 to 4,928 (5 to 103 ms into the note). The tail after
against before: from **-33.7 dB** (EDGE, note 24, FDBK 40) to **+15.5 dB** (CHEB, note 24, FDBK 40); SINE at note
12 -22.7 and -28.5 dB; 13 of the 33 change by more than 3 dB, 7 by more than 10 dB; the largest difference
between the two renders is up to 1.27 of full scale. So `live.py:68-71`'s "only a voice already silent changes"
and the manual's line are not true with the ratio down below about C1, and a p-locked RATIO or a pitch LFO
reaches there from anywhere. The unit test that guards the claim (`test_v035_the_owners_patch_never_rescued`)
holds one patch at 36, 48 and 59. *Asked:* is 2^-12 for 256 samples measured against the slowest orbit the knobs
allow, or assumed? A fixed point repeats z exactly; a tolerance near float32's own step would tell the two apart
(K5 has the count, *run*: it does not; the number of samples is the thing to change, not the tolerance).

**K-B2. A slot whose frames really changed plays silent once, then plays what is there.** *Read*: v0.35 no
longer empties a slot whose frames fail their sum (`pools.c:920`), it marks it (`link.c:954`) and keeps its
entry. But the list's sums are written from `smp_pl_slot_sum()` (`pools.c:369`, `snapshot()`), which is 0, "not
known", for a slot the loader did not pass this load (`link.c:931-940`: `SSUM` is set only by `slot_done`'s good
path; at power-on it is zeroed, `link.c:2658`). The next write of the owner's list (`pools.c:924` on any change
to the pool, `pools.c:906` at a project change) therefore records **no sum** for the marked slot, the load after
that expects none (`pools.c:541`, `622`), gives the DSP whatever the frames hold, and the fill step
(`pools.c:836`) then records that as the slot's right sum. The header of `pools.c` promises "frames that changed
behind our back ... play as silence, never as a wrong sample"; after one list write that is no longer so. A bad
*read* is unharmed by this (the frames are right on the next load, as `emu_pools` case 10b shows); the case the
sums exist for is not. `emu_pools` has no case with the frames still wrong at the second load after a list
write. *A fix, not compiled here:* in `snapshot()`, a marked slot keeps the sum its list asked for:
`W_SUMS[k] = smp_pl_is_bad(k) ? smp_pl_expect(k, dir + 8 + 16 * k) : smp_pl_slot_sum(k);`.

**K-B3. A rescued note comes up slowly, on every note, and C1 with FDBK 80 stays silent.** *Run*
(`keep_contour_sweep.py`, `_onset.py`, `_rise.py`, `_seam.py`). The rescue does what S-B1 asked: of 528 cases
(eight surfaces at their defaults, notes 24, 36, 47, 48, 59, 60, eleven FDBK settings) 315 are rescued and 11
end under 0.001 RMS after 200 blocks; settled, a rescued B3 is within 0.6 dB of C4 in every case tried. What is
left:
- **Still silent.** After two seconds held: note 24 with FDBK 80 is at -63.4 dBFS on SINE, FOLD, RING and EDGE
  (rescued at sample 288 to 1,216, never comes up); RING at 36 with FDBK 80 is at -80.3 dBFS and is **never
  rescued** (its z never stands still, its output is silent). `test_v035_a_stalled_voice..._is_rescued` passes at
  0.001 RMS (-60 dBFS), and tries FDBK 3 to 6 only.
- **Slow.** `note_on` clears `rs` (`live.py:126`, `program.py:166`), so every note stalls again, waits its 256
  samples (5.3 ms; the rescue came at sample 256 to 1,184 in the sweep) and then builds from nothing. Between 47
  and 80 ms into the note the 315 rescued voices are at a median **-28.3 dB** against the same patch at FDBK 0
  (183 more than 20 dB under, 51 more than 40 dB). Within 6 dB of its settled level: SINE at 36, FDBK 20: 160
  ms; FDBK 80: 620 ms; RING at 24, FDBK 20: 1,170 ms; FOLD at 48, FDBK 80: 910 ms. A sixteenth at 120 BPM is
  125 ms. Above B3 the centred feedback is slow as well at high FDBK (C4, FDBK 80: 340 to 450 ms on SINE, FOLD,
  EDGE), so part of this is v0.33's own; below B3 it is on every setting that stalls, from FDBK 2.
  **For the owner's ear:** a bass line at C2 with FDBK 20 on SINE; the renders can be made from
  `keep_contour_rise.py` if he wants them (none attached: this pass changed no sound).
- **The seam where nothing stalls is as it was** (S-B2): at FDBK 80, B3 to C4 steps -27.0 dB on RING, -14.7 dB on
  FM, -12.6 dB on CHAOS; BITS at FDBK 4 steps +10.5 dB (`keep_contour_seam.py`).

**K-B4. The load tried again is a whole load: every sample blank until its entry is back, with no word.**
*Read*: `load_poll` (`link.c:1289-1293`) calls `smp_load()` ten seconds after any give-up that is not a
preview's. `smp_load` clears every overview and slice column (`link.c:1245-1248`) and its first range is the
directory page with all 128 entries zeroed (`K_BLANK`, `link.c:1349-1351`), so each sounding sample track stops
until the loader has walked back to its slot (the spans spare the frames, not the walk). In v0.34 a give-up on
one LIGATURE wiring edit or one settings push cost that push; in v0.35 it also costs a gap in every sample
track ten seconds later, mid-performance, and the pages say LOADING. How long the gap is was not measured (no
emulator). *Asked:* a give-up on a push (`K_WIRE`, `K_SETS`, `K_AREA`, `K_ENTRY` of a live edit) wants that push
again, not the pool; only a give-up inside a whole load wants the whole load.

**K-B5. The retry waits for nothing, and forgets the push it was made for.** *Read*:
- The retry fires on `smp_lstate == L_IDLE` alone (`link.c:1289`). The other two callers that start a load on
  their own wait: the +Drive command checks `smp_pl_busy()` (`link.c:2956`), the pools wait for
  `!rec_running()` and `smp_pl_idle()` (`pools.c:899-905`). Between a project change's steps and while a take
  records the loader is idle, so the retry can blank the directory under a running take, or load the old
  project's image half way through a switch. Nothing clears `l_retry_due` when another load starts, so a project
  loaded cleanly inside the ten seconds is loaded a second time.
- The comment (`link.c:1406-1408`) says the retry is so "the pushes that ride the loader ... are not stopped for
  good". The range in flight when the link gave up has already had its flag cleared when it was queued
  (`smp_sets_due`, `link.c:1044`; `wire_all`, `1053`; `wire_magic`, `1061`; a wiring's bit, `1069`; `area_push`,
  `1080`), and `smp_load` sets none of them: **the one push that failed is the one push not sent again**. If the
  magic after the wirings is the range that failed, the DSP has every wiring and no magic for the session.
  *A fix, not compiled:* at the give-up, `if (l_kind == K_SETS) smp_sets_due = 1; else if (l_kind == K_WIRE)
  wire_all = 1;` and the slice table's slot back into `area_push`.
- The gate's dead-link step shows a retry **starts** (`emu_waverider_menu.py:448-462`:
  `smp_lstate != 0`). Nothing shows the three-a-power-on cap, a retry that **succeeds** (the link back: the
  slots in, the wiring and the settings at the DSP), or a retry during a take or a switch. The feature's purpose
  has no test.

**K-B6. A slot NOT LOADED for its sum stays so until the project is loaded again.** *Read*: one bad read marks
the slot (`link.c:954`); nothing reads it a second time in that load, and the retry of K-B4 is for the link
only. The player sees NOT LOADED (good: S-B6's and S-B7's word) with no way to ask for another try short of
loading the project again or a power cycle. S-B7 proposed a second read before giving up; the cheaper form of it
now: queue the marked slots once more at the end of the same load. The manual should say what NOT LOADED means
and what to do (not checked: the manual's text was not read this pass).

**K-B7. A FLEX take on PLAY's own first step starts 3.7 to 4.3 ms after the step's note** (the build session's
own figure, `ship_gate.py:4560-4561`: 176 to 208 samples, outside DN2 mk2's 144, so mk2's `flexlag0` step was
left out). Not run here. It is a number a player hears as a flam on a loop's downbeat, it is recorded only in a
comment that points at `docs/qa/TAKEN-v0.35.md`, which is not in the tree (the first pass's is
`TAKEN-v0.35-first.md`), and it has no gate step at the value it does meet. *Asked:* is 176 to 208 the frame's
own period (one or two blocks plus the link) or something that can be taken out? A step that holds it at 208
would at least stop it growing.

### C: untidy, slow or fragile

**K-C1. The rescue's watch is paid by every CONTOUR voice.** *Run* (`keep_contour_steps.py`, the DSL's steps a
held block, RESCUE on against off): **+74** with FDBK 0 and +71 above B3 (the per-sample test of `wa`,
`program.py:421`, on voices that are never watched); **+524** (12,027 to 12,551, 4.4 %) at or below B3 with FDBK
up until rescued, and for a voice that never stalls (the owner's patch) for as long as it sounds; +459 once
rescued. See K5.

**K-C2. `smp_pl_bad_fix()` is dead** (`link.c:2786-2799`, its `extern` at `pools.c:130`; `smp_pl_bad_any` at
`link.c:2782` and `pools.c:129` too): nothing calls them since `0821a59`. The image has 1,099 bytes to spare.

**K-C3. The handles are not all out.** *Read* (`git grep`, names not repeated here): `9d4798f` says "every tester
handle out of comments and docs"; nine comment and docstring lines in eight files still carry one:
`src/dnfw/organ/live.py:413, 421, 435`, `src/dnfw/perc/program.py:471`, `src/dnfw/sampler/machines.py:235`,
`src/dnfw/sampler/program.py:2263`, `test/test_libtree.py:104`, `test/test_organ_program.py:171`,
`docs/mute-research.md:69`. (The credits in README, FIRMWARE.md, the manual and past announcements are the ones
`TAKEN-v0.34.md` leaves to the owner.) The commit's sweep covered `csrc/`, `scripts/` and most of `docs/`.

**K-C4. `bootpoison` has one seed and no control that fails.** *Read* (`ship_gate.py:705-718`,
`emu_boot_check.py:88-97`): stock is booted the same way, which shows the poison does not break a good boot. The
charter asks each step for a negative control that fails: the build it was written for (DN2 mk2's pulled one),
or a routine that reads its RAM before writing it, is not in the step. Seed 1 only.

**K-C5. NOT LOADED also names the moment before the first load.** *Read* (`smp_page.c:1124-1125, 1158`): a named
slot with `smp_lstate` idle and no overview says NOT LOADED; at power-on, between the page being drawn and the
RAM check ending (up to four seconds on a dead link), that is every named slot. Before v0.35 it said EMPTY
there, which was worse; LOADING would be right while a first load is still owed.

**K-C6. The browser's three words, one unreachable order.** *Read* (`smp_page.c:2345-2348`): inside a folder an
unreadable +Drive still says EMPTY FOLDER (the folder test comes first). If the folder list can be shown while
`smp_lib_state` is -1 or 0, that is C7 again one level down.

**K-C7. LIGHTER's idle pass now writes sixteen words every frame** (`rectrig.c:899-908`) where v0.31 to v0.33
returned at once: right (the fix), and its `flexcore` check has both values (50 then 90). Not counted: no
ColdFire emulator. The slide smoother's skip (`slide.c:314`) was read against every writer of `sl->n`
(`slide.c:119, 274, 299, 347`): each sets or clears its bit; nothing found.

**K-C8. ASSIGN's [YES], the combo in the poll, the question's width** (`rec.c:1995-2001`, `735-745`,
`smp_page.c:3006-3007`): read against S-B3, S-B4, S-B5; 23 characters at most on both lines; `combo_poll` opens
once a hold and not over a question or NAME; nothing found. Not seen on a screen.

## K3. Time and memory

*Measured* on the scratch build (not gated): no cycle count (no SHARC emulator).

| | v0.33 (8c9a77f) | v0.34 STEADY (b81eee8) | **v0.35 KEEP (c012075)** |
|---|---|---|---|
| DSP upload, unpacked, of 1,048,575: bytes to spare | 1,191 | 4,739 | **4,523** (1,044,052) |
| the image, of the 2 MiB upgrade buffer: bytes to spare | 1,301 | 1,604 | **1,099** (2,096,053) |
| CONTOUR, the DSL's steps a held block, C3: FDBK 0 / FDBK 4 | not run | 12,024 / 12,027 (RESCUE off, this tree) | **12,098 / 12,551** (12,486 once rescued) |

**The image is the tight one now: 1,099 bytes**, 505 fewer than STEADY, the least since v0.27 (796). The
preflight refuses a file that does not fit, so this cannot reach a unit; it can stop a release. K-C2's dead
routines are the first bytes to take back.

## K4. What nobody asked

**The subsystem taken: saved data and project changes** (in turn after the STEADY pass's link and loader),
*read* from the player's seat: `csrc/sampler/pools.c` (the lists and their two copies, `copy_read`,
`list_read`, `list_write`, `snapshot`, `res_build`, `apply`, `write_owner`, `pl_boot`, `smp_pl_poll`), and
`link.c`'s sums and marks that feed it. The first commit of this pass had the poll, the snapshot and the owner's
write; the second added the lists' read and write, the superblock and `apply` (K-A1 came from there). Not read:
`erase.c`'s ERASE MOD DATA, the OS's own project file and what RIFT adds to it (the machines' saved bytes, the
lock store's third record), a project from an older RIFT loading. Not played: no emulator. **Next in turn: MACHINE SEL and the machine pages.**

- **Does stock have this?** No: stock has no samples, so the lists, their two copies and the sums are ours. The
  nearest stock thing is the project's own save, which is all-or-nothing and says so; ours is silent (below).
- **Measured or assumed?** `pools.c:887`'s half second "for a NEW that may follow" and `pools.c:903`'s six
  seconds before "whatever still runs is cut" are constants with no measurement beside them in the file. The six
  seconds cut a take that is still being written at a project change; what the player loses when it is wrong in
  the safe direction is six seconds of a frozen pool at every LOAD while a recorder trig runs. *Asked:* how long
  does the longest legitimate job (a 48 s take's store) take on the model, against 9,000 periods?
- **What fails with no sign?** K-A1 above (a list not read is a list not there). **K-P1 (B, *read*): a list that cannot be written is tried again on every poll,
  for ever, with nothing on the screen.** `write_owner` returns -1 and leaves `dirty` set (`pools.c:663-674`);
  `smp_pl_poll` calls it again the next time round and returns (`pools.c:924-927`), so the fill step below it
  never runs either. On a +Drive that refuses writes the player's pool changes (an assign, a kept take, a
  rename) are in the image and in no list, the pages look saved, and the next project change or power cycle
  brings the old list back. No counter the page reads, no backoff, no word. K-B2 is this subsystem's other
  silent one.
- **What was never tested?** The lists' cases in `emu_pools` are the build session's own; this pass found no
  case for: a read the device refuses (K-A1; `emu_pools.py` was searched for one, not read whole), a write that
  fails (K-P1), frames still wrong at the second load (K-B2), a retry during a switch (K-B5).
- **Power loss**, *read*: a list goes into its older copy, parts first, header last (`pools.c:412-416`), and a
  failed write marks only that copy (`pools.c:417-420`); the reader takes the newer header whose parts check
  (`pools.c:327-339`). Nothing found there. The superblock's two copies likewise (`sb_load`).
- **An unsaved project** (`ACTIVE_PROJECT` -1): `write_owner` writes no list for it (`pools.c:665`), so its pool
  is the image's directory alone, and a LOAD replaces that directory (`apply`). *Asked, not answered here:* is a
  take kept IN POOL in a project that was never saved then in any list at all, and are its frames still kept
  from the next recording? The first pass's "buffers emptied at a project change with no question" is the same
  moment for the buffers; this is it for the pool.
- **A simpler way?** One "this slot again" list for the loader would serve K-B5's lost push, K-B6's second read
  and the retry, in place of a whole load.
- **The users' reports.** Not read: the bench is out of this session's reach (seventh review running), so no
  complaint is named here with its cause and none is listed as unexplained. **This is the charter's part the
  reviews have never done.**

## K5. Optimizations

None done: nothing here fitted the pass with its proof (no SHARC emulator to hold the DSP to a changed model).
Proposed:

1. **The watch once a block, or for the note's first blocks only** (K-C1). The stall comes at the note's start
   in every case found (rescued by sample 1,216 at the latest). Watching the first 64 blocks of a note gives the
   524 steps a block back to every voice that never stalls, the owner's patch among them, after 43 ms; a voice
   that stalls later (a knob turned into it) would need the watch armed again by a change of FDBK or pitch.
   Size: 1 h with the tests. The +74 on unwatched voices goes with a second loop body, which costs upload bytes
   (4,523 to spare): not worth it alone.
2. **Not the tolerance** (K-B1), *run* (`docs/qa/v0.35/keep_contour_tol.py`): a smaller tolerance does not tell
   a stall from a slow orbit. Of 94 voices silent with RESCUE off (128 cases at the defaults) and 48 cases at
   RATIO 0:

   | RESCUE_TOL | silent voices rescued, of 94 | sounding voices rescued, RATIO 0 |
   |---|---|---|
   | 2^-12 (as shipped) | 93 | 33 |
   | 2^-16 | 90 | 30 |
   | 2^-20 | 84 | 12 |
   | 2^-23 | 77 | 3 |

   *Proposed, not built (1 to 2 h with the tests; the owner's ear for the low notes):* the count, not the
   tolerance: z still for one whole period of the slower of the two oscillators, and never fewer than 256
   samples (`RESCUE_N` from `ix` and `iy`, once a block: no step in the sample loop). A fixed point outlasts any
   period; a slow orbit moves inside one. The cost is a longer wait before a true stall is rescued at low
   notes (a period of C1 at RATIO 1 is 1,468 samples, 31 ms). Not tried here: whether it clears all 33.
   `keep_contour_false_rescue2.py` and `keep_contour_sweep.py` are the two sets to hold it to.

## K6. For the build session

1. K-B2: `pools.c:369`, the marked slot's sum kept (one line), and an `emu_pools` case: frames still wrong after
   a list write, still silent.
2. K-B5: `link.c:1289` wait for `!smp_pl_busy()`, no take running, no store running; clear `l_retry_due` in
   `smp_load()`; put the failed range's flag back at `link.c:1409`.
3. K-B4: retry the push, not the pool, when the give-up was a push's.
4. K-B1: the count from the note's period (K5, 2); a test at RATIO 0, notes 0 to 24, RESCUE on equal to off
   wherever off sounds.
5. K-B3: the rescue test's floor (0.001) against FDBK 0's level, and FDBK 20 and 80 in it; the manual's line for
   C1 and the slow start.
6. K-C2: `smp_pl_bad_fix`, `smp_pl_bad_any` and their externs out.
7. K-C3: the nine lines.
8. K-B7: `ship_gate.py:4561` names a file that is not there; the lag as a step at its own bound.
9. K-C4: a second seed and a control that fails for `bootpoison`.
10. K-P1: a failed list write counted, backed off, and said.
11. K-A1: a refused read kept apart from a failed check in `copy_read` / `list_read` / `apply`, and its
    `emu_pools` case. Grade A: for the owner's line in the usual report.

## K7. Not checked

- No gate step, no runner step, no emulator of either core: every C item is read; no screen was seen; no cycle
  count. The DSP was held to its model only by the unit tests that ran (CONTOUR's 60).
- The bench's feedback reports: not reachable.
- The manual's and the site's text (`gen_rift_manual.py`, `site/`), `emu_settings.py`'s and
  `emu_coupled_flexlag.py`'s changes: not read.
- `fascia.asm` and the generated JSON: not read (the model and the DSL program were; the unit tests hold the
  one to the other in run mode, not the assembled code).
- K-B4's gap in milliseconds, K-B7's lag: not measured here.
- The scratch build was made for its sizes and preflight only: not gated, not booted, not kept.

---

# The first review of v0.35 (`rc/v0.35` at `1fb1870`, 2026-11-29), unchanged

The frozen source `rc/v0.35` at `1fb1870`, against the last released tag `v0.30` (`3e8ba58`): twenty-eight
commits. v0.31 to v0.34 had `REVIEW-v0.32.md`, `-v0.33.md` and `-v0.34.md`; this pass read the five since
`rc/v0.34`: CHORUS and CONTACT once a block a track and CHORUS's line cleared after a gap (`e5120dc`), the mono
chorus without WID (`75a64b5`), the browser's DELETE question (`570ee0a`), SMEAR's turn (`f030605`), and fair
turns switched off (`1fb1870`). Reviewed 2026-11-29 by a fresh session, started with no message: `rc/v0.35`
was the newest `rc/*` with no review.

**How it was done.** The Python side ran, with the stock OS 1.11, the Digitakt, Machinedrum and Monomachine
images: the build (`dnfw mods apply`, preflight 21/21; added in this pass's second commit), the unit tests of
CHORUS, CONTACT and fair turns (109 passed), and the DSP's programs in the DSL's run mode (the model the SHARC
runner holds the unit's code to) for the cases in `docs/qa/v0.35/`. **No SHARC emulator, no ColdFire
emulator, no access to the bench repository** (this session's GitHub scope is the public
repository only; fourth review running): no gate or runner step, no cycle count, no screen, no feedback
report. Each item says *read*, *run* (the model) or *measured*. Steps are the DSL's, never the unit's cycles.
Nothing here is a gate result.

## 0. Fired a second time: the same commit

The task fired again at 06:04 UTC with the build session's line: v0.35, `rc/v0.35`, `1fb18705`, the last
released tag `v0.30`, v0.31 skipped, v0.32 and v0.33 in their gates, v0.34 folded into v0.35. `rc/v0.35` has
not moved and is the commit this report is on, so there is no second pass (the charter: one pass a release).
The line agrees with the base and the diff this pass took. One thing follows from it, *read*: which of this
report's findings are also in the files now in their gates.

| finding | in v0.32 and v0.33 as well? |
|---|---|
| B1, B3, C3 (`once_a_block`, the line's clear, `BLOCKS`) | no: v0.35's |
| C1 (the LOOSE check, the control), C2's manual word, C4 (the DELETE question) | no: v0.35's |
| B2 (the FX voice is the one an overload leaves out, never stolen) | yes: CONTACT in v0.32, CHORUS too in v0.33 (neither has turns) |
| B4, B5, B6, C6 and section 4's list (the recorder and FLEX) | yes, and in every release that has the recorder |

None could harm a unit, so none is a reason to stop a gate.

## 1. Headline

Nothing found that could harm a unit. One thing touches saved work and is not new: **the recorder says
SAVED whatever the +Drive answered** (B6; raised as C8 in v0.33 and v0.34, regraded).

Of this release's own changes, one makes an overload worse than v0.34's did:

- **B1. A CHORUS voice the guard leaves out for one block comes back with its delay line wiped, and pays
  for the wiping on that block.** v0.35's "cleared after a gap" cannot tell a new note after a pause from a
  voice the guard skipped for 0.67 ms. *Run:* one block left out, the wet is 34 dB down for the next nine
  blocks (control without the clear: +0.5 dB), and the block it comes back costs 19,171 steps where a block
  costs 6,863: 2.8 times, on the block straight after the DSP was found full. A three-line fix (clear only on
  a note's block) is on this branch as a patch, its unit tests green. **Renders for the owner's ear.**
- **B2. Under an overload the effect track is the voice that goes.** With turns off the same voice waits
  every block, and a CHORUS or CONTACT voice whose trig is past its LEN is that voice (*run*). It is never
  stolen, so it is silent for as long as the overload lasts; CONTACT's THRU is the cheapest thing on the DSP.
- **B3. TRIG ON: a retrigger's sweep restart is lost** when the old slot is walked first (*run*).
- From Part 2 (FLEX and the recorder, *read*): **B4. a recorder trig's take ignores the pattern's scale**
  (v0.52 fixed the manual recorder only); **B5. R.LEN 1 above 150 BPM is refused, and the reason shown is NO
  ROOM**; B6 above.
- DSP code as assembled: **172 bytes smaller than v0.34 as reviewed**, 56 larger than v0.33; **1,135 bytes of
  the DSP upload to spare** (v0.33: 1,191) (*measured*).

## 2. Findings

**B1. One block left out wipes CHORUS's line, and the wipe lands on the overloaded block.** *Run:
`docs/qa/v0.35/chorus_gap.py`.* `src/dnfw/chorus/program.py:166-196`: `once_a_block` clears the line
(4,100 words of DDR) whenever the track did not render the block before. CHORUS runs under the guard
(`fascia/program.py:3943-3947`: "never stolen: left out of a block, the effect is tried again the next"), and
a block left out is a block not rendered. So the guard's mildest act, one block skipped, now also empties
the delay.

| CHORUS all wet, FB 100, a steady tone; left out on block 300 only | blocks 301-309 | 310-329 | the block it comes back |
|---|---|---|---|
| v0.35 | **-34.3 dB** | -1.3 dB | **19,171 steps** (a block: 6,863; the clear: 12,306) |
| control: the clear skipped | +0.5 dB | +0.3 dB | 6,866 steps |
| the patch (clear only on a note's block) | +0.5 dB | +0.3 dB | 6,866 steps |

Two harms. The player hears the wet drop out for the delay's length instead of one 32-sample hole. And the
guard lets the voice back in on what it cost last time (`grow=2`), while its first block back now costs 2.8
times a block in the model's steps, more on the unit where every DDR word waits on memory: the block after
an overload is the worst one to add 4,100 writes to. Under a held overload it repeats each time the voice
returns. Not measured: the cycles, and whether the frame then runs over (the runner's fstress with a CHORUS
track would say).

The v0.33 review's B3, which this change answers, was a new note playing what the line held when the voice
stopped. **The fix** (`docs/qa/v0.35/clear_on_a_note_only.patch`, three lines in `once_a_block`): clear when
the track did not render last block **and this block has a note**. `test_a_gap_in_rendering_clears_the_line`
and the other 24 CHORUS tests pass with it; `fascia.asm` must be regenerated and the runner asked. Missing
test either way: a voice left out one block with no note (the script's case).

The same clear is also on every first note after a pause in ordinary playing (+12,306 steps on a trig
block, the heaviest block there is). `rcost`'s new CHORUS line starts from silence, so the gate does see
that one; what it reports against the limit was not available here. Spreading the clear, or clearing only
the span the taps can reach, is the saving if it is tight (proposed, section 5).

**B2. The effect is the first thing an overload takes, and it stays out.** *Run (the real `mnm_ages` via
`test_fair_turns._run`): SILT and FASCIA held, CHORUS on a trig past its LEN: left out 2, 2, 2, 2, 2, 2 (the
CHORUS slot); CHORUS in slot 0, the others struck later: 0, 0, 0, ...* Read: a slot whose note-off has come is
"released" and sorts behind every held voice (`perc/program.py:153-159`, `:230-233`); CONTACT and CHORUS are
never stolen (`fascia/program.py:3937-3947`). v0.35 turns the turns off, so the voice at the back waits on
every block of the overload. For an instrument voice that ends in a steal after 43 ms; for an FX voice it
does not end: the track's effect, or with CONTACT the external input itself, is gated off block by block
until the load drops, then (B1) comes back with an empty line. Questions nobody asked:

- An FX voice's "released" means nothing (it sounds for as long as its source does). Should CONTACT and
  CHORUS sort as held, or first? They are what a player notices going.
- CONTACT's THRU costs almost nothing (not measured here: `rcost` has no CONTACT line that this pass could
  run). Leaving it out buys no time. Should it be under the guard at all?
- The CPU mark is set only for a slot whose last cost was 8,000 cycles or more (`guard.py:666-680`,
  `AUDIBLE_COST`). If CONTACT's block is under that, an input cut by the guard shows **no mark**. Read, not
  measured: the runner knows CONTACT's cycles.

**B3. TRIG ON: the new note's restart is dropped when the old slot renders the block.** *Run:
`docs/qa/v0.35/chorus_trig.py`: two slots on one track, the second struck on block 100, TRIG ON; the DSP's
output against live with the restart on block 100, on 101, or never.* Old slot walked first: equals "never".
New slot first: equals "on the note's block". `chorus/program.py:196`: the slot that finds the track
rendered is silent and its `trig` is spent; the restart lives in `render` (`:316-325`). So with VOICES above
1 on a CHORUS track, whether a note restarts the sweep depends on which slot the allocator gave it. The new
unit test (`test_two_slots...`) runs with TRIG at its default and gives live no restart, with the comment
"lost on its block": it asserts the loss. At VOICES 1 (the start value when picked) it cannot happen. Fix: the
silent slot keeps the restart owed (`pending`, CONTACT's unused word) for its first rendered block.

**B4. A FLEX recorder trig's take is counted in 1x sixteenths whatever the pattern's scale.** *Read; not
played.* `csrc/sampler/rectrig.c:396-397`: `frames = steps * frames_a_step()`, and `frames_a_step` (`:169-175`)
is 48,000 x 60 / 4 / BPM. `rec.c:199-216` carries v0.52's fix for the manual recorder ("at 2x, 64 steps took
twice the pattern's 64") by reading the pattern's scale; `rectrig.c` has no such read (no `122202`, no
ticks). So on a 2x pattern R.LEN 16 records 32 of the pattern's steps and MAX records two passes; at 1/2x,
half. `rt_late` (`:533-537`, the one-tick delay) is 1x too. `emu_rectrig.py` has no scale case. To confirm:
that harness with the pattern's scale byte at 2x and the take's frames read.

**B5. A take under a tenth of a second is refused, and the page says NO ROOM.** *Read.* `rectrig.c:406`:
`frames < 4800u` shares `refuse(track, 3)` with a real lack of room. A sixteenth is 720,000 / BPM frames: under
4,800 above 150 BPM. So R.LEN 1 on a recorder trig records at 150 BPM and never above it, and "REC REFUSED:
NO ROOM" (`smp_page.c:3131`, `:3267`) sends the player to unload samples. Is 0.1 s measured or assumed? The
comment gives no reason; the manual recorder has no such floor (`rec.c:193-217`). Either the floor goes (32
frames is the DSP's unit) or it gets its own word.

**B6. SAVED is shown before the store has run, and whatever it answers.** *Read; C8 in the v0.33 and v0.34
reviews, not recorded as taken or declined; regraded because it is about saved work.*
`smp_page.c:3408-3411`: with the DSP's state 3 the box says "SAVED n" unless `smp_rs_last == 2`. `link.c:2532-2601`:
`smp_rs_last` is the **last store's** result, set only when a store ends; the new take's store is queued
behind naming and has not begun when the line is drawn. Ways a take is not on the +Drive with SAVED on the
screen: the queue of eight is full (`:2523`, dropped, no word); no directory or store (`:2545`, dropped,
`smp_rs_last` left at the take before's 1); the library refused for a reason other than full (`:2561`, 3);
a read or write failed part-way (`:2581-2587`, 3); the end failed (`:2600`, 3). Only "full" is told. Whether a
take that stayed in the pool survives a power cycle by another road was not traced. The line should be the
store's own result for that slot: nothing until it ends, then SAVED, +DRV FULL, or NOT SAVED.

**C1. The gate lost a check and gained none for what v0.35 promises.** *Read.* `sharc_waverider_m5.py:5377-5378`:
mixcut's K3 LOOSE line is now made only while `FAIR_TURNS` is on, so it is gone. The manual's v0.35 line says
the last voice "is stopped cleanly; the others play whole". `guardmark`'s STEAL half holds the first half for
one held voice; nothing on LOOSE asserts the second (per track: blocks heard, and that exactly one was
stolen). `test_fair_turns.py:50-58`: with turns off the test and its control (`:61`) assert the same thing, so
the control controls nothing.

**C2. "Stopped cleanly."** *Read.* `guard.py:686-700`: a voice left out has its buffer zeroed from the block's
first sample, no ramp, 64 blocks before it is stolen. The stop is a step from wherever the waveform was.
v0.34's B3 asked whether a hole should have a ramp; the owner chose the stop, the question of its edge is
still open. A 32-sample ramp down from the buffer's last sample costs no engine time (proposed).

**C3. `BLOCKS` is a bare number in three files.** *Read.* `chorus/program.py:43`, `contact/program.py:36`,
`sampler/program.py:133`: 0x2DE118, "block_count.asm's counter", with nothing tying it to `block_count.asm`
or `dsp.py`. If the counter's word moves, CHORUS and CONTACT either never render twice or always think they
have: silence on every FX track, and only the runner would say. One assert in `dsp.py` beside `COUNT_DM`.
Likewise `CONTACT_RB_DDR` (`dsp.py:267`): sixteen words at `CONTACT_DDR + 0x80` with no assert that they end
inside the room; never initialised (harmless: a word equal to the counter on a track's first block is one
silent block in 2^32).

**C4. The DELETE question.** *Read; no screen here.* `smp_page.c:2433-2435`: right, and it answers v0.34's B5.
"UNLOAD 127" beside "SELECTED?" in the 59-pixel panel has not been looked at on a screen by this pass, and
no gate step draws it (`SELECTED` appears in no harness but `emu_drive_nest.py`'s MOVE). The menu row itself
still reads DELETE.

**C5. The record.** `docs/qa/` on `rc/v0.35` still ends at `TAKEN-v0.29.md` (fourth review to say so). The
commit messages do name what was taken, which is most of it: v0.34's B1, B2, C1, C2, C4 (`a107040`), B5
(`570ee0a`), C3 (`f030605`); v0.33's B1 and B3 (`e5120dc`), C5 (`75a64b5`). **Not in any commit, and nowhere
declined: v0.34's B6 (SELECT UNUSED does not look in the Sound Pool), C7 (a +Drive that did not answer
reads EMPTY), C8, C9, C10; v0.33's C1 and C8 (B6 above).**

Read or run and found sound, no finding: `once_a_block` for two slots, both walk orders (*run*: one chorus a
block, bit-equal to live; the test's own case passes); the room's word 14 is free (asserted) and is written
after `track_init` clears the room; CONTACT's word is stored before its render. WID out of the mono chorus:
`_wid` is the old lines moved, nothing in mono reads `wid`, `A`, `B` (`mfx2/chorus.py`), and kittito's
reference outputs still hold (*run*: the unit tests' sha256 cases pass). `FAIR_TURNS` off: `mnm_ages` is back
to v0.33's 1,566 steps with nothing of ours (*run*), `LASTSKIP` is neither written nor read, the turns' code
is whole behind the switch (the owner's backup rule), `guard.END`'s assert (v0.34's C4) is in. SMEAR's turn
is behind the same switch. The manual's v0.35 entry says what the code does, B1 and C2 apart. Commits all
signed De-Pattern; no owner's name in the diff.

## 3. Time and memory

No cycle count (no SHARC emulator). The file was built in scratch for its sizes only (sha256 f31d60b5...,
**not gated**, deleted after) and checked with `dnfw preflight` (PASS, 21/21).

| | v0.33 (`8c9a77f`) | v0.34 (`165d333`) | v0.35 (`1fb1870`) |
|---|---|---|---|
| our DSP code as assembled (`sharc_code.json`'s parcels, the ledger's count), *measured* | 190,264 | 190,492 (190,524 at `a107040`, the review's fixes in) | **190,320** (perc 9,296, smp 24,232, fascia 144,964, smear 6,848, mverb 3,712) |
| `mnm_ages`, steps a block, nothing of ours / sixteen of ours held, *run* | 1,566 / 6,718 | (turns: +151) | **1,566 / 6,718** |
| DSP upload, unpacked, of 1,048,575: bytes to spare, *measured* | 1,191 | not built | **1,135** (1,047,440) |
| the image, of the 2 MiB upgrade buffer: bytes to spare, *measured* | 1,301 | not built | **1,301** (2,095,851) |
| CHORUS, steps: a block / its first block / the block after one left out, *run* | | | 6,863 / 19,274 / **19,171** |

perc and smp are v0.33's again (the turns off). fascia is 56 bytes up on v0.33 as frozen: `once_a_block`
twice, the line's clear and v0.34's MARK and NaN changes, less WID's 254. So the 254 bytes `75a64b5` gave back
are spent again in the same release: the upload has 56 bytes less to spare than v0.33's, and 1,135 is about
five of CHORUS's `once_a_block`.

## 4. What nobody asked

**The subsystem: FLEX and the recorder** (next in turn after the sampler's lists; the bench could not be
read, so not chosen by the users' reports, and "each complaint with a cause" is **not met, again**).
**Read, nothing played, and only part of it**: `rec.c:1-360` and `:703-850` (the commands, R.LEN, THRES, the
poll), `rectrig.c:1-175`, `:321-450`, `:529-627`, `:662-726` (a trig's take, its refusals, the audio interrupt's
step watch, the room planned), `rec.c:520-568` (FUNC + YES), `link.c:2510-2604` (a take's store), `smp_page.c:3121-3270` in part and `:3376-3420` (the status box).
**Not read:** the trim and naming screens, MUTE/BUS, FLEX REC's knobs, the DSP's
recorder and FLEX's voice (`sampler/program.py`), QREC's boundaries beyond `rt_frame`. Next in turn: the rest
of this, then the link and the loader.

B4, B5 and B6 above are from it. Also:

- **One take at a time, for all eight buffers** (`rectrig.c:385-390`): a trig while any buffer records is
  refused, BUSY. Two FLEX tracks with a trig on step 1 and R.LEN the pattern's length: the second never
  records, every pass. The Octatrack, whose way this follows, records its recorders at once. A limit of the
  DSP's one recorder, stated nowhere in the manual that this pass found (`gen_rift_manual.py` has no line
  on it).
- **A refusal is seen only on that track's FLEX REC page, for three seconds** (`smp_page.c:3266`). On any
  other page a trig that did not record leaves the old take playing and no sign. What can never be seen.
- **A second YES while the last take is still saving does nothing and says nothing** when the RECORDER was
  closed during the take and opened again (`rec.c:259-262`: a silent return; the box still offers YES).
- **Takes are gone at a project change or a power cycle** (`rectrig.c:29-31`, by design), **and nothing asks
  first**: `rt_poll` (`rectrig.c:666-674`) empties every buffer when the project changes, and `pools.c` names
  no routine of the buffers'. Stock asks before it discards an unsaved project; a buffer with a take that
  was never saved (FUNC + YES) goes without a word.
- **FUNC + YES with no empty slot, or while a take is armed or recording, says NOTHING TO SAVE**
  (`rec.c:536-544`, `smp_page.c:3262-3263`): there is something to save; the reason is the pool or the
  recorder. (C6.)

*The questions.* **Does stock have this, and is ours weaker?** Stock has no recorder on this instrument; the
DT2's and the Octatrack's are the measure: ours has one recorder for eight buffers, and its SAVED is not a
result (B6). **Measured or assumed?** The 0.1 s floor (B5), the one-second NO LINK, the 20 s save watchdog,
0.4 s for YES YES: none carries a measurement in its comment. B5's floor triggers on every R.LEN 1 trig above
150 BPM. For the diff: "a gap" as one block (B1) was assumed to mean a pause; it triggers on every guard
skip. **The first five minutes** with CHORUS: pick it (VOICES 1), a note, the wet fades in over 64 blocks
(kittito's start-up, as the Monomachine); with a busy pattern beside it, B2 and B1. **What can never be
seen:** B2's unmarked input cut, B6, a refused trig off its page. **Never tested because its author wrote the
test:** B3's test asserts the loss; B1's gap test has a note on the block it comes back, the only case where
clearing is right. **A simpler way:** B1's patch is the smaller rule. For B2: FX voices out of the order
(always first) removes a case instead of adding one.

## 5. Optimizations and renders

**Done as commits: none.** The SHARC code is generated and this session cannot assemble or run it; the one
fix written is a patch (`docs/qa/v0.35/clear_on_a_note_only.patch`: no bytes or cycles claimed; in the model
it takes 12,306 steps off the block a skipped CHORUS voice comes back on).

Proposed:

1. The line's clear, when it is wanted (a note after a pause): only the words the taps can reach at the
   track's DEL and DEP, or 512 words a block over eight blocks under kittito's start-up fade. Up to 12,306
   steps off the heaviest trig block. An hour, with the runner.
2. A ramp at the edge of a left-out block (C2): 32 multiplies once, no sound touched otherwise.
3. Standing: `track_init`'s clear in runs (v0.33), the voice order's sort and SMEAR's scan (the ledger).

**For the owner's ear** (sent with this review's message; made by `docs/qa/v0.35/chorus_gap_render.py`): three
one-second WAVs of the DSP's CHORUS program, a two-note tone, MIX 100, FB 100, the voice left out for one
block every 0.1 s: never left out; v0.35 (the line cleared each time); the patch (the line kept). They are
the model's output, not the unit's.

## 6. For the build session

- `chorus/program.py:183-185`: the clear only on a note's block (B1; the patch). A unit case: left out one
  block, no note. A runner case: a CHORUS track in fstress or mixcut, its frame after a skip.
- `perc/program.py:230-233` or the walk: FX voices not "released", or first in the order; CONTACT's cost
  against `AUDIBLE_COST` for its mark (B2). The owner's ear decides the rule.
- `chorus/program.py:196`: the silent slot keeps its restart owed (B3); the two-slot test with TRIG ON.
- `rectrig.c:397`, `:535`: the pattern's scale, as `rec.c:204-216` (B4); a scale case in `emu_rectrig.py`.
- `rectrig.c:406`: the floor gone or its own word (B5).
- `smp_page.c:3408-3411`, `link.c:2523`, `:2545`: the take's own result on the line (B6).
- `sharc_waverider_m5.py:5377`: a LOOSE check for v0.35's rule (C1). `test_fair_turns.py:61`: a control
  that differs.
- `dsp.py:173`, `:267`: asserts for `BLOCKS` and `CONTACT_RB_DDR` (C3).
- A screen of "UNLOAD 127 / SELECTED?" in a gate step (C4).
- `rec.c:536-544`: FUNC + YES's two other reasons their own words (C6); a question, or at least a line, before
  a project change empties buffers never saved.
- `docs/qa/TAKEN-v0.30.md` to `-v0.35.md` (C5).

## 7. Not checked

- **The bench's feedback reports**: no access from this session. No recurring complaint is named or
  explained here.
- **Part 2**: read only, nothing played, and the parts section 4 lists as not read.
- Anything that needs the SHARC or ColdFire emulator: every gate and runner step, cycles (B1's cost on the
  unit, CONTACT's and CHORUS's against the guard's thresholds), the guard's real choice of voice, the
  screens, B4 on `emu_rectrig`.
- The build's file was made for its sizes and preflight only: not gated, not booted, not kept.
- The regenerated `fascia.asm`, `perc.asm`, `smp.asm` against their programs: the runner's to say.
- The 23 commits before `rc/v0.34` were not read again; the manual and the site beyond the v0.35 entry.
- How it sounds on the unit.
