# Release review: v0.62-t19 (`rc/v0.62-t19`, `e427d5a7`)

Reviewer's pass of 2026-12-29 (01:50 UTC), before the gate. Advisory: the build session decides every item.

**How it was done: by reading, with three small runs.** No message from the build session reached this run, so the rc was
taken by the task's rule: the newest `rc/*` with no review. The tag `v0.62-t18` is a release commit on `main`; the diff read is
`rc/v0.62-t18` (`51471404`) `..` `e427d5a7`: 22 commits, 47 files. This session has no stock firmware, no emulator, no selas and
not the bench repository (the users' reports were read from QA's assessment of 2026-12-28 and `TAKEN-v0.62-t19.md`, by id).
**No gate step and no runner scene ran.** Run here: `test_gate_trace_reads.py`, `test_shift_fix.py`, `test_gate_out_reuse.py`
(13 passed, 2 skipped: the PyPy cases); the DSP objects' bytes counted for both commits; nothing else. The other new unit tests
do not collect here (they want a file kept beside the repository). `check_shapes.py` needs the emulator's decoder: not run (the
auditor's report 87 ran it on `f84e07a3`: 158 shapes, 28 reviewed, 0 wrong).

**The build session's message reached this run after the report was pushed.** It names the same rc and commit, and as the
last release's source `51471404`, which is the base read here: the diff reviewed is this release's, all of it and nothing
else. It asks for the hardest look at the recorder change (`rec.c` PH_FAIL and `fail_poll`, `link.c` `save_fail`,
`smp_save_again`, `rs_fail`, `lib.c` `smp_lib_host_drop`): that is where this pass went (A1, B1 to B3, C1 to C6, Part 2).
Nothing is added or withdrawn.

**Where the weight went.** The stability auditor's report 87 measured `f84e07a3` (the guard, SILT_RESTS, F155, F156, the
gate's reuse) and says of itself "anything on the ColdFire: not checked". The two commits after it are the recorder's
(`e77e8b96`, `e427d5a7`, the last written at 20:47 on the evening of the rc) and nobody but their author has read them. So
Part 1 reads those hardest, and Part 2 takes the same subsystem whole: **the recorder's road from YES:STOP to +DRIVE >
RECORDED.**

Read whole: the diffs of `link.c`, `rec.c`, `lib.c`, `smp_page.c`, `guard.py`, `strata/live.py`, `strata/program.py`,
`strata/machines.py`, `fascia2/live.py`, `sampler/program.py`, `perc/program.py`, `mverb/program.py`, `gate_cache.py`,
`gate_trace/sitecustomize.py`, `gate_hwrules.py`, `check_widths.py`, `ship_gate.py`, the runner, `emu_waverider_menu.py`;
`check_shapes.py` whole; in `link.c` as it stands `smp_save_recording`, `save_poll`, `norm_chunk`, `range_held`'s test,
`rs_poll`, `smp_rec_store_named`, the pool move (`lp`), the take's move out of the area (`rl`), `smp_pl_idle`; in `rec.c`
every use of `rec_phase`, `bn_save`, `fail_poll`, `fail_close`, `after_pop`'s top, ASSIGN, `smp_slot_played`; in `lib.c`
`w_begin`, `w_put`, `w_end`, the `put_*` four, the folder rules for RECORDED. Not read: `silt/program.py`'s 639 lines and
`fascia2/program.py`, `slot.py` (bit for bit by the runner's own word; the auditor's runs exercised them), the generated
objects, `emulib/panel.py`, the unit tests' bodies.

## Headline

**Nothing found that could harm a unit. One finding loses a take and says SAVED (A1, by reading, not run): a LOAD TO
PROJECT and a recording both take "the first empty slot", neither marks it, and the load writes its entry at its end
without looking again.** A take whose save begins while a load is copying is overwritten in the directory by the loaded
sample a moment later; its copy into RECORDED is then skipped as "already a library sample's" and answered as saved. That
is the owner's report of 2026-12-28 symptom for symptom (named, "saved", nowhere on the +Drive). It is old code, not this
release's, and **whether it is what happened on his unit depends on one fact only he has: was a sample being loaded to the
project around that take?**

The new recorder code itself is the right repair for the right complaint (a take that failed never again answers as the
take before it), and its gate scenario does make a +Drive refuse a write. It has holes a player will meet, all in the
code written last: one failed-save road still opens TRIM with no word and can leave the take playing at two levels (B1);
the new "still waiting" screen comes up when nothing is wrong and stays up after the copy has gone in (B2); a take closed
with NO after TAKE NOT SAVED is lost at power-off without a second word, which `TAKEN` already names as open (B3).
QA's point 3 on Q-R-49 (a last-stage limit so that a stuck value cannot leave the outputs as a constant full-scale tone)
has no line in `TAKEN-v0.62-t19.md`: it is the one thing in this firmware that can hurt something outside the unit, and it
deserves a taken, deferred or declined.

## Findings

### A1. A load into the project and a recording can take the same slot; the take is lost and the screen says it was saved (read, not run; old code)

- **Two pickers, no reservation.** The recorder: `rec.c` `next_empty(0)`, the first slot `smp_slot_empty` (at REC, and in
  `bn_save`). LOAD TO PROJECT: `link.c` `lp_poll`, `while (s < REC_FIRST && !smp_slot_empty(s)) s++` when a sample leaves
  the queue. `smp_slot_empty` reads the directory's entry only. Neither side writes the entry when it picks: the recorder
  at the save (`smp_save_recording`), the load at its end (`link.c:3169`). `lp_into(k)` exists and one caller asks it
  (`smp_analyse_ui`); `next_empty` and `smp_slot_empty` do not. `rec.c:294` holds a new recording back for a save and a
  project switch, not for a load.
- **The load's end does not look again.** The move's end does (`le32(e) != lp_from ...: left as it is`); the plain
  load's end writes address, frames, rate, format, `LIBID`, the name and the long name into `lp_slot` whatever is there.
- **The order that loses the take:** a load is copying into slot S (64 KB a pass; a long sample is some hundred passes)
  when a recording, begun any time before that load ends, stops. `smp_save_recording(S)` writes the take's entry and
  clears `LIBID(S)`; `lp_poll` stands still while `sstate` is set, so the load waits for the save and the reload; the
  player is in TRIM and NAME; then the load ends and slot S is the library sample, `LIBID` set. The take's frames lie in
  the recordings' area with no entry. The name typed goes onto the loaded sample's slot. `smp_rec_store_named(S)` reaches
  `rs_poll`, which finds `LIBID(S) != 0`: "already a library sample's", `rs_result(k, 1)`: saved. Nothing is copied.
- **The other order loses the sample:** the load ends inside the recording; the save then writes the take over the
  loaded sample's entry. The sample's frames stay in the pool with no slot (room lost until the pool is rebuilt), and
  the sample the player asked for is not in the project. No word either way.
- **Reachable:** several samples sent to the project (the queue drains one at a time, each waiting for the DSP's load of
  the one before, each picking its slot only as it leaves the queue), then a recording; or recorder trigs and FLEX takes
  running from the sequencer while the browser loads.
- **Not known:** how long one pass takes on a unit, so how wide the window is. I did not run it: no emulator here.
- **Suggested, small:** one function "the first slot nobody has": `smp_slot_empty(k) && !lp_into(k) && k != the
  recorder's pending slot`, used by both pickers; and the load's end takes another slot if its own is no longer empty.
  **A gate scenario beside `saverace`: a save begun while a load copies into the first empty slot; both in the project
  afterwards, in two slots, the take in RECORDED. Its control: today's code, which fails it if this reading is right.**
  That run is also the quickest way to learn whether A1 is real.

### B1. A save that fails while the normalised take goes back to the DSP still opens TRIM, says nothing, and the take can play at two levels (read)

- `link.c` `save_poll`, state 4: `smp_saved = smp_lstate == L_DONE ? 1 : -1;` with `smp_save_why` left at 0.
  `rec.c` `fail_poll` clears its watch on `smp_saved != 0` and speaks only when `smp_save_why` is set; the next lines
  (`rec_phase == PH_WORK && smp_saved != 0`) open TRIM. So this is "a failed save opened TRIM as a success", still there on
  one road. `TAKEN` says of it "a reload refused for good keeps the save's picture": the picture is kept, the player is
  not told.
- What the player has then: the +Drive's copy is whole and normalised; the DSP's frames are normalised up to where the
  reload stopped and as recorded after it. A quiet take normalised by 30 dB plays with a 30 dB step somewhere inside it,
  until its frames are next loaded. Nothing on any screen says so, and TRIM draws the saved picture.
- The gate's own scene knows the case and checks the wrong half: `norm`'s last part makes the +Drive refuse the reload and
  asserts `saved == -1` and the picture; nothing asserts the player is told or what the DSP holds.
- Suggested: state 4's failure gets a reason of its own ("SAVED. NOT RELOADED: PLAYS AS RECORDED", YES asks the reload
  again: state 3 with `s_off = s_end` is that), or the reload is simply asked again a few times before giving up.

### B2. "NOT ON +DRIVE YET" (why 12) comes up when nothing is stuck, stays after the copy is in, and takes the whole screen on any page (read)

- **Needless.** `rs_poll`'s mark of "something moved" holds `rs_at`, `rs_tail`, the computer's place, `s_off`, `l_off`,
  `smp_lstate`, `sstate`, `dir_due` and the length of the `lp` queue. It does not hold `lp_at`, and `rs_poll` waits on
  `lp_k >= 0`. So a copy queued behind **one** pool move (a long take moved out of the recordings' area, or one long
  sample of LOAD TO PROJECT: 64 KB a pass, the area is 31.4 MiB, about 500 passes at most) sees nothing move, and after 20 s the
  screen says the +Drive is being waited for. Record a long take, name it, give it a track, record a second and name it:
  that is the case. **How long a 64 KB read and write takes on a unit nobody has measured that I can find; the 20 s is
  assumed.** `smp_pl_state`'s own progress is not in the mark either.
- **Stale.** Only `fail_close` clears `rec_fail_why`. When the copy goes in a second after the screen came up, the screen
  still says NOT ON +DRIVE YET / WAITING FOR THE +DRIVE until YES. A wrong statement on the screen.
- **Heavy.** Why 12 is not a failure, yet it raises the same full-screen overlay "on whatever page is up", in the middle
  of playing, and eats YES and NO until answered while every other key goes to the page underneath unseen.
- Suggested: `lp_at` (and the pools' place) into the mark; `rs_result(k, 1)` clears a why 12 for that slot; 12 as a line
  on the RECORDER and SRC pages, the full screen kept for what has failed.

### B3. After TAKE NOT SAVED and NO, the slot goes on naming frames the +Drive does not have (read; `TAKEN` names it as open)

`smp_save_recording` writes the slot's entry into the directory in RAM before any frame is on the +Drive. A save that
fails leaves the entry; NO closes the screen; the next thing that writes the directory (another take, a rename, a move)
puts that entry on the +Drive. After a power cycle the slot plays whatever lies at that place in the recordings' area:
an older take's audio, or nothing. The screen said TAKE NOT SAVED once; it does not say the take will be something else
tomorrow. This is the one road I found by which a take the player kept is gone later, so it should not stay open past
this build: on NO, either the slot is held as `pl_bad` holds one (kept for the session, written as empty), or the screen's
third line says LOST AT POWER OFF and the directory write leaves that entry out.

### C1. YES: SAVE AGAIN after a save cut in state 4 writes a worse take over a good one (read; narrow)

`smp_pl_idle(1)` (a project switch, six seconds in) ends a save with `save_fail(6)` in any state. In state 4 the +Drive's
copy is already whole and normalised, and the DSP holds a mix. The screen offers YES: SAVE AGAIN; `smp_save_again` saves
from the DSP's frames: the mix, whose peak is already 32,767, so it is not normalised again and goes over the good copy.
The entry test in `smp_save_again` will usually refuse after a switch (another project's directory), and then YES closes
without saying it did nothing. Suggested: `save_fail` keeps the state; from state 3 or 4, "again" is the reload, never a
second save.

### C2. Why 2 and why 9 leave no way out but power-off, and one of them says nothing at all (read)

- After THE SAVE STOPPED MOVING (9), `sstate` is still set. From then on `rec.c:294` (`smp_save_mark() || ...`) makes
  REC do nothing, with no word, and FLEX's FUNC + YES gets THE LAST TAKE WAS SAVING (2), YES:OK only. Both until
  power-off. The 9 screen should say so, or the stalled save should be ended (`save_fail`) when 9 is raised so that
  the road is open again and "again" is offered.
- Why 2 refuses a take that would save a moment later. It is the one reason where waiting is certain to work; it has no
  retry (`smp_save_again` wants `k == s_slot`, which is the earlier take's).

### C3. The computer's stalled send gives way only when a recording is waiting (read)

`smp_lib_host_drop` is called from `rs_poll`, inside "a copy is waiting". With no recording queued, a send that stopped
halfway still holds the library until power-off for everything else that tests `w_idx >= 0` (`lib.c:906`, the export's
READ). The 20 s belongs in `lib.c` on the send's own clock. **And 20 s is assumed:** a browser tab in the background is
slowed by the browser; whether the site's sender can go 20 s between packets in a hidden tab nobody has measured. If it
can, a recording made during a long send kills the send.

### C4. ERASE MOD DATA used in the middle of a copy says the wrong thing (read)

`rs_poll`'s first test wants `rs_slot < 0`. With a copy under way (`rs_slot >= 0`) and `smp_er_lock` set, the copy waits
for good, the library's write stays open, and after 20 s the screen says WAITING FOR THE +DRIVE (12), not POWER OFF AND ON
FIRST (13).

### C5. One message at a time (read)

`smp_rec_tell` holds one reason and one slot. A second failed copy overwrites the first unsaid; a failed save overwrites
a failed copy of another slot. With RSQ takes queued behind a full library the player hears of the last one only.

### C6. The gate: `recfail` has no control and does not read its screens; four of the new screens are never drawn (read)

- `recfail` pokes the state and checks the phases and that three pictures differ. Nothing fails if the text is wrong or
  runs off the display, and there is no negative control (a poke that must not raise the screen: `smp_saved = -1` with no
  reason is B1's case and would have shown it).
- Three of the new lines are 24 letters ("THE LAST TAKE WAS SAVING", "YES:SAVE AGAIN  NO:CLOSE", "IN PROJECT RAM, SLOT
  127"). `smp_page.c:3272` records an earlier review's limit for this screen: 23. Only the second is drawn in the gate
  (`f4.png`); please look at it, and draw why 2 and a three-digit slot once.
- Whys 1, 2, 3, 7, 9, 12, 13 are never on a screen in any step. `notsaved` covers the reasons' numbers well (a real
  refused write, the retry, the 40 s moving send, the 20 s stall) and is the good part of this commit.

### C7. FASCIA: the model was changed to match the code, and one sound change has a figure but no render (read)

- `fascia2/live.py`: the feedback's DC filter now stands still while FDBK is 0, "as the program's always has". So the
  DSP was not its model in that state until now, and no scene caught it: the scenes I can see set FDBK at the strike.
  **Never tested: FDBK raised from 0 inside a note** (a p-lock or an LFO on it), where the filter starts from old state.
- `TREM_LINE` (`c54919cb`) changes the sound; the old sine is kept behind the switch, as the rule asks. Its likeness is
  one sentence ("within -80 dB of a true sine for 3 s"). My own sum agrees in size (a 5.5 Hz sine as a line over 32
  samples is wrong by about (2 pi 5.5 x 32 / 48,000)^2 / 8, near -84 dB of the wobble, before TREM's depth). The charter
  asks for the renders for the owner's ear when a sound-touching optimization is taken: BAR with TREM up, before and
  after.

### Held as read (no finding)

- `e77e8b96` (Q-R-50): `range_held` now counts the slot in state 4 only; the overview is no longer cleared. The comment's
  claim "every peak at least as large" holds because a take is normalised only when `s_peak < NORM_PEAK` (gain above 1).
- `448c779a` (ERO_HOLD): the model's rule and the program's agree line for line (switch seen, `es` set; `rel = es`, then
  the attack's test; arrived when the step is inside ERO_LIM). Both new words are cleared in the reset beside `amp`.
- `dbd8d5bd` (SILT_RESTS), `54da0680`, `f84e07a3`: read; the auditor measured them. **His F158 is a player-facing B and
  is new with this build:** a held SILT note that misses its room by a little is heard for one block in 48. Before, it
  was silent to its end; neither is good, and this one is the sound the owner's order of 2026-12-11 was against.
- `sitecustomize.py`: the mode decides where there is one; `gate_cache.inputs` keeps a source read and written. Right
  as read; the two tests that hold it ran here.

## Time and memory

Counted here from the objects under `csrc/waverider/sharc/`, bytes:

| object | `rc/v0.62-t18` | `rc/v0.62-t19` | |
|---|---|---|---|
| `fascia.json` | 127,318 | 131,386 | +4,068 |
| `mverb.json` | 3,748 | 3,736 | -12 (ASTAT's save, F155) |
| `pvmix.json` | 2,620 | 2,608 | -12 |
| all objects | 201,290 | 205,334 | +4,044 |

So the lean work costs 4 KB of code net, after `4b4990cd` gave 9.1 KB back. `TAKEN`'s "28.4 KB free" was not measured
here. No cycle figure was measured here: the commits' own (FIBER in SOLO 20,045 to 16,064, the bell 984 less, DUST 1,680
less, TREM 1,230 less, SILT's passes 3,038 less) are theirs, and the auditor's memory-clock figure for a ringing FIBER
voice (25,286 to about 18,800) is his.

## What nobody asked: the recorder, from YES:STOP to +DRIVE > RECORDED

Taken because the two newest reports are both here (Q-R-50 and the owner's lost take). Next in turn: the link and the
loader.

**Does stock (the DT2) have this and is ours weaker?** The DT2 saves a take in one step and has one answer. Ours has
five stages, each with its own way to stop: the save to the project's image, the normalising on the +Drive, the reload
to the DSP, the copy into RECORDED, the move out of the area; and until this build three of the five failed without a
word. The new screen closes two (save, copy), not the reload (B1), and the move was never said (`smp_rl_kept`,
`smp_ar_lost` are counters nobody shows: a take that could not leave the recordings' area keeps filling it, and the
player learns it when REC stops finding room).

**Is each limit measured or assumed?** Assumed, all three: 20 s without movement for the save (9), 20 s for the copy
(12), 20 s for the computer's send. None is held against a unit's +Drive speed. B2 is where it is wrong in the safe
direction.

**What can never be seen?** A1, both orders; B1 (the reload); REC doing nothing after a stalled save (C2); a take whose move failed
(above); a copy whose slot was emptied meanwhile (`rs_fail` says nothing by design: right); YES on SAVE AGAIN that
could not begin (C1).

**What was never tested because its author wrote the test?** Every screen but two (C6); a failure in state 4 as the
player sees it; the copy behind a long move; a save retried from another page (`fail_close` puts the RECORDER up over
whatever page was there and leaves it up after ASSIGN).

**Is there a simpler way?** One: the take's five stages share one "what became of slot K" word (saved, reloaded, copied,
moved, each yes, no or pending) that SRC and the RECORDER both draw, in place of `smp_saved`, `smp_save_why`,
`smp_rs_last`, `rec_fail_why` and three counters. The failures of this month were each a stage whose answer lived in a
word another stage reused. Size: half a day; a proposal, not started.

**The users' reports, each with a cause:**

| id | what | cause |
|---|---|---|
| Q-R-49 | 0.62-t17: one STRATA note ends all sound | named in 0.62-t18 (a shift beside a move assembled without its sign); gone from the objects since; the gate has `check_shapes` for the class. QA's question on a limit before the outputs: **not answered** |
| Q-R-50 | NO WAVEFORM after a take from MAIN | named and fixed here (`range_held` dropped the save's own reload, 0.62-t16 to t18); the same bug left every normalised take playing as recorded, which nobody reported |
| the owner's take of 2026-12-28 | named, "saved", nowhere on the +Drive | **a cause that fits, not proven: A1** (the slot shared with a LOAD TO PROJECT; "saved" is `rs_poll`'s answer for a slot that already has a library id, `link.c:3306`). It needs a load to have been under way; one question to the owner settles it, and one more: what did that slot play afterwards? Ruled out by reading: RECORDED cannot be renamed or dropped (`lib.c:671`, `:1046`); NO at ASSIGN drops the project's copy only after the library's entry is written (`rl` is queued from `smp_lib_put_end`'s success alone); the library's entry is written last and checked. If no load was under way: unexplained, and the stalled computer's send this release cures stays the next candidate (then the take was still in the project) |
| Q-R-20 | four SILT tracks, one silent | the auditor: all four play on this tree at ENTRY 150,000 (the lean string) |
| F158 (no user report yet) | a SILT note heard one block in 48 | named (the rest's return is not asked its cost); new with this build |

## Optimizations

None done in this pass. Proposed: nothing new for DSP time; the recorder's one status word (above) is for code and
failures, not time.

## For the build session

0. **A1 first:** the scenario (a save begun while a load copies), then one picker for both and the load's end looking again.
1. `link.c` state 4: a reason on failure, or ask the reload again (B1).
2. `link.c` `rs_poll`: `lp_at` in the mark; clear a why 12 on `rs_result(k, 1)` (B2).
3. `rec.c` `fail_close` on NO after whys 4, 6, 9: the slot must not be written to the directory as it is (B3).
4. `link.c` `smp_save_again`: never a second save from state 3 or 4's failure (C1).
5. `rec.c`: raising 9 ends the save (`save_fail`) so REC works again; or the screen says POWER OFF AND ON (C2).
6. `lib.c`: the send's own 20 s, not `rs_poll`'s (C3). `rs_poll`: the `smp_er_lock` test without `rs_slot < 0`, with
   `smp_lib_put_abort` (C4).
7. `ship_gate.py` `recfail`: a control (`smp_saved = -1`, no reason: today it opens TRIM), and why 2 and slot 127 drawn
   and looked at (C6).
8. A runner scene with FDBK raised from 0 inside a note (C7). The TREM renders to the owner.
9. `TAKEN`: a line for the limit before the outputs (QA on Q-R-49).

## Not checked

Everything that needs the emulators, the stock file or a unit: no screen was seen, no scene run, no cycle counted. The
24-letter lines' width (C6) is a question, not a finding. `silt/program.py` and `fascia2/program.py`, `slot.py` were not
read. Whether STRATA's two new words a partial fit the slot's reviewed footprint (`docs/memmap-footprint.json` is not in
the diff) was not checked: the `memmap` step is the proof. The time a 64 KB pass of a pool move takes on a unit (B2) is
not known to me. The bench's feedback folder was not reachable: reports by QA's assessment only.
