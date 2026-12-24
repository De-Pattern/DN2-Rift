# Release review: v0.62-t14 (`rc/v0.62-t14`, `4fbd504d`)

Reviewer's pass of 2026-12-24, before the gate. Advisory: the build session decides every item.

**How it was done: by reading only.** No message named the version, so the newest `rc/*` without a review was taken.
This session has neither the stock firmware, the emulators, selas nor the bench; the bench repository was not given
to this run (the users' reports were read from QA's assessment of 2026-12-23, referred to by id). Nothing imports
here without the files beside the repo, so no test and no scene was run. **Every number below is quoted from the
tree with its place; none is this review's measurement.** Read: the 66 commits since 0.62-t13's source (`52fb739b`);
whole: `csrc/sampler/link.c`'s new task and send, `lib.c`'s RENAME, `scripts/gen_park_asm.py`, `dsp.py`'s park and
metronome placement, `guard.py`'s diff and `tail_limit`, the settings page and sector, `gate_sharc.py` and
`ship_gate.py`'s diff, `site/index.html`'s `call`. Skimmed only: the engines' register rewrites (stated bit for bit),
`metro.asm` and pvmix's add, `sampler/program.py`.

## Headline

**Nothing read could damage a unit or lose saved data**: the bootstrap, updater and block bounds are untouched by
this diff, RENAME writes one sector as MOVE does, and the link's new task reads the card under stock's own lock.
**The release's risk is PARK**: t14 is the first build of either firmware in which parking acts on hardware (the
bounds fix `924c5306`), it is ON for every unit that updates, and **its OFF switch cannot stop it at power-on** (B1).
A tail that passes through silence is cut for good (B2). The link's new reply path can make the import page repeat
a write that already happened (B3), and neither the new task nor a parked FM TONE's sound has a gate step that
runs it as the unit will (B4, B5).

## Findings

### B1. PARK VOICES OFF does not act until the settings arrive; at power-on every idle FM TONE voice is parked first

`scripts/gen_park_asm.py:137-150`, `dsp.py` `PARK_SWITCH`, `link.c:1181`. park.asm's state is zeros at load and its
OFF word is "nonzero = park nothing". The player's OFF reaches the DSP as the fourth SETS word, read from the pool's
DDR page each block, and only counts once `SETS_MAGIC` is there, which is after the link's boot. Until then parking
is on, and a voice parks after `PARK_BLOCKS` = 8 quiet blocks (5.3 ms). A unit with OFF saved therefore parks all
of its silent FM TONE voices within the first few milliseconds of every power-on, and unparks nothing when OFF
arrives (the off path clears the mask, so they do come back then; but the code has already run).

Why it matters: the owner asked for the switch "so I can test it", and the tree's own note says PARK "acts on
hardware for the first time in t14". If parking misbehaves on a unit in a way the runner cannot show, the switch is
the only way back short of flashing t13, and it does not cover the boot. With a dead or slow link (no SETS at all)
it never acts.

Suggested, small: turn the word's sense round. Park only when `SETS_MAGIC` is present **and** the word says on; no
SETS yet means park nothing. One compare in `wr_pa_nosets`, and `sets_words[3]` sent as 1 for ON. Then OFF is OFF
from the first block, and the step's "PARK VOICES OFF parks nothing" control should start from a state with no SETS
page. Separately the owner may want t14 to ship OFF by default until his unit has run it; that is his call, and the
release post must say which it is (an older settings sector gives ON: `jump.c:148`).

### B2. A released FM TONE note whose output passes through silence is cut until the next trig

`gen_park_asm.py` docstring and `wr_pa_peak`. The test is the track's buffer **after the whole chain** under 2^-16
for 8 blocks with the gate off. It cannot tell "ended" from "momentarily silent". Read, not run, these park a voice
that stock would bring back:

- a long release with a square or random LFO on the amp's volume, or a deep slow sine: the first silent stretch
  longer than 5.3 ms parks it, and the rest of the tail never sounds (any LFO under about 90 Hz at full depth);
- a release tail under a filter that closes fully and reopens (LFO or a knob), or VOL turned to 0 and back up;
- anything that makes a released voice swell again after 5.3 ms of silence.

No scene plays any of these: `step_park` is one voice, one patch, 33 blocks, no modulation. The manual's line
("the next note starts as it would have") is true and beside the point: it is the **current** note that is lost.
Asked: one runner scene (FM TONE, release long, LFO square on VOL, depth full) run with park on and off, the tail
compared. If it fails as read, the cheap cures are a longer count (8 blocks is 5.3 ms; 64 ms costs the budget
nothing that matters, a parked voice is parked for seconds) or the amp envelope's own level instead of the output.

### B3. The link drops a finished write's reply after 250 ms, and the import page then repeats the write

`link.c` `smp_ex_send` (`EX_WAIT_MS` 250), `ex_put` (queue full), `site/index.html:703` (`call`: 3 s, three tries,
a new sequence number each time, for **every** command). Before t14 a reply waited in stock's sender until the host
took it. Now a reply is thrown away when the host stalls 250 ms (the tree's own table lists stalls of 20 to 400 ms
as ordinary) or another SysEx holds the port. For a read that is harmless. For a write the instrument has already
acted:

- END (20) repeated: `w_idx` is already -1, so status 1. The page shows the sample as failed; it is stored. Sent
  again it becomes a second copy.
- BEGIN (18) repeated with an upload open; DELETE (22), MOVE, DROP, RENAME repeated: each answers by a state the
  first one changed. (The pool's WRITE (2) carries its offset and is safe; the library's WRITE (19) answers with
  where it wants the next, which a careful page can use and ours does not.)

`emu_export_soak.py` asks READ after READ only (its header), so no run has put a lost reply behind a write.
Suggested: a write's reply is not timed out while the host is up (it is already queued in its own task and holds
nothing), or the last write's sequence, command and reply are kept and a repeat within a few seconds is answered
from them. And one soak run that uploads.

### B4. The new task is in no gate step

`scripts/ship_gate.py` names neither `emu_export_soak.py` nor `build_export_soak.py`. The gate's emulator steps set
`smp_ex_up` to 1 by hand and call `smp_ex_run` themselves (`emu_waverider_menu.py:199-206`, `emu_erase.py:521-528`),
so in the gate `TASK_CREATE`, the 96-byte TCB, the stack at `SMP_MIRROR + 0x410000`, the semaphore and `ex_try`'s
walk of stock's descriptors never execute. The boot step does not reach them either: the task is made at the first
request. A fault there shows the first time the import page connects. CLAUDE.md: a new harness joins the gate in
the commit that brings it. Asked: a step `exsoak` (the plain run and one stall run are enough), its negative control
the `SMP_EX_TASK 0` build on the held-lock row, where the tree says the old link stops.

### B5. With PARK on, nothing in the gate compares a sounding FM TONE with stock's but one 33-block scene

TAKEN-v0.62-t13 left open (DN2 mk2's F67) that the `stock` part's FM TONE, WAVETONE and FM DRUM are silent in the
runner. The cause was found here (`d2e99967`: the frame's master tuning was 0), but only `step_park` sets it
(`sharc_waverider_m5.py:3999` is the one `0xA58` in the runners). So `stock` still compares silence, and now a
silent FM TONE voice in that part is also parked: the part that is meant to say "stock's machines are untouched"
passes with the one stock machine RIFT now touches both silent and parked. Asked: the tuning in `base_frame`, so
`stock` hears its machines, and `stock` run with parking as built. If that changes many scenes at once, at least
the `stock` part.

### C

- **C1. `docs/sampler.md` describes repairs the build does not make.** The new section says `smp_ex_watch` "mends
  three states" and its table gives "goes on / mended 88, 92, 96" for v0.62. The build has `SMP_EX_REPAIR 0`
  (`link.c:3521`): it only counts. With it off, rows two to five stop the new link as they stopped the old one. The
  doc, and any line of the release post about the export, should say what ships.
- **C2. Scenes moved on the day their rule moved, the second release running** (t13's C3). `dtail` K 3 -> 3.5 -> 4.5
  (`88530d01`), `dlall` excuses a block silent in the uncut note (`5393821e`), `dstrike`, `jbusy`, `jhatk` controls
  moved to where HALF_CREDIT refuses (`bb4a086a`), `dcrush`, `fformkill` to the P/32 reserve (`fee23036`). Each
  keeps a control and says why, and I found none loosened without reason by reading. But `dtail`'s click check now
  only reaches a cut at 3.5 times the unit's clock, and all of them were rewritten by the session that changed the
  guard. The auditor's own scenes (`gcut`) are the independent ones; the others are not.
- **C3. ENTRY now moves with the music.** A woken FM TONE voice costs about 12,400 cycles (the tree's figure); the
  reserve is 20,833 since this build (`HARD_MARGIN` 5). The guard reads the clock inside the block, so by reading
  this cannot overrun the frame; what it does is leave out or cut RIFT voices that were let in while the FM tracks
  rested, on the block an FM chord wakes them. No scene alternates FM TONE chords with RIFT hits (the scoreboard's
  patterns and `lsoak`'s stock machine were not read closely enough to rule it in). Worth one row in SCOREBOARD:
  the busy patterns with their FM tracks playing chords every other bar, park on and off.
- **C4. JUNCTION's strike to its first deadline check is over the reserve** (KICK 23,955, SNARE 27,269, HAT 27,872,
  CLAP 26,972 against 20,833) and `dlall` prints it without checking it (TAKEN-stability, the build session's own
  note). The argument from the ask is sound as far as it goes; it is an argument, not a step.
- **C5. RIFT SETTINGS' third row cannot be seen.** `smp_page.c`: two rows in view, PARK VOICES appears only after
  DOWN from MSTR DRIVE, and nothing on the page says there is more. A scroll mark, or three rows in a smaller pitch.
- **C6. READ answers status 3 when a library write lands during its card read** (`lib.c:917`). The doc calls 3 "the
  card did not read"; the page's text for 3 is "the +Drive refused the write". A program that stops on 3 stops an
  export for nothing. A status of its own, or "ask again" in the doc.
- **C7. The version's fit on RIFT SETTINGS** ("0.62-T14"): deferred at t13, still unchecked.

## Time and memory

Not measured (no runner here). The tree's own figures for this build: JUNCTION 8,944 -> 8,198 instructions with
64-bit copies, **which are off** (`dsl.LW_COPY` False, `docs/stability/lw-copy.md`), so that saving is not in t14;
`knobs_fast` 400 to 600 fewer instructions a block; SILT ringing 18,009 -> 15,636; STRATA 10,548 -> 8,755;
CONTOUR 20,395 -> 15,475; the fixed cost 5,479 cycles a block less with 8 idle tracks. Lost notes 6 of 48 and 17 of
72 (SCOREBOARD) against t13's 12 and 28. The ledger's row says "not measured by the review".

## What nobody asked

**Subsystem taken: the link and the loader**, out of turn (t13 named the sampler's pages next), because it is where
the newest reports are: Q-R-42 and the owner's own import-tool stall of 2026-12-23, and it is this build's largest
ColdFire change. **Next: the sampler's pages, lists and naming.**

- *Does stock have this, and is ours weaker?* Stock hands a SysEx to a worker and answers from there; ours now does
  the same in its own task, which is right (a stuck send of ours cannot stop Transfer). Ours is weaker in one
  place: stock's sender never gives up on a reply, ours does after 250 ms, writes included (B3).
- *Measured or assumed?* `EX_WAIT_MS` 250, `EX_SYX_MS` 150, `EX_ROOM` 2,048, the 16 KB stack and priority 3 are
  all from reading stock and from the emulator, where the tree says plainly the audio interrupt, the UI task's real
  work and the card are not modelled. None is from a unit. Priority 3 is below the UI task: how long the UI task
  can run without yielding during a pool load, a SCAN or a save decides how late a HELLO can be, and that was not
  measured. The page allows 3 s.
- *What fails with no sign?* A dropped reply is counted in STATUS, which nothing on the instrument shows and the
  page does not read. The player sees "no answer" or "refused" on the computer and nothing on the screen.
- *Never tested:* uploads over the new path; the task on a unit; the cable pulled with requests queued (28 can
  wait; they are answered into a dead port and dropped one by one at 0 ms, by reading: fine).
- *Simpler?* The cause of the owner's stall is, by the tree's own words, not known and may not be RIFT's. The
  counters alone would have told which row it is. The task is defensible; the repairs were rightly left off.
- *Checked and clean, by reading:* each request moved to the new task (1, 3, 10, 16, 21, 23, 24, 27, 29, 31, 34 to 36, 38 to 40)
  for a write to state another task owns: none but PEEK's and READ's kept sector, both guarded here, and TIMING (40)
  clearing its own peak words (harmless). INFO does not touch the allocator's sort scratch. RENAME was read for
  bounds (the name's length, the folder's limits, a taken name, the write refused): nothing found; a project's
  slots keep their own copies of names, so a rename breaks no project.
- *First five minutes:* connect, HELLO, the lists: all reads, all in the new task, none in the gate (B4).

**The users' reports, each with a cause** (ids from QA's assessment of 2026-12-23):

| report | cause |
|---|---|
| Q-R-42 the metronome is recorded and starts THRES | named and changed here: stock's click was mixed before the recorder's tap (`dsp.METRO`, step `metro`) |
| the import tool went quiet (the owner, one night) | **unexplained**; this build adds the counters that could name it |
| Q-R-13 fades on full projects | the guard leaving voices out; 6 of 48 and 17 of 72 still lost by the tree's count |
| Q-R-38 TUNE units, Q-R-39 no version at boot, Q-R-40 slow flash | not in this diff; not read |
| a sample after CLEAR + reload silent for a while; +DRIVE previews loud; click when switching; Q-R-10; Q-R-14 | **unexplained** in the tree as far as CLAUDE.md's list says; not read in this pass |

## Optimizations

None made: nothing can be measured here. Proposed: none new. The 64-bit copies are the largest saving on the table
and are correctly off until an L2 move is proven on a unit.

## For the build session

1. B1: invert the park word's sense (no SETS = park nothing); `gen_park_asm.py:137-150`, `link.c:1181`.
2. B2: the tremolo-tail scene; then the count or the envelope.
3. B3: a write's reply is not dropped while the host is up, or repeats are answered from the last reply.
4. B4: `exsoak` in `ship_gate.py`. B5: the master tuning in `base_frame`.
5. C1: `docs/sampler.md`'s table against `SMP_EX_REPAIR 0`. C5, C6 as above.
6. The release post: PARK is ON after the update, what it does to a tail if B2 stands, how to turn it off, and that
   OFF does not cover power-on unless B1 is taken.

## Not checked

Every run. The engines' rewrites beyond their commit messages (KNOBS_FAST, XOR1, EDGE_FLAT, TAIL_PASS, LINE_PTRS,
OUT_REGS, REGS, DRIFT_LINE, BUS_LEAN's sound). `metro.asm` and pvmix's add line by line (where the click now sits
against the master stage and the USB outputs was not established). The memory map's new footprints. The DSP image's
size. The screens as drawn. The bench's newest report itself. SILT 1 against SILT 2 again.

## Second part (04:05 UTC): the four places the build session named

The firing's line came after the first part was pushed: look hardest at `HARD_MARGIN` 5, `HALF_CREDIT`, park.asm
and metro.asm. Park is B1, B2 and B5 above. The other three, still by reading:

### B6. Does parking move stock's TAIL? The runner cannot say, and the reserve that would cover it is spent

`guard.py:553` (`tail_limit`), `guard.py:35-37`, `dsp.py` (the park's note). TAIL is "the voice chain, FX, mix"
after our voices (v0.32's own words), held at its peak and **eased by 1/4096 a frame**, so about 2.7 s after stock's
tail falls the estimate has followed it most of the way down. The park's note counts a parked voice's 12,400 cycles
as ENTRY. That is the engine's render. Whether stock's per-voice **chain** in the tail is also skipped for a voice
whose machine word reads MIDI is not stated anywhere in the tree, and it is the natural reading of how stock treats
a MIDI track. If it is skipped, then on the block an FM chord wakes N parked voices the tail is longer than the
estimate HARD was computed from, by N chains, and nothing in that block can see it: the tail runs after the walk.
What stands between that and a late frame is the reserve, which this same build halves to P/32 = 20,833 cycles, of
which `dlall`'s worst time past a check already takes 19,532 (TAKEN-stability): 1,301 cycles are left.

The runner cannot show this either way: with no idle time TAIL stays 0 there, and the unit scenes set it by hand
(`LSOAK_UNIT`: 348,000). **Only a unit can answer, and it is one photo:** the FUNC line's raw TAIL on a project of
silent FM TONE tracks, PARK VOICES ON against OFF. Equal: this finding is void. Lower with ON: the tail's estimate
must not ease below what the awake voices would cost (hold the peak while any voice is parked, or add the parked
count times the chain's cost to TAIL), before P/32 and parking ship together. Until that photo exists, P/32 **or**
parking, not both, is the cautious build.

### HARD_MARGIN 5 and HALF_CREDIT: the arithmetic holds; one scene to name

- Checked by hand from `tail_limit` and `junction/program.py:2517`: with a tail measured, HARD - LIMIT is 3P/32 =
  62,500, the halfway credit 31,250, so a JUNCTION strike is let in only if its ask ends 31,250 before HARD. At the
  other extreme (TAIL at its largest valid reading, 0.6875 P, LIMIT on its P/4 floor) HARD - LIMIT shrinks to
  about 20,833 and the credit to 10,417. Even there KICK (ask at least 23,500, first check at 23,955), SNARE, HAT,
  CLAP and CYMBAL 2 (ask at least 9,500, whole cost 19,225) reach their first deadline check before HARD or end
  inside the reserve. So C4's "an argument, not a step" stands as worded, and the argument is right for JUNCTION on
  every tail the guard accepts. TAKEN-stability's sentence ("passes P - TAIL only if it costs over its ask by more
  than the reserve") understates it: on an ordinary tail the overrun would have to pass 52,083.
- What the arithmetic does not cover is B6: all of it takes TAIL as true for the block.
- **C8. `jorgan` at K 2 under HALF_CREDIT.** v0.59 turned `KEPT_HALF` off because the owner's jorgan pattern ducked
  a chord note about 32 blocks at the drums' first hits when a hit was let in early (`junction/program.py:2377`).
  HALF_CREDIT lets every JUNCTION strike in up to 31,250 cycles earlier, the same direction. `bb4a086a` names
  `dstrike`, `jbusy` and `jhatk`; it does not name `jorgan`. If it ran green on this tree, one line in TAKEN saying
  so closes this.

### metro.asm and pvmix's add

Read whole (`metro.asm`, 12 instructions; `sampler/program.py:4200`). The registers are the call's scratch, the mute
falls back to stock's own path, the buffer is cleared as it is added and the flag only stands while a click plays.
Nothing found that could leave a stale click or a stuck flag. Three things a player could hear, none run here:

- **C9. A hot mix is hard-clipped on click blocks.** The add clips mix + click at just under full scale
  (`0x3F7FFFFF`), and only on blocks where a click plays. Stock put the click in before its master stage, whose
  limiter took the sum. With the mix near full scale the click now arrives as a short hard clip of the music, in
  the headphones though not in the take. The `metro` scene's "heard as stock's" should be repeated with a mix at
  -1 dBFS; scaling the click, or the sum, would be gentler than a clip.
- **C10. The click no longer passes MSTR DRIVE, the compressor or the master volume stage** if those sit between
  stock's call and our add (the tap is "after the master stage" by the comment). Its level against the music then
  changes with those settings where stock's did not. One line in the manual if so.
- **C11. Where the USB main stream is taken** against pvmix's add was not established: if before, the click is gone
  from the computer's main input too (which most would want, and stock does not do).
