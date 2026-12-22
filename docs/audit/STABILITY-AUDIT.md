# RIFT stability audit: first report

RIFT Stability Auditor, 2026-12-11 (first pass). Tree: `audit/stability` at `807d4f5`
(= `stab/v0.57`'s head). Nothing here is an instruction to the build session: take, defer or decline each item.

**How this pass was done.** By reading the source and the generated DSP assembly, and by arithmetic on the
numbers already in `docs/stability/budget.md`. No emulator was run, nothing was measured on a unit, and the
ColdFire side was not read. Each finding says what it rests on. Section 4 lists what was not checked; by the
handoff's rule those are open risks, not passes.

**The short version.**

1. The fixed budget, as sketched, gives the owner's 14-FM-track project the same 51,000 cycles the guard gives it
   today. It would turn that project's fades into refused or stolen notes, not into whole notes (F2).
2. The fades reported at light load are not explained by `budget.md`; the bench ledger says so itself. The
   guard's limit hangs on a peak-held measurement of the stock tail, and one long frame can starve every RIFT
   voice for about a second. This is the first thing I would test on a unit (F3).
3. The budget removes the mid-note tests, but only three of the walk's machines can be ended by the hard
   deadline. For the others nothing would stand between a wrong cost table and a frame overrun (F1).
4. The memory trace files accesses by code object, and one object (`fascia`) holds twelve machines, the guard and
   the sanitizer. A clash between two of them is invisible to it (F8).

---

## 1. Findings, worst first

Severity is one of: **could harm a unit**, **changes how a note plays**, **cosmetic**. "Plan" marks a finding
about the design in `budget.md`, not about v0.56 as shipped.

### F1. Plan: the "last resort" exists for three machines only. Could harm a unit (a frame overrun stops the audio until a power cycle)

`budget.md` (lines 30-32, 82-83) keeps `HARD` / `past_hard` as the last resort that "still ends a voice that would
run the frame past the point the audio stops", and removes every mid-note test.

- **Evidence.** A voice is only ended mid-block where its own render checks the clock: FASCIA
  (`fascia/program.py:1140`, `deadline_f`), SILT (`silt/program.py:1619`), JUNCTION (`junction/program.py:1824`,
  `1890`). There is no such check in `strata`, `organ`, `ligature`, `contour`, `spall`, `contact`, `chorus`,
  `smear` or the sample machines (`grep deadline src/dnfw/*/program.py`). REVIEW-v0.55's K-B1 found the same gap
  for kept voices, and v0.56 closed it with `KEEP_TESTED` (`guard.py:865`), which is a mid-note test.
- `past_hard` (`guard.py:1131`) only asks "is the frame already past HARD?" before a voice. A STRATA voice
  (strike up to 93,367 cycles, `fascia/program.py:141`) or a CHORUS (126,000 on the runner, `budget.md:36`) entered
  just under HARD runs its whole block past it.
- **Suggested fix.** Keep one generic test in `gbefore` after admission: `now + WHOLE[t] > frame's end - margin`
  leaves the voice out for that block with the existing fade, counted in `KILLS`. It is `KEEP_TESTED`'s rule with
  a different bound, so it costs no new code. It should never fire if the budget is right, which is exactly what a
  last resort is. Do not remove it until every machine has its own deadline.

### F2. Plan: on the owner's own FUNC reading the budget equals today's limit. Changes how a note plays

- **Evidence (arithmetic from `budget.md:47-49` and `guard.py:390-461`).** P = 666,667. LIMIT 273,000 means
  `P - TAIL - P/8 = 273,000`, so TAIL is about 310,000. HARD = `P - TAIL - P/16` = about 315,000. The sketch's
  `BUDGET = HARD - ENTRYP - margin` (line 77) = 315,000 - 222,000 - 41,667 = **51,000 on SAFE**, 72,000 on LOOSE.
  Today's room is LIMIT - ENTRY = 51,000.
- So the budget admits no FASCIA voice there at the runner's 103,000, and is borderline at "half that". The project
  goes from a FASCIA that fades to a FASCIA that is refused or steals itself.
- **Where the time is.** At peak tail the frame still has `P - ENTRY - TAIL` = 135,000 cycles free. The guard
  hands out 51,000 of them. The rest is margin stacked three deep: TAIL held at its peak, P/16 inside HARD, and
  another P/16 (SAFE) in the budget.
- **`budget.md` misreads WORST.** Line 49 calls it "the least time left at any frame's end ... the frame was
  nearly full". `end_mark` (`guard.py:508-519`) keeps `LIMIT - (OURS_END - MARK0)`: the headroom to LIMIT when our
  voices finish, not to the frame's end. WORST 3,000 says the walk came within 3,000 of LIMIT; the frame then
  still had P/8 plus whatever TAIL over-states.
- **A second gap: our own fixed work is in neither term.** ENTRY is taken at `MARK` (`block_count.asm`). Between
  MARK and the first walk voice run `keep_triggers`, `mnm_ages` (unrolled 16 times), all of `smp.asm` (the sample
  machines, the recorder, the link's packets, SMEAR's stage) and the walk's dispatch for 16 slots. TAIL subtracts
  all our time (`guard.py:406-409`), so this work is in neither ENTRYP nor TAIL, and the sum of WORSTM does not
  hold it either. A recording in progress or a link burst moves it.
- **Suggested fix.** (a) Measure before designing: put ENTRY, TAIL now and TAIL held, LIMIT's minimum, and
  `(OURS_END - MARK) - sum of voice costs` on the FUNC line, and read them on an empty project, on the 14-FM
  project, with MSTR DRIVE on STOCK, and with the plate off. That splits the 310,000 into stock's part and RIFT's
  own always-on part (plate, drive, sanitizer, routing). (b) One margin, not three. (c) Subtract our measured
  fixed work.

### F3. (CORRECTED in the fourth report: holds only at a high stock entry.) The limit follows a single-frame peak of the stock tail; one long frame starves every RIFT voice for about a second. Changes how a note plays (candidate cause of Q-R-13 at light load)

- **Evidence.** `tail_limit` (`guard.py:390-441`): TAIL = max(TAIL, this frame's reading), then eased by 1/4096 a
  frame. At 1,500 frames a second that is a time constant of 2.7 s. A reading is taken whenever it is under
  0.6875 P (458,000).
- The reading is `AFTER`'s move, and `idle_load.asm` adds `now - MARK` to AFTER at the idle task's first pass
  after the busy stretch. So it holds everything that ran before the DSP went idle: the per-track chain, FX and
  mix, and also any other task or interrupt work that happened to follow the audio work in that frame.
- **What one long frame does.** A reading of 458,000 gives LIMIT = max(P - 458,000 - 83,333, P/4) = 166,667.
  The stock's own entry is above that even on a silent project (`docs/sharc-load.md:25`: silent stock is 62.4 % of
  a frame; the guard's docstring puts the tail at 0.29 of it, which leaves the entry near 220,000). Every RIFT
  voice is then "already past the limit" and is left out, rested and faded. A sounding voice expected at
  62,000 (FASCIA at the "half the runner" estimate, times 1.25) fits again when TAIL has eased to about 298,000: 2.73 x ln(458/298) = **1.2 s later**. A smaller bump
  does the same in proportion: TAIL 200,000 to 300,000 takes the room from 160,000 to 60,000 for half a second.
- **Why it matters for Q-R-13.** The bench ledger records that on 12-09 the reporter had one light stock track
  playing, "so probably not load". `budget.md:51-52` attributes the light-load fades to a full frame. Those two
  do not agree. A transient that poisons TAIL needs no load at all.
- **Not reproduced.** I have not shown what makes a long frame on a unit (a pattern change, a sample preview, a
  +Drive access, the link's table transfer are candidates). The check is cheap: on a light project hold [FUNC] on
  RIFT SETTINGS and watch LIMIT while doing those things. If LIMIT sags below about 330,000 and creeps back over
  a second or two, this is the fade.
- **Suggested fix.** Make TAIL robust to one frame: hold the second-highest of the last N readings, or raise by
  at most a fraction of the difference per frame, and ease faster (tens of milliseconds, not seconds). The fixed
  budget inherits this input unchanged (`budget.md:22`, "held at its peak, as today"), so it inherits the fault:
  for a second after one long frame, every new note would steal a playing one for no reason.

### F4. A struck FASCIA or STRATA note needs 108,000 cycles under LIMIT on SAFE and LOOSE, and is lost after six blocks if it does not get them. Changes how a note plays

- **Evidence.** `FASCIA_FLOOR` and `STRATA_FLOOR` are 108,000 (`fascia/program.py:145`, `152`).
  `_floor_after_mode` (`guard.py:346`) raises a trigger block's expectation to the floor in every mode but OFF.
  A note left out on its struck block is kept (`keep_struck`, `guard.py:1149`) for at most `KEEP_MAX` = 6 blocks,
  then dropped silently.
- On the owner's reading (room 51,000) no FASCIA or STRATA note can start on SAFE or LOOSE at all. If he did hear
  FASCIA on that project with the guard on SAFE, I have misread one of the FUNC numbers, and that is worth
  knowing before the budget is built on them.
- With F3, the same happens on a light project for the second after a long frame: notes vanish, they do not fade.
- **Suggested fix.** This goes away with admission (a note that does not fit steals). Until then, the FUNC line
  should count dropped notes (a KEPT count reaching 7) apart from SKIPS, so a report can say which it was.

### F5. Plan: "a note that is already playing is never touched" cannot hold when the load moves after admission. Changes how a note plays

- The stock voices run before ours and are never refused. A stock chord struck after a RIFT voice was admitted
  raises ENTRY; the admitted voices no longer fit, and the sketch has no rule for that block except HARD (F1).
- A voice's own cost moves mid-note: FASCIA's cost by patch spans 2.5 times (`docs/rift.md`: 3.2 to 8.2 voices
  across the 30 patches), JUNCTION needed a hash of five knobs to predict a strike (`guard.py:193-198`), CONTOUR
  has its own `guard_expect`. An LFO or a knob turn on those parameters changes the cost of a held note.
- The recorder, the link and SMEAR's stage move our fixed work (F2). Overbridge was not examined (section 4).
- **Suggested fix.** Say what happens, and make it one clean act instead of a per-block rule: when the sum stops
  fitting, the same steal as at note-on (oldest released voice first, one fade, counted), at most one per so many
  blocks. That is a mid-note decision, but it is the hardware-synth one the owner already chose, and it replaces
  about forty constants with one.

### F6. Plan: WORSTM "never lowered within a session", one word per machine. Changes how a note plays, and only a reboot undoes it

- **Evidence.** `budget.md:73-75`. Costs are EMUCLK differences around a voice (`guard.py:919-925`), so a
  measurement that an interrupt lands in, or one extreme patch played once, raises that machine's worst cost for
  every later note of every patch until power-off. Polyphony then shrinks through a session and comes back after
  a restart, which is the class of fault the month is meant to remove.
- One word per machine also charges FASCIA's cheapest patch at its dearest patch's price.
- **Suggested fix.** For a sounding voice use its own measured peak since its note-on (the `WHOLE` word already
  exists per slot, `guard.py:130`). Use the machine-level figure only for the new note, whose cost is not yet
  known, and let it ease back (as TAIL does) instead of only rising. Reject a sample that is far above the
  machine's table.

### F7. Plan: a note-off does not free a voice's time; the steal must end the voice. Changes how a note plays

This answers the handoff's question on how a steal should end a voice.

- `budget.md:80-81` gives the stolen voice "a note-off and a 2-block fade". A note-off starts a release: a FASCIA
  body, a STRATA tail at DETH 127 or a SILT string rings on for seconds at full cost. The new note would start
  the block after into a frame that is no emptier.
- **Use the `stolen` word.** Every walk machine already reads it at the top of its block and goes to rest
  (`stolen_check` in `fascia`, `organ`, `silt`, `ligature`, `junction`, `contour`, `spall`, `strata`, `contact`,
  `chorus`). The fade should be done once, in the walk, not per machine: run the voice one last block and ramp its
  buffer to zero (the mirror of `fade_in`, `guard.py:1065`), set `stolen[t]`, and clear the slot's cost word so it
  stops counting as sounding. A 32-sample ramp is 0.67 ms; two blocks need the voice run twice.
- **Details the sketch leaves open.**
  - FX slots (CONTACT, CHORUS) must never be the victim; they sit first in the order by design
    (`perc/program.py`, `fx_first`) and are "never stolen" today.
  - Two notes struck in one block: the second's sum must include the first, whose cost word still reads idle.
  - A slot whose cost word carries another machine's stamp reads as zero (`guard.py:761-765`), so "sounding" by
    `AUDIBLE_COST` misses a voice on its first block after a machine change.
  - The ColdFire still believes the stolen voice is allocated. Its later note-off reaches a resting voice; that
    looks harmless in the machines I read, but it is not tested anywhere.
  - Heavy machines default to VOICES 1, so most steals will take another track's only voice. Released tails
    first, then the same track, then the oldest held note, is closer to what a player expects than age alone.

### F8. The memory trace's owner is the code object, which is too coarse to find the next LONGHAND. Changes how a note plays (it is the tool that guards against unit-level memory faults)

- **Evidence.** `scripts/sharc_memmap.py:78-100` files an access under the object whose address range holds the
  PC. There are twelve objects, eleven of them in the build. `fascia` (158,634 parcels) is FASCIA, ORGAN, SILT, LIGATURE, JUNCTION, CONTOUR,
  SPALL, STRATA, CONTACT, CHORUS, the guard's leaves and the sanitizer. `smp` is every sample machine, the
  recorder, FLEX and the link. `docs/memmap.md`'s limits say "two uses by the same object are one owner"; in
  practice that covers most of RIFT. LONGHAND was caught only because `pvmix` happens to be its own object.
- **The reviewed shares are wide.** "The sample pool in DDR" whitelists 128 MB for five owners. Inside it sit
  the takes, the slice tables, every machine's link tables, LIGATURE's wirings and the GUARD setting
  (`sampler/machines.py:155-180`). A take written over the tables would pass. "The walks' bookkeeping in L2"
  whitelists 16 KB for three owners.
- **Three objects were never traced.** The static scan below finds no traced footprint at all for `idle_load`
  and `entry_mark` (the runner's clock does not move and its scenes never run the idle task), and none for `a2f`
  (not in the build: `glass.coldfire.ON` is False). `idle_load` writes six words in stock's reply pages
  (`0x2c49d4..`, `0x2c59d4..`); that share is argued in the source's comments but is not in `docs/memmap.json`.
  SMEAR's use of the KEPT words (`0x2de140..0x2de158`) was never traced either: no scene leaves a SMEAR note out.
- **`GAP = 0x40` words.** Spans closer than 256 bytes are merged (`sharc_memmap.py:257`), so another owner's
  word inside such a gap is inside the baseline.
- **Suggested fix.** (a) Sub-owners inside `fascia` and `smp`: the walk already stores the machine it is running
  in `GSTAMP` (`guard.py:63`), so the recorder can file each access under object + stamp at no cost to the
  firmware. (b) Split the pool share into its named areas, each with its own owners. (c) Add
  `scripts/audit_static_addrs.py` (proposed on this branch) as the static half: it lists every fixed data address
  each generated `.asm` names, those no trace has touched, and those named by two objects outside the reviewed
  shares. Its output today is clean apart from the items above (its other hits are constants that look like
  addresses: 3,000,000 is `0x2dc6c0`).
- **What a trace can never see, in my reading:** code the scenes do not run (every guard path that needs a
  moving clock); a pointer computed from data (a pool entry, a link packet's target, a record index); stock's
  stack depth and heap high-water under interrupt nesting or Overbridge; hardware writes (DMA, the SPORT rings);
  and the ColdFire's side of the link.

### F9. After the sanitizer wipes a SILT slot, SILT keeps its delay lines. Changes how a note plays, possibly until power-off (conditional, not reproduced)

- **Evidence.** The sanitizer zeroes a block that is not finite **or is 64 or more in size**, and sets the slot's
  last type to -1 (`fascia/program.py:4131-4228`). The next block's type-change path clears SILT's magic, and
  `fresh()` then keeps the lines if the slot's `SILT_CLEAN` bit is set (`silt/program.py:566-571`). The bit is set
  on every block the lines are ready and nothing in the sanitizer clears it.
- SILT's own in-voice wipe does it properly (`blown`, `silt/program.py:1607-1611`: `clear_at = 0`,
  `clean_out()`), and so does the model (`live.py:326`, `_check` calls `become()`). But that path fires on a
  non-finite sample only. A finite runaway of 64 or more takes the sanitizer's path, the lines keep the runaway,
  the next note reads them, and the slot is wiped again on every note. Slots are voices, so a SILT track would
  lose notes whenever the allocator lands on that voice.
- **Not shown:** that SILT's lines can reach 64 without going non-finite. If its feedback is bounded below that,
  this cannot happen. The fix is two instructions either way.
- **Suggested fix.** The sanitizer's `bad()` clears the slot's bit in `SILT_CLEAN`, so "afresh" means the same in
  both wipe paths. More generally: the gate's `sanitize` step pokes empty SMEAR slots and checks the zeroing and
  the mark (`sharc_waverider_m5.py:8566`). It does not check that any machine plays its next note after a wipe.
  CHORUS and CONTACT also keep lines in DDR outside the voice state.

### F10. `finite.md` is wrong about the sample machines, and the plate should get its wipe. Could harm a unit only in the loud-noise sense; otherwise changes how a note plays

- **Evidence.** The sanitizer covers machine types 18 to the walk's last, type 9 (SMEAR) and filter type 6
  (`fascia/program.py:4150-4159`). ONESHOT (8), STRETCH (10), REPITCH (11), GRID (12), SLICE (13) and FLEX (17)
  are not covered. `finite.md`'s row for the recorder and FLEX says a bad take "plays back ... into a sanitized
  slot"; `docs/SAFETY.md` says every engine sanitises its output. Neither is true of those six.
- The practical risk is small if takes are int16 (they cannot hold a NaN), but pool entries may also be float32
  (`sampler/program.py:653`, format 0), and I did not trace who writes those.
- **The plate.** `finite.md` leaves `mverb` unchecked because its inputs "cannot be non-finite unless a stock
  machine produces one". Its state is 270 KB of DDR that lives until power-off, and it is fed from a bus the
  sanitizer does not own: the gate's own step shows a NaN on a stock slot passing through untouched. This is the
  one place where a single bad sample still costs a reboot. **Take the 60-byte wipe.**
- **Suggested fix.** Add the six types to the sanitizer's test (a compare each), correct the two documents, and
  put `BLOWN_COUNT` on the FUNC line as `finite.md` already proposes.

### F11. A machine change cuts the old voice with no fade. Cosmetic (the "click when switching")

- **Evidence.** On a type change the walk zeroes `on`, `pending`, `fading` and every machine's magic at once
  (`fascia/program.py:4286-4306`), and a slot that left the walk gets `off()` (`4121`). A sounding voice's block
  goes from signal to nothing in one sample. `CLICKLESS` (`guard.py:222`) fades a voice the guard leaves out, but
  nothing fades this.
- **Suggested fix.** On a type change with `AT[t]` equal to the last block, write the guard's ramp from `LASTS[t]`
  for that block. The code and the words exist.

### F12. The guard's rules only ever run at the clock values their own gate steps chose. Changes how a note plays

The runner's EMUCLK does not move unless a step feeds it (`guard.py:19-21`). Every rule in the guard, the kept
notes, the rests and the deadlines are exercised only in the steps written for them, at the clock values those
steps chose. The soak runs at K 1, where by design nothing is ever left out. So the gate shows that the
arithmetic of each rule is right in isolation, and says little about how the rules meet under a real frame. This is
the same point as the plan's premise; I add only that the fixed budget will have the same blind spot unless the
soak feeds a clock that behaves like the unit's (F3's long frames included).

---

## 2. Verdict on the plan

**Is the fixed budget sound on this hardware?** The principle is: decide once at note-on, steal like a synth, keep
one last resort. I would build it. As sketched it has four faults that would ship as new bugs: no last resort for
most machines (F1), inputs that are peak-held or that only rise (F3, F6), no rule for load that moves after
admission (F5), and a steal that does not free time (F7).

**Is the 50,000-cycle reading the cause of the fades?** On that project, yes in effect, but not because the frame
is full: the guard hands out 51,000 of about 135,000 free cycles, and the budget as written would hand out the
same (F2). For the light-load reports, no; F3 is my candidate and it needs one look at a unit.

**What I would change, in order.**

1. **Instruments first (two or three days).** The FUNC line gets TAIL now and held, LIMIT's minimum since the
   last look, our fixed work, dropped notes, wipes and kills. The owner reads it on four projects. Everything
   after this rests on one FUNC reading today.
2. **Fix TAIL and the stacked margins on today's guard.** Small, behind a switch, and it may remove most of the
   fades before any rework. If F3 is confirmed this is the release with the most effect for the least risk.
3. **The generic steal and fade in the walk** (F7, F11), tested on every machine.
4. **Admission on top of the guard** (`budget.md`'s own first stage), with per-voice measured costs (F6), our
   fixed work subtracted (F2) and the overload rule (F5).
5. **Only then** retire the mid-note rules, one at a time, each when the FUNC counters show it never acts.

**In parallel from day one: the replay harness.** `mswitch` does not reproduce the v0.48 video, and
`emu_reselect.py` plays no live note with the DSP running. Machine switching, load and reload, CLEAR and long play
are the behaviours no gate step exercises, and they all need that harness. It is the critical path, not the
budget.

**Timeline.** Steps 1 to 4 by January 3 is realistic if step 2 is allowed to ship alone as soon as it is ready.
Removing the old guard (the sketch's steps 3 and 4) by January 10 is not, and I would not try: "stable" should
mean the counters read zero on testers' units for a week with the old rules still present as the net. Two unit
checks from the owner gate the whole schedule (the FUNC readings, and the v0.48 video on v0.56), so they should
be asked for now.

---

## 3. Test scenes the replay harness and the soak must contain

**Clock and load (runner, with a fed clock)**
1. A long frame: one block whose tail reads 0.65 P, on an otherwise light scene. Every sounding voice must be
   heard on every block after it. (Fails today, by F3.)
2. Stock load that rises after admission: a held RIFT pad, then 8 stock voices struck. One clean steal or none;
   never a rest, never a kill.
3. A strike with exactly less room than its floor, held there for 10 blocks: the note sounds late or steals; it
   is never dropped. (F4.)
4. A cost that grows mid-note: FASCIA with an LFO on its dearest parameter; JUNCTION's QUAL and TOPO swept on a
   ringing CYMBAL; CONTOUR's FDBK.
5. The recorder recording, a FLEX take playing and a link transfer under way while the walk is at its budget.
6. Two, four and eight notes struck in one block on one machine and on mixed machines: admitted in order, the
   sum never over the budget on any block.
7. The soak at K 1 to 3 with a clock model taken from unit readings, 10,000 blocks, `KILLS` and wipes zero.

**Steals**
8. For each walk machine: steal a held note and a released tail. No sample-to-sample step over a set size, the
   slot's cost near idle within three blocks, the next note on that slot whole.
9. A stolen voice's late note-off arriving on the resting slot, and arriving on the block of a new note there.
10. An FX slot (CHORUS, CONTACT) is never chosen while any synth voice sounds.

**Wipes and non-finite values**
11. For each machine with state outside its voice (SILT's lines, CHORUS, CONTACT, SMEAR's lanes): poison the
    state with a NaN and, separately, with 100.0; require the wipe, then a whole note on the same slot. (F9.)
12. A NaN and a 100.0 on a stock slot's send: the plate must be finite 100 blocks later. (F10.)
13. A NaN on each sample machine's slot (8, 10 to 13, 17). (F10.)

**Machine switching, loads, CLEAR (both processors; needs the harness)**
14. The v0.48 video as recorded: a one-note pattern, MACHINE SEL through every machine and back, every pick heard
    on its first note. Also with the switch on the note's own block, one block before and one after.
15. Every ordered pair of walk machines on one slot, with the first still ringing: no click over a set size
    (F11), the second machine's first note whole.
16. A project load and a pattern change with RIFT voices ringing; SAVE, power cycle in the emulator, reload: the
    first note of every RIFT track sounds, and the GUARD setting and LIGATURE's wirings are the saved ones.
17. CLEAR on a sample track, then its next trig: heard on the first trig. CLEAR on each walk machine's track.
18. Voice allocation moving a track's notes across all 16 voices (the DN2's dynamic allocation), each voice
    having last held a different machine.
19. Thirty minutes of pattern play with parameter locks on every page of every machine, compared block for
    block with the model.

**Memory**
20. The memmap trace on all of the above, with sub-owners (F8), plus the static scan in the gate.
21. A take recorded to the last byte of its room, and a pool filled to its last byte: the link tables' checksum
    unchanged afterwards.

---

## 4. Not checked (open risks)

- **Nothing was run.** No emulator, no gate step, no model render: I did not set the emulators up in this
  pass. F3, F4 and F9 are code readings and arithmetic, not reproductions.
- **Nothing on a unit.** Every cycle figure is the runner's or the owner's single FUNC reading.
- **The ColdFire side, entirely:** `csrc/`, MACHINE SEL, SAVE and LOAD, CLEAR, the link's sender, the pool's
  allocator, the +Drive previews. So for the open bugs:
  - *The v0.48 video:* not explained. I checked the DSP's type-change path and the `stolen` word across machines
    and found nothing that alternates. The lead (the machine word on the link against the note) is untouched.
  - *A sample after CLEAR:* not looked at. One thing to rule out first: `entry_check`
    (`sampler/program.py:720`) plays an untrusted pool entry as an empty slot, so a directory entry re-sent over
    the link after CLEAR would be silent until the last packet lands.
  - *JUNCTION hats and cymbals:* not explained. Under F3 or F4 a hit is kept up to 4 ms late and then dropped,
    and `STEAL_SHORT` stops a hit left out three blocks; both would be heard as glitches and skips.
  - *Previews very loud:* the preview is added after MSTR DRIVE at a fixed gain and passes no track level
    (`sampler/program.py:4073-4128`). Its gain has been retuned more than once. I did not measure it.
- **The stock engine's buffers.** The handoff asked me to derive them myself, including circular buffers set up
  through index, base and length registers, and DMA. I did not. What exists is `docs/waverider-dsp-compare.md`'s
  static argument for the L1 region and `_check_ddr`'s test against the boot stream's blocks, which cannot see
  memory stock only allocates at run time. `DDR_FLOOR` (`0x80600000`) is 1.3 MB above the track buffers (`0x804ad790`), the
  highest stock DDR words named in `docs/memmap.json`; I do not know where stock's delay and reverb lines end.
- **Whether the frame repeats a note's pitch and velocity on the blocks after its trigger.** A kept note reads
  them from the later frame (`docs/fascia.md`, "Velocity", "Note"). The runner builds its own frames. One run of
  the coupled emulator settles it.
- **Whether stock's per-track chain reads the trigger word after our entry.** If it does, a kept note retriggers
  the stock envelopes once per kept block. `docs/memmap.json` says stock reads it before; I did not verify.
- **Overbridge and USB audio**, the recorder's cost, and the link's cost while tables load.
- **Each machine's DSP beyond its guard hooks**; `smp.asm`, `smear`, `mverb`, `pvmix` and `route` beyond what is
  cited; the earlier reviews (`docs/qa/REVIEW-*`, `TAKEN-*`) beyond v0.55's K-B1 and the lines quoted.
- **The tables in the pool.** The link tables and the GUARD setting live in DDR inside the recordings' area and
  are sent at power-on. I did not find, or look for, a check that they are still intact later (scene 21).

---

# Second report, 2026-12-11 13:40 ET: the long frame, in the runner

RIFT Stability Auditor, 2026-12-11 13:40 ET. Tree: `stab/v0.57` at `05ec992`. Input, not instructions.

**What changed since the first report.** The SHARC runner now runs in the auditor's session (the bench's pins, the
stock files taken from the owner's project and kept outside git). So F3 and F4 are no longer readings of the code:
they are reproduced on the DSP's own code. The clock values fed to it are still mine, not a unit's. Whether a unit
ever produces them is the one thing left for the owner's FUNC line to show.

## F14. (CORRECTED in the fourth report: holds only at a high stock entry.) One stock-tail reading of 250,000 cycles on the block a machine comes up silences FASCIA for the whole pick. Changes how a note plays (candidate cause of the v0.48 video and of Q-R-13 at light load)

- **Reproduction.** `scripts/audit_mswitch_tail.py` (proposed on this branch). It is the runner's own `mswitch`
  scene (a note on track 4 every 10 blocks, the track's machine switched every 20 blocks, FASCIA and a stock
  machine in turn; GUARD on SAFE) with two things added: every clock read is 222,000 cycles into the frame (the
  owner's ENTRY reading), and `AFTER` moves on each block by our time plus a stock tail.

  | case | stock tail fed | LIMIT | FASCIA blocks heard per pick (of 16) |
  |---|---|---|---|
  | control | 190,000 on every block | 393,380 | 16, 16 |
  | spike | 450,000 on the first block of each FASCIA pick, 190,000 otherwise | 166,666 | **0, 0** |
  | spike | 300,000 on that block | 283,407 rising 73 a block | **0** |
  | spike | 250,000 on that block | 333,395 rising 60 a block | **0** |

  Results: `docs/audit/data/mswitch_tail*.json` (the row of every block, LIMIT and TAIL by block).
- **What it shows.** With a stock entry of 222,000, a struck FASCIA note needs LIMIT above about 335,000, which
  is a held tail under about 245,000. The control's 190,000 passes; one reading of 250,000 does not, and because
  TAIL eases by 1/4096 a frame the pick stays silent for all of its 20 blocks. Both of its notes are kept six
  blocks and dropped (F4). The stock machine in the other turns is not under the guard and plays.
- **How long.** `scripts/audit_long_frame.py` feeds one 450,000 reading into a 190,000 tail and compares the
  DSP's LIMIT, HARD and TAIL with the integer recursion read off `guard.tail_limit`: equal on all 24 blocks
  (`docs/audit/data/f3_long_frame.json`). Run on, the recursion gives the time until a voice fits again above an
  entry of 222,000: 0.84 s for a voice expected at 30,000, 1.12 s at 62,000, **1.58 s for a struck FASCIA or
  STRATA note** (the 108,000 floor).
- **Why this could be the video.** "FASCIA loads silent; the next machine plays; back to FASCIA, it plays" is what
  this gives if a MACHINE SEL pick sometimes makes one long frame on the DSP: the pick is silent for a second or
  more, a stock machine is unaffected, and a later pick that falls outside the sag plays. `step_mswitch`'s
  "loaded late" case tests the late block itself (K 40) and passes; it never feeds a tail, so it cannot see this.
- **What is not shown.** That a pick, or anything else, makes a long tail reading on a unit, and what ENTRY is on
  a light project (at a lower entry the threshold tail is higher by the same amount). The FUNC line's new LO and
  TAIL fields can show both, with F13's caveat that LO is sampled.
- **Suggested fix.** As F3: do not let one frame set TAIL. With that alone the three spike rows above would
  play. A runner step for it is this script with its check inverted; it fails today by design.

## F15. The footprint baseline is older than the sine move, and table lookups make it report "new memory" for unchanged code. Cosmetic today; it decides whether the memmap gate step can be trusted

- **Evidence.** `scripts/sharc_memmap.py --steps stock` on `05ec992` ends with `NEW memory for fascia`: 59 ranges,
  580 bytes, `0x8bf7522c..0x8bf756f0`. That is the walk's sine table in the link's table area. The baseline
  (`docs/memmap-footprint.json`, `17a541b`, 12-10 19:02) was written five minutes before the sine moved there
  (`53f659e`, 19:07). If the gate's `memmap` step fails on new footprint, it fails on `stab/v0.57` as it stands.
- **The wider point.** The baseline is the set of words the scenes happened to read. A lookup reads the entries
  its data selects, so a new patch or scene reads other entries of the same table and is "new memory" again. A
  check that fires on unchanged code gets its baseline rewritten without review, and then it guards nothing.
- **Suggested fix.** Take the baseline's spans from the declared structures (each `Layout`'s rooms, the table
  area's entries with their lengths, the pool's named areas) and let the trace check that every access lies in a
  declared span of its owner. That also gives F8's sub-areas of the pool for free.

## The stock engine's buffers: what I checked, and what it does not cover

The handoff asked me to derive stock's buffers myself. A partial answer, from a trace and not from the code:

- `sharc_memmap.py`'s raw trace keeps stock's own accesses. In the `stock` step (types 0 to 4 and the stock
  filters, modified image against stock) stock code touched 191 spans
  (`docs/audit/data/stock_footprint_stock_step.json`): L1 up to `0x2d0404`, plus RIFT's relocated machine lookup
  at `0x2dee04..0x2dee50` (the intended share); L2 up to `0x20078200`; DDR up to `0x8052fbd0`.
- RIFT's lowest words are L1 `0x2dd600`, L2 `0x20098400` and DDR `0x80600000`. Nothing stock touched in that
  step is within 53 KB (L1), 128 KB (L2) or 848 KB (DDR) of them. This agrees with the static work already in
  `docs/link-research.md` (every DDR immediate in stock's code is under `0x80530be8`).
- **Not covered:** a few blocks of one scene do not walk a delay or reverb line through its whole length; the
  runner does not run FreeRTOS, the idle task, USB or Overbridge; and I have not read stock's code for buffers
  set up through index, base and length registers or for DMA descriptors. `docs/waverider-dsp-compare.md` records
  that no stock render or dispatch routine writes an L or B register. That is the render path only.

## Not done in this pass

The ColdFire side of MACHINE SEL and CLEAR. I looked for what a track CLEAR does to a sample's link state in
`csrc/sampler/` and did not find the path in the time I gave it. It is next.

---

# Third report, 2026-12-11 14:10 ET: a proposed fix for the long frame, tried in the runner

RIFT Stability Auditor, 2026-12-11 14:10 ET. Tree: `stab/v0.57` at `05ec992`. Input, not instructions.

## F16. Proposed code for F3 and F14: the tail is raised only by a reading two frames in a row reach (`guard.TAIL_TWO`)

- **The change** (`src/dnfw/perc/guard.py` on `audit/stability`, switch **off**): in `tail_limit`,
  `TAIL = max(TAIL, min(this frame's reading, the last frame's))` in place of `max(TAIL, this frame's reading)`.
  The last reading is kept in `TAIL_R1`, which is `TRIGNOW`'s word (`0x2de170`, free since v0.55 and named nowhere
  else in `src`, `scripts` or `csrc`). Three instructions, 16 bytes of `perc`.
- **With the switch off the generated code is unchanged:** `scripts/gen_perc_asm.py` rewrites `perc.asm` byte for
  byte (`git status` clean but for `guard.py`).
- **With the switch on** (assembled in the auditor's bench with selache at the bench's pin; with the switch off
  the same toolchain reproduces every object in `sharc_code.json`, so it can be trusted for this):

  | scene | v0.32 rule (today) | `TAIL_TWO` |
  |---|---|---|
  | one reading of 450,000 in a 190,000 tail (`audit_long_frame.py`) | LIMIT 393,380 to 166,666; a struck FASCIA out 1.58 s | LIMIT stays 393,380; nothing left out |
  | three readings of 450,000 in a row (`--frames 3`) | LIMIT falls on the first | LIMIT falls on the second (block 9, not 8), then as today |
  | `audit_mswitch_tail.py`, 450,000 on the block FASCIA comes up | FASCIA heard 0 of 16 blocks | **16 of 16** |
  | the same, control (190,000 throughout) | 16 of 16 | 16 of 16 |

  The DSP's LIMIT, HARD and TAIL equal the script's integer recursion on every block in both modes. Results:
  `docs/audit/data/tail_two_*.json`.
- **What it costs.** A load that really rises is taken one frame (0.67 ms) late. For that one frame LIMIT is too
  high by the size of the rise; the P/8 under LIMIT (83,000 cycles) covers a rise up to that size, and above it
  the frame leans on HARD, which only FASCIA, SILT and JUNCTION can act on (F1). So I would take it together with
  F1's generic pre-entry test, or accept the one frame knowingly.
- **What it does not fix.** The 2.7-second ease after a load that really was there (a stock chord's tail keeps
  RIFT's room small for seconds after it stops), and the steady-state case of F2 and F4 (a held tail above about
  245,000 at an entry of 222,000 admits no FASCIA or STRATA note). Those need the margins and the budget.
- **Not tested:** on a unit; with the first power-on frames (the first reading alone now raises nothing, so LIMIT
  is 0.6 P for one more frame than today: 401,040 against 393,380 in the control's first block); the gate (the
  auditor's bench has no ColdFire emulator, so no gate step other than the SHARC runner's can run there).

---

# Fourth report, 2026-12-11 14:45 ET: a correction to F3, F4 and F14; RIFT's fixed cost

RIFT Stability Auditor, 2026-12-11 14:45 ET. Tree: `stab/v0.57` at `05ec992`. Input, not instructions.

## CORRECTION to F3, F4 and F14: the long frame silences FASCIA only on a project whose stock entry is high. It does not explain fades on a light project

I was wrong on one point in the first and second reports, and it changes what those findings explain.

- **What I said.** That the stock's entry is near 220,000 cycles "even on a silent project", so one long frame
  starves RIFT's voices on any project (first report, F3), and that this is a candidate for Q-R-13 at light load
  and for the v0.48 video (F14).
- **Why that was wrong.** I took `docs/sharc-load.md`'s 62.4 % busy for silent stock, less the tail's 0.29 P, as
  the entry. That remainder also holds the handler's own stretch before `MARK0` (idle_load's A), which is not in
  ENTRY. In the runner a silent block runs 16,700 instructions before our entry and about 140,000 after it
  (`docs/audit/data/tail_steps.json`), so on a light project ENTRY is a small part of the frame. The owner's
  222,000 is fourteen FM voices rendering.
- **What the runner shows at a low entry** (`audit_mswitch_tail.py --entry 30000`): a 450,000 spike takes LIMIT
  to its floor, P/4 = 166,666, and FASCIA still plays 16 of 16 blocks. The floor leaves room for one struck
  FASCIA (108,000) whenever the entry is under about 55,000.
- **What stands.** Everything measured at an entry of 222,000: there one reading of 250,000 silences the pick,
  and a held tail above about 245,000 admits no FASCIA or STRATA note at all (F2, F4, F14's table). F16's fix is
  still right for that case. The arithmetic on the owner's 14-FM project is unchanged.
- **What falls.** F3 and F14 as an explanation of the light-load reports and, unless that tester's project had a
  high entry, of the v0.48 video. **Q-R-13 at light load is unexplained again.** F15's and F16's evidence is not
  affected.
- **What settles it.** ENTRY on a light project, from the owner's FUNC line. If it reads tens of thousands, the
  long frame is a heavy-project fault only.

## F17. RIFT's code costs about 17,000 instructions a block with nothing of RIFT's sounding, 11 % over stock; 12,800 of them fall between ENTRY and the first walk voice, where the budget's sketch counts nothing. Changes how a note plays

- **Evidence.** `scripts/audit_fixed_cost.py` (proposed on this branch): the runner's `stock` scene pair, the same
  silent frames on RIFT's image and on the stock image, instructions attributed by the runner's PC histogram.

  | per silent block | instructions |
  |---|---|
  | stock image, whole routine | 152,888 |
  | RIFT image, whole routine | 169,929 |
  | of which in stock's code | 144,126 |
  | `perc` (the chain head, the voice order) | 2,429 |
  | `smp` (sample machines, recorder, link) | 7,168 |
  | `smear` (its stage) | 604 |
  | `fascia` (the walk and the sanitizer, 16 idle slots) | 2,642 |
  | `mverb` (the plate, in the stock reverb's place) | 12,572 |
  | `route`, `ping`, `block_count` | 388 |

  `pvmix` (MSTR DRIVE, the preview) runs at the handler's site outside this routine and is not in these numbers.
- **Reading it.** The plate costs 12,572 where stock's reverb cost about 8,800 (stock's code runs 8,762 fewer
  instructions on RIFT's image). The 12,843 in `perc`, `smp`, `smear` and the idle walk run after ENTRY is taken
  and before any voice. Today's guard sees them, because it reads the clock at each voice. The budget's
  `HARD - ENTRYP - margin` does not (F2). At stock's average of about 2.7 cycles an instruction (416,000 cycles
  for 152,888) that is of the order of 35,000 cycles: most of the 51,000 the owner's project has.
- **Instructions are not cycles.** `smp`'s share will be dearer than its count if it reads DDR. This gives the
  split, not the price.
- **Suggested fix.** As F2: measure this stretch on the unit and subtract it. And `smp`'s 7,168 with no sample
  voice sounding is the first place I would look for time to give back; it is nearly three times the idle walk.

## A machine change does not lengthen the DSP's stock side (answers part of F14's open question)

`scripts/audit_tail_steps.py`: the `mswitch` scene, 44 blocks, instructions per block from the runner's own count.
Before our entry: 16,659 to 17,143. After our last object: 140,416 to 142,269. Neither moves on the blocks where the
track's machine changes. So if a MACHINE SEL pick makes a long frame on a unit, it comes from something the runner
does not run: another DSP task after the audio work, or what the ColdFire sends at the pick (A4).

## F18. (CONFIRMED in the sixth report.) A released STRATA, ORGAN, CONTOUR or SPALL voice is ended for good after 43 ms of silence after the AMP, whatever silenced it. Changes how a note plays (a reading of the code, not reproduced)

- **Evidence.** `quiet_rest` (`perc/program.py:100`, used by `strata/program.py:312`, `organ:418`, `contour:195`,
  `spall:247`): once the note is released and the track's buffer after the AMP has stayed under 2^-16 for 64
  blocks, the voice's `on` word is cleared. A sequenced note is released as soon as its length ends, so this
  covers nearly every note a pattern plays.
- **When it would be heard.** The silence does not have to be the voice's own. A filter closed by an LFO or an
  envelope, a volume LFO at the bottom of a square or ramp, or a level brought down for longer than 43 ms ends a
  tail that was still ringing, and it does not come back when the filter or level opens. The owner's rule
  (2026-12-01) was to free a voice once silent after the note; the v0.41 review limited it to released voices for
  the held-note case. This is the same case after the note-off.
- **Is it Q-R-13?** STRATA is in that report; FASCIA, which does not use `quiet_rest`, is too. So at most part.
- **Suggested check.** A runner scene: STRATA at DETH 127, a short note, the track's filter closed for 80 blocks
  and opened again. If the tail is gone, this is confirmed. I have not run it: the stock filter's parameters in a
  frame are the build session's ground and I did not want to guess them.

---

# Fifth report, 2026-12-11 15:40 ET: a word taken twice; how long a FASCIA voice lives; the new commits

RIFT Stability Auditor, 2026-12-11 15:40 ET. Tree: `stab/v0.57` at `e182426`. Input, not instructions.

## F19. My own proposal (F16) and the build session's `e182426` took the same free guard word the same afternoon. Would change how a note plays if F16 were ported as first written

- **What happened.** `guard.TRIGNOW` (`0x2DE170`) was marked "unused, kept free" since v0.55. At 13:55 `e182426`
  made it `DROPS` (F4's counter). At 14:10 I pushed F16 with `TAIL_R1 = TRIGNOW`, from a tree fetched at 13:15.
  Ported together, the dropped-note count would be overwritten by every tail reading, and the tail's two-frame
  test would read the count as last frame's tail.
- **Fixed on my side** (`6b1a5f7`): `TAIL_R1 = 0x2DE17C`, the last word under PERC's state at `0x2DE180`, named in
  no source of `src`, `csrc` or `scripts` on `e182426`. Whoever ports F16 should check that word again.
- **Why it is a finding and not only my slip.** This is the hand-picked-address fault of the handoff's second
  belief, happening live between two careful parties in 75 minutes. The memmap trace would not have seen it:
  both users are in the guard's reviewed share, and `perc` and `smp` are both listed owners of it.
- **Suggested fix.** One table for the guard's words (name, address, who writes it), with a unit test that no two
  names share an address unless declared as an alias, and "free" words listed in it instead of in comments. Five
  lines of test; it turns this class into a failing unit step.

## F20. A FASCIA note lives for seconds at full cost, and a quarter of that is more than 60 dB below its own peak. Changes how a note plays (my candidate for the light-load fades; partly measured, not shown on a unit)

- **Measured, the model** (`scripts/audit_fascia_voice_life.py`, `docs/audit/data/fascia_voice_life.json`):
  each of the audition patches, one note released after 10 ms, run until the IDLE rule ends it (a block peaking
  under 1e-5, `model.py:35`). Of 29 patches, 17 run for 2 seconds or more and 2 are still running at 8 seconds.
  The init patch, the vibraphone, runs 5.08 s; it is within 60 dB of its own peak for 3.72 s. Across the 27 that
  end, the median share of a voice's life spent more than 60 dB under its peak is 27 %, and it is 25 % or more
  for 17 of them.
- **Measured, the DSP** (`scripts/audit_fascia_tail_cost.py`, the vibraphone, 240 blocks): the `fascia` object
  runs 63,143 instructions on the strike's block, 51,260 for the next 80 blocks and 39,660 after that, flat. The
  idle walk is about 4,500. I did not run the DSP to the note's end (it is 7,600 blocks); the model says the
  voice is on that long, and nothing in what I read makes a quiet voice cheaper than a loud one.
- **What follows.** With more than one voice on a FASCIA or STRATA track, a line of four notes a second on the
  init patch has twenty voices wanting to ring at once, each at the cost of a loud one. The guard thins the
  oldest, rests them for 32 blocks and brings them back for 64: tails that fade and return. This needs no stock
  load at all, which fits the Q-R-13 reporter's "one light stock track". With VOICES 1 (the default since
  v0.41 for heavy machines) each new note cuts the last one's tail instead, by design; a tester on an older
  project, or one who raised VOICES, gets the thinning.
- **Not shown.** That this is what the reporter heard. It needs the reporter's VOICES setting and patch, which
  the ledger says are still wanted.
- **Suggestions, in order of cost.**
  1. **Steal the quietest released voice, not the oldest.** The walk already keeps each slot's last sample
     (`LASTS`) and could keep a block peak for a few instructions. A quarter of every voice's life is a tail
     nobody hears; taking that one is free. Oldest-first takes the loudest long note as often as not. The owner's
     decision (2026-12-11) says oldest; his plan of 12-05 said "oldest, quietest". This is his to decide and is
     on his to-do list; it does not block stage 1, where the victim's choice is one routine.
  2. **End a FASCIA voice at a higher floor**, as a render for the owner: -80 dB instead of -100 dB shortens the
     vibraphone's 5.1 s by about a second. It is a sound change by the letter, so it goes to him first.
  3. Count voices per machine on the FUNC line, so a report can say how many were ringing.

## The commits made from the first report, checked (read only, nothing of theirs run)

- **`752c3c6` (F10): reads correct.** The sanitizer's test now holds every sample machine's type and the
  Monomachine's; the plate scans its 64 output samples with the sanitizer's own exponent test and, on a bad
  block, zeroes it and clears its magic. One thing to know, not to change: a sample slot wiped by the sanitizer
  gets `lasttype = -1`, which resets a walk machine's voice but nothing in `smp`. If a sample voice's own state
  were the source it would be wiped again every block until its next note. I found no path that makes it so.
- **`e182426` (F4): reads correct**, apart from F19. `DROPS` counts where the kept count passes `KEEP_MAX`.
- **`8fc42b7` (F8, in part)** and **`d407d42`** (the FUNC line's gate step): documents and tests; read, no remark.

## Still not done

The ColdFire side of MACHINE SEL and CLEAR, and the F18 scene. They are next, in that order.

---

# Sixth report, 2026-12-11 16:20 ET: F18 confirmed in the runner; the ColdFire side, read

RIFT Stability Auditor, 2026-12-11 16:20 ET. Tree: `stab/v0.57` at `e182426` (no new commits since 13:55; no
decisions yet on reports 2 to 5). Input, not instructions.

## F18, CONFIRMED: 43 ms of silence after the stock chain ends a released STRATA voice that is still ringing, for good. Changes how a note plays

- **Reproduction.** `scripts/audit_quiet_rest.py` (proposed on this branch), on `e182426`. STRATA on track 0 at
  DETH 127, a note struck at block 1 and released at block 6. In the "silenced" case the track's buffer is zeroed
  as our code is entered on blocks 12 to 89, which is exactly what `mnm_ages`'s `listen` reads as "the block the
  chain left" (`perc/program.py:238-252`). The voice's own output, before the chain, is then read.

  | case | the voice's own output | peak after block 90 |
  |---|---|---|
  | released, control | sounds on every block to 129 | 0.777 |
  | released, chain silent on blocks 12 to 89 | **stops at block 75 and never returns** | 0 |
  | held, chain silent on blocks 12 to 89 | sounds on every block | 0.777 |

  Results: `docs/audit/data/quiet_rest_released.json`, `quiet_rest_held.json`.
- **What it means on a unit.** The voice was at 0.777 of full scale when the rule ended it. Anything that makes
  the track's buffer read under 2^-16 for 64 blocks after the note-off does this: the track's level or AMP volume
  at zero from a knob, an LFO or a parameter lock, and possibly a closed filter or a mute. I have not shown which
  of those reach a true zero in stock's chain; the level at zero must. The same rule is on ORGAN, CONTOUR and
  SPALL (`organ/program.py:418`, `contour:195`, `spall:247`).
- **Why the rule reads the chain.** ORGAN, CONTOUR and SPALL never go quiet by themselves, so their end can only
  be seen after the AMP envelope. That is sound. The fault is treating any silence there as the envelope's end.
- **Suggested fixes, cheapest first.**
  1. For STRATA only, drop the rule: STRATA has its own decay (DETH) and its own end. It was added in v0.41 with
     the other three; I found no note of why STRATA needs it.
  2. For all four, a longer count. 64 blocks is 43 ms. At 3,000 blocks (2 s) a gate or a slow LFO no longer
     ends a tail, and a voice behind a finished envelope is still freed. It costs up to 2 s of a silent voice's
     time, which under the budget is exactly the voice a steal would take first (F20's quietest-first).
  3. Properly: end the voice on the AMP envelope's own state, if a word in stock's record says the envelope has
     finished. I did not look for one.
- **Is this Q-R-13?** It can be part of the STRATA reports (a level lock or LFO on a STRATA track would do it).
  It cannot be the FASCIA ones.

## The ColdFire side of MACHINE SEL: read, nothing found

- A machine's type reaches the DSP in the frame's header word `148 + 2t`, from the per-track mirror stock's frame
  builder already keeps (`waverider/coldfire.py:29-31`, the edit at `0x4002757C`). MACHINE SEL's commit is
  stock's `commit(model, track, type, 1, 1)` at `0x4005BBA0`, hooked only to keep SAMP between two sample
  machines. So a pick changes the frame's type word and the sound's parameters through stock's own path. I found
  nothing RIFT adds at the pick that is sent over the link (A4 stands as a question; the link's kinds are frames,
  entries, tables, wirings and settings, and none is queued by the commit that I could see).
- In the runner the DSP's stock side does not lengthen on a type change (fourth report). The build session's
  `emu_reselect.py` says every FASCIA pick puts the type and a trigger in the frame.
- So I have no mechanism for the v0.48 video on v0.56's code. `step_mswitch`'s docstring already names the
  v0.48 to v0.51 fault (a voice silenced for its note when its first block ran late, fixed in v0.52) as what made
  FASCIA play "only on some selections". The owner's retest on v0.56 is the test of that. If it still fails
  there, the project's ENTRY and VOICES on that track are the two things to record with it.

## A sample after CLEAR: not explained

I read `link.c`'s send queue (`slot_range`, lines 1040-1200). After a load the link walks every slot; a slot whose
bytes the DSP already holds, with a matching sum, is sent as its 16-byte entry only, and any other is read from
the +Drive again at the link's pace. If CLEAR followed by a reload leaves a slot's sum or span not matching, that
slot is silent until its frames have all gone over again, which is "for a while" and scales with the sample's
length. That is a place to look, not a finding: I did not find what CLEAR changes.

## Where the audit stands

Twenty findings in six reports. Confirmed by a run: F9's fix, F14 (at a high entry), F15, F16, F17, F18, F20's
measurements. Corrected: F3, F4 and F14's reach. Open and needing someone else: the owner's FUNC readings
(ENTRY on a light project first), the build session's decisions on reports 2 to 6, and VOICES on the Q-R-13
reporter's track. What I can still do alone is stand up the ColdFire emulator and the coupled harness in my
bench; that is the next pass.

---

# Seventh report, 2026-12-11 15:35 ET (one bounded pass): the build session's port of F15, F16, F18, F19 checked; F21, F22

Read against `stab/v0.57` at `d28ac6f` (new since the last pass: `f136560`, `68ad714`, `fe74380`, `d28ac6f`).
What ran here: `test/test_guard_words.py` (3 passed) and a listing of the guard's words. **No runner scene ran**: the
bench is gone with the container and was not rebuilt in this pass, so everything else below is a reading of the code.
All twenty earlier findings now have a decision in `docs/qa/TAKEN-stability.md`; the backlog is empty.

## The commits made from reports 2 to 6, checked

- **F18 (`f136560`): correct as ported.** `RIFT_QUIET_BLOCKS = 1500` reaches the four sites in `fascia.asm`
  (`0x40` to `0x5dc`: ORGAN, CONTOUR, SPALL, STRATA). The Monomachine's and the Machinedrum's own rests keep 64
  (`perc/program.py:262`, `:566`, `:583`). The cost table that calls a slot "free" at 64 is not a mismatch on RIFT:
  with `RIFT` set no slot gets a cost there (`:208`), so it is zero either way. The runner's new case skips the count
  ahead instead of waiting 1,500 blocks, which tests the compare and not the wait; that is enough.
  Keeping STRATA on the rule is right: I had missed that it never ends by itself at DETH 127. **The port has a cost
  the decision does not mention: F21 below.**
- **F16 (`f136560`): the same three instructions as mine, switch off.** `TAIL_R1 = 0x2DE17C` is inside the zeroed
  state load (`dsp.STATE_DM + STATE_BYTES = 0x2DE180`) and inside `memmap.json`'s reviewed range. A note on my own
  design, not on the port: `TAIL_R1` is written only when a reading is taken, so "two frames in a row" is really
  "two readings in a row"; frames with no idle time between two long ones do not reset it. Small; worth a line in
  the comment before the switch goes on.
- **F19 (`f136560`): the test does what it says.** It covers names in `guard.py` and literals in `src/dnfw`. It does
  not see a guard-range address written in `csrc/` or `scripts/`, or one another module builds from a base plus an
  offset. With `TAIL_R1` the stretch `0x2DE140..0x2DE17F` is full. By the test's own listing 33 words are free in
  `0x2DE000..0x2DE0FF` on `d28ac6f`; stage 1 needs about twenty (16 `WORSTM`, ENTRY's peak, FIXED), so they fit
  there, and should be claimed through the test.
- **F15 (`f136560`): the span is the table's** (`0x8bf75200..0x8bf75708`). Not re-traced here.

## F21. Since F18's port a silent released ORGAN, CONTOUR, SPALL or STRATA voice is rendered for a second instead of 43 ms, ahead of older tails. Changes how a note plays (a reading, not measured)

- Evidence: `quiet_rest` now rests a released voice at 1,500 silent blocks (`perc/program.py:121`). Until then the
  voice is on and takes its full render. The walk goes through PERC's ORDER (`fascia/program.py:4297`): held voices
  first, then released ones, the newest first (`perc/program.py:70`, `RELEASED_BIAS`). So a released voice that
  went silent a moment ago is rendered before every older released voice, including a FASCIA or STRATA tail that is
  still ringing (F20: most of a FASCIA note's life is such a tail).
- What it does on today's guard: on a full frame the voices at the end of ORDER are the ones left out. Until v0.56 a
  finished voice left the queue after 43 ms; now it holds its place for a second. A line of short notes on a track
  with VOICES 4 used to keep about one voice running and now keeps up to four. Q-R-13's fades and the owner's
  JUNCTION and ORGAN ducking are both a frame that is already full, so v0.57 with this change and the old guard is
  likely to thin more than v0.56, not less.
- What it does to the budget (stage 1, point 2): `need` sums every sounding walk slot. A silent voice counts for a
  second, and "the oldest sounding" may be a held note while a silent released voice stays.
- Suggested fix, two small parts:
  1. Old guard: keep the second when there is room and the 43 ms when there is not. Once a block, where
     `mnm_ages` already runs, set one word to 64 if the guard left a voice out on the last block (`LASTSKIP` is not
     zero) and to 1,500 otherwise; `quiet_rest` compares against that word in place of the constant. A dip in level
     ends a tail only on a frame that was already dropping voices. (One new word: pick it with
     `test_guard_words`.)
  2. Budget: `budget_victim` first takes any released slot whose quiet count has reached `MNM_QUIET_BLOCKS`. Its
     track's output has been at zero for 43 ms, so this needs no decision from the owner; his choice (D1) applies
     to the voices that can be heard.
- Scenes: an ORGAN line of eight short notes a second at VOICES 4, counting voices rendered a block with
  `QUIET_REST_64` on and off (the measurement I did not make); the same line beside a FASCIA tail at a tight clock:
  the tail's heard blocks must not fall when `QUIET_REST_64` goes off.

## F22. Budget stage 1 as written: on SAFE its room is today's LIMIT again, and "the oldest" takes the held chord in the owner's own scene. Changes how a note plays (design text, `budget.md` at `fe74380`)

- Evidence, the room: `room = HARD - ENTRY - FIXED - margin`, with `HARD = P - TAIL - P/16` (`guard.py`, v0.50)
  and SAFE's margin P/16. So the room's top is `P - TAIL - P/8`, which is LIMIT (`tail_limit`). On LOOSE it is
  P/32 higher. `need` is summed from eased worst costs, which are at or above what a voice really takes. So on SAFE
  admission is as tight as today's guard or tighter. This is F2 in its new form.
- Evidence, the victim: the acceptance scene is six JUNCTION tracks and a held 4-note ORGAN chord, "no voice of
  the chord thinned". The chord ducks today because that load does not fit under LIMIT. With the same room, a
  JUNCTION strike will not fit at admission either, and the victim is "the oldest sounding": the held chord, older
  than every drum hit. Its `stolen` word is set and it rests until its next note. Today the chord ducks; by the
  text it would lose notes for good. The scene as written can pass only if the load fits, and the report says it
  does not.
- Suggested fix:
  1. The victim's order: a released and silent voice (F21), then a released voice, and a held voice last or never
     (the strike waits in KEPT and counts in DROPS instead). Whether a new note may take a held one is the owner's;
     it is D1 on his list, now with his own scene as the example.
  2. The margin: measure admission against HARD with only the strike's own uncertainty taken off (the difference
     between the machine's worst and its typical strike), not a second fixed share of the frame, and say in the
     text how much higher than LIMIT the room then is on SAFE.
  3. Run the acceptance scene with BUDGET off first and record which rule thins the chord (LIMIT, a rest rule or a
     strike floor). If it is not LIMIT, the arithmetic above is not the cause and the scene tells us which rule is.

## A6. A question on stage 1's room

`FIXED` covers our code before the first walk voice. What of ours runs after the last walk voice and before
`OURS_END` (the sample machines' voices, the recorder), and where do the plate and MSTR DRIVE run: inside our own
time, or inside the stock tail that TAIL reads? TAPE alone is about 23,000 steps a block (`TAKEN-v0.56`, T-C1).
Whatever is inside our time and after the walk is in neither `need`, `FIXED` nor TAIL as the text stands.

## Where the audit stands

Twenty-two findings in seven reports; F1 to F20 decided, F21 and F22 new. Not done in this pass: any runner scene
(F21 is unmeasured), the memmap trace on `f136560`, the coupled harness. The next pass comes with the next firing.

---

# Eighth report, 2026-12-11 15:40 ET (one bounded pass): budget stage 1 attacked before it is built; F23, F24, F25

Asked for by the build session's firing: the last section of `docs/stability/budget.md` at `fe74380`
("Stage 1 as it will be built"). Nothing new had landed on `stab/v0.57` since the seventh report (`d28ac6f`), so
this pass is that one question. It is a reading of the design text against `perc/guard.py`; nothing ran, and stage 1
does not exist as code yet. F21, F22 and A6 of the seventh report are part of the same answer and are not repeated.

## F23. Point 1: the only test left is made before a voice runs, on what it cost last block, with half of today's slack. Could harm a unit if built as written (a frame overrun stops the audio until a power cycle)

- Evidence: with BUDGET on, a sounding voice meets one test, `now + WHOLE > HARD`. WHOLE is "its last whole
  block's cost: what it ran, never eased nor grown" (`guard.py:134`). `HARD = P - TAIL - P/16` (`:105`); today's
  test is against LIMIT, P/8 under the tail. The list of what goes (`budget.md:85`) includes `TRIG_ROOM` and the
  strike expectations.
- Nine of the twelve walk machines have no deadline of their own inside a block (F1). For them a voice that costs
  more this block than last runs to its end whatever the clock says. Three ways that happens: (a) the strike
  block, if a struck voice is tested with WHOLE (the text does not say what a struck voice is tested with; WHOLE
  is then a quiet block of the last note, or nothing); (b) a knob, a parameter lock or an LFO that raises a voice's
  cost mid-note; (c) a machine change on the slot. A FASCIA or STRATA strike is 96,000 to 113,000 cycles
  (`guard.py:375`); P/16 is 41,667.
- Today the same under-guess is caught by LIMIT's P/8, the strike floors and `TRIG_ROOM`. Stage 1 removes all
  three and keeps P/16.
- Suggested fix: the last resort asks `now + max(WHOLE, the machine's floor) > HARD` for a machine with no
  deadline of its own, and `now + strike worst > HARD` on a strike block (the number admission already used).
  The three machines that can end themselves at HARD keep WHOLE alone.
- Scene: one voice of each walk machine at a tight clock, its cost raised mid-note by the knob that moves it
  most, and a strike on a slot whose last note ended quiet; the frame's end must stay before `P - TAIL` on every
  block. This is the scene that says whether stage 1 is safe to gate; I would not turn BUDGET on by default
  without it.

## F24. Point 2: the loop steals before it knows the strike will fit. Changes how a note plays

- Evidence: "If `need > room`: the victim ... gets its `stolen` word set ... repeat until it fits or no victim is
  left. A strike that still does not fit is kept for the next block."
- A strike whose own worst is more than the room can never fit. By the text it first ends every sounding walk
  voice, then waits in KEPT and is dropped after `KEEP_MAX` blocks. On the owner's 14-FM-track project (ENTRY
  222,000; F4: a FASCIA strike needs 108,000) every FASCIA note played would silence all of RIFT's voices and
  then not sound.
- The same on a smaller scale: a strike that would fit after three steals but only two victims exist takes both
  and still does not play.
- Suggested fix: two passes. First add up what the allowed victims would free; steal only if the strike then
  fits, and only as many as it needs. If it cannot fit, nothing is stolen and the strike takes the KEPT and DROPS
  path. A kept strike is tried on the next block's real numbers, not stolen for again unless it now fits.
- Scene: `ENTRY` forced to 222,000, four ORGAN voices held, one FASCIA strike: the ORGAN voices play on, DROPS
  goes up by one.

## F25. Points 2 and 3: the two numbers admission asks with are both too large for the acceptance scene. Changes how a note plays

- **The machine's worst, one word a machine.** `WORSTM` is the running maximum of WHOLE for a machine, eased
  1/4096 a block (half in about 1.9 s). JUNCTION's strikes differ by about two to one between panels; v0.54 added a
  per-slot, tagged memory (`STRIKE[t]`, `guard.py:194`) because one number a type asked every strike "1.5 to 2
  times its cost". A kick track then sets the price of every hat. In the six-JUNCTION scene that is the over-ask
  that decides whether the chord is stolen from.
  Suggested: a strike is asked at its slot's own last strike (`STRIKE[t]`, extended from JUNCTION to every walk
  machine, tagged by stamp) and at `WORSTM` only when the slot has none.
- **ENTRY at its peak.** Admission runs at our entry, where this block's `MARK - MARK0` is known exactly. The
  held peak is the right number for what a voice will need on later blocks, and the wrong one for the strike
  block's extra cost, which is spent now. Suggested: two tests. Sustained: the sounding voices plus the new one's
  running cost fit under the peak ENTRY. Strike block: this block's real entry, FIXED, the sounding voices and
  the strike's full cost fit under HARD. A strike on a block where the stock side is light is then let in.
- Together with F22 (the margin) this is where the room over today's LIMIT comes from; without them stage 1 is
  the old guard with a permanent steal in place of a one-block dip.

## A7. Smaller questions on the text

1. **"Sounding".** How does `keep_triggers` know a walk slot is sounding? Each machine keeps its own `on`. `AT[t]`
   (the block a slot last ran) misses a voice the last resort left out a block ago, and a rested slot keeps a
   stale WHOLE. One mask the walk writes (set when a voice is on, cleared when it rests or is stolen) would do.
2. **The sample machines.** `RESERVE` (`guard.py:58`) is today's expected cost of the sample voices, which run after
   the walk. It is not in `room`. Are strikes on sample slots and on SMEAR admitted by this rule, or left to their
   own? (A6, sharper.)
3. **GUARD OFF.** The margins are given for SAFE and LOOSE. Does BUDGET steal on OFF, and with what margin?
4. **The fade.** A stolen voice's "2-block fade from LASTS" is a ramp from one sample value over 1.3 ms. For a
   loud held voice that is a click (F11's kind). If a held voice can be a victim at all (F22, D1), it wants the
   voice's own release or a longer ramp.

## Verdict on stage 1 as written

Build the last resort (point 1) with F23's test before anything else, and its scene first: it is the part that
protects the unit. Admission as written would turn the owner's ducking chord into missing chord notes (F22) and
can silence a project for a note that never plays (F24). With released voices first, the two-pass steal, per-slot
strike costs and the real entry on the strike block, the design is sound.

---

# Ninth report, 2026-12-11 20:35 ET (one bounded pass): budget stage 1 part 1 and the port of F21 and F23 checked in the runner; F26, F27, F28

Read against `stab/v0.57` at `a7b3918` (new since the eighth report: `39df58a`, `1153211`, `31be9f2`, `3f86e90`,
`a7b3918`). `TAKEN-stability.md` now decides F21 to F25, A6 and A7; nothing of mine is waiting. No reply doc and no
firing message. The SHARC bench was rebuilt for this pass (the list in `LOG.md`), so most of what follows ran:

- `scripts/audit_quiet_n.py` (new): the port of F21, one left-out block. 4 min.
- `scripts/audit_jorgan_tail.py` (new): the runner's own `jorgan` scene, its cases changed to carry a measured stock
  tail, with `guard.BUDGET` off (the committed objects) and on (regenerated in the scratch tree, restored after).
- `test/test_guard_words.py`: 4 passed, with BUDGET off and on.
- `gen_*_asm.py` and `gen_waverider_sharc.py --assemble` on `a7b3918`: every committed object reproduced unchanged.

K below is the runner's clock factor, as in `dcrush` and `jorgan`: I do not know which K the owner's unit is on
this pattern (A8).

## The new commits, checked

- **`31be9f2`, F21 (`QUIET_N`, `SKIPS_PREV`): does what its comment says.** The walk sets the word once a block
  before the first slot (`fascia/program.py:4286`), and the four callers of `quiet_rest` are all walk machines, so
  none reads it stale. `SKIPS` is only ever added to (`guard.py:1337`, `smear/stage.py:243`), so "moved" cannot be
  a reset. `GUARD + 0x34` and `+ 0x38` are named nowhere else in `src`, `csrc`, `scripts` or `memmap.json`. I had
  suggested `LASTSKIP`; `SKIPS` is the better word (it also sees the sample voices and SMEAR). **The rule itself,
  which was my suggestion, has a hole: F26.**
- **`31be9f2`, F23 (WHOLE x 1.25): as described.** One thing the comment does not say: on a block inside
  `REST_KEEP` the older `tested()` (`guard.py:919`) writes R9 again as WHOLE without the quarter, so for the 64
  blocks after a rest a voice is tested at WHOLE alone. That is v0.56's rule for those blocks, so nothing new, but
  the per-machine scene (your gate for BUDGET on) should raise a cost inside those 64 blocks too.
- **`39df58a`, BUDGET part 1: reads correct.** The registers it uses (R11 to R13, I4) are free at that point; the
  strike block and a machine change fall through to today's test as the comment says; JUNCTION's `expect` acts on
  strike blocks only and CONTOUR's is off (`contour.live.CENTRED`), so no `expect` puts LIMIT back on a sounding
  voice. Two small things: the block relies on WHOLE being written, which happens only under
  `REST_HOLD and KEEP_TESTED` (`guard.py:1050`): an `assert` beside `BUDGET` would say so. And if `CENTRED` ever
  goes off, CONTOUR's every-block `expect` (`contour/program.py:562`) would test a sounding CONTOUR voice against
  LIMIT again.
- **`jorgan`: what it judges is narrower than the claim built on it: F27.** Also, its check is waived whenever
  KILLS is not zero (`... or kills or all(n == 0 ...)`). KILLS was 0 in every run here, so it changed nothing today;
  with admission, deadlines will fire in this scene and the waiver would pass a ducking chord.

## F26. One left-out block anywhere ends every released tail that has been quiet for 43 ms. Changes how a note plays (measured)

- Evidence: `QUIET_N` is 64 on any block after one on which `SKIPS` moved, and `quiet_rest` compares a slot's
  quiet count against it with no memory. So a single block on which any voice was left out (one kept strike of a
  chord, one late block, an idle slot's 12,000-cycle floor not fitting) ends, on the next block, every released
  ORGAN, CONTOUR, SPALL and STRATA voice whose count is anywhere from 64 to 1,499. That is F18 again, behind a
  coincidence instead of always.
- Measured (`audit_quiet_n.py`, `docs/audit/data/quiet_n_one_skip.json`): STRATA at DETH 127, struck at block 1,
  released at 6; its track's buffer zeroed after the chain on blocks 12 to 99 (a 59 ms dip: a level LFO, a closed
  filter). Control: it rings on after the dip (peak 0.77), `QUIET_N` 1,500 throughout. With `SKIPS` raised by one
  at block 90: `QUIET_N` reads 64 for that one block, the voice ends there and stays silent after the dip.
- How often a single skip happens at an ordinary load: in `jorgan` at K 1.5 with a measured tail the chord plays
  whole and the frame stays under LIMIT on every block, and `SKIPS` still rose by 8 in 48 blocks on v0.56's
  guard (by 1 with BUDGET on). `guard.py:89` records the same of a 4-note FASCIA chord (a note or two a block).
- Suggested fix (no new word, about three instructions): let the word fall instead of jump.
  `QUIET_N = 1,500` on a block after one with no skip; after one with a skip, `QUIET_N = max(64, QUIET_N - 180)`.
  Eight skipped blocks in a row (5 ms: any real overload, and every rest of `REST_HOLD`) reach 64 as today; one
  stray skip only lowers it to 1,320 for a block, which can end nothing that was not already silent for 0.88 s.
  Zero at load reads as "no skip": 1,500 on the first block.
- Scene: mine, with the skip on one block (the voice must survive) and on eight in a row (it must rest).

## F27. `jorgan` judges BUDGET only with no stock tail measured, where it has 100,000 cycles of room; with a tail, as on a unit, it has 41,667 and the chord still ducks at K 2. Changes how a note plays (measured; a test gap)

- Evidence: the judged case is `(K 2, tail 0)`. With `TAIL` 0, `tail_limit` leaves LIMIT at 0.6 P and HARD at
  0.75 P (`guard.py:467`): 401,040 and 500,001 as the DSP left them. With any tail measured HARD is LIMIT + P/16:
  390,048 and 431,715 at the scene's own 0.29 P. A unit has a measured tail from its first idle stretch on. The
  only case with a tail is K 3, which is reported and not judged.
- Measured (`audit_jorgan_tail.py`; ORGAN voices of the chord that go out for a rest, of 4; 48 blocks):

  | case | BUDGET off (v0.56's guard) | BUDGET on | BUDGET on, without F23's quarter |
  |---|---|---|---|
  | K 2, no tail (the judged case) | 3 | **0** | |
  | K 2, tail 0.29 P | 4 | **2** (t8 out 32 blocks, back 3, out again; t9 out 36) | 2 |
  | K 1.75, tail 0.29 P | 3 | **1** | 0 (three blocks end up to 1,200 cycles past HARD) |
  | K 1.5, tail 0.29 P | 0 | 0 | |

  KILLS 0 everywhere. So part 1 helps at every K (fewer voices rest), and "keeps the owner's chord whole at K 2"
  (`budget.md`, "Stage 1, revised") holds only for the frame without a tail. At K 1.75 the one voice still resting
  is the price of F23's quarter; I would keep the quarter (without it today's P/16 is already overrun) and say so
  in the text.
- A side reading from the same runs: v0.56's guard itself ends one block 1,138 cycles past HARD at K 1.75 with the
  tail (432,853 against 431,715; P - TAIL is 473,381, so the stock's tail still fits). Not new and not a unit
  risk, but it is the size of today's under-guess, measured.
- Suggested fix: judge `jorgan` with the tail poked (0.29 P, and one heavier, since sixteen voices lengthen it),
  at the K the owner's unit turns out to be (A8), and drop the KILLS waiver or bound it. Until then the text should
  say which frame the claim is for.

## F28. (WITHDRAWN 20:50 ET, the same evening: my error, see the correction at the end of this report.) With BUDGET on, our time ends past LIMIT on most blocks, and the sample machines, which run after the walk and are tested against LIMIT, pay for it with their notes

- Evidence, measured (the same runs; blocks of 46 on which `OURS_END - MARK0` is past the mark):

  | case | past LIMIT, off | past LIMIT, on | past LIMIT - 37,500, off | past LIMIT - 37,500, on |
  |---|---|---|---|---|
  | K 2, no tail | 11 | 43 | 41 | 43 |
  | K 2, tail 0.29 P | 12 | 36 | 37 | 43 |
  | K 1.75, tail 0.29 P | 10 | 24 | 23 | 43 |
  | K 1.5, tail 0.29 P | 0 | 1 | 18 | 18 |

  37,500 is a 30,000-cycle sample voice at x 1.25 (the comment above `sampler/program.py:3518`: ONESHOT and GRID about 30,000).
- Evidence, read: the sample voices' `around` (`sampler/program.py:3518`) keeps `limit=LIMIT`, and a sample voice
  left out a second time in one note is stopped until its next note (`struck`, in `guard.skipped`). BUDGET lets the
  walk's sounding voices use LIMIT to HARD on every block, not only on strike blocks. So a ONESHOT or FLEX note
  beside a held chord that sits in that band is left out on its strike, left out again, and stopped: the note is
  lost whole, where on v0.56 the chord's last voice rested and made room. `TAKEN-stability` A7.2 subtracts RESERVE
  in admission, which is not built yet; part 1 as it stands subtracts nothing.
- I did not run a sample voice in this scene, so the lost note is a reading. The scene is small: `jorgan` with one
  ONESHOT track struck every 8th block at K 1.75 with the tail; count its notes heard with BUDGET off and on.
- Suggested fix, either: (a) the last resort leaves RESERVE free: `now + 1.25 x WHOLE > HARD - RESERVE` (RESERVE
  is already this block's sample expectation, `guard.py:58`; today only PERC's limit uses it); or (b) under BUDGET
  the sample voices are tested against HARD as the walk's are. (a) keeps the owner's order of who gives way (a
  sustained voice rests, a sample hit plays); (b) is two instructions but lets a sample voice run into the P/16.
  This should be in before BUDGET goes on by default, with the scene.

## A8. Which K is the unit?

Everything about whether stage 1 fixes the owner's chord turns on where his unit sits between K 1.5 (whole
either way) and K 2 (two voices rest even with BUDGET). One FUNC-line reading on that project (ENTRY, LIMIT, TAIL,
WORST, with the drums playing) gives the real LIMIT, tail and headroom, and the scene can then be set to it. It is
item 8 on his to-do list from me, now with TAIL added.

## Where the audit stands

Twenty-eight findings in nine reports; F1 to F25 decided, F26 and F27 new, F28 withdrawn (two waiting: under the
limit of 8).
Not done in this pass: the per-machine scene of F23 (yours, as the gate),
the memmap trace on `a7b3918`, the ColdFire emulator and the coupled harness (not started; the SHARC bench alone
took the first forty minutes of this pass).

## CORRECTION, 20:50 ET: F28 is withdrawn. The sample machines run before the walk, not after it

- My error: F28 said the sample voices run after the walk. They do not. The chain is `wr_perc` (our entry,
  `keep_triggers`, the limits) -> `wr_smp` (the sample machines) -> `wr_smr` (SMEAR) -> `wr_fsc` (the walk, last)
  -> the shared tail (`gen_perc_asm.py:31`, `gen_smp_asm.py:30`, `gen_smear_asm.py:27`; `end_mark` is called at the
  end of both `sampler/program.py:3550` and `fascia/program.py:4503`, and the walk's is the one that stands). I
  found it while setting up the scene F28 asked for, before running it.
- So a sample voice is tested against LIMIT before any walk voice has run that block, and BUDGET's use of LIMIT to
  HARD by the walk cannot leave it out. **Please do not act on F28's suggested fix.** The frame-end table in F28 is
  measured and stands as data (with BUDGET on, our time ends between LIMIT and HARD on 24 to 43 blocks of 46, so
  the standing margin before the stock's tail is P/16 where v0.56's is mostly P/8); it is part of F27's picture
  and asks for nothing by itself.
- The same wrong order is in two earlier texts of mine, and one line of `TAKEN-stability.md` repeats it:
  - my A7.2 (eighth report): "the sample voices, which run after the walk". Wrong; they run before it.
  - my A6 (seventh report) asked what runs "after the last walk voice and before `OURS_END`". Answer, from the
    chain above: nothing of ours but the shared tail. The sample voices and SMEAR are in the stretch F17 measured
    between ENTRY and the first walk voice.
  - `TAKEN-stability.md`, A6: "the sample voices after the walk are in our time and go into admission's
    FIXED+RESERVE". The arithmetic is still right (admission runs at our entry, before both, so RESERVE and FIXED
    are still ahead of the walk and must come off the room), but the order is the other way round, and it matters
    for one thing: a sample voice's real cost is known by the time the walk starts, so the walk's own tests need no
    RESERVE at all; only admission, which runs before `wr_smp`, does.
- What I checked again after finding this: F26 and F27 rest on runs, not on the order, and stand.

## F26's suggested rule, tried in the runner (21:20 ET)

The rule from F26, in the scratch tree on `a7b3918` (restored afterwards; nothing of it is committed to `src`):

    @@ -4291,7 +4291,13 @@ def program(L: Layout, next_sw: int, prefix: str = "fs", organ_tables: int | Non
             p.ld(12, _Gw.SKIPS_PREV)
             p.st(_Gw.SKIPS_PREV, 0)
             p.iconst(11, _PPw.RIFT_QUIET_BLOCKS)
    -        p.if_(0, "NE", 12, lambda: p.iconst(11, _PPw.MNM_QUIET_BLOCKS), kind="i")
    +        def fall():                            # (audit F26, tried: the word falls 180 a skipped block, never under 64)
    +            p.ld(11, _Gw.QUIET_N)
    +            p.iconst(12, 180)
    +            p.iop(11, 11, "-", 12)
    +            p.iconst(12, _PPw.MNM_QUIET_BLOCKS)
    +            p.iop(11, 11, "MAX", 12)
    +        p.if_(0, "NE", 12, fall, kind="i")
             p.st(_Gw.QUIET_N, 11)
         p.iconst(0, 0)
         p.st(L.order_i, 0)

Five instructions in place of one, no new word. `audit_quiet_n.py` again, the same STRATA tail behind the same dip
(`docs/audit/data/quiet_n_fall_one_skip.json`, `quiet_n_fall_eight_skips.json`):

- one skipped block (`--skips 1`): `QUIET_N` reads 1,320 for a block, then 1,500; **the tail rings on** (peak 0.77,
  as the control). On `a7b3918` as it is, this case ends the voice.
- eight skipped blocks in a row (`--skips 8`): `QUIET_N` falls 1,320, 1,140, ... 240, 64; **the voice rests on the
  eighth**, as F21 wants on a frame that is really dropping voices.

Not checked: the image's size with the four extra instructions, and the runner's own `quiet` cases (they poke the
count, so they should not notice).

# Tenth report, 2026-12-11 23:00 ET: `fc38361`, `b2f3d5f`, `419394f` (rc/v0.57) checked; the f23 scene at its edge; F29

Against `stab/v0.57` = `rc/v0.57` = `419394f`. The SHARC bench was rebuilt (about 15 minutes) and
`gen_waverider_sharc.py --assemble` reproduces every object of that tree unchanged, so `b2f3d5f`'s `fascia.asm` is
the tree's own with `BUDGET = True`. `test_guard_words`: 4 passed. Not checkable here: `419394f` (the ColdFire chunk).

## What `fc38361`'s step f23 covers, and what it leaves

The step holds a SPALL or CONTOUR voice, raises its cost at block 30, and checks our part's end against P - TAIL at
three fixed entries (150,000, 250,000, 330,000). With BUDGET a sounding voice is let in while
`now + 1.25 x WHOLE <= HARD`, so the latest possible end is at one entry: the last that still lets the voice in.
Three fixed entries meet it only by chance (the step's own worst, 461,042, looks like the light voice before the
jump at 330,000, not the jump). Two more gaps against what `TAKEN-stability.md` took for F23 ("every walk machine"):
ORGAN and STRATA are not in it, and no cost is raised inside the 64 kept blocks after a rest (the ninth report's
note on `tested()`).

`scripts/audit_f23_edge.py` (new, read-only: it replaces the step in memory) runs the same scene and finds that
entry by bisection (8 or 9 runs a machine, to about 1,000 cycles). The note begins at entry 150,000 and the entry
rises at block 4 (a strike is tested against LIMIT, so it cannot begin at the edge); the knobs jump at block 12.
TAIL 193,333 poked, SAFE, HARD 431,715, P - TAIL 473,334.

| machine, K | X before | Y after | latest entry let in | worst end | against P - TAIL |
|---|---|---|---|---|---|
| SPALL, 3 | 25,350 | 52,932 | 317,656 | 457,537 | -15,797 |
| CONTOUR, 3 | 37,845 | 57,345 | 301,796 | 446,441 | -26,893 |
| CONTOUR note 84, 3 | 38,955 | 57,297 | 300,663 | 445,248 | -28,086 |
| ORGAN (one rank to all, celeste, tremolo), 3 | 30,114 | 39,411 | 311,425 | 438,097 | -35,237 |
| STRATA (default to `_str_heavy`), 3 | 127,968 | 172,989 | 188,515 | 448,600 | -24,734 |
| SPALL, 4 | 33,800 | 70,576 | 279,140 | 465,648 | -7,686 |
| SPALL, 5 | 42,250 | 88,220 | 241,757 | 474,892 | **+1,558** |

(`docs/audit/data/f23_edge_k3.json`, `f23_edge_spall_k45.json`.)

**Reading.** At K 3, the clock the step uses, part 1 holds at the edge for all five, the closest SPALL with 15,800
cycles left. So `b2f3d5f` is sound by its own gate's measure, and I have nothing against it going out on that.
The room left is what the P/16 under HARD gives (41,667) less `Y - 1.25 X` and about 4,500 of ours after the walk,
and both scale with the clock: SPALL's goes at about K 4.8. Which K a unit is stays open (A8); the rule has no room
to spare for a machine whose worst knob jump is larger than SPALL's, and LIGATURE, SILT and FASCIA were not run.

## F29. Inside the 64 kept blocks after a rest the test asks WHOLE with no quarter, and a STRATA voice whose knobs move there runs our part past P - TAIL at K 3. Could stop the audio (a frame overrun) in a narrow case; in v0.56 as released, not new with BUDGET (measured)

- Where: `guard.py:919`, `tested()` (v0.56's `KEEP_TESTED`). On a block inside `REST_KEEP` it writes R9 again as
  `WHOLE + LIMIT - HARD`, over the `1.25 x WHOLE` that `budget_sounding` (BUDGET) or the ordinary expectation
  (v0.56) had put there. The ninth report noted it from reading; this is the run.
- Scene (`audit_f23_edge.py --rest`): as above, but three blocks at entry 440,000 from block 10: the voice is left
  out, rests (33 blocks out, the rows show it), comes back at block 43 kept for 64; the knobs jump at block 54.

| machine, K 3 | X | Y | latest entry let in | worst end | against P - TAIL |
|---|---|---|---|---|---|
| STRATA | 128,517 | 171,054 | 220,234 | 478,594 | **+5,260** |
| SPALL | 25,395 | 52,941 | 323,319 | 463,557 | -9,777 |
| STRATA, the quarter added in `tested()` (scratch tree) | 128,523 | 171,060 | 188,515 | 446,881 | -26,453 |

  (`docs/audit/data/f23_edge_rest_k3.json`, `f23_edge_rest_k3_quarter.json`.) The latest entry moves by 31,700,
  a quarter of X, which is the missing quarter exactly.
- How narrow: STRATA (the one machine here whose `Y - X` is over P/16: 42,500); a rest in the last 43 ms, which
  needs a frame already overloaded; the heaviest panel reached from the default in one block (an LFO or a p-lock
  on DENS, COHE, RING and the rest moves less); an entry inside the last 5,500 cycles before the test says no; and
  the stock's tail really at its held peak that block, since P - TAIL is where a tail of that length stops fitting,
  not the frame's end. I am not marking it UNIT RISK for those reasons, and because v0.56, on the owner's unit now,
  has the same rule. It is the frame-overrun class all the same, and it fails the criterion step f23 was written to
  hold.
- Suggested fix (tried): the quarter in `tested()` too, two instructions in the leaf (`fascia.asm` 36,001 to
  36,003 instructions):

      p.iop(12, 12, "AND", 13)
      p.lsh(13, 12, -2)
      p.iop(12, 12, "+", 13)

  With BUDGET on, `tested()` then writes what `budget_sounding` already wrote, so under BUDGET the kept branch
  could instead be left out of the emit altogether (smaller, same result); I did not try that form. Scratch tree
  only, restored afterwards.
- Suggested for the step: the entry found by bisection (or computed from WHOLE and the voice's start), ORGAN and
  STRATA added, and one case with a rest first.

## Where the audit stands

Twenty-nine findings in ten reports; F1 to F25 decided; F26, F27 and F29 waiting, A8 open (three waiting: under the
limit of 8). F26 and F27 were not answered before `rc/v0.57` was pushed; both change how a note plays, neither is a
safety matter, so nothing in them argues against the gate. F27 does bear on what the announcement may say: the
chord is whole at K 2 only with no tail measured.

Not done in this pass: LIGATURE, SILT, FASCIA in the edge scene; the memmap trace on `419394f`; the ColdFire
emulator and the coupled harness (still not started: this pass went to the runner checks).

# Eleventh report, 2026-12-12 14:45 ET: the edge handoff's three asks answered in the runner; F30 to F34

Against `stab/v0.58` at `ea95b48` (the handoff names `8c968a6`; the four commits after it change nothing asked
about). `stab/v0.57` = `rc/v0.57` = `c275b15`. The SHARC bench was rebuilt (about 15 minutes); the runner's own
`fsingle` number is reproduced (K 1, TAIL 328,000, the vibraphone, OFF, ENTRY 183,000: our part ends at 271,678).

**Read this first.** The measured deadline is not sound as written (F31, F32, F33), and by itself it starts no
more notes: on the tester's numbers the test at the strike is what refuses them (F34). While measuring it I found
something that matters more than the proposal: **FASCIA's strike floor is below its real strikes, and several
patches run 34,000 to 50,000 instructions with no deadline check (F30). With `EDGE_FASCIA` on, a struck note runs
our part 13,400 cycles past P - TAIL at K 1.3, which is the K the build session reads off the tester's unit.**
`EDGE_FASCIA` is committed off, so nothing shipped has this at that K. As committed, `stab/v0.58` does it from
about K 1.5, and the strike rule of v0.56 and v0.57 from about K 1.67.

## How it was measured

`scripts/audit_post.py` changes nothing in the DSP code. It hooks every `R8 = EMUCLK;` in `fascia.asm`, as
`fsingle` does, and logs each read with its kind: a walk voice begins, its cost is taken, a deadline check, the
end mark. So each block gives the time of every deadline check, the voice's start and end, and OURS_END.

With `--rule post` it emulates the proposal exactly: the clock a deadline check reads is moved by
max(HARD, LIMIT) - D, so the check fires when the real clock passes D = P - TAIL - POST - P/64. POST is kept in
Python by the proposal's rule (the last check to OURS_END, held at its peak, eased by 1/4096 a block, 0 at the
start). With `--adm 1` the voice's own two clock reads are moved the same way, so FASCIA is also admitted against D
(with `EDGE_FASCIA` on, that is the whole of FASCIA's test). `--fired 1` measures POST from the check that fired
instead of the last check.

Three trees were used, each regenerated in the scratch worktree and restored: as committed; `EDGE_FASCIA = True`;
`BUDGET_STRIKE = False` (the strike rule of v0.56 and v0.57). The results are `docs/audit/data/post_*.json`.

## The new commits, checked

- **`2aae4d4` (reports 9 and 10 taken):** F26's falling `QUIET_N` is in `fascia/program.py` as tried. Read, not run
  again.
- **`05c5fd9`: F29's fix is off.** `KEPT_QUARTER = False`, because the gate's `mixcut` at K 3 silenced a held FASCIA
  for its whole note with it. So v0.57 has F29's case as v0.56 has it (STRATA 5,260 past P - TAIL at K 3, narrow).
  `TAKEN-stability.md`'s F29 row still says "taken"; `TAKEN-v0.57.md` has it right. The row wants correcting, and
  F29 stays open on my list.
- **`c275b15`:** the gate's own scenes and footprint spans. Nothing of mine in it.

## F30. FASCIA's strike floor is under its real strikes, and five patches have long stretches with no deadline check. Could stop the audio (a frame overrun), measured

**What the floor is.** A struck FASCIA note is expected at 108,000 cycles (`FASCIA_FLOOR`, "its heaviest audition
strike, 94,510, plus a seventh"), or 95,000 with `EDGE_FASCIA`. The floor is in cycles. The cost is instructions
times K.

**What the strikes cost.** All 30 audition patches at K 1 (note 60, full velocity, the first strike after load;
`post_fascia_uncuttable_k1.json`, from `scripts/audit_post_sweep_table.py`):

| patch | strike block | start to the first check | widest gap between checks | last check to OURS_END |
|---|---|---|---|---|
| 20 snare wires | 121,828 | 48,200 | 36,085 | 15,560 |
| 30 water glass | 114,275 | 37,634 | 4,327 | 49,893 |
| 23 bowed string resin | 100,776 | 40,316 | 34,160 | 11,395 |
| 19 thump tom choke | 99,554 | 52,201 | 3,460 | 15,074 |
| 08 glass harmonica | 99,389 | 38,210 | 34,160 | 11,422 |
| 24 bow scrape plate | 98,375 | 37,215 | 34,160 | 11,395 |
| 06 plasticine | 98,112 | 51,313 | 4,467 | 14,225 |
| 22 col legno strings | 96,994 | 48,604 | 7,167 | 13,976 |
| 29 water droplet vibe | 96,354 | 26,137 | 4,327 | 49,423 |
| 25 blown tube | 73,644 | 26,842 | 24,052 | 10,929 |
| 03 vibraphone | 59,029 | 27,337 | 4,327 | 10,898 |
| the other 19 | 57,209 to 94,252 | 25,497 to 50,149 | 3,479 to 7,180 | 10,898 to 14,221 |

- Nine strikes cost more than 94,510 at K 1, and two cost more than the 108,000 floor itself.
- Snare wires, the two bowed patches, glass harmonica and blown tube run 24,000 to 36,000 instructions between two
  checks (between the two bodies' mode loops).
- The two water patches run 49,400 and 49,900 instructions after their last check. HARD stands P/16 = 41,667 under
  P - TAIL. So for them the deadline cannot keep our part inside P - TAIL even at K 1.

**Where it overruns.** A strike is let in when now + floor reaches the strike's line, and then costs K times its
instructions. For water glass no check can cut the last 49,900 K, so our part passes P - TAIL when
K x 114,275 - floor is more than the room between the line and P - TAIL:

| tree | floor | room | overruns from | measured (TAIL 328,000, SAFE, water glass) |
|---|---|---|---|---|
| v0.56 and v0.57's rule (a strike against LIMIT) | 108,000 | 83,333 | K 1.67 | K 1.8, ENTRY 98,000: **+16,949** |
| `stab/v0.58` as committed (halfway to HARD) | 108,000 | 62,500 | K 1.49 | K 1.6, ENTRY 124,000: **+14,336** |
| `EDGE_FASCIA` on (HARD itself) | 95,000 | 41,667 | K 1.20 | K 1.2, ENTRY 169,000: **+2,087**; K 1.3, ENTRY 166,000: **+13,400** |

In all three the deadline never fired (KILLS did not move): the voice passed its last check before HARD and ran
on. Snare wires with `EDGE_FASCIA` at K 1.2 stayed 5,236 inside, because a check happened to fall 15,800 past
HARD; its 36,000-instruction gap can sit across HARD as easily.

**How much it matters.** The first row is the released firmware, and K 1.67 is above the 1.1 to 1.3 read off the
tester's unit, on one patch, in a band of entries about 17,000 wide, with the stock's tail at its held peak. I do
not call that a unit risk. It is why v0.58's two changes need care: each takes room from the same margin, and
`EDGE_FASCIA` leaves none at the unit's own K. The unit's K is still A8.

**This is also `fsingle`'s K 3 overshoot.** edge.md puts it down to P/16 not covering the work after the check.
On the bell at K 3 the first check of the heavy block comes 113,805 cycles after the voice starts, and 49,000 more
follow the check that fires: 163,000 that no deadline can cut, against a floor of 95,000 or 108,000. No placing of
the deadline passes that scene (measured below, F33).

**Suggested fix, in the order I would take it:**
1. Do not turn `EDGE_FASCIA` on with a 95,000 floor.
2. Put a deadline check in the three unchecked stretches (between the bodies' loops; in the water patches' last
   49,900; before the first mode on a strike block). That bounds what cannot be cut for every patch.
3. Take the strike's expectation from the slot's own last strike, as JUNCTION's `STRIKE[t]` does since v0.54, and
   keep the floor for a slot with no strike measured. Then the expectation scales with K, which a constant cannot.
4. Add the scene to the runner: every audition patch struck at the latest entry that lets it in, at K 1.3 and
   K 2, our part inside P - TAIL. `audit_post.py --patch NAME` is that scene for one patch.

Not measured: other notes and velocities (a lower note may run more modes), and VOICES above 1.

## F31. The proposal's POST counts every walk voice that runs after FASCIA, and the order changes at each strike. Changes how a note plays, measured

POST is "the time from FASCIA's last deadline check to OURS_END". The walk runs the newest strike first. So
whatever was struck before the FASCIA note runs after it, inside POST.

FASCIA (the vibraphone) on track 0, a CONTOUR voice on track 1, K 1, TAIL 328,000, ENTRY 160,000 to 165,000
(`post_fc_k1_*.json`, `post_fc_heavy_k1_*.json`):

| | POST read | the deadline D |
|---|---|---|
| CONTOUR struck last (it runs first) | 10,796 | 316,990 |
| FASCIA struck again (CONTOUR, 12,600, now runs after it) | 23,726 | 304,525 |
| the same with CONTOUR's heavy panel (19,400) | 30,524 | 297,730 |

- POST steps by the other voice's whole cost on the block FASCIA is struck. That is the "jump within one frame".
- With one 19,400-cycle voice behind it, D is back at today's HARD (297,081), and the proposal has gained nothing.
- With more behind it (a 42,000 CONTOUR as edge.md measures, a STRATA, an ORGAN chord), D is below today's HARD,
  and FASCIA is cut and refused earlier than today. A second FASCIA voice behind does not count: its checks move
  the "last check".
- Held at its peak, one such block keeps D down for seconds after the other voice has stopped.

The voices behind FASCIA are let in by their own tests against HARD. POST does not need to cover them.

**Suggested fix:** measure inside the voice, from the check to the voice's own end (the cost read in `after()`),
and add the walk's fixed end as a constant (1,707 instructions here).

## F32. POST starts at 0 and eases toward 0 when no FASCIA voice sounds, and then the deadline is too late. Could stop the audio at a high K, measured

With POST 0, D = P - TAIL - P/64. A voice the deadline cuts then ends POST later.

| scene (SAFE, `EDGE_FASCIA` on) | today | the proposal, the first strike |
|---|---|---|
| the bell, K 3, TAIL 193,333, ENTRY 230,000 | +9,170 | **+33,080** past P - TAIL |
| the vibraphone, K 3, ENTRY 230,000, admitted against D too | -3,982 | **+20,315** |

- At K 1 the loss is small: POST is about 11,000 and P/64 is 10,417, so a cut voice ends about 500 past P - TAIL.
  At K 1.3 it is about 3,800 past.
- It is not only the first frames. Eased by 1/4096 a block, POST loses a third in 1.1 s and two thirds in 3 s of a
  pattern with no FASCIA note. The next note is the one with the late deadline, and it is a strike, the heaviest
  block.
- ENTRY 196,000 at K 1 shows the other side: the first note starts while POST is 0 (D 328,251) and the second is
  refused once POST is read (D 317,347).
- The proposal also needs today's branch for no tail measured (TAIL 0 means no reading, not no tail). As written,
  D would be P - POST - P/64.

**Suggested fix:** start POST at 3P/64, so D begins at today's HARD. Never ease it on a block with no reading.
On a block with a reading, take a higher one at once and move a fraction toward a lower one.

## F33. "The last check" is not the check that fired, so the overshoot the proposal is for stays. Measured

`deadline_f` goes on being called at every fourth mode after the voice is dead. So on a cut block the last check
is late in the loop, and POST as worded reads short.

The bell, K 3, ENTRY 230,000 (`post_bell_k3_*.json`):

| | POST read on a cut block | from the check that fired | the heavy block after a strike |
|---|---|---|---|
| today (HARD) | | 48,414 to 48,792 | **+7,475** |
| the proposal as worded | 32,415 to 32,742 | 43,215 to 48,792 | **+7,475**, unchanged (D 430,494; HARD is 431,715) |
| POST from the check that fired | 49,173 | | **+3,401** (D 413,828) |

- As worded, D at K 3 comes out within 1,500 of today's HARD, and nothing changes.
- Measured from the firing check, D is 17,900 earlier and the block still overshoots. Its first check comes at
  427,562, after D: the voice cannot be cut before its first check. That is F30's point again. The strike was let
  in on a floor of 95,000 and needs 163,000 that cannot be cut.

**Suggested fix:** store the check's clock only while the voice is not dead (or skip the check once it is, which
also saves its instructions). And do not judge the proposal by `fsingle` at K 3 until F30's floor is dealt with.

## F34. On the tester's numbers the test at the strike refuses the notes, not the deadline; and two lines of edge.md are not what the runner does. Changes how a note plays, measured

**Two corrections to edge.md ("Measured after").**
- "ENTRY 215,000 and up: no note sounds ... the deadline ends the voice before it is heard." The voice is never
  entered. The log shows the read before the voice and nothing after it: no check, no cost, KILLS unchanged. OFF
  still asks a strike for its floor less P/8 (`_mask_only`, since v0.41), so a strike starts only while
  now + 108,000 is at most P - TAIL. At K 1 that is ENTRY 203,000.
- OFF is not "deadline only" for a sounding voice since BUDGET. A held note with the entry raised to 240,000 is
  left out by the last resort on every block and is heard on 5 blocks of 12 (`post_f_k1_today_rise.json`).

**What sets the latest entry.** The walk's first voice begins 27,400 instructions after our entry. A strike starts
while ENTRY + 27,400 K + its expectation is at most its line. In the runner (K 1, TAIL 328,000, SAFE,
`EDGE_FASCIA` on; `post_edge_k1_safe_*.json`):

| | line | latest ENTRY | ENTRY 183,000 | 196,000 | 207,000 |
|---|---|---|---|---|---|
| today | HARD 297,081 | 174,600 | 0 of 2 | | 0 of 2 |
| the proposal, admitted against D | D 317,300 | 194,800 | 2 of 2 | the first only | 0 of 2 |

(At 196,000 the JSON's `started` says 2 of 2: it counts a strike as started while the first note still rings. The
log has no voice entered on the second strike.)

The vibraphone's strike block really costs 59,029. The 95,000 floor asks 36,000 more than that, and the whole
proposal moves the line by 20,000. With the deadline alone (admission left at HARD) no note starts that does not
start today.

**The same sums with the unit's numbers** (K 1.2, P - TAIL 322,000, so HARD 280,300; the vibraphone's strike
70,800; its unit's ENTRY 183,000 to 207,000; not run, the measured costs scaled):

| the strike is expected at | against | latest ENTRY |
|---|---|---|
| 108,000 | halfway (v0.58) | 118,600 |
| 95,000 | HARD (`EDGE_FASCIA`) | 152,400 |
| 95,000 | D (the proposal, POST 13,100) | 170,600 |
| its own last strike x 1.25 | HARD | 158,900 |
| its own last strike | HARD | 176,600 |
| its own last strike | D | 194,800 |
| what fits at all (the strike ends at P - TAIL) | | 218,000 |

Only the last rule but one reaches 183,000, and none reaches 207,000. On these numbers the frame is that full,
unless the tail is not what LIMIT says (ask 3).

## Ask 1, the questions as put

- **Is it sound?** Not as written: F31, F32, F33. With the three fixes it is a sound way to place the deadline of
  one voice. It gains about 20,000 cycles at K 1 for a voice with nothing behind it, and only if admission moves
  with it.
- **POST jumping within one frame.** F31: it jumps on FASCIA's own strike by the cost of the voices behind it.
  Upward, the frame of the jump is covered only by P/64, 10,417 cycles.
- **SILT's and JUNCTION's deadlines.** Untouched if D is a word of FASCIA's own and HARD stays. But a FASCIA voice
  let in to end between HARD and D leaves every voice behind it in the walk out for that block (`past_hard`). On
  the blocks FASCIA is struck it runs first, so the others are what gives. Read, not measured.
- **The first frames.** F32.
- **The margin.** P/16 under HARD is also what covers a step up in the stock's tail from one frame to the next,
  and F16 (`TAIL_TWO`) leans on it for the frame it lets pass. P/64 leaves a quarter of that. The two proposals
  draw on the same margin and want deciding together. Read, not measured.

## Ask 2: the memory words. Seventeen are free, checked against `ea95b48`

- **`COST_PERC`'s sixteen words, `0x2DE040` to `0x2DE07C`, and `GUARD + 0x3C`.** No generated object names an
  address from `0x2DE03C` to `0x2DE07F` (every `0x2de...` literal in `csrc/waverider/sharc/*.asm` listed), and the
  traced footprint has no object touching them (`memmap-footprint.json`: smp's spans end at `0x2DE034` and begin
  again at `0x2DE080`; fascia's reach `0x2DE03C`). RIFT has no PERC walk; `sampler/program.py` says the same of
  the words ("which nothing in RIFT writes"). They are in the guard's reviewed share and in the block loaded as
  zeros (`STATE_DM`, `0x380` bytes).
- **`RES_I` (`0x2DE0E0`)** is unnamed in the objects too: `perc_limit` is not emitted in RIFT.
- **`COUNT` is not safe to reuse.** The zeroing and fade loops write it (`skipped()`, `fade_lasts`, the fade in
  `after()`), and a left-out voice behind FASCIA runs them between a check and the end mark.
- **`TAIL_R1`** stays F16's.

So no transient needs sharing. I would name two of `COST_PERC`'s words, and add to `test_guard_words` that no
object names an address in the old array, so the next claim is checked by the test and not by a grep.

## Ask 3: would F16 alone fix this unit? Only if the tail is one-frame spikes, and the photos already argue against a single held spike

- **A spike held "for seconds" would not look like the photos.** TAIL eases by 1/4096 a frame, so LIMIT climbs
  8,000 cycles in 65 ms and 100,000 in about a second after a spike. LIMIT reads 238,000 to 246,000 on every one
  of the tester's projects. So either the tail is steady, or it is re-armed at least about fifteen times a second.
- **The tail does not follow the load.** LIMIT is the same on his light project (ENTRY 20,000) as on the heavy one
  (182,000). A tail of about 343,000 with almost nothing playing is 150,000 more than the 0.29 P measured on the
  owner's unit with few voices. Something outside the voices is in it.
- **If it is one-frame spikes that recur,** `TAIL_TWO` removes every one of them, TAIL falls to the steady level,
  and this unit's one-track case is fixed: one FASCIA voice ends near 290,000, and even a spike frame of 343,000
  after it fits in 666,667. A fuller project would then run over on each spike frame, which is what F16 gives up.
- **If it is steady,** F16 changes nothing and the frame is that full (F34's last table).
- **What tells them apart.** v0.57's TAIL readout shows the held peak, which is the same in both cases. The raw
  reading beside it tells: store this frame's reading in `TAIL_R1` whatever `TAIL_TWO` is (one instruction) and
  show it. Without new firmware: watch LIMIT on the FUNC line for a few seconds on the light project. Climbing
  digits that snap back are spikes.
- **Worth asking the tester:** whether USB is attached or Overbridge is running, and which stock effects are on,
  since the tail is the same with nothing playing.

## SILT's and JUNCTION's own deadlines, measured the same way

One voice each on its default panel, K 1 (`post_silt_junction_k1.json`):

| machine | strike block | checks a block | start to the first check (strike) | widest gap | last check to OURS_END |
|---|---|---|---|---|---|
| JUNCTION KICK | 32,899 | 8 | 14,235 | 2,215 | 4,898 |
| JUNCTION SNARE | 39,649 | 8 | 16,203 | 3,207 | 5,274 |
| JUNCTION HAT | 38,700 | 8 | 16,120 | 3,020 | 5,287 |
| JUNCTION CLAP | 44,806 | 8 | 15,563 | 3,571 | 6,254 |
| JUNCTION CYMBAL | 52,995 | 8 | 17,831 | 4,814 | 6,786 |
| JUNCTION TOM | 36,587 | 8 | 15,395 | 2,531 | 5,214 |
| SILT | 25,614 | 3 | 11,227 | 4,571 | 6,958 |

Nothing here is like F30: a cut voice ends at most about 7,000 instructions after its last check, which P/16
covers up to about K 6. FASCIA is the one machine whose deadline has holes. Default panels only; SILT's heavier
panels and JUNCTION's knobs up are not measured.

## Where the audit stands

Thirty-four findings in eleven reports. Waiting for a decision: F30 to F34 and the three asks' answers (five, under
the limit of 8). F29 is open again in fact (its fix is off). A8, the unit's K, now decides how much room F30
leaves.

Not done in this pass: other notes, velocities and VOICES for F30's table; SILT's and JUNCTION's heavier panels;
the ColdFire emulator and the coupled harness, still not started.

# Twelfth report, 2026-12-12 19:00 ET: F30's port checked in the runner (`2e0ac81`, `3f66b31`); F35 to F37

Against `stab/v0.58` at `ab72b69`. `stab/v0.57` is at `e1ac765` (a memmap owner added; read). A firing at 17:28 ET
with no message. The SHARC bench was rebuilt (about 15 minutes). The objects regenerate unchanged and
`test_guard_words` passes (4).

**Read this first.** `DEAD_GATES` does what F30 asked: in every run below our part now ends inside P - TAIL, where
the same scene ran up to 25,900 cycles past it before. But the test in front of the post stage holds a slot silent
for good in a wide band of entries (F35). **The vibraphone, FASCIA's first patch, is silent on every block from
ENTRY 164,000 to 188,000 at K 1.3, and at 185,000 and 200,000 at K 1 (TAIL 328,000, SAFE). The tree without the
gates plays every note there, and ends 35,000 to 65,000 cycles inside P - TAIL.** Nothing released has this:
it is on `stab/v0.58` only. It is not a unit risk (a silent track, no overrun). `FSTRIKE` changes none of these
runs: every number is the same with it off.

**And one that is older than the gates (F36).** A FASCIA voice that is already sounding is never cut for its post
stage, and with the post effects on that stage is 60,000 cycles at K 1. When the entry rises under a held note,
or the effects are turned on in one, our part ends past P - TAIL on every block of the note: **+9,700 at K 1
(ENTRY 215,000) and +10,600 to +38,500 at K 1.3 (ENTRY 170,000 to 198,000), the same in v0.56 as released, in
`stab/v0.57` (the release candidate) and in `stab/v0.58` without the gates.** With the gates it is one block
(+25,670, +38,670), then the slot is silent (F35). I have not called it a unit risk, as with F29 and F30: it
needs a heavy stock load and a late entry under a ringing FASCIA voice with WATR or several effects on, the
overrun is against the held peak of the stock's tail, and v0.57 does nothing here that v0.56 does not. But it is
in what testers run, at the K read off a tester's unit.

## How it was measured

`scripts/audit_post.py`, as in the eleventh report, with 40 blocks and a strike every 8 (five notes). New options:
`--patch2 NAME --swap B` changes the slot's patch at block B, and `--panel` / `--panel2 "WATR=127,..."` set knobs
over a patch. One FASCIA voice on track 0, note 60, full velocity, TAIL 328,000, SAFE. So HARD is 297,081 and
P - TAIL is 338,667.

Three trees, each a scratch worktree regenerated from `ab72b69`, nothing of them committed:

- **tip**: as committed (`DEAD_GATES` and `FSTRIKE` on).
- **no FSTRIKE**: `guard.FSTRIKE = False`.
- **no gates**: `fascia.program.DEAD_GATES = False` and `FSTRIKE = False`. This is `ea95b48`'s FASCIA.

"Heard" is a block whose output peak is over 1e-5. "Killed" is a block on which KILLS moved.
The results are `docs/audit/data/gates_*.json`.

## The new commits, checked

- **`2e0ac81` (`DEAD_GATES`): the overrun of F30 is gone.** Water glass, the worst end over five notes:

  | K | ENTRY | no gates | tip |
  |---|---|---|---|
  | 1.3 | 140,000 | -11,566 | -39,473 |
  | 1.3 | 152,000 | **+434** | -53,819 |
  | 1.3 | 164,000 | **+12,434** | -41,819 |
  | 1.3 | 176,000 (after the vibraphone) | **+23,450** | -31,293 |
  | 1.3 | 188,000 (after the vibraphone) | **+25,901** | -28,846 |
  | 1.6 | 100,000 | -8,389 | -42,736 |
  | 1.6 | 112,000 | **+3,611** | -30,736 |
  | 1.6 | 124,000 | **+15,611** | -19,525 |

  edge.md's -19,536 (K 1.6, ENTRY 124,000) is reproduced as -19,525; its K 1.8 run was not repeated. What the tip pays for it
  is F35.
- **`3f66b31` (`FSTRIKE`, `POST_FIRST`):** read, and run with the switch on and off. In these scenes the two trees
  give the same notes, the same killed blocks and ends within 60 cycles of each other. A strike after a lighter
  patch is expected lower than the floor (the vibraphone's 72,509 x 1.25 = 90,636 at K 1.3, where water glass
  costs about 148,000), but the new checks cut it before it runs late: after the change the strike blocks end
  44,000 to 49,000 inside P - TAIL. So I found no overrun from the lower expectation. Not measured: the strike's
  expectation at the edge with two FASCIA voices.
- **`POST_CAP` is defined and never used** (`fascia/program.py:148`; `post_gate` reads the word as it is). See F37.
- **`e1ac765` / `1decc40`, `32feaa9`, `ab72b69`:** read. Nothing to add.

## F35. The test in front of the post stage never corrects itself: a slot whose stage is refused stays silent, and nothing rests it. Changes how a note plays (FASCIA silent on a track), measured

**The rule.** Before the post stage `post_gate` asks: now + POSTC[t] > max(HARD, LIMIT)? If so the block is
killed and the stage is skipped. POSTC[t] is the stage's last measured cost on the slot, and the image loads it as
52,000 (`POST_FIRST`, "WATR's 49,900 and a little"). Only the stage itself writes the word, after it has run.

**So a refusal cannot end.** A stage that is refused is not measured, so the word stays, so it is refused again
on the next block, for as long as the entry stays where it is. Two ways into that state, both measured:

1. **The first value is ten times the vibraphone's stage.** The vibraphone's post stage costs 3,993 cycles at K 1
   and 5,191 at K 1.3. It is expected at 52,000 until it has run once. From the entry where the last check
   plus 52,000 passes HARD it never runs:

   | K | ENTRY | no gates: notes, blocks heard, end | tip: notes, blocks heard, killed, end |
   |---|---|---|---|
   | 1 | 170,000 | 5 of 5, 38 of 40, -79,989 | 5 of 5, 37, 1, -79,910 |
   | 1 | 185,000 | 5 of 5, 38, -64,989 | **0 of 5, 0, 37**, -68,209 |
   | 1 | 200,000 | 5 of 5, 38, -49,989 | **0 of 5, 0, 37**, -53,209 |
   | 1 | 215,000 | 0 of 5 (the strike test refuses it) | the same |
   | 1.3 | 140,000 | 5 of 5, 38, -83,386 | 5 of 5, 37, 1, -83,283 |
   | 1.3 | 152,000 | 5 of 5, 38, -71,386 | 5 of 5, 37, 1, -71,283 |
   | 1.3 | 164,000 | 5 of 5, 38, -59,386 | **0 of 5, 0, 37**, -63,572 |
   | 1.3 | 176,000 | 5 of 5, 38, -47,386 | **0 of 5, 0, 37**, -51,572 |
   | 1.3 | 188,000 | 5 of 5, 38, -35,386 | **0 of 5, 0, 37**, -39,572 |

   At K 1 and ENTRY 185,000 the voice's last check is at 254,341 and the whole voice would end at about 261,700:
   35,000 cycles before HARD itself. It is refused because 254,341 + 52,000 is over 297,081. By the arithmetic the
   silence starts at ENTRY 175,700 at K 1 and 155,000 at K 1.3, and for another TAIL at 503,700 - TAIL (K 1).
2. **A heavy stage's cost outlives it.** Water glass's stage costs 55,270 at K 1.3 and 68,566 at K 1.6. Once it
   has run once at an entry where last check + that cost passes HARD, it never runs again:
   - Water glass alone, K 1.6, ENTRY 112,000 and 124,000: the first note is heard for 2 blocks, then 36 killed
     blocks and four notes that never sound. Without the gates all five notes play (and the frame ends +3,611 and
     +15,611 late on one block of each note: F30).
   - Water glass alone, K 1.3, ENTRY 152,000 and 164,000: nothing is heard at all.
   - Water glass, then the vibraphone on the same slot from the third note (a preset change or a sound lock),
     K 1.3, ENTRY 152,000: the two water notes are silent and the vibraphone plays. At 164,000 to 188,000 both
     are silent. The other way round (the vibraphone, then water glass) at 152,000: the water note sounds for 2
     blocks and the next two notes never start.

**The runner's own `fsingle` says the same.** Run as it stands on the tip (TAIL 193,333, its five entries; 5.5
minutes): ENTRY 120,000 starts 8 of 8; **ENTRY 160,000 starts 0 of 8 and the step fails ("every note starts")**;
ENTRY 200,000 starts 0 of 8, where `463b3d4` reported 8 of 8. The step is not in the gate, so nothing stopped on
it.

**Nothing rests the slot.** On every one of those blocks the voice is entered, runs 44,000 to 80,000 cycles up to
the post stage, is killed and gives no sound. SKIPS never moves (it reads 1 in every run) and KILLS climbs by one
a block. So the last resort does not see it as a voice that does not fit: the cost it stores never holds a post
stage that did not run. The time is spent, the voices behind it get later entries, and the FUNC line's kill count
means "a silent FASCIA slot", not "a cut block".

**A first note loses its first block.** On the tip the first strike on a slot is killed in every run that plays
(140,000 to 170,000: "killed 1", 37 blocks heard for 38), with 80,000 cycles of room: the strike block's last
check plus 52,000 is over HARD. Water glass loses the block after each strike the same way (5 killed blocks for 5
notes at K 1.3, ENTRY 140,000, ending 39,000 inside). A killed block's output is the fade from the last sample,
so the note's first 1.5 ms are missing.

**How much it matters.** The band is where a unit already has little room (a late entry under a heavy stock
load), which is where the fades of Q-R-13 are reported. There the tree before the gates played these notes inside
P - TAIL, and the tip is silent on the slot until the load changes. For the vibraphone that is a new fault, not a
trade for F30: its stage never ran late.

**Suggested fix. The build session's choice; the first is what F30 (2) meant.**
1. **Checks inside the post stage, and no expectation.** The stage is seven effects in a loop (`post()`: RING,
   SHIFT, FORM, WATR, FOLD, CHAR, the VCA). A deadline check before each (the `fdl` leaf that exists, one call
   each) and inside WATR's sample loop if WATR alone is long, with the rest skipped on a met block as body B is.
   Then there is no cost word, no first value and nothing to go stale. The costs of each effect alone are in
   "The post stage's effects" below.
2. **If the test ahead stays:**
   - The first value by what is on, not WATR's for every patch (the vibraphone has only the VCA on).
   - The word tagged with the set of effects that are on, as JUNCTION's STRIKE carries its knob hash, so a cost
     measured under WATR is not used for a patch without it, or the other way round (F36).
   - A refused stage must lead somewhere. Either its expected cost goes into the slot's WHOLE, so the last resort
     and the rest rule take the slot and their retry measures it again; or the stage is tried again every few
     blocks against P - TAIL - P/64, where a measured cost is safe (every refused block above would have ended
     19,000 to 68,000 cycles inside P - TAIL).
3. **The scene must listen.** The scene taken as F30 (4) ("every audition patch at its latest entry, our part
   inside P - TAIL") passes a silent slot. Beside the end it should ask that every note the no-gates tree plays
   inside P - TAIL is heard on the tip. `audit_post.py --patch NAME --entries ...` prints both.

## F36. A sounding FASCIA voice's post stage is not covered: it can be 60,000 cycles at K 1, and it is expected at what it cost last block. Could stop the audio (a frame overrun); in v0.56 as released and in the release candidate; measured

**The post stage's effects, each alone, K 1** (the vibraphone with one knob set; `gates_post_effects_k1.json`):

| on | the post stage, a held block | the strike block, whole voice |
|---|---|---|
| nothing (LPG 0) | 2,654 | 58,062 |
| the vibraphone as it is (the VCA) | 3,993 | 55,776 |
| FOLD 127 | 5,616 | 61,012 |
| CHAR 127 | 6,099 | 61,487 |
| FORM 127 | 7,648 | 63,395 |
| RING 127 | 8,266 | 63,654 |
| SHIFT 100 | 11,549 | 66,971 |
| WATR 127 | 39,813 (42,207 on the strike) | 97,620 |
| all six on water glass | 60,600 (63,286 on the strike) | 135,432 |

So `POST_FIRST` (52,000, "WATR's 49,900 and a little") is under a patch with WATR and the others on by 8,600 to
11,300 at K 1, and the heaviest strike is 135,432, not snare wires' 121,828 (F30's table had only the audition
patches, where no patch has more than one of these on).

**The case.** One vibraphone note, struck at an early entry (130,000 at K 1.3, 110,000 at K 1) and left ringing;
the entry then rises, as it does when stock tracks start playing; TAIL 328,000, SAFE. The end of our part, a
block, against P - TAIL:

| tree | K | what | ENTRY | the block it changes | every block after |
|---|---|---|---|---|---|
| v0.56 as released (`79babb68c`) | 1 | all six effects on from the strike | 200,000 | -5,292 | -5,500 |
| v0.56 as released | 1 | the same | 215,000 | **+9,708** | **+9,400** |
| v0.56 as released | 1.3 | the six turned on at block 13 | 150,000 | -9,438 | -13,000 to -15,700 |
| v0.56 as released | 1.3 | the same | 170,000 | **+10,562** | **+4,300 to +7,000** |
| v0.56 as released | 1.3 | the same | 185,000 | **+25,522** | **+19,300 to +21,900** |
| v0.56 as released | 1.3 | the same | 198,000 | **+38,522** | **+32,300 to +34,900** |
| `stab/v0.57` (`e1ac765`) | 1.3 | the same | 170,000 / 185,000 / 198,000 | **+10,606 / +25,566 / +38,566** | **+4,300 to +34,900** |
| `stab/v0.58`, no gates | 1.3 | the same | 185,000 / 198,000 | **+25,567 / +38,567** | **+21,900 / +34,900** (the next two blocks) |
| `stab/v0.58` tip | 1.3 | the same | 185,000 / 198,000 | **+25,670 / +38,670** | silent (F35), -45,700 to -58,700 |
| `stab/v0.58` tip | 1.3 | WATR alone turned on | 185,000 / 198,000 | -3,944 / **+9,056** | silent, the same |
| `stab/v0.58` tip | 1 | the six turned on at block 13 | 200,000 / 215,000 | -715 / **+14,285** | silent |

In the three trees without the gates KILLS never moves and SKIPS stays at 1 or 2: the voice passes its last
deadline check before HARD (the mode loops are done by then), the post stage then runs 60,000 x K cycles, and
nothing leaves the voice out on the next block. It goes on for as long as the note rings.

**Why the gates do not close it.** `post_gate` asks with the stage's last cost on the slot. A knob, a sound lock
or a preset change moves the real cost from 5,200 to about 85,000 (K 1.3) in one block, and the test passes on the old
number. HARD is only P/16 = 41,667 under P - TAIL, so the block can end well past it (+38,670 measured). This is F23's case (a
cost that jumps in a note) inside FASCIA's own stage, and it is the reason F30 (2) asked for checks in the stretch
and not for an expectation.

**How much it matters.** It needs all of: a heavy stock tail (328,000 here; a tester's unit read 343,000), an
entry of 170,000 or more while a FASCIA voice still rings, and WATR or several post effects on that voice. P - TAIL
is the tail's held peak, so a block that ends 10,000 past it is not always a late frame. The released firmware has
had this since the post effects existed. I do not call it a unit risk; it is the widest of the overruns found so
far, because it lasts for the whole note and starts at K 1.

**Suggested fix.**
1. F35's first: deadline checks inside the post stage (before each effect, and inside WATR's loop, which is
   38,000 of it at K 1), the rest of the stage skipped on a met block. That closes this, F35 and the first-value
   question with one mechanism, and needs no cost word.
2. If the test ahead stays: expect the stage at the heaviest it can be for the effects that are on this block
   (the knobs are read before the stage runs: `ons` in `post()`), not at what it cost last block.
3. A runner scene: a held FASCIA note with the six effects on, the entry rising under it to the latest that
   still enters the voice, at K 1 and 1.3; and the same with the effects turned on in the note. Our part inside
   P - TAIL on every block. `audit_post.py --panel/--panel2 ... --e0 E0 --rise 6 --every 64` is that scene.

Not measured: two FASCIA voices; notes other than 60; SILT's, STRATA's and JUNCTION's heavier panels with a
rising entry (the eleventh report measured their default panels at a fixed entry only).

## F37. `POST_CAP` is never applied, and the post cost word takes whatever one measurement gives. Cosmetic today; it becomes F35 if a measurement is ever long

`fascia/program.py:148` defines `POST_CAP = 200_000` ("a post cost word read as at most this"), and `post_gate`'s
docstring says "at most POST_CAP", but the code loads the word and adds it as it is. The word is written with
clock-after minus clock-before around the stage. Anything that lengthens one measurement (an interrupt inside
the stage on the unit, which the runner does not have) is kept as the stage's cost, and by F35 a cost that does
not fit is never measured again. A MIN with `POST_CAP` on the read does not help that (200,000 never fits
either). What helps is F35's fix; with it this line can go.

**Suggested fix:** with F35. If the word stays, bound what is stored at a small multiple of the heaviest stage
(about 100,000 x the K margin), and let a refusal lead back to a measurement.

## The scene the build session plans (F30 (4)), and what it should assert

"Every audition patch at its latest entry, K 1.3 and 2, our part inside P - TAIL" would have passed the tip: every
run in F35 ends inside P - TAIL, most of them because nothing sounds. Three things to add:
- **Heard.** Each note the same scene plays inside P - TAIL with `DEAD_GATES` off is heard on the tip.
- **The effects.** A panel with WATR and the other five on (no audition patch has it): the heaviest strike and
  the heaviest post stage.
- **Change.** A patch change on the slot between notes, and a knob turned in a held note (F36's scene).

## The long task: the ColdFire emulator and the coupled harness now run in the auditor's bench

Started this pass, beside the runner work. What stands (rebuilt in about 25 minutes; the list is in `LOG.md`):
- The m68k toolchain, digikit's venv at its lock, the bench's archived `libunicorn.so.2` in it (the patched
  Unicorn was not rebuilt: the archived file is what every run uses), `emu.unicorn_compat` and the EMAC probe
  pass, the `emu/` fingerprint is the bench's (`0a0bc6ed92e55d85`), the boot ladder snapshots copied in.
- **The build under test is the released v0.56 file from the `builds` branch** (sha256 `6741dac5f7b1...`, as
  `FIRMWARE.md`), kept outside every repository. I build nothing. The scripts run from a worktree at v0.56's
  source (`79babb68c`), with `emu_reselect.py` copied in from `stab/v0.57`.
- `emu_machine_boot.py` on it: **PASS** (6 minutes; the kit set at the first draw, 37 frames after, no low read,
  no EXCEPTION).
- `emu_reselect.py`, ColdFire only, picks 18,19,18,20,18,0,18,2,18: **PASS** as the script judges (about 20
  minutes).
- `emu_reselect.py --dsp` (both processors, PyPy): runs, about 11 s a period as the build session said, and no
  pick is heard, the stock FM DRUM included (0 of 8 periods). That is the harness limit the handoff names, now
  seen here too. So this harness cannot yet say whether a note sounds after a pick.

**One thing it does show, and I cannot yet tell what it means (A9).** `scripts/audit_reselect.py` is the same
scene with the frame's machine word printed at more points (`docs/audit/data/reselect_v056_nodsp.log`,
`reselect_v056_dsp.log`):

| step | kit type | the frame's machine word |
|---|---|---|
| fresh boot, FM TONE picked | 0 | 1 on all 16 tracks |
| FM DRUM (2) picked, before a trigger | 2 | 1 |
| the trigger held | 2 | 2 |
| FASCIA (18) picked, before a trigger | 18 | 2 |
| the trigger held | 18 | 18 |
| FM TONE (0) picked, before and during the trigger | 0 | **18** |
| STRATA (19) picked, the trigger held | 19 | 18 |
| FM DRUM (2) picked, before and during the trigger | 2 | **18** |

The same with the DSP running, as far as that run went (2, 18, 0). So in this emulator the word follows a pick
at the next trigger from a stock machine to a stock machine or to ours, and does not go back from ours to a stock
machine. On a unit that would mean a stock machine dispatched as the walk after FASCIA, which testers would have
reported at once, and the tester's video shows the machine after FASCIA playing. So I take it for a limit of the
harness until shown otherwise, and it is not a finding. But `emu_reselect.py` passes it only because, for a stock
pick, it does not look at the word (`good = got == t and (t < 18 or set(types) == {18})`), so the script as it
stands cannot see a stale 18 either way.

**The writer, found at the end of the pass** (`audit_reselect.py` now hooks every write to the word;
`reselect_v056_writes.log`): one place writes it in every phase, 3 or 4 times before a trigger and 12 to 15
through one, at pc `0x40027582` as Unicorn reports it (the start of the translated block, so the instruction is
near there, not at it). The bytes there are stock's, unchanged by the build. So stock's composer copies the word
every period from somewhere else, and that source went 1, 2, 18 and then stayed 18. Our code does not write the
frame's word itself.

**Next for this task:** find the source the composer reads (a read hook in the same block) and who writes it at
a trigger: stock's voice set-up or our hook, and why it is not written at a stock machine's trigger after one of
ours. Then why no note is heard with `--dsp`, and the same scene on v0.48's build (also on `builds`) against the
tester's video.

## Where the audit stands

Thirty-seven findings in twelve reports. Waiting for a decision: F35, F36, F37 and A9 (four, under the limit of 8).
F29 is deferred to v0.58 by the build session; A8 (the unit's K) is the owner's reading and now also sets how far
F36 reaches.

Not done in this pass: F30's table at other notes, velocities and VOICES; SILT's and JUNCTION's heavier panels;
two FASCIA voices in the scenes above; the frame-word question (A9).

# Thirteenth report, 2026-12-12 21:15 ET: the firing's message answered (the sweep, `FSTRIKE` attacked, `RESCUE_RANGE`); F38

The message of the 17:27 firing reached the session after the twelfth report was pushed (as on 12-11). It asks
for three things on `stab/v0.58` at `3f66b31` / `ab72b69`: the `audit_post` sweep again (every audition patch,
K 1.3 and 2), an attack on `FSTRIKE` (a patch change between strikes; a JUNCTION tag meeting `FTAG`; the
KILLS == KILL0 keep rule), and a look at CONTOUR's `RESCUE_RANGE` (`b6f663c`). This report is those three. The
twelfth report already holds the main result on the same tree (F35, F36).

## `FSTRIKE` attacked: it holds; two small notes

- **A patch change between strikes: no overrun, and no note lost to it.** Water glass then the vibraphone, and the
  vibraphone then water glass, on one slot, K 1.3, ENTRY 30,000 to 188,000 (ten entries), `FSTRIKE` on and off.
  The two trees give the same notes, the same killed blocks, and ends within 60 cycles. After a heavy strike is
  kept, the light patch's notes all start (30,000 to 120,000: 5 of 5). After a light strike is kept, the heavy
  patch's strike is expected low (90,636 for a strike of about 148,000), and the new checks cut it: its blocks end
  44,000 to 49,000 inside P - TAIL. What goes wrong in those runs from 152,000 up is F35, with the switch on or off.
- **A JUNCTION tag cannot be `FTAG`.** JUNCTION's tag is the TYPE record plus five knobs shifted by 7 to 11 bits,
  cut to 14 bits. Its low 7 bits are the record alone, 0 to 120. `FTAG` is 0x3FFF, low 7 bits 127. So no panel
  reaches it, for as long as the record stays under 127 (`junction.program` asserts the slot's range is 0 to 120).
  A line in `test_guard_words`, or an assert beside `FTAG`, would keep that true if TYPE ever grows.
- **The keep rule (KILLS == KILL0).** Read: KILL0 is set at our entry and again after every voice of a walk with
  strikes, so a kill in one voice does not stop the next voice's strike being kept. A FASCIA strike block cut by
  any of its checks, or refused at the post stage, is not kept, which is right (it did not run whole). I found no
  way to keep a cut strike. One thing follows from F35: a slot whose strike blocks are always refused at the post
  stage never keeps a strike, so it stays on the floor. Harmless.
- **Small: 18 bits.** The kept cost is held to `STRIKE_COST` = 262,143 cycles. That was sized for JUNCTION (53,000
  at K 1). FASCIA's heaviest strike is 135,432 at K 1 with the six post effects on (snare wires 121,828), so from
  K 1.94 (2.15) the kept number stops at 262,143 and the expectation at 327,679 while the strike costs more. Above
  the K read off a unit, and the checks still cut the voice. For the record only.
- **Not attacked:** two FASCIA voices at the edge; a machine change on the track between two FASCIA notes (the word
  keeps its `FTAG` strike across another machine, so the first note back is expected at the old patch's strike: the
  same as a patch change, by reading).

## F38. `RESCUE_RANGE` takes slow orbits that were sounding: at RATIO 0 and low notes it switches a playing voice to the feedback of the notes above B3 for the rest of the note. Changes how a note plays, measured in the model

**The claim in `live.py`:** "a voice that moves is never touched (its range passes 2^-10 within the window)". The
window is 512 samples, 10.7 ms. At C1 with RATIO 0 (y at a quarter of x's rate) the slower phase's period is
5,870 samples, so the orbit can sit on a flat part of the surface for 512 samples and still be a playing note.
This is the case v0.35's review found with the first tolerance (K-B1: "2^-12 took slow orbits at RATIO 0").

**Measured** (`scripts/audit_rescue_range.py`, the Python model only, which the DSP equals bit for bit by the
runner's `contour` step; `docs/audit/data/rescue_range_committed.json`): 1,280 notes, each run with the switch on
and off for 400 blocks: the 8 surfaces; C1, C2, C3, A3; FDBK 1, 3, 6, 20, 64; four SIZX/SIZY pairs; RATIO 0 and
40; the rest at the panel's defaults.

| | notes |
|---|---|
| rescued by the new rule alone | 123 |
| of them quiet under the old rule (under 0.02 peak to peak afterwards) | 94 |
| ... that now sound: the fix doing its work | 74 |
| of them **not quiet under the old rule** (over 0.02 peak to peak afterwards) | **29** |
| ... at RATIO 0 | 27 (22 at C1, 5 at C2): 25 sounding at 0.17 to 1.26, 2 nearly quiet (0.02) and louder now |
| rescued by the old rule and not by the new | 0 |

For the 25, the new rule's rescue comes 16 to 82 blocks into the note, where the old output had dipped 5 to 50 dB
for a moment, and the voice then runs as `hi` (the centred feedback of the notes above B3) until its next
note-on. The level afterwards is about the same (0.63 against 0.64, 1.23 against 1.24) or up to 2 dB lower (SURF
1: 0.56 to 0.47), and the waveform is another one: the difference is 0.7 to 1.6 times the old rule's own rms. So
21 of the 160 C1 notes at RATIO 0 in this grid (13%) play differently from v0.56. The owner's own rule for this
machine is that at or below B3 every sample is v0.30's. The other 2 of the 29 are the late start the change is
for (A3, EDGE, FDBK 3: 54 and 62 dB down for 11 ms, then the old rule came back by itself).

The build session's own check found the same thing smaller: of 120 random patches 17 differ and 12 were silent
before, so 5 were not.

**Suggested fix, tried in the model (`--period`; `rescue_range_period_tried.json`):** count the stillness over
one period of the slower phase, 1 / min(ix, iy) samples and never under 512, instead of 512 always. A voice
stopped on a point or in a tiny cycle stays still for as long as you wait; a slow orbit does not.

| | 512 always (committed) | one period (tried) |
|---|---|---|
| quiet notes rescued that now sound | 74 | 70 |
| sounding notes at RATIO 0 taken | 25 | **0** |
| the two late starts at A3 | rescued | rescued |
| rescued by the old rule, not by the new (within 400 blocks) | 0 | 3 |
| the latest rescue | block 82 | block 244 (C1, RATIO 0: one period is 122 ms) |

The price is a later rescue for a stuck low note at a low RATIO (up to 122 ms at C1, against 11). The owner's
patch (RATIO 40, C2 and C3) has a period of 734 and 367 samples, so its rescue stays at about 15 ms and 11 ms.
In the DSP it needs the count as a per-note word (one reciprocal at note-on). I have not written the DSP side or
measured its room. The other way is to leave it and send the owner two renders (C1, RATIO 0, SURF 1, FDBK 6, with
the switch on and off): it is his ear that decides whether the 25 matter.

## A9 followed up in the emulator: the stale machine word is not about our machines

The long task, continued beside the sweep (ColdFire only, the released v0.56 file; `scripts/audit_reselect.py`,
`docs/audit/data/reselect_v056_source.log`, `reselect_v056_callers.log`).

- **The writer.** The frame's machine word is written at `0x40027582` (exact: `move.b $d8c(a0),d0`, `ext.w d0`,
  `move.w d0,$92(a3)`, in a loop over the tracks with a 0x99-byte step). It is stock's composer. Its source is one
  byte of the track's record, `0x8000487c` for track 1.
- **The source's writer.** That byte is written only by a block copy at `0x401344ac`, four bytes at a time; the
  stack at the write holds return addresses in stock's code (`0x4002551c`, `0x40026c02`) and none in ours
  (`0x4670c000` up): `02 00 03 00` at the trigger after FM DRUM was picked,
  `12 00 03 00` at the trigger after FASCIA was picked.
- **When it runs, in this emulator.** Picks 2, 3, 18, 2, 2 (FM DRUM, SWARMER, FASCIA, FM DRUM, FM DRUM), each
  followed by a held trigger:

  | pick | kit type | the frame's word at the trigger | the copy ran |
  |---|---|---|---|
  | FM DRUM (from the boot) | 2 | 2 | yes |
  | SWARMER | 3 | **2** | no |
  | FASCIA | 18 | 18 | yes |
  | FM DRUM | 2 | **18** | no |
  | FM DRUM again | 2 | **18** | no |

So the word also stays from one stock machine to the next. It is the emulator (or the way the script picks and
triggers) that does not make stock copy the track's record, except on the first pick and on a pick of one of
ours. **A9 is answered as far as I can take it: not a finding against the firmware.** Two things follow for the
harness:
- `emu_reselect.py` cannot tell a FASCIA pick that reached the frame from a word left at 18 by the pick before,
  because every walk machine reads 18 and the stock picks between them leave it at 18 too. Its "frame [18]" check
  proves less than it looks. A check on the source byte's copy (did it run at this pick's trigger) would be the
  real one.
- What makes stock run that copy is the next thing to find (the condition in the caller at `0x4002551c`); it is
  probably also why no note is heard with `--dsp`. A pick of ours triggers it and a pick of a stock machine does
  not, and that difference is worth a look by whoever knows MACHINE SEL's hook: does our pick mark the track's
  sound changed in a way a stock pick in the emulator does not?

# Fourteenth report, 2026-12-12 21:00 ET: A9 answered (the frame's machine word is per voice slot, and nothing is stale; the thirteenth report's reading corrected); why the coupled reselect scene hears nothing (stock's smoother under the halving EMAC); F39

The scheduled 19:47 pass, no message. **Two passes overlapped this evening:** the session of the twelfth report
went on with the 17:27 firing's message (the thirteenth report, above, pushed 20:10 and 20:39) while this one, a
fresh session, took up the long task from the LOG's 19:25 row. Both followed A9; this report has the fuller
answer and corrects one reading of the thirteenth. New on the branches since 19:25: `c745e01` on `stab/v0.58`
(the runner's step f30), not checked here; `TAKEN-stability.md` unchanged; no reply doc. `gate-status` says v0.57's full
gate cleared at 19:46 on `e1ac765`. Nothing below bears on that file: this pass is the long task only, on the
**released v0.56 file** from `builds`, in the emulators. I built nothing.

## In short

- **A9 is answered and withdrawn. No stale machine word, no finding against the firmware.** The frame's machine
  word number s belongs to **voice slot** s, not to track s. Stock's composer (`0x4002757c`) reads it from byte 0 of
  a 153-byte block per slot at `0x8000487c + 153 * slot`, and stock's delivery `0x4002549c(sound, slot)` fills that
  block from `sound + 222` (the machine type) at each note-on. In the scene, each trigger after FASCIA's went to
  the next slot, and that slot carried the right machine every time (0, 19, 2, 0). Slot 0 kept FASCIA's 18 because
  nothing played on it again. I had read index [track] and so had the step.
- **The thirteenth report's table corrected.** It says stock's copy "did not run" at a stock pick's trigger after
  another machine, and that every walk machine reads 18. Its hook watched slot 0's byte only. The copy runs at
  every trigger, on the note's slot; and STRATA's slot reads 19. So there is no condition to look for in the
  caller at `0x4002551c`, and its question about MACHINE SEL's hook falls away.
- **Why no pick is heard with `--dsp`: measured.** `emu_reselect.py` runs stock's parameter smoother
  (`0x400db12a`) as the emulator computes it. digikit's EMAC halves fractional products (the bench's
  KNOWN-FAILURES B4), so every smoothed frame word (LEVEL and the slot parameters 25 to 99) falls to **2.9 % of
  its value within eight periods of a note-on**: volume `0x7f00` reads 16256, 8372, 4548, 2693, 1794, 1358, 1146,
  which is the halved one-pole to the digit. The other coupled steps install `emu_coupled_flex.install_smoother_model`;
  this one does not. With the model copied into my audit script the frame carries the sound's own values
  (LEVEL `0x6400`, volume `0x7f00`, FREQ `0x6117`) and the stock FM DRUM starts to sound.
- **F39 (a test gap, not the firmware):** the step looks and listens at the track's index, runs the smoother raw,
  and holds each note for 16 ms. Three small changes would let it hear a pick, which is what the v0.48 video needs.
- Still open in the long task: FASCIA itself stays near silent in this scene even with the right frame (below).

## A9: the frame's machine word, traced to its source

`scripts/audit_reselect_slots.py` on the released v0.56 file, ColdFire only, picks 2, 18, 0, 19, 2, 0 on track 1, each
[TRIG] held 6 periods (`docs/audit/data/reselect_v056_slots.log`). Every slot's word at the end of each hold:

| pick | kit type | slots 0 to 4 of the frame's machine word | the note's slot |
|---|---|---|---|
| start | 0 | 1, 1, 1, 1, 1 | |
| FM DRUM (2) | 2 | **2**, 1, 1, 1, 1 | 0 |
| FASCIA (18) | 18 | **18**, 1, 1, 1, 1 | 0 |
| FM TONE (0) | 0 | 18, **0**, 1, 1, 1 | 1 |
| STRATA (19) | 19 | 18, 0, **19**, 1, 1 | 2 |
| FM DRUM (2) | 2 | 18, 0, 19, **2**, 1 | 3 |
| FM TONE (0) | 0 | 18, 0, 19, 2, **0** | 4 |

- The composer's loop, stock bytes in the build (`0x400274fa` to `0x4002759e`, 16 turns): `d3` starts at
  `0x80003af0` and steps 153; `move.b 3468(a0),d0 ; ext.w d0 ; move.w d0,146(a3)` with `a3` at the frame + 2 + 2s.
  So word s is the byte at `0x8000487c + 153 s`. The trigger masks, NOTE, LEVEL and the routing words are filled in
  the same loop, by slot.
- The write hook on those bytes fires once per trigger, inside stock's memcpy, on the slot in the table. It is
  `csrc/include/dn2_111.h`'s delivery (`memcpy(0x8000487c + 153 * slot, sound + 222, 153)`).
- In a fourth pick of FASCIA after FM TONE (the run with the DSP, below) the note went back to slot 0. So in this
  scene our machine reuses its slot and a stock machine takes the next one. I did not look at why; it is stock's
  allocator with no project loaded.
- STRATA's slot carries **19**, not 18. `emu_reselect.py`'s comment says the walk types all travel as 18. They do
  not: the frame carries the kit's type and the DSP's lookup turns it into the walk's dispatch.

So the table in the twelfth report ("the word does not go back from ours to a stock machine") was
slot 0 seen through the wrong index. Nothing for the build session to answer.

## Why the coupled scene is silent: stock's smoother, emulated raw

`--frames` in the audit script writes every period's frame. Slot 0 over the FM DRUM hold, ColdFire only
(`docs/audit/data/smoother_halving_v056.json`):

| period after the note-on | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| volume (parameter 90), measured | 16256 | 8372 | 4548 | 2693 | 1794 | 1358 | 1146 |
| `0x7f00 x (f + (1 - f) a^n)`, a = `0x7c29`/65536, f = 0.0291 | 16256 | 8372 | 4548 | 2693 | 1794 | 1358 | 1146 |

- That is `state' = (0x7c29 state + 0x3d7 src) / 2`: the instrument's one-pole with both products halved. Its
  fixed point is 2.91 % of the source. LEVEL sits at `0x02ea` (2.91 % of `0x6400`), the filter's FREQ at 3 % and so on.
- The build session knows the cause: `emu_slides.py:379` and the bench's KNOWN-FAILURES B4 say it, and
  `emu_coupled_flex.install_smoother_model` is installed by `emu_coupled_flex`, `flexlag`, `slicelag`, `mute` and
  `emu_movd` (as on `stab/v0.58`). `emu_reselect.py` (new on `stab/v0.57`) does not install it, and CLAUDE.md records the result as a
  harness limit ("with the DSP no live note sounds").
- Forcing LEVEL alone to `0x6400` (`--level 6400`) changes nothing: every buffer stays at exactly 0.0
  (`reselect_v056_dsp_level6400.log`). The slot's own volume and envelope words are at 3 % too.
- **With the model** (`--smoother-model`, emu_slides' arithmetic copied; the state set to its source one period
  into each hold, so a note does not wait 100 periods of glide): the frame carries LEVEL `0x6400`, volume
  `0x7f00`, FREQ `0x6117`, the sound's own values. The FM DRUM's buffer then rises through the hold: 0, 0, 0, 1e-5,
  2e-5, 2e-5, 2e-5, 3e-5 over 8 periods, which is 5 ms of audio (`reselect_v056_dsp_smoother_model.log`). It is a
  voice starting, still under the step's 1e-4 line when the hold ends.
- FASCIA on the same slot: 1e-5 at most over its 8 periods, with the right frame. So something else is still
  missing for our machine here. My first suspects are the link's tables (FASCIA waits for `tables_in`) and the
  length of the hold. Not known yet; it is the next step of the long task.

## F39. `emu_reselect.py` cannot hear or see what it is for: it reads the track's index, runs stock's smoother raw, and holds 16 ms. A test gap (the firmware is not involved)

- Evidence, all above: (1) `types.append(frame_word(FR.MACHINE))` and `c.last_bufs[track]` read index [track],
  and the note is on another slot from the second stock pick on. Its check `set(types) == {18}` passed for STRATA
  on FASCIA's old slot while STRATA's own slot carried 19. (2) No `install_smoother_model`, so every level the
  DSP is given is 3 % of the sound's. (3) `--hold 24` is 16 ms of audio, and "heard" wants half of it over 1e-4.
- What it costs: the step passes without the DSP whatever the frame carries for the pick, and fails with the DSP
  whatever the firmware does. The tester's v0.48 video (FASCIA silent on alternate picks) cannot be tried on it.
- Suggested fix, in the step only:
  1. `from emu_coupled_flex import install_smoother_model` and call it after `Coupled(...)`, as `emu_coupled_mute.py`
     does.
  2. Find the note's slot from the frame's note-trigger mask in the trigger period (bit s of the word at 34), and
     read the machine word and the buffer of that slot. For one of ours expect the kit's type (18 to 29), not 18.
  3. Hold long enough to cross the line (the FM DRUM needs more than 8 periods at the init sound), or lower the
     line for the first periods.
- I have not run the changed step: these are in `scripts/audit_reselect_slots.py` as options, and a longer hold was
  still running when this was written (appended below when it ends).

## How it was measured

The auditor's bench, rebuilt this pass (the container had restarted): digikit at `21b38b9` with the bench's
archived `libunicorn.so.2` (`unicorn_compat` and the EMAC probe pass), the boot ladder snapshots, PyPy 3.11.15, the
SHARC emulator worktree at `6f812e9`, the stock files from the owner's project (sha256 as the bench's manifest,
outside every repository). The file under test is `RIFT_v0.56_TAPE_OS1.11.syx` from `builds` (sha256
`6741dac5f7b1...`), run from a worktree at its source `79babb68c`. `emu_machine_boot.py` on it: PASS (6 minutes).

    ../digikit/.venv/bin/python -u scripts/audit_reselect_slots.py --build RELEASED.syx --snapshot machines-boot.snap \
        --stock ../Digitone_II_OS1.11.syx --picks 2,18,0,19,2,0 --hold 6                       # 10 min, ColdFire only
    ... --picks 2,18,0 --hold 6 --frames frames.json                                             # the decay table
    ../pypy-venv/bin/python -u scripts/audit_reselect_slots.py ... --dsp --picks 2,18,0 --hold 8 --level 6400
    ../pypy-venv/bin/python -u scripts/audit_reselect_slots.py ... --dsp --picks 2,18,0,18 --hold 8 --smoother-model   # 17 min

The raw frames are not committed (they hold the kit's sound bytes); the logs and the decay table are.

## Where the audit stands

Thirty-nine findings in fourteen reports. Waiting for a decision: F35, F36, F37, F38 (the thirteenth report's,
`RESCUE_RANGE`), F39 (five, under the limit of 8). A9 is withdrawn (answered above). F29 is deferred to v0.58 by the build session; A8 (the unit's K) is the
owner's reading.

**The long task, where it stopped and what comes next:** the coupled scene now gives the DSP a true frame and a
stock voice starts. Next: (1) the longer hold's result (FM DRUM over the line or not); (2) why FASCIA stays at
1e-5 with the right frame: read `tables_in` and the link's delivered count through the hold, and FASCIA's own
buffers; (3) once a FASCIA note is heard after a pick, the alternate-pick scene of the tester's video on v0.48's
file from `builds` and on v0.56.

# Thirteenth report, continued, 2026-12-12 21:45 ET: the sweep the firing's message asked for; F40

From the session of the twelfth and thirteenth reports. The fourteenth report (above) was pushed by the other
session while the sweep ran. Two things about the overlap:
- **A9: the fourteenth report is right and my follow-up in the thirteenth is wrong where they differ.** I hooked
  one slot's byte and read "the copy did not run"; it ran, on the note's slot. Take the fourteenth's account.
- **Numbering.** The fourteenth report used F39 for the `emu_reselect.py` gap, so the finding below is F40.

## The sweep, as asked: every audition patch on the tip, K 1.3 and K 2

`audit_post.py --patch NAME --k K --entries ... --nb 14` for the 30 patches: two strikes (blocks 2 and 10), TAIL
328,000, SAFE. K 1.3 at ENTRY 40,000, 70,000, 100,000, 120,000, 140,000, 160,000; K 2 at 10,000, 40,000, 70,000,
95,000, 120,000. 330 runs, 100 minutes. `docs/audit/data/gates_sweep_table_tip.json` has every cell (the worst end
against P - TAIL, blocks entered, heard, killed, and whether each note was heard).

| | K 1.3 (180 runs) | K 2 (150 runs) |
|---|---|---|
| our part ends past P - TAIL | **0** (the nearest: snare wires, -5,933 at 160,000) | **5**: snare wires +22,079 (95,000) and **+47,079** (120,000); bowed string resin +16,343, glass harmonica +13,569, bow scrape plate +11,541 (120,000); see F40 |
| both notes heard | 130 | 84 |
| the voice entered on 8 or more blocks and never heard (F35) | **45**: every patch at 160,000; 11 patches from 140,000; 4 from 120,000 | **60**: every patch at 120,000; 25 from 95,000; 4 from 70,000; snare wires from 40,000 |
| a block killed in a run that plays (the first note's strike block, mostly) | 45 runs | 43 runs |

- No run that plays ends late. Every late end is in a run where the voice is entered, killed on every block and
  silent: the checks cut it and it still ran past P - TAIL (F40).
- The band where a patch plays ends 20,000 to 40,000 cycles of entry earlier than the band where its blocks would
  still end inside P - TAIL. In all of that band the slot is entered and silent (F35), and FASCIA's heavier
  patches reach it at ENTRY 120,000 to 140,000 at K 1.3.
- `28_swell_attack_vibe` shows its first note as not heard and its second as heard for 5 blocks at every entry.
  It is a slow attack (under my 1e-5 threshold for the first blocks), not a fault.

## F40. `DEAD_GATES` leaves the longest stretch where it was: 33,100 instructions with no check after body A's modes, in the patches with a bow or BUZZ. Could stop the audio (a frame overrun) on the tip from K 1.3, measured

F30's table gave snare wires 36,085 instructions between two checks, and 34,160 for bowed string resin, glass
harmonica and bow scrape plate ("between the two bodies' mode loops"). `2e0ac81` put checks before body A's
coefficients and before body B. The stretch is between those two places, not at them, so it is still there.

**Where** (snare wires, K 1, one held block, instructions from the voice's start; every check logged): eleven
checks from 12,404 to 22,418 (body A's modes), **then none until 55,525: 33,107 instructions**, then the second
group (55,525 to 73,791) and the test ahead of the post stage at 81,881. The same four patches have it, 31,400 to
33,100 instructions, on every block; blown tube has 24,000. What they share is a driven exciter (TYPA 53, the
bow; TYPA 32, the breath) or BUZZ: the per-sample part that runs after body A's modes.

**What it does.** HARD is P/16 = 41,667 under P - TAIL, which covers 33,107 x K only to K 1.26. Snare wires on the
tip, the heavy block of each note:

| K | ENTRY | our part against P - TAIL | heard |
|---|---|---|---|
| 1.3 | 150,000 / 165,000 | -15,933 / -933 | 0 of 14 blocks |
| 1.3 | 170,000 / 175,000 / 180,000 / 190,000 | **+4,067 / +9,067 / +14,067 / +23,616** | 0 of 14 |
| 1.6 | 120,000 | -6,071 | 0 of 14 |
| 1.6 | 130,000 / 140,000 / 150,000 | **+3,929 / +13,929 / +23,929** | 0 of 14 |
| 2 | 95,000 / 120,000 | **+22,079 / +47,079** | 0 of 14 |

In every one of those runs the voice is silent (F35) and is still entered on every block, at 90,000 to 134,000
cycles a block (SKIPS stays at 1). A check passes just under HARD, the stretch runs, and the next check is already
past P - TAIL. The checks that follow all fire (KILLS climbs 14 to 22 a block: every check after the first counts
again, F33).

**How much it matters.** One patch family, at the K read off a tester's unit (1.3) and up, from ENTRY 166,000 at
TAIL 328,000. Before the gates the same patches ran late in the same place (F30) and were heard; now they run
late and are not. Not a unit risk by the measure used for F30 and F36; it does mean F30 is not closed.

**Suggested fix:** a deadline check inside that per-sample loop (every 8 or 16 samples, the leaf that exists), the
rest of it skipped once the block is met. And the walk's test should stop entering a FASCIA voice that was killed
on every block (F35's "nothing rests the slot"): the late block needs both a pass just under HARD and a voice that
is let in there.

## Where the audit stands

Forty findings in fourteen reports. Waiting for a decision: F35, F36, F37 (twelfth), F38 (thirteenth), F39
(fourteenth), F40 (here): six, under the limit of 8. A9 is withdrawn. F29 is deferred to v0.58 by the build
session; A8 (the unit's K) is the owner's reading.

`FSTRIKE` itself came through the attack. What is wrong on the tip is around it: the test ahead of the post stage
(F35), the stretches no check reaches (F36 in the post stage, F40 after body A), and nothing that rests a FASCIA
slot whose every block is killed.

Not done by this session: `c745e01` (the runner's step f30, pushed while the sweep ran; the fourteenth report did
not check it either); two FASCIA voices; the sweep at other notes and velocities; a machine change between two
FASCIA notes; `RESCUE_RANGE` on the DSP (the model only).

# Fourteenth report, continued, 2026-12-12 21:40 ET: every pick heard in the coupled scene; the runner's step f30 run on `c745e01` and on `1a6bdcf`; A10

Read since the first part: `TAKEN-stability.md` at `079983e` (F35, F36 taken as `b778442`; F37 moot; F38 taken;
A9 noted), `b778442` and `1a6bdcf` on `stab/v0.58`. The other session's F40 is above.

## The coupled scene now hears every pick (the long task)

Two more runs of `scripts/audit_reselect_slots.py --dsp --smoother-model` on the released v0.56 file:

- **Hold 40** (`reselect_v056_dsp_smoother_model_hold40.log`): the FM DRUM and FASCIA both rise in a straight line
  from 0 to 2e-4 over 27 ms. The same shape on a stock machine and on ours, so it is not the machine. The frame's
  amp attack word (parameter 81) reads `0x7232` in this booted state: a slow attack on the track's sound.
- **The same with the frame's amp attack forced to 0** (`--frame-param 81=0000`, hold 8;
  `reselect_v056_dsp_smoother_model_attack0.log`): picks FM DRUM, FASCIA, FM TONE, FASCIA all heard, 7 or 8 of 8
  periods, peaks 0.016, 0.014, 0.011, 0.007. The script's own verdict is PASS with the DSP.

So the harness limit CLAUDE.md records ("with the DSP no live note sounds") is two things, both curable in the
step: stock's smoother emulated raw (F39) and this snapshot's slow amp attack. One caution before anyone leans on
it: all four notes show in buffer 0, the FM TONE too although its voice is on slot 1, so `TRACK_BUFFERS` is by
track here, and a pick's 8 periods may hold the note before's tail. To say "FASCIA sounds after this pick" the
scene must read FASCIA's own output (the runner's `fsc` tap) or leave a silent gap first. That is the next step,
then the alternate-pick scene on v0.48's file.

Where the `0x7232` comes from I do not know: writing 0 to the sound's word 81 (`--poke-param`) moved the frame's
word to `0x6332`, not to 0, so the frame's index 81 is not the sound's word 81.

## Step f30 (`c745e01`), run on two trees

`F30_ONLY=03_vibraphone,30_water_glass F30_K=1.3`, the step's own TAIL 344,000 (limit 322,667). A row is the 16
blocks, x heard; the number is the worst end (`docs/audit/data/f30_step_*.log`):

| tree | patch | ENTRY 100K | 150K | 200K | 250K | verdict |
|---|---|---|---|---|---|---|
| `c745e01` (before F35's fix) | vibraphone | 15 heard, 214,364 | none, 188,459 | none, 238,459 | none, 288,460 | PASS |
| | water glass | 2 heard, 286,184 | none | none | none | PASS |
| `1a6bdcf` (`POST_AHEAD` off) | vibraphone | 15 heard, 214,329 | none, 188,459 | none, 238,459 | none, 288,460 | PASS |
| | water glass | 2 heard, 286,732 | none | none | none | PASS |

- **The step passes with nothing sounding**, as the twelfth report said it would: its check is the end against
  P - TAIL only, and the row of blocks heard is printed, not judged. On `c745e01` it would not have caught F35.
- **On `1a6bdcf` the rows did not change.** At 150K and up the end is ENTRY + 38,459 on both trees: no FASCIA
  voice ran at all, so the strike was refused. The vibraphone costs 76,000 here (224,338 at ENTRY 110K) and would
  end near 264,000 at ENTRY 150K, 58,000 inside the limit.
- Where it stops, vibraphone, K 1.3, `1a6bdcf`: heard at ENTRY 110K, **refused at 120K, 130K, 140K** (TAIL 344,000);
  with `F30_TAIL=328000`, refused at 140K, 152K, 164K and 188K.

**A10 (a question, not a finding yet).** `TAKEN-stability.md`'s F35 row says the vibraphone at K 1.3 plays 5 of 5
notes at ENTRY 152,000 to 188,000 with `POST_AHEAD` off, measured with `audit_post.py` (TAIL 328,000). Step f30 on
`1a6bdcf` at the same K, TAIL and entries hears none of its one note. Which is right for a unit? The scenes differ
in at least this: f30 starts every run from a fresh image and strikes once at block 1, so it is always a slot's
first strike. If the refusal is `FSTRIKE`'s first expectation (by the arithmetic it is between 123,000 and
133,000 cycles for a voice that costs 76,000), then a slot's first note is refused wherever the entry is over
about 120,000 at K 1.3, and nothing measures the strike that was refused. That would be F35's shape again at the
strike. I have not shown that: the other session's attack on `FSTRIKE` found it holds, with strikes that had
already been measured. Worth one run of f30 with two strikes, and a line in the step that fails a patch heard at
no entry where it fits.

## Where the audit stands

Forty findings in fourteen reports. Decided since the first part: F35, F36 (taken), F37 (moot), F38 (taken).
Waiting for a decision: F39 (the reselect step), F40 (the other session's), and the question A10. Under the limit.

**The long task, where it stopped:** every pick is heard on the track's buffer with the smoother's model and the
amp attack at 0. Next: read FASCIA's own output after each pick (or a silent gap between picks), then picks
18, 19, 18, 20, 18, 0, 18, 2, 18 on v0.48's file from `builds` and on v0.56, against the tester's video.
# CORRECTION, 2026-12-12 21:50 ET: every `audit_post.py` table in reports 11, 12 and 13 is GUARD OFF, not SAFE

My error, found by the build session (`TAKEN-stability.md`, reports 12 and 13): `audit_post.py`'s default
`--gmode 2` is GUARD **OFF** (SAFE is 0, LOOSE 1). I wrote "SAFE" over every table measured with it: F30 to F34
(eleventh), F35 to F37 (twelfth), the sweep, F38's neighbours and F40 (thirteenth). The numbers stand; the
setting they belong to is OFF. The script now prints the setting on every line and says so in its head.

What that changes, measured tonight on SAFE (`--gmode 0`):

- **F36, "in v0.56 as released": on GUARD OFF only.** On SAFE, v0.56 leaves the voice out as soon as the entry
  rises (heard 5 to 9 of 24 blocks, our part 89,000 to 150,000 inside P - TAIL): no late block, at any of 150,000
  to 198,000, K 1.3, the six effects turned on or not. That is the fade of Q-R-13, not an overrun.
- **F36 on `stab/v0.57` (BUDGET), SAFE:** one block. The note struck at ENTRY 60,000, the entry risen, the six
  effects turned on at block 13, K 1.3: **+10,565 at ENTRY 170,000** on the block of the change, then the voice is
  left out; -9,435 at 150,000; at 185,000 and 198,000 the voice was already left out. This is F23's case (a cost
  that jumps in a note against the last resort's one-block memory), which the build session knows.
- **F40 (the stretch after body A's modes): seen late on OFF only.** On SAFE snare wires is not entered at
  140,000 to 190,000 (K 1.3). The one way I could think of to reach the stretch on SAFE (snare wires struck after
  a vibraphone note, ENTRY 100,000 to 135,000) ends 25,000 to 42,000 inside. The stretch is there on every
  setting; what lets it cross P - TAIL is a voice still running at HARD, which OFF allows and SAFE did not in
  these runs.
- **F35:** the build session measured it on both settings before taking it.
- **F30 to F34 (eleventh report):** the same label. Their overruns (water glass +14,336 and so on) are OFF's.

So my lines "in what testers run" and "the widest overrun so far" in the twelfth report were too strong: the
released firmware does these on GUARD OFF, which is a setting a user chooses (a tester's unit plays its one FASCIA
track only on OFF, so it is not an empty case), and not on SAFE as shipped by default. None of it was called a
unit risk, and that judgement is easier now, not harder.

## The newest commits (`b778442`, `079983e`, `1a6bdcf`), checked as far as the hour allowed

- The objects regenerate unchanged at `1a6bdcf`.
- **F35 is gone where I looked** (snare wires, K 1.3, OFF): at ENTRY 140,000 and 165,000 both notes are heard
  (11 and 10 of 14 blocks; the tip before: 0 of 14), ending 22,436 and 969 inside.
- **F40 is still there on OFF:** the same patch at 175,000 and 190,000: +9,027 and +23,570, entered and killed on
  11 blocks, nothing heard. `DEAD_RAN` does not leave the voice out on OFF. The post stage's new checks are not in
  the stretch that does this (after body A's modes).
- Not run: the vibraphone and water-glass tables of F35 on the new tree (the build session's own numbers are in
  TAKEN), `RESCUE_PERIOD` (F38's fix, in `1a6bdcf`), step f30 (`c745e01`). For the next pass.

# Fifteenth report, 2026-12-12 22:15 ET to 2026-12-13 00:25 ET: `62240d2` checked (F40's fix holds where F40 was measured; the code's move is sound); F41, F42, F43; the long task on v0.48's and v0.56's files

A firing at 21:49 ET with no message, right after `c11096f` (your decisions on report 14, the correction and F40).
New since my last row: `62240d2` and `c11096f` on `stab/v0.58`. Nothing new on `stab/v0.57` or `rc/v0.57`; no reply
doc. Every finding of mine has a decision. The container had restarted: the SHARC bench rebuilt at `62240d2`
(10 minutes), nothing built, no firmware made.

**Every number below names its GUARD setting.** `audit_post.py --gmode 2` is OFF, `--gmode 0` is SAFE.

## In short

- **F40's fix does what it says, on OFF, where F40 was measured.** Snare wires at K 1.3, ENTRY 175,000 and 190,000:
  +9,027 and +23,570 on `1a6bdcf`, now **-16,502 and -14,117**. K 1.6: all inside (nearest -10,354). K 2: one block
  at **+469** (ENTRY 135,000), from +47,079. Table below.
- **Its price, on OFF:** the same patch that played at ENTRY 165,000 on `1a6bdcf` (10 of 14 blocks, ending 969
  inside) is now entered on every block, cut on every block and silent, at about 100,000 cycles a block. That is
  the safe side of the trade, and it is F35's shape again for this patch family on OFF. Not a finding: a number
  for the admission step you have said waits on the tester's photo.
- **The move of `fascia.asm` 2 KB lower is sound.** The reverb's L2 lines end exactly where the code now starts
  (gap 0), every access to them is masked to its line, and nothing else in the source names that 2 KB. One assert
  is worth adding (below).
- **F41 (low, sound only, new in `62240d2`):** a block the deadline meets inside the driven body leaves the rest
  of the shared scratch array `OA` as the last writer left it, and `done_body` still takes the body's peak from
  it. The peak never falls within a note, so the body's level stays low for the rest of the note: BEND and COUP
  play wrong until the next strike. Measured; a two-line fix suggested.
- **F42 (sound, OFF, since `b778442`):** a block cut inside WATR still feeds the note's level match; the wet's
  gain jumps (to 16 when the strike's block is the one cut) and the next block bursts to the voice's limiter,
  +10.7 dB against the clean note. Measured; a small fix suggested.
- **F43 (function, SAFE, since `b778442`; the one to read first):** with strikes now kept, `FSTRIKE` asks a slot's
  later notes for 1.25 x the first one's cost while the first was asked the floor. In a band of entries 16,000
  cycles wide (tubular bell, K 1.3) the first note plays and no later note ever starts, with 70,000 cycles or
  more of the frame unused. Your `fsingle` fell from 8 of 8 to 2 of 8 at ENTRY 120,000 at `b778442` (bisected).
- **F38's fix checked in the model:** playing notes the new CONTOUR rule takes: 29 before, 2 now.
- **The long task:** FASCIA's own voice read from the DSP after each of nine alternate picks on the released
  v0.48 and v0.56 files: it starts after every FASCIA pick on both. The tester's video is not reproduced in an
  empty frame; the next step is the same scene with the frame tight.
- **`65d42e7` (F39's port), read at the end:** its "heard" can still be the note before's tail.
- No unit risk in any of it.

## `62240d2` checked

**The objects regenerate unchanged** (the six generators and `gen_waverider_sharc.py --assemble`, selache at the
bench's pin, in a scratch worktree: `git status` empty). `test_fascia_program.py::test_the_layout_fits` passes.

**The layout** (computed from the tree, not read off the comments):

| | from | to (exclusive) |
|---|---|---|
| mverb's register save area | `0x200B7700` | `0x200B7774` |
| mverb's L2 lines `i0 i1 i2 i3 a_ap` (256 + 256 + 1024 + 512 + 2048 words) | `0x200B7800` | `0x200BB800` |
| `fascia.asm` (159,574 bytes + 256 of padding, 2,218 free) | `0x200BB800` | `0x200E3000` (smp.asm) |

- Gap 0. The last line before the code is `a_ap`, the modulated allpass, written every sample the reverb runs.
- Every address into those lines is `base + ((4 wi - 4 d) & (4 SIZE - 1))` (`MG._at`, and the allpass's two taps
  each masked on their own), so no tap or interpolation neighbour can leave its line. The clearing loop writes
  exactly `l2_words` (4,096) words. The reviewed footprint has mverb at `0x200b7800..0x200bb800` and nothing in
  `0x200bb800..0x200bc000`, and the memmap step would call a write past the lines new memory.
- Nothing in `src`, `scripts`, `test` or the ColdFire C names `0x200BB800..0x200BC000` or the old `0xbde000`
  except `smear.asm`'s jump to `wr_fsc`, which the commit regenerated (`JUMP 0xbddc00`).
- **Suggested (one line, no code):** `mverb.program.layout()` asserts `l2_words * 4 <= 0x4000`, a number that
  was true of the lane and is now also the wall of FASCIA's first instruction. Assert it against the code:
  `dsp.SMEAR_LANE0_L2 + 4 * L.l2_words <= dsp.FSC_L2_LOAD`, and the same for SMEAR's WF and WB under `VOC_ON`
  (the switch is kept, and the lane was "to 0x200bb800" with 2 KB of nothing after it until today). `dsp.py`'s
  line 243 ("0x200b1000..0x200bc000 is free again") and the `FSC_L2_LOAD` comment still describe the old start.
- Not checked here: the DSP hardware rules (`gate_hwrules.py` needs a build, which I never make). The new call
  to `fdl` sits inside `jloop`'s software loop (`sloop`, a counter in memory), not at the end of a hardware loop,
  by my reading.

**F40 re-measured** (`audit_post.py --patch 20_snare_wires --nb 14 --gmode 2`, GUARD OFF, TAIL 328,000; "end" is
our part's worst end against P - TAIL; `1a6bdcf`'s column from the correction's runs and F40's table on `ab72b69`):

| K | ENTRY | before | `62240d2` | heard, `62240d2` |
|---|---|---|---|---|
| 1.3 | 150,000 | -15,933 | -17,595 | 11 of 14 |
| 1.3 | 165,000 | -933 (`1a6bdcf`: -969, heard 10) | -16,955 | **0 of 14**, cut on 11 blocks |
| 1.3 | 170,000 / 175,000 / 180,000 | +4,067 / +9,067 / +14,067 | -16,729 / -16,502 / -16,684 | 0 |
| 1.3 | 190,000 | +23,616 | -14,117 | 0 |
| 1.3 | 200,000 | | -100,063 (not entered) | 0 |
| 1.6 | 120,000 | -6,071 | -11,064 | 11 of 14 |
| 1.6 | 130,000 / 140,000 / 150,000 / 160,000 | +3,929 / +13,929 / +23,929 / | -11,379 / -10,354 / -10,981 / -11,263 | 0 |
| 2 | 70,000 | | -3,637 | 11 of 14 |
| 2 | 95,000 / 120,000 | +22,079 / +47,079 | -2,755 / -3,903 | 0 |
| 2 | 135,000 | | **+469** (one block, the one after the second strike) | 0 |

What is left after a check fires, on this patch: 19,900 instructions on a strike's heavy block (the widest gap
between two checks after the firing is 7,000) and 11,200 to 14,900 on a held block. P/16 covers 19,900 to K 2.09,
and a check that passes just under HARD adds its own stretch, hence the +469 at K 2. At K 1.3 the worst is 14,000
inside. The strike's heavy block still runs 46,600 instructions before its first check (the note's set-up); on
OFF the last resort stops entering the voice between ENTRY 190,000 and 200,000 at K 1.3, before that stretch
alone could reach P - TAIL (it would need the voice to start after 252,000).

## F41. A block the deadline meets inside the driven body takes the body's peak from stale scratch; the level then stays wrong for the rest of the note. Sound only, low; new in `62240d2`

**Where.** `run_driven`'s new `j()` skips `j_all` for the rest of the block once `dead` is set, so `OA[j]` is not
written for those samples. `OA` is one of the shared scratch arrays (`L.A["OA"]`), the same words for every FASCIA
voice. Straight after the loop `done_body()` takes `pk = max |OA|` over all 32 samples and sets
`peak = max(peak, pk)`, `level = pk / peak`. `peak` is cleared only at a note's start, and `DEAD_RESUME` lets the
voice play on, so one stale value lasts the note. `level` feeds BEND (`exp2((c_bend x level + ch) / 12)`), body
B's pitch and time under COUP.

Before `62240d2` the driven body wrote all 32 samples whatever the clock said, so this is new. (The modal body is
different: its checks sit between modes, every sample of `OA` is written, and a cut block gives a low `pk`, never
someone else's.)

**Measured** (`audit_post.py --patch 23_bowed_string_resin --panel BEND=100 --k 1.3 --gmode 2 --e0 190000
--rise 6 --entries 60000 --words 1`, GUARD OFF: the note struck at ENTRY 190,000, the entry falling to 60,000 at
block 6; `--words 1` reads body A's `peak` and `level` after each block, read-only):

| | blocks 2 to 5 (deadline met in the driven body) | blocks 6 to 10 (the frame has room, the note plays) |
|---|---|---|
| `OA` as the voice's own last block left it | peak 0.0009, 0.019, 0.028, 0.034 (each the scratch's max) | peak 0.038 to 0.051, **level 1** |
| `OA` holding 4.0 before each block (`--oafill 4`, as a loud voice on another track could leave something) | **peak 4** | peak 4, **level 0.009 to 0.017** |

The first row already shows the mechanism with nothing injected: snare wires at ENTRY 190,000 takes
`peak = 0.0176577` on the block after its second strike, which is exactly the largest value in `OA` from the
block before (the note before's last output), with `dead` met at sample 0. The second row makes it visible: with
BEND at 100 the note should bend about 5.5 semitones at level 1 and bends 0.05 to 0.09. 4.0 is larger than a
voice normally leaves there; a second FASCIA track at full level leaves values of the order of 0.3 to 1, so the
real error is a level of a few percent to a few tenths instead of 1, on a patch with a bow or breath and BEND or
COUP, after a block that was already cut. Hence low.

**Suggested fix** (either; both emit-only, a few instructions, and you have 2,218 bytes):
1. Run `done_body()` only while `dead` is 0 after the driven loop (`self.icmp(self.V("dead"), "EQ", 0,
   self.done_body)`), leaving `peak` and `level` as the block before had them. The block's output is the fade
   anyway.
2. Or have the skipped branch write 0.0 into `OA[j]`, so `pk` is the played part's own.
I would take 1: `Y = OA + OB` and body B's drive from `OA` are already skipped on a met block by the gate before
body B, so `OA`'s content matters only to `done_body`.

Data: `docs/audit/data/f41_*.json`.

## The other driven patches after `62240d2`, GUARD OFF

`audit_post.py --patch NAME --nb 14 --gmode 2`, two strikes, TAIL 328,000 (`docs/audit/data/f40_driven_off_62240d2.json`).
The thirteenth report's sweep had three of them late at K 2, ENTRY 120,000 (+16,343, +13,569, +11,541).

| patch | K 1.3: 160,000 / 175,000 / 190,000 | K 2: 95,000 / 120,000 / 135,000 |
|---|---|---|
| bowed string resin | -27,606 (11 heard) / -26,395 (0) / -26,071 (0) | -18,881 (10) / **-18,633** (0) / -18,865 (0) |
| glass harmonica | -27,139 (11) / -26,785 (0) / -26,636 (0) | -19,751 (11) / **-19,503** (0) / -17,831 (0) |
| bow scrape plate | -27,905 (11) / -26,866 (0) / -26,717 (0) | -19,875 (11) / **-19,627** (0) / -17,955 (0) |
| blown tube | -43,722 (12) / -32,985 (11) / -29,027 (0) | -36,059 (12) / -26,015 (8) / -21,187 (0) |

None late. Wherever "0" stands the voice is entered and cut on 11 of the 14 blocks (the price above). On SAFE
at these entries the voice is not entered at all (snare wires, K 1.3, 150,000 to 200,000: the end is ENTRY +
38,600 on every block), as the correction said; I stopped that half of the sweep, it measures nothing.

## F38's fix (`RESCUE_PERIOD`, in `1a6bdcf`) checked in the model

`audit_rescue_range.py` on `62240d2` (the same 1,280-note grid, the tree's rule against `RESCUE_RANGE = False`,
which is v0.56's; `docs/audit/data/rescue_range_62240d2.json`):

| | `b6f663c` (512 samples) | my trial of the period rule | **`62240d2`** |
|---|---|---|---|
| notes that differ from v0.56's rule | 424 | 462 | 442 |
| taken by the new rule alone | 123 | 90 | 70 |
| of those, still sounding under v0.56's rule after that point | **29** | 2 | **2** |

- **The 27 slow orbits at RATIO 0 are left alone.** The two that remain are the two my trial had: SURF 80, FDBK 3,
  A3, RATIO 40 (SIZ 90,90 and 40,40). Under v0.56's rule they fall 54 and 62 dB under their peak around block 55
  and come back by themselves to full level; the new rule takes them at blocks 56 and 55 and they come back as a
  different waveform at about the same level (1.19 against 1.01 peak to peak). They are a fall and a return, not
  a held orbit; I do not see a period rule that tells them from a stopped voice. For the renders you promised the
  owner, these two are the pair to include.
- **The delay you bought, in the model:** a voice both rules take is taken later at low notes: C1 at RATIO 40, 22
  to 30 blocks later (15 to 20 ms); C2, between 9 blocks earlier and 9 later; C3 and A3, the same block or up to
  9 earlier. At C1 and
  RATIO 0 it is block 183 to 185 instead of 17 to 44 (123 ms instead of 12 to 29;
  `rescue_range_62240d2_long.json`, 420 blocks). Those six are silent meanwhile and near silent after under
  either rule (under 0.005 peak to peak), so nothing is lost there.
- **Three notes v0.56's rule takes and the new one never does** (within 280 ms): SURF 16, FDBK 20 and 64, SIZ 40,40,
  C1; SURF 112, FDBK 1, SIZ 40,40, C2; all RATIO 0. They are sounding slow orbits (0.13 to 0.89 peak to peak) that
  v0.56 switches to the centred feedback at 512 samples (the K-B1 kind). Leaving them is the owner's rule (below
  B3, v0.30's samples), and it means these three now differ from v0.56 as released. Worth a line in the notes.
- 50 notes that end silent after v0.56's rescue sound after the new one; none the other way.
- Not checked: the DSP against this model (the runner's `contour` step; queued below).

## F42. A block the deadline meets inside WATR still feeds the note's level match: the wet gain jumps (to 16 when the strike block is the one cut) and the next block plays it. Sound only: a burst to the voice's limiter, about +11 dB, measured on OFF. Since `b778442`

F41's kind, in the post stage. I looked for it after F41; it is the larger of the two.

**Where** (`water()`, `fascia/program.py`). WATR matches the wet's level to the skin's with two sums kept for the
whole note: `ss += BZ^2` and `sw += E^2` over every sample, `g = min(sqrt(ss / sw), 16)`, and the block ramps the
wet's gain from the last `g` to the new one. Since the checks went inside the stage (`b778442`, every sample in
`1a6bdcf`), a met block skips the bands, so `E[j]` is 0 from the cut on, while `BZ[j]` is still computed for all
32 samples and the `acc` loop still adds both. The skin's energy goes in, the wet's does not, `g` comes out high,
and it is stored. The cut block is the fade and nobody hears it; the block after starts its ramp from that `g`.

**Measured** (`audit_post.py --patch 30_water_glass --k 1.3 --gmode 2 --words 1`, GUARD OFF, TAIL 328,000; ENTRY
60,000 except where the row says; `--words 1` reads `ss`, `sw`, `g` and the block's output peak;
`docs/audit/data/f42_watr_level_match_62240d2.json`):

| | the strike's block | the block after | the three after that |
|---|---|---|---|
| no busy block | g 0.617, peak 0.249 | g 0.647, **peak 0.194** | g 0.56, 0.56, 0.55; peak 0.27, 0.24, 0.19 |
| the strike's block alone at ENTRY 155,000 (cut late in WATR) | cut; sw 0.53 of 1.15; g 0.91 | g 0.667, peak 0.307 | g 0.58, 0.60, 0.54 |
| the same at 160,000 | cut; sw 0.32; g 1.17 | g 0.730, peak 0.348 | g 0.60, 0.62, 0.55 |
| **the same at 165,000 (cut at WATR's first sample)** | cut; sw 0.0001; **g 16** | g 1.015, **peak 0.667** (the voice's limiter) | g 0.76, 0.73, 0.65; peak 0.34, 0.24, 0.27 |
| the entry at 165,000 for four blocks, then 60,000 | cut; g 16 | cut; 1.30 | cut; then heard at g 0.44 (clean 0.55) |

- One busy block at the strike is enough: the next block is 3.4 times the clean block's peak (+10.7 dB), stopped
  by the limiter, and the wet stays 1.5 to 3 dB up for the next three blocks. Water glass's own loudest block in
  the clean note is 0.356.
- On SAFE the same scene refuses the strike at 165,000 (the block is not entered) and plays it a block late with
  the clean numbers: no burst. A cut inside WATR on SAFE is F36's case (a cost that rises in a held note); there
  the sums are already large and one block moves `g` little. So: OFF, or a cut on a note's first WATR block.
- It was not there with `POST_AHEAD` (the stage ran whole or not at all), nor before the gates.

**Suggested fix** (emit-only, a few instructions): on a met block leave the level match alone: skip the `acc`
loop and the store of `g` (and of `amt`) while `dead` is set. The block's own output does not matter (it is the
fade), so `W` can be whatever the skipped ramp leaves. A scene for it: the row at 165,000 above, asserting the
block after the cut peaks within, say, 3 dB of the clean run's.

**The same shape elsewhere, read not run:** WATR and the driven body (F41) are the only two places a stage is cut
part-way. SHIFT and FOLD are gated before the stage (run whole or skipped whole), RING, FORM, CHAR and VCA have no
check inside, and the modal body's checks sit between modes with `OA` cleared first. Inside WATR the bands'
followers `e` and `es` are skipped together with the wet, so they only stall.

## The runner's own steps on `62240d2`

- **`fascia`: PASS.** Tubular bell and snare wires (the driven body, so the new per-sample check) bit-exact to the
  model and to live.py on every block; the runaway bound, the idle rule, the steal and the p-locks too.
- **`contour`: the first 21 cases bit-exact** (defaults, the negative control, the seven surfaces, the feedback
  cases), so `RESCUE_PERIOD` in the DSP equals its model where I looked; I stopped the step there for time.
- **`fsingle`: FAIL, and worse than on `ab72b69`.** Next section.
- `fdead` was queued behind `contour` and did not run.

## F43. With the strikes now kept (`POST_AHEAD` off), `FSTRIKE` asks a slot's second note for more than its first: in a band of entries the first note plays and no later note ever starts, with 70,000 to 90,000 cycles of the frame unused. SAFE, K 1.3, measured; since `b778442`. Function, not safety

This is A10's question answered by your own step, and it is partly my doing: `FSTRIKE` was F30 (3).

**Your step first.** `fsingle` (tubular bell, SAFE, K 3, TAIL 193,333, a note every 8 blocks), per commit
(`docs/audit/data/f43_fsingle_bisect.log`):

| | ENTRY 120,000 | ENTRY 160,000 |
|---|---|---|
| `ab72b69` | **8 of 8** start | 0 of 8 |
| `b778442`, `1a6bdcf`, `62240d2` | **2 of 8** | 1 of 8 |
| `62240d2` at `FS_K=1.3` and `FS_K=2` | 8 of 8 | 8 of 8 |

At K 3 on `62240d2`, block by block (`audit_post.py --patch 01_tubular_bell --k 3 --tail 193333 --gmode 0
--entries 120000 --nb 34`): the first strike runs whole, 228,168 cycles, ending 434,850 (3,000 past HARD, 38,000
inside P - TAIL, no check fires). After it **the voice is not entered again on any block, for any of the next
three strikes**; every frame then ends at 208,000 of 473,334. On `ab72b69` the same scene has a kill on the first strike
block (the test ahead of the post stage, by my reading), so the strike is not kept, every strike is asked the floor, and all four
notes start (each is left out after its heavy block: 16 of 34 blocks heard). So `ab72b69`'s pass was thin, and
the fall to 2 of 8 is the kept strike.

**At the K read off a unit, the same thing in a band** (the same command, `--k 1.3`, SAFE, four strikes, 34 blocks;
`docs/audit/data/f43_strike_band.json`):

| TAIL | ENTRY | `62240d2` | heard | worst end against P - TAIL |
|---|---|---|---|---|
| 193,333 | 230,000 / 250,000 | 4 of 4 notes | 32 of 34 | -105,882 / -85,882 |
| 193,333 | **254,000 / 258,000 / 262,000 / 266,000** | **the first note only** | 9 of 34 | -82,899 to -70,899 |
| 193,333 | 270,000 | none | 0 | (not entered) |
| 328,000 | 110,000 | 4 of 4 | 32 of 34 | -91,215 |
| 328,000 | **118,000 / 122,000 / 126,000 / 130,000** | **the first note only** | 9 of 34 | -84,232 to -72,232 |
| 328,000 | 134,000 | none | 0 | (not entered) |
| 193,333 | 258,000 on `ab72b69` | 4 of 4 | 31 of 34 (one block killed) | -77,861 |
| 193,333 | 250,000 / 258,000 / 266,000, **`FSTRIKE = False`** (scratch tree, objects regenerated, restored) | **4 of 4** | 32 of 34 | -85,917 / -77,917 / -69,917 |

**Why.** A slot's first strike is expected at the floor (108,000). It runs, costs 98,873 here (held blocks 69,706),
and is kept. Every later strike is expected at 1.25 x 98,873 = 123,591, tested against the same line (halfway
between LIMIT and HARD). So the second note needs 15,600 cycles more room than the first did, the band is that
wide, and in it the first note is the only one. A refused strike is never run, so nothing corrects the number
while the entry stays: F35's shape, at the strike. With TAIL 328,000 the band starts between ENTRY 110,000 and
118,000 and ends between 130,000 and 134,000 for this patch: the region your A10 answer calls the tester's no-start margin, made 16,000 cycles wider for
every note after the first. For a heavier patch the band is wider (a quarter of its strike, less what the floor
already asks).

To the user it reads as: the first note after power-on or a patch change plays, then the track is dead on SAFE
and LOOSE until the project gets lighter, while GUARD OFF plays every note. Until `b778442` the test ahead of the
post stage kept cutting strike blocks in these scenes, strikes were rarely kept, and `FSTRIKE` rarely bit; my
thirteenth report's "it holds" attacked overruns and patch changes and did not look at a repeated note at the edge.

**Suggested** (yours to weigh; each is a constant or a line in `guard.py`):
1. Expect a kept FASCIA strike at what it measured, not at 1.25 x it. The 1.25 was for machines whose strike can
   grow with nothing to stop it; FASCIA now has a check at every stretch (the worst left after a check fires is
   19,900 instructions, above), so an under-expected strike is cut, not late. Or
2. never ask a kept strike more than the first one was asked: expect `min(1.25 x kept, max(kept, floor))`. For a
   patch under the floor that is the floor every time (today's first-note rule); for a heavy patch it is its
   measured strike.
3. Whichever: let `fsingle` (or f30, where you plan the "heard at no entry where its cost fits" line) fail on
   "a later note refused at an entry where the first note of the same patch ran and ended inside", so the band
   cannot come back unseen. `fsingle` at K 3 will stay red at 120,000 for another reason (the bell's strike is
   228,000 cycles there and does end 3,000 past HARD); at `FS_K=1.3` with `FS_E=258000` it shows this finding
   alone.

Not a unit risk: every run above ends 70,000 cycles or more inside P - TAIL.

## The long task: FASCIA's own voice after each pick, on v0.48's released file (the tester's video) and on v0.56

`scripts/audit_reselect_slots.py` gained `--fsc` (each held period, read from the DSP: every voice slot whose
`on` word is 1, its `blocks` count, and on v0.56 its `lim`, the voice's own output peak follower, and the walk's
record of the slot's machine) and `--gap`. So a pick no longer rests on the track buffer, which can hold the note
before's tail. Both released files from `builds` (sha256 checked against their gate records), each booted with
`emu_machine_boot.py` (PASS) in a worktree at its source (`f94aadf`, `79babb6`); picks 18, 19, 18, 20, 18, 0, 18,
2, 18 on track 1, the smoother's model in, the frame's amp attack at 0, hold 6, gap 8.

**v0.48 (`docs/audit/data/reselect_v048_alt_fsc.log`): FASCIA's voice runs after every FASCIA pick.**

| pick | machine | the note's voice slot | FASCIA's voice (slot 0) over the 6 held periods | track buffer heard |
|---|---|---|---|---|
| 0 | FASCIA | 0 | on, blocks 1 to 6 | 5 of 6 |
| 1 | 19 | 1 | the old note rings on (blocks 18 to 23) | 6 |
| 2 | FASCIA | 0 | off in the first period, then on, blocks 1 to 5 | 6 |
| 3 | 20 | 2 | rings on (17 to 22) | 6 |
| 4 | FASCIA | 0 | off, then on, 1 to 5 | 6 |
| 5 | FM TONE | 3 | rings on (17 to 22) | 6 |
| 6 | FASCIA | 0 | off, then on, 1 to 5 | 6 |
| 7 | FM DRUM | 4 | rings on (17 to 22) | 6 |
| 8 | FASCIA | 0 | off, then on, 1 to 5 | 6 |

- **Not reproduced.** On every alternate FASCIA pick the voice is struck and counts its blocks. The one visible
  difference between the first FASCIA pick and the later ones is a single period (0.7 ms): on a re-pick the old
  voice on slot 0 is ended and the new one is on from the second held period.
- **Each machine's note takes a fresh slot and FASCIA's always comes back to slot 0**, while the notes before ring
  on in their slots (stock's allocation, the fourteenth report's source bytes: 18, 19, 18, 20, 18, 0, 18, 2, 18 on
  slots 0, 1, 0, 2, 0, 3, 0, 4, 0). So after a few picks the track has several machines' voices alive at once.
  That is load the single-machine scenes do not have, and it is where I would look next for the video: the
  emulated scene runs with an almost empty frame, the guard far from any line.
- The largest |Z| I also print is the shared scratch: after a pick of another walk machine it holds that machine's
  numbers (96.0, 74.0). Read `on`, `blocks` and `lim`; ignore Z unless FASCIA is the only walk machine alive.

**v0.56 (`docs/audit/data/reselect_v056_alt_fsc.log`): the same, with the voice's own level.** FASCIA's voice on
slot 0 after every FASCIA pick (picks 0, 2, 4, 6, 8): blocks 1 to 5 or 6, its `lim` 0.118, 0.137, 0.136, 0.135,
0.196 each time (the same five numbers on every pick: the same note), the walk's record of the slot's machine 18.
During the other machines' picks it rings on at `lim` 0.24 to 0.27. The same slots as v0.48 (0, 1, 0, 2, 0, 3, 0,
4, 0), the same one-period start on a re-pick. The script's verdict: PASS on both files.

**Where the long task stops, and what comes next:** the same scene with the frame made tight during the picks
(the DSP's clock moved as `fsingle` does, through `emu_coupled`'s `taps`: ENTRY and TAIL poked each block), on
v0.48's file first, at the entries where a FASCIA strike is at the guard's edge. If the alternate silence is the
guard's (a refused strike, a rest), it will show there and not in an empty frame. One pick costs about two
minutes with the DSP; nine picks are 20 to 25 minutes a file.

## `65d42e7` (your port of F39 into `emu_reselect.py`), read, not run

It landed a minute after this pass's first fetch; I saw it at the end. Against what the two runs above show:

- **The slot's machine word is the kit's type on every pick**, stock ones too: slots 0 to 4 read 18, 19, 20, 0, 2
  on both files. So your `set(types) == {t}` is right for ours, and the stock branch
  (`t < 18 and len(set(types)) == 1`) can be the same strict test.
- **"Heard" can still be the note before.** The buffer is by track, and 8 periods after a release it peaks 0.0023
  to 0.0144 (FM TONE the least, type 20 the most): 20 to 140 times the step's 1e-4. A 24-period gap is 16 ms; the
  vibraphone rings 5 s and each machine's last note rings on in its own slot. A FASCIA pick that struck nothing
  would pass on the tail of the pick before, which is the case the step exists for (the v0.48 video). Suggested:
  for a pick of ours, judge the note's own voice from the DSP: `c.dsp_word` of the slot's `on` (1) and `blocks`
  (counting up from 1 within the hold) and `lim` above a floor; that is what `--fsc` prints
  (`audit_reselect_slots.py`, about fifteen lines). For a stock pick the slot's own buffer is not available here;
  the slot's trigger and machine word are what there is.
- The 48-period hold with a quarter heard fits the booted sound's slow attack (my hold-40 run crossed 1e-4 about
  half-way); forcing the frame's amp attack to 0 (`--frame-param 81=0000`) gives 5 or 6 heard of 6 and a scene
  eight times shorter, if the step's time matters.

## Where the audit stands

Forty-three findings in fifteen reports. New: F41 (low), F42 (sound, OFF), F43 (function, SAFE). Every earlier
finding has a decision. Waiting for one: F41, F42, F43 and the one-line assert. Under the limit.

The 30-patch sweep on `62240d2` was started as the pass ended and stopped after its first patch. Water glass,
OFF, K 1.3: 140,000: -26,391 (11 heard); 160,000: -23,869 (0 heard); 180,000: -24,030 (0 heard). K 2: 95,000:
-13,543 (0 heard); 120,000: -14,355 (0 heard). None late.

Checked this pass: `62240d2` (F40's port: good; the move: sound; `fascia` bit-exact), `RESCUE_PERIOD` in the
model (29 sounding notes taken down to 2). Not run: `fdead`, the 30-patch sweep on the new tree beyond the six
patches above, the hardware rules.

# Sixteenth report, 2026-12-13 00:40 ET: the firing's message answered (it reached the session after the fifteenth report); F44

Your message for the 21:49 firing (62240d2 landed; attack F40 on OFF and SAFE at K 1.3, 1.6 and 2, the move, DEAD_RAN
after one spike on a held FASCIA voice, RESCUE_PERIOD on the owner's patch) arrived when the fifteenth report was
already pushed. That report answers F40 on OFF and the move. This one answers the rest, on `62240d2`, the same
bench. Every table names its GUARD setting. No unit risk.

## In short

- **F40 on SAFE, K 1.3, 1.6 and 2: never late** (snare wires; the nearest -4,691 at K 2, -16,645 at K 1.6, -25,423
  at K 1.3). But the runs show something else, which is F44.
- **F44 (function, SAFE, in v0.57's source too):** after a heavy strike the voice's next block is tested at 1.25 x
  the strike block's cost. Snare wires' strike block costs 159,000 cycles at K 1.3 and its held blocks 114,500. So
  from ENTRY about 60,000 the note is left out straight after its strike, for the rest of the note, while a held
  block would end 100,000 cycles inside P - TAIL. On the tip F43 then refuses every later strike as well.
- **The move:** nothing else names `0x200BB800..0x200BC000` (fifteenth report). Nothing to add.
- **DEAD_RAN:** a spike in the entry alone never reaches it (the voice is left out for the one block and is back
  on the next, both settings, no kill). A cost that rises in a held note does: one cut block, now inside (-21,137,
  where `stab/v0.57` ran +10,565 late), then the voice is out for at least the 25 blocks my run went on.
- **RESCUE_PERIOD on the owner's patch:** C3, FDBK 3, 4, 5 sound from block 20 to 23 (13 to 15 ms), the same blocks
  as the 512-sample rule. Nothing lost there. At C1 it costs 20 ms more silence; one cell at C1 fades again.

## F40 on SAFE (snare wires, `audit_post.py --patch 20_snare_wires --gmode 0 --nb 14`, TAIL 328,000)

| K | ENTRY | worst end against P - TAIL | the two notes, block by block (S strike, h heard, K a cut) |
|---|---|---|---|
| 1.3 | 40,000 | -101,084 | both whole |
| 1.3 | 55,000 | -87,102 | the first whole; **the second never starts** (F43) |
| 1.3 | 65,000 / 80,000 / 100,000 | -77,102 / -62,102 / -42,102 | **Sh h, then left out**; the second never starts |
| 1.3 | 115,000 / 130,000 | -30,347 / -25,423 | the first strike cut (so not kept); the second starts, one or two blocks |
| 1.6 | 50,000 | -46,741 | Sh h, then left out; the second never starts |
| 1.6 | 70,000 / 90,000 / 110,000 | -30,735 / -21,085 / -16,645 | first strike cut; the second starts, one or two blocks |
| 2 | 20,000 / 40,000 / 60,000 | -21,811 / -16,753 / -10,921 | first strike cut; the second one block |
| 2 | 80,000 | -4,691 | both strikes cut, nothing heard |

No block past P - TAIL on SAFE at any K. The driven body's new check is doing the cutting in the K 1.6 and K 2
rows (the cut blocks end 4,700 to 31,000 inside).

## F44. Under BUDGET the block after a strike is asked 1.25 x the strike block's cost; a patch whose strike is much dearer than its ring is left out after two blocks, for the rest of the note, with 60,000 to 100,000 cycles free. SAFE; in `stab/v0.57` at `e1ac765` and on the tip; function, not safety

**Measured** (snare wires, K 1.3, SAFE, TAIL 328,000; `docs/audit/data/f44_and_firing_asks_62240d2.json`):

| tree | ENTRY 40,000 | 55,000 | 65,000 | 80,000 | 100,000 |
|---|---|---|---|---|---|
| `e1ac765` (v0.57's source, `--as-step f23`) | both notes whole | | | **Sh h, then out**; the second note starts and plays | the same |
| `62240d2` | both whole | first whole, second refused | **Sh h, then out**; second refused | the same | the same |

The strike block runs 159,003 cycles (158,364 on v0.57) and ends inside: 276,565 at ENTRY 80,000, 62,000 short of
P - TAIL. The block after costs 114,539 where it is run (ENTRY 40,000 and 55,000). At 65,000 and up it is not
entered, nor is any block after it: SKIPS climbs by one a block, KILLS stays 0, and every frame ends at ENTRY +
38,600.

**Why, by the arithmetic** (I did not trace the test's registers): a sounding voice is tested by the last resort,
now + 1.25 x WHOLE against HARD (297,000 here). WHOLE after the strike block is the strike block: 1.25 x 159,003 =
198,750, and 38,600 + 198,750 passes 297,000 from ENTRY 59,600. That is where it starts (whole at 55,000, out at
65,000). The ring's own cost, 114,539, would fit to ENTRY 143,000 with the same 1.25, and a block of it at 80,000
would end at 233,000. WHOLE is never eased and a voice left out is not measured, so nothing brings it back
within the note.

**Who has it.** Any FASCIA patch whose strike block is well above its ring: snare wires here (1.39 x); the bell is
1.42 x (98,873 against 69,706) but light enough that the line is further off (it would start near ENTRY 137,000
with TAIL 328,000, past where the bell's first strike is refused at all). v0.57 is released with BUDGET on, so this is in testers' hands on
SAFE: a heavy patch that plays whole on OFF and gives a two-block tick on SAFE at a moderate entry is this.

**Suggested** (yours to weigh):
1. Do not let the strike block set WHOLE for the block after: keep the strike apart (it already has STRIKE[t]) and
   test the first block after a strike at the slot's last non-strike WHOLE, or at the floor on a first note. Or
2. test a sounding FASCIA voice at WHOLE, not 1.25 x WHOLE: its own checks now cut it within 19,900 instructions
   of the deadline (fifteenth report), which is what the 1.25 was standing in for.
3. A scene: snare wires, SAFE, K 1.3, ENTRY 80,000, asserting the note is heard on more than two blocks.

## DEAD_RAN on a held FASCIA voice

**One busy block (the entry alone).** `--spike 13:E` (new: that block alone at ENTRY E), a note struck at block 2
and held, K 1.3:

| patch, resting ENTRY | the spike | SAFE | OFF |
|---|---|---|---|
| vibraphone, 100,000 | 230,000 | not entered on block 13 (the fade), back on 14; 38 of 40 heard; no kill | the same |
| vibraphone, 100,000 | 170,000 | the same | |
| water glass, 60,000 | 200,000 | the same | the same |

So a spike in the entry does not reach DEAD_RAN: the last resort leaves the voice out for that block before any
check can cut it, on OFF as well, and the stored cost is untouched. One caution about my own scene: `audit_post.py`
makes an entry later by moving the frame's start mark earlier, so the block after a spike sees one frame measured
longer and its deadline line read 419,000 to 428,000 instead of 297,081 (in the data's `line` column). With a
voice that fits, that changed nothing here; it is F14's long frame showing in the harness, not a new finding, and
it does mean this scene cannot say what a late frame does to a voice at the edge.

**A cost that rises in the held note (F36's scene; this is what DEAD_RAN is for).** Vibraphone struck at ENTRY
60,000, the entry risen to 170,000, the six post effects turned on at block 13, K 1.3:

| | block 13 | after |
|---|---|---|
| SAFE | cut by a check, ends **-21,137** (`stab/v0.57`: +10,565) | not entered on blocks 14 to 38 (the run's end): out, as DEAD_RAN means it |
| OFF | cut, -21,136 | entered and cut on every block (26 killed), each ending 20,900 inside, silent |
| SAFE, ENTRY 150,000 | cut, -22,431 | out to the run's end |

- F36's late block is gone on both settings.
- On SAFE the voice is out from the next block. The cost kept is what it ran before the cut (109,629), and
  nothing measures the voice again, so it stays out while the entry stays; whether REST_HOLD brings it back after
  32 blocks I did not see (the run was 40 blocks). **What I could not run and you asked for:** a cost that rises
  for one block only and falls back (an LFO peak, a knob flicked). By reading, DEAD_RAN keeps the cut block's
  number just the same, and the voice is out for the rest of the note although it fits again. `--panel2` has no
  "and back"; that option and a 100-block run are the next pass's first job.
- On OFF DEAD_RAN changes nothing (known): entered and cut every block, about 109,000 cycles a block for silence.

## RESCUE_PERIOD on the owner's patch (the model; `scripts/audit_rescue_owner.py`, the runner scene's own knobs)

EDGE, WARP 104, FOLD 22, FM 17, GRIT 27, RATIO 1 (knob 40), SIZ 90, 600 blocks. The block each rule takes the voice
at, and the output's peak to peak over 0 to 20 ms / 20 to 100 ms / 100 to 400 ms
(`docs/audit/data/rescue_owner_patch_62240d2.json`):

| note | FDBK | v0.56 | 512 samples (`b6f663c`) | the tip |
|---|---|---|---|---|
| C3 | 3 | never; 1.02 / 0.007 / 0 | 20; 1.02 / 1.61 / 1.53 | **20; the same** |
| C3 | 4 | never; 0.92 / 0.005 / 0 | 20; 0.92 / 1.53 / 1.49 | **20; the same** |
| C3 | 5 | never; 0.83 / 0.005 / 0 | 23; 0.90 / 1.46 / 1.46 | **23; the same** |
| C3 | 6 | 24; 1.01 / 0.17 / 1.46 | 19; 1.01 / 0.10 / 1.46 | 19; the same |
| C3 | 8 | never; 0.10 / 0.001 / 0 | 17; 1.21 / 0.16 / 1.41 | 17; the same |
| C2 | 4, 5, 6, 8 | never; silent | 16 or 17; sounding | 23 or 24 (5 ms later); sounding |
| C1 | 2, 3, 4 | never; silent | 17 to 20 | 46 to 50 (20 ms later); sounding after |
| C1 | 5 | never; silent | 16; 0.04 / 0.84 / **0.0005** | 46; 0.04 / 0.84 / **0.04** |
| C1 | 6, 8 | never (8: block 16) | 16 | 46; sounding after 100 ms |
| C4 | 2 to 8 | never taken, sounding | the same | the same |

- **His patch at C3, FDBK 3 to 5, is unchanged by the period rule:** at C3 a period of the slower phase is under 512
  samples, so the tip is the 512 rule there. FDBK 8 at C3, silent in v0.56, sounds too.
- **C1, FDBK 5: rescued, sounds for 80 ms, then falls silent again** under both new rules (a second stall; the
  rescue is once a note). Below his patch's notes, and silent in v0.56 anyway; for the record.

## Where the audit stands

Forty-four findings in sixteen reports. Waiting for a decision: F41, F42, F43, F44, the assert, and the note on
`65d42e7`. Under the limit. F43 and F44 together are why a heavy FASCIA patch gives one tick on SAFE at entries
where the frame is two thirds empty; F44 is in v0.57 as released.

Next pass: whatever answers these; `--panel2` with a way back (DEAD_RAN after a one-block rise), 100 blocks; F44
on the other heavy patches and on v0.56's source (to say whether BUDGET brought it); `fdead`; then the long task
(the coupled alternate-pick scene with the frame tight).

# Seventeenth report, 2026-12-13 13:50 to 14:35 ET (continued below): 3,888 bytes of DSP image found for stage 2 (stock's reverb core is dead code); F45 (WHOLE never falls: a held FASCIA note left out once stays out); F41 to F44 checked on the tip; stage 2's design attacked before it is built

The scheduled 13:47 pass, no message. Measured on `stab/v0.59` at `0a215d2` (the tip; DSP objects regenerate byte
for byte, image 1,048,424 of 1,048,575). Every table names its GUARD setting. Nothing built, nothing flashed.
Answers `claude/REPLY-rift-to-stability-auditor-image-room-and-stage-2-2026-12-13.md`.

**Corrections to my own reports first.** The sixteenth report left open whether REST_HOLD brings a voice back
after DEAD_RAN kept a cut block's cost ("I did not see"). It does not: F45 below. Nothing else withdrawn.

## In short

- **The room for stage 2 exists: 3,888 bytes, with no RIFT code touched.** Stock's reverb core (sw `0xb82d1a`,
  3,394 bytes) and the three helpers only it calls (78, 136 and 450 bytes) have one reference from outside
  themselves in the whole image: the call RIFT replaced with `JUMP MVERB_SW` in v0.21. With those four ranges as
  zeros the stream is 1,044,536 bytes: **4,039 free** instead of 151. Zero executions inside them in 374 runner
  blocks with our reverb running.
- **F45 (sound; SAFE measured, LOOSE by reading; the rule is in v0.57, the worst case needs v0.58's DEAD_RAN, and
  v0.58 is in its full gate as I write).** WHOLE[t] only changes on a block the
  voice runs. A held FASCIA voice whose WHOLE is once too high for the frame is left out on every later block,
  with 130,000 to 200,000 cycles of the frame free, until its next note. A cost that rises for ONE block (six post
  knobs up and back) does it. This is your DN2 mk2 lesson, measured here. A fix that fits today's 151 bytes
  (+36) is tried below.
- **F41 to F44 as ported (`22bfa05`, `352a6bb`): F43's band and F44 are gone** on the scenes that showed them.
- **The guard machinery is small:** every switchable rule off together frees 1,212 bytes. Stage 2 cannot be paid
  for by deleting it; the reverb core pays for it four times over.
- **fascia.asm:** three groups of its leaf subroutines are byte-identical (286 bytes for nothing); the ten largest
  repeated straight-line runs hold about 6,200 bytes, mostly loop scaffolding and the noise generator.
- **Stage 2:** five attacks on the design as written, and the smallest version I can see (about 30 instructions),
  below.

## 1. Stock's reverb core is dead code: 3,888 bytes (`scripts/audit_image_room.py STOCK dead 0xb82d1a`)

Method: `scripts/sharc_callgraph.py`'s cjump call graph of stock section 7 (461 entries), then every function all
of whose callers are already in the set; then two scans of every loaded byte for any other reference.

| range (load) | sw | bytes | cjump callers |
|---|---|---|---|
| `0x200053e0..0x2000542e` | `0xb829f0` | 78 | the core, 1 site |
| `0x2000542e..0x200054b6` | `0xb82a17` | 136 | the core, 8 sites |
| `0x20005872..0x20005a34` | `0xb82c39` | 450 | the core, 2 sites |
| `0x20005a34..0x20006776` | `0xb82d1a` (the core) | 3,394 | the FX function, 1 site: sw `0xb8370c`, RIFT's `JUMP MVERB_SW` |
| | | **4,058** | |

- **Operands.** Every 4-byte window at a 2-byte step in both code regions, read as a 48-bit instruction's low 24
  bits (the layout of the call at `0xb8370c`: `04 18 | b8 00 | 1a 2d`), for any address inside the four ranges:
  24 hits. 23 are inside the ranges themselves (the core's own calls to its helpers and the return addresses it
  pushes). **One is outside: `0x20006e18`, the call RIFT replaces.** The same window also catches a 32-bit
  immediate load of such an address (a function pointer taken): none.
- **Data.** Every 4-aligned loaded word equal to a sw address or a load address inside the ranges: **0**.
- **The runner** (`scripts/audit_dead_reverb_exec.py`, GUARD as each step sets it, `0a215d2`): all 2,029
  instruction addresses of the ranges hooked in every `run_blocks` call of step `mverb`: 374 blocks, our reverb's
  entry reached 374 times (the control), **0 hits** (`docs/audit/data/dead_reverb_exec_mverb_0a215d2.log`). A
  second run under `soak` and `route` was stopped by me before it printed its count (I had misread the clock:
  see the note under this report) and started again; its result is in the continuation below.
- **The saving, on the real stream.** `dsp.section7()` of this tree, then the stock payload block holding the
  ranges re-emitted through `dsp._blocks` with the ranges zero (each range's first 8 bytes kept, so no fill block
  starts mid-word and a trap can sit there): **1,048,424 -> 1,044,536 (-3,888); 4,039 bytes free.** This is the
  stock stream rewritten, which `section7()` does not do today (it only inserts and patches), so it is new
  builder code and new rules for `dsp-identity` and `hwrules` (the four ranges are allowed to differ from stock,
  and must be zero).

What I did not prove, and what would. A jump by PC-relative displacement from a neighbouring stock function into
a range would not show in an absolute-operand scan; a compiler does not emit one across functions, and the
callers' frames would not match, but it is not excluded by this scan. The cheap proof is the one above made
permanent: the gate's SHARC parts already run under `sharc_memmap.py`'s recorder; add the four ranges as "never
executed" to it (an execute hook, as `audit_dead_reverb_exec.py` does), so the whole SHARC set says it on every
build. **Unit risk if the claim were wrong:** execution would enter zeros in L2 and run on into the next
function with the wrong frame: audio garbage or a stopped DSP until power-cycle; not a brick (the bootstrap,
updater and ColdFire image are untouched, and the DSP image is loaded at every boot). Keep each range's first
instruction as a jump-to-self rather than zeros and that failure is a silent DSP that the idle meter shows, not
garbage in the outputs. I rate it low, and it is yours and the release reviewer's to weigh.

Also free with this: nothing in RIFT's own objects names `0xb829f0..0xb833bb` (grep of the generated .asm).

## 2. What deleting guard rules frees (`docs/audit/data/guard_switch_sizes_0a215d2.log`; scratch tree, restored)

`guard.py` with one switch changed, all six generators and `--assemble` run, `len(section7())` read:

| switch off | image bytes |
|---|---|
| `REST_HOLD = 0` (the rest rule, KEEP, RECENT, TRIGPREV) | -646 |
| `STRIKE_EXPECT` (JUNCTION's and FASCIA's kept strikes) | -512 |
| `STRIKE_EASE` | -164 |
| `DEAD_COST` | -96 |
| `FSTRIKE` | -88 |
| `TAIL_RAW` | -62 |
| `KEEP_TESTED` | -60 |
| `BUDGET_STRIKE` | -54 |
| `DEAD_RAN` | -24 |
| `FSTRIKE_CAP` | -22 |
| `FASCIA_WHOLE` | -12 |
| `FSTRIKE_EASE` | +12 (off costs more) |
| `TRIG_KEPT` | +50 (off costs more: JUNCTION's own drop comes back) |
| `CLICKLESS` | does not generate (the rest reads AT) |
| **REST_HOLD, STRIKE_EASE, FSTRIKE, STRIKE_EXPECT, FASCIA_WHOLE, DEAD_RAN, TRIG_KEPT, BUDGET_STRIKE together** | **-1,212** |

For scale: the two guard leaves in fascia.asm are `gbefore2` 868 bytes and `gafters` 912 (one copy each, 8 call
sites). So the whole per-block guard of the walk is under 2 KB plus `skipped()`; the rules stage 2 replaces are
about 1.2 KB of it. Your question 3's answer: deleting them cannot pay for 900 bytes of admission and leave
anything over, and they cannot go before admission has proven them idle anyway. The room has to come from
section 1.

## 3. fascia.asm's duplication (`0a215d2`; 36,116 instructions, 159,610 bytes; leaves: 37, 5,166 bytes)

**Free, bit-exact, no time cost: identical leaves.** `sb1`, `tbi` and `sbi` are the same 70 bytes of text;
`sb2` and `tnb` the same 70; `lrg` and `tnu` the same 76. `Prog.call` keys a leaf by name, so the same body
under two names is emitted twice. Keying by the emitted body (or sharing the names) gives back **286 bytes**.

**Repeated straight-line runs** (8 or more identical instructions, no branch or label inside, exact text; what
each group would give back as a leaf at 12 bytes a call and 6 for the return; `R12`/`I12` are the call's own
scratch, so a run that carries R12 across needs a register moved first):

| copies | bytes each | would save | what it is |
|---|---|---|---|
| 28 | 68 | 1,494 | a loop's tail: four counters in the scratch stepped (`DM(227,I5) += 4`, `DM(263,I5) += 4`, `DM(158,I5) += 1`, `DM(129,I5) -= 1`) |
| 28 | 42 | 792 | the same loop's head (`DM(227,I5) = 0x2e69a0`, ... `DM(129,I5) = 0x20`) |
| 27 | 42 | 762 | the noise generator's three xorshift steps on R15 (R13, R14 scratch; no R12) |
| 21 | 48 | 702 | another loop tail (`DM(-60,I5) += 0x28`, `DM(-62,I5) += 0x14`, `DM(-61,I5) += 1`) |
| 23 + 14 | 44 | 686 + 398 | two more loop tails |
| 20 | 38 | 476 | "the slot's buffer" address set-up |
| 21, 14, 15 | 30 to 38 | 342 + 320 + 290 | smaller loop tails and a table address |

The ten largest groups: about 6,260 bytes; all 161 groups: 11,500 (an upper bound: many overlap what a rewrite
of the loop emitter would remove anyway). (Your own count in the bench's RESUME, 12:55 ET, agrees: about 11 KB.) The pattern is one thing: `p.loop` keeps its counters in scratch words
and emits the stepping in line at every loop, so a 28-times-unrolled stage carries 28 copies. Each call adds two
jumps a pass to the time, so the head (once a loop) is cheaper to share than the tail (once a pass); the
xorshift runs once a sample where it is used. I measured none of the time. With section 1 none of this is needed
for stage 2; it is the next 1 to 2 KB if the image fills again.

## 4. F45. WHOLE never falls while its voice is left out: a held FASCIA note that is left out once at a too-high WHOLE is silent until its next note, with a third of the frame free. Sound; SAFE measured, LOOSE by reading; the rule is v0.57's, the knob scene needs v0.58's DEAD_RAN

**Severity:** sound (a note that dies and does not come back). Not a unit risk: every run ends 120,000 cycles or
more inside P - TAIL. This is Q-R-13's shape ("fades", "gone until retriggered") by a second road.

**Your note in the bench's RESUME (12:55 ET) expected the rest rule to bring the voice back after 32 blocks. It
does not**, in 116 blocks: the rest ends, the kept window opens, and the kept window's test is the same WHOLE.

**Why.** Under BUDGET a sounding voice is tested at `now + WHOLE > HARD` (x 1.25 for the machines other than
FASCIA). WHOLE[t] is stored by `gafters` on a block the voice runs, and nowhere else: `skipped()` eases the cost
word only (the logs show COST falling 61,343 -> 46,002 -> 34,502 while WHOLE stands). A voice left out is not
measured. So a WHOLE that is too high stays too high, and the rest rule's kept window tests at the same WHOLE
(`KEEP_TESTED`). `DEAD_RAN` makes it certain for FASCIA: the cut block's own run is stored as the cost.

**The smallest reproductions** (`audit_post.py`, vibraphone, one note struck at block 2 and held, K 1.3,
TAIL 328,000, `0a215d2`; H = heard blocks):

| scene | GUARD | result |
|---|---|---|
| ENTRY 100,000, nothing done | SAFE | 38 of 40 heard (the note is whole; a block costs 61,343; ends 214,333) |
| **the poke test: WHOLE[0] forced to 250,000 before block 13** (`--poke WHOLE:13:250000`), 130 blocks | SAFE | **12 of 130 heard.** Not entered again on any of 117 blocks; WHOLE reads 250,000 on every one; every frame ends at 138,222 of 338,667 |
| the same, a note every 32 blocks | SAFE | out for 21 blocks, back at the next strike (3 of 3 start): a strike is tested at its own record, and its block stores WHOLE again |
| the same poke | OFF | 58 of 60: OFF does not test |
| COST[0] forced to 190,000 | SAFE | 58 of 60: the cost word is eased, it recovers |
| STRIKE[0] forced to 250,000, a note every 8 | SAFE | 5 of 5 start (`FSTRIKE_CAP`: never above the floor) |
| **a real one: struck at ENTRY 60,000, ENTRY 170,000 from block 6; WATR, RING, SHIFT, FORM, FOLD, CHAR up at block 13 and back at block 14** (`--panel2 ... --swap 13 --back 14`), 130 blocks | SAFE | **12 of 130 heard.** Block 13 is cut by a check (ends -21,935, one kill); WHOLE = 108,841 (what it ran) from then on; the voice is never entered again although its blocks cost 61,343 again and would end at 267,000 of 338,667 |
| the same | OFF | 57 of 60: two cut blocks, then whole |

**The other words you asked about, as far as this pass got:**

| word | falls when its voice is left out? | how I know |
|---|---|---|
| WHOLE[t] | **no** | the poke test |
| the cost word | yes (a quarter a block, to the floor) | the poke test |
| STRIKE[t], FASCIA | cannot rise above the floor (`FSTRIKE_CAP`) | the poke test |
| STRIKE[t], JUNCTION | never over the TYPE table, never under half of it (`guard_expect`'s MIN and MAX) | read, not run |
| DEAD_RAN's kept cost | is WHOLE: **no** | the knob scene |
| TAIL | yes, 1/4096 a block on every block, run or not (`tail_limit`) | read; reports 3 and 8 measured it |

WHOLE for the other walk machines (ORGAN, STRATA, LIGATURE, CONTOUR, SPALL, SILT, JUNCTION) is the same word by
the same code with a quarter added; I did not run them (the script pokes track 0's FASCIA). CONTOUR and SPALL
are the likely ones (their cost moves with knobs in a note: F23's scene).

**A fix, tried** (`docs/audit/data/f45_whole_falls_tried.diff`; scratch trees only, restored; FASCIA only):
in `gbefore`'s `budget_sounding`, where WHOLE is already in R12 and its address in I4, store it back less 1/64
(five instructions). A block that runs stores the measured cost over it, so only a left-out voice sees it fall.
FASCIA only, because its own checks cut a wrong guess inside the deadline; the others have no check inside a
block (that is why `EASE_WHOLE` ran STRATA to 489,000 in your f23). And in `DEAD_RAN`, keep a cut block's cost
half again (two instructions), or the voice is entered and cut every other block under a lasting overload.

- **DSP bytes: +36** (1,048,460 of 1,048,575; +28 without the half-again). It fits today's 151 bytes; your
  `EASE_WHOLE` for FASCIA cost 202 because it sat in `skipped()`.
- Measured with it (SAFE, K 1.3, the scenes above):

| scene | tip | with the fix |
|---|---|---|
| the poke test | 12 of 130, never back | **96 of 130**: out 34 blocks (the rest's 32 and the fall), then whole |
| knobs up and back | 12 of 130, never back | **55 of 130**: cut at 13, out 36, entered and cut once more at block 50 (ends -21,416), out 36, whole from block 87 (49 ms after the knobs went back) |
| the knobs up and left up (a cost that stays risen), 130 blocks | 12 of 60: one cut block (-21,935), then never entered | 12 of 130: four cut blocks, one about every 37 blocks, each ending about -21,300; silent between, as it should be while it does not fit |
| snare wires, ENTRY 80,000 (F44's scene) | 12 of 14 | 12 of 14 (unchanged) |
| bell, ENTRY 126,000 (F43's scene) | 4 of 4 start, 32 of 34 | 4 of 4, 32 of 34 (unchanged) |

  The second cut at block 50 is worth a look before you take it: the knobs had been back for 36 blocks, yet the
  voice's first block back ran 109,000 again (by my reading the six stages ramp out on the first block that
  runs, at full cost). Without the half-again it would be tried sooner and oftener; with a smaller one (a
  quarter) the wait is 18 blocks. Yours to tune.
- **The scene that would hold it** (runner, SAFE, K 1.3): a held vibraphone at ENTRY 100,000; poke WHOLE[t] to
  250,000 at block 13; assert the voice is heard again within 64 blocks and every block ends inside P - TAIL.
  The same poke for each word stage 2 sums. It is the DN2 mk2 poke test, and it fails on the tip.

## 5. F41 to F44 as ported (`22bfa05`, `352a6bb`), on `0a215d2`

| finding's scene | GUARD | before (`62240d2`) | `0a215d2` |
|---|---|---|---|
| F43: bell, K 1.3, TAIL 328,000, four strikes, ENTRY 118,000 / 126,000 | SAFE | the first note only, 9 of 34 | **4 of 4, 32 of 34**; ends -83,229 / -75,229 |
| the same, ENTRY 110,000 | SAFE | 4 of 4 | 4 of 4 |
| the same, ENTRY 134,000 | SAFE | none | none (0 of 34; the frame ends at 172,594 of 338,667: see stage 2, attack 4) |
| F44: snare wires, K 1.3, TAIL 328,000, ENTRY 40,000 / 55,000 / 65,000 / 80,000 / 100,000 | SAFE | "Sh h, then out" from 65,000; second note refused | **both notes whole at all five, 12 of 14**; worst end -41,708 |
| the same, ENTRY 65,000 / 80,000 / 100,000 | OFF | | both whole; worst end -41,093 |

F41 and F42 I read (`done_body` only while `dead` is 0; the `acc` loop and the store of `g` skipped on a met
block) and did not re-run. `0646d7b` (the unshipped switches removed): the objects regenerate unchanged here
too. `0a215d2` (`emu_reselect.py` judging a FASCIA pick by its own slot): read, right; not run (no ColdFire
bench this pass).

## 6. Stage 2, attacked before it is built

Facts from this pass's runs to design with (SAFE, K 1.3, TAIL 328,000, `0a215d2`): our fixed stretch from ENTRY
to the first walk voice is 35,642 cycles and 2,232 after the last; HARD reads 297,081, LIMIT is about
255,400 by `tail_limit`'s rule (not read), P - TAIL is 338,667. A held block costs 61,343 (vibraphone), 69,706 (bell), 114,539 (snare wires); strike blocks 76,782,
98,873, 159,003. So at ENTRY 100,000 the frame holds two held vibraphones and a third does not fit (135,642 +
3 x 61,343 = 319,671 > 297,081, by this arithmetic; not run): three notes of a chord on one VOICES 4 track is already a steal.

1. **Every word in the sum must pass the poke test first (F45).** `need = sum of WHOLE over sounding slots`
   inherits WHOLE as it is: one stuck-high WHOLE on a left-out voice is counted on every later strike, so
   admission steals for a load that is not there, forever. Fix F45 (or its like for all machines) before
   admission reads the word.
2. **"Sounding" cannot be "cost word above AUDIBLE_COST".** A left-out voice's cost word eases to its floor and
   stops (34,502 here, above 8,000): it would be counted as sounding at its full WHOLE while it costs the frame
   nothing. Count a slot only if it ran last block (`AT[t] == BLOCKS - 1`, a word the walk already keeps), or
   make a voice the last resort has left out for REST_HOLD blocks the first victim.
3. **"The oldest" has a ready meaning: the last sounding slot in `ORDER`.** The walk already runs the slots in
   `perc.program.ORDER`, newest note first, so under load the oldest voices are the ones the last resort reaches
   last and leaves out. Taking the victim from ORDER's end is the same choice the frame already makes, made once
   and with a fade instead of block by block. Across machines it needs no table: ORDER is by note age, whatever
   the machine. Leave out: FX slots (CHORUS, CONTACT: no note), a slot struck this block, and the slot being
   admitted. Your 18:40 text prefers released voices first; whether ORDER's key already puts a released slot
   after a held one for the walk's machines I did not check (`mnm_ages` keeps a RELEASED word per slot).
4. **The first note's floor is its own deadlock, and stage 2 as written keeps it.** Bell, ENTRY 134,000, SAFE:
   no note ever starts, the frame ends at 172,594 of 338,667. The strike is asked the floor (108,000) against
   the halfway line (about 276,200): 169,642 + 108,000 is about 1,400 past it. Its measured strike is 98,873 and would end at
   270,700. A refused strike is never run, so nothing ever measures it: F43's shape with no word to blame. If
   admission uses "the machine's worst" for a slot with no record, the same patch is refused the same way and
   an older voice is stolen for nothing. Proposal: a strike refused KEEP_MAX times with no record is tried once
   at the hard line (FASCIA only; its checks cut it), so the record exists; cost a few instructions in
   `keep_struck`.
5. **A note that arrives while a steal fades** needs nothing new if the steal is the existing `stolen` word
   (`rests`, "silent until its next note") set at the refusal: the struck note is already kept for the next
   block (KEPT, up to KEEP_MAX = 6 blocks), by which time the victim is out of the walk and its time is free.
   The victim's own next note clears `stolen` as today.

**The smallest stage 2 I can see ("steal on refusal"), for you to weigh against the summed admission.** Do not
predict; let the test that already exists decide, and act on its refusal once:

- Where the walk refuses a struck slot and keeps its note (`keep_struck`'s call in the walk's `skipped()`; as a
  leaf if that is emitted more than once), walk ORDER from its end and set
  `stolen` on the first slot that ran last block, is not FX, and is not struck; count it (a STEALS word beside
  DROPS for the FUNC line). About 25 to 30 instructions, 130 to 170 bytes; no new per-slot word, no sum, no
  table of worsts.
- The victim leaves through today's CLICKLESS fade from LASTS (one block, 0.67 ms). That is shorter than "a short
  fade": for a real one the victim needs a note-off (the KEPT_OFF bit, existing) and `stolen` set N blocks
  later, which is a counter per slot; I would hear the one-block version in a render before paying for it.
- The new note is one block late per victim (0.67 ms), at most KEEP_MAX victims, then DROPS as today.
- What it saves is the victim's real cost, since it simply stops running: 61,000 to 115,000 cycles a block for the
  patches above. Nothing is estimated, so nothing can be stale; F45's word is not read.
- What it does not do: it cannot protect a held chord from drum hits (the owner's D1); every refusal takes the
  oldest. That is the owner's decision as it stands ("steals the OLDEST").
- Then the rules to delete (section 2's 1,212 bytes) are the ones a strike no longer needs once refusals steal:
  REST_HOLD's cadence for a voice that is now simply gone, and the halfway line.

Not built, not run: this is a design on paper; the byte count is an estimate from the size of like loops in
`guard.py`, not a measurement.

## How it was measured

The SHARC bench rebuilt in the container (stock files from the owner's project, sha256 checked; digikit and its
SHARC worktree and selache at the bench's pins; PyPy 3.11.15 with the bench's freeze; the bench's
`m2_init_9a6cd04f3db7.snap`). No ColdFire bench this pass. Two scratch worktrees at `0a215d2` under
`/home/claude/dn2`; `guard.py` changed in them for section 2 and for F45's fix, regenerated, measured, restored
(`git status` clean); nothing of them committed, nothing built.

    PYTHONPATH=src python3 scripts/audit_image_room.py ../Digitone_II_OS1.11.syx size
    PYTHONPATH=src python3 scripts/audit_image_room.py ../Digitone_II_OS1.11.syx dead 0xb82d1a --json OUT.json
    DT2_SECTIONS=../sec111 PYTHONPATH=src PYPY -u scripts/audit_dead_reverb_exec.py --ranges OUT.json \
        --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu --steps mverb --no-selmap --tag deadrv
    PYPY -u scripts/audit_post.py --repo . --image ../Digitone_II_OS1.11.syx --patch 03_vibraphone --k 1.3 --gmode 0 \
        --every 400 --nb 130 --entries 100000 --poke WHOLE:13:250000
    ... --entries 170000 --e0 60000 --rise 6 --panel2 WATR=127,RING=127,SHIFT=100,FORM=127,FOLD=127,CHAR=127 --swap 13 --back 14

Harness limits, said plainly: K 1.3 is one tester's ratio, not a measurement of the owner's unit; `audit_post.py`
sets TAIL and the entry by hand each block, so nothing here says how often a unit's frame is this full. The
dead-code claim rests on the static scans; the runner's 0 hits cover the scenes run, not every path.

## Where the audit stands

Forty-five findings in seventeen reports. Waiting for a decision: F45; the dead reverb core (a proposal, not a
finding); stage 2's five points. Under the limit.

Not done this pass, in the order I would take them: the poke test on CONTOUR's and SPALL's WHOLE (the script
needs a track and stamp option); F45's fix under a cost that stays risen for longer runs and on LOOSE; direction
3 (JUNCTION's hats, Q-R-10, the click, the silent sample after CLEAR, Q-R-19, Q-R-20): nothing this pass; the
long task (the coupled alternate-pick scene with the frame tight): not touched, where the fifteenth report
left it.

**A correction to the heading and the times above (14:40 ET).** I first dated this report 13:50 to 16:50 ET and
stopped the `soak` run "at the time box". The container's clock read 14:34 ET when it was pushed: the pass had
run 45 minutes, not three hours (I had been adding up my own waits, wrongly). Nothing measured is affected. The
pass goes on below.

# Seventeenth report, continued, 2026-12-13 14:40 to 15:30 ET: F46 (JUNCTION's hats and cymbals: a strike is asked its table against LIMIT, so on a unit with a long stock tail no hit starts from ENTRY 107,000 / 150,000 with half the frame free; three busy frames end a ringing cymbal); F45 on CONTOUR; the dead core under `soak`; stage 2: the walk is newest first, so a note that does not fit is today the NEW one

The same pass, the same bench, `stab/v0.59` at `0a215d2`. Every table names its GUARD setting.

## In short

- **F46 (function and sound; SAFE; measured on the tip only; the table against LIMIT is older than v0.58, which I did
  not run).** Direction 3's first
  item, with a cause. A JUNCTION strike is asked its TYPE table (CYMBAL 113,000, HAT 70,000) against LIMIT; the
  halfway line v0.58 gave strikes is lost for JUNCTION because `guard_expect` raises the expectation after the
  credit is taken off. At K 1.3 a CYMBAL strike costs 68,893 and a HAT 50,310. With TAIL 328,000 (the tester's
  unit) **no CYMBAL hit starts above ENTRY 106,800 and no HAT above 149,800**, though each would end 80,000 to
  110,000 inside P - TAIL; GUARD OFF plays them whole at 180,000. A refused strike is never measured, so the
  table is never corrected: the first-note deadlock again. And a ringing cymbal is ended for good by three
  left-out blocks less than 64 blocks apart (v0.48's STEAL_SHORT), on SAFE and OFF alike. Skips and cut rings:
  what the report describes. A 34-byte fix for the first part is tried below.
- **F45 on CONTOUR:** the same poke, the same result (silent for 86 blocks with 178,000 cycles free). So it is
  the walk's rule, not FASCIA's.
- **The dead reverb core under `soak` and `route`:** 334 more blocks, our reverb reached 334 times, 0 hits. 708
  blocks in all.
- **Stage 2, a correction to my own section 6:** the walk runs the newest note first, so a new note's test never
  sees the older voices. The note that "does not fit" is today the new one, refused by its floor while the old
  one rings on (measured below); "steal the oldest" is then two changes, neither of them a sum.

## 7. F46. JUNCTION: a strike is asked the TYPE table against LIMIT, and a refused strike is never measured. HAT and CYMBAL hits do not start on a unit whose stock tail is long, with half the frame free. Function; SAFE (LOOSE by reading); measured on the tip only

**The smallest reproduction** (`audit_post.py --scene j:CYMBAL --k 1.3 --gmode 0 --tail 328000 --every 8 --nb 34
--entries E`; one JUNCTION track at the bench's default panel for the type, a hit every 8 blocks; `0a215d2`):

| type | GUARD | TAIL | ENTRY | hits started | heard | worst end against P - TAIL |
|---|---|---|---|---|---|---|
| CYMBAL | SAFE | 328,000 | 100,000 / 105,000 | 4 of 4 | 32 of 34 | -132,248 / -127,248 |
| CYMBAL | SAFE | 328,000 | **109,000 / 130,000 / 140,000 / 160,000 / 180,000 / 200,000 / 220,000** | **0 of 4** | 0 | not entered; the frame ends at ENTRY + 39,900 (-189,780 to -80,024) |
| CYMBAL | OFF | 328,000 | 180,000 | 4 of 4 | 32 of 34 | -52,247 |
| CYMBAL | OFF | 328,000 | 220,000 | 4 of 4, two blocks each | 8 of 34 | -33,963 (the frame is full there: now is past LIMIT) |
| HAT | SAFE | 328,000 | 100,000 / 140,000 / 148,000 | 4 of 4 | 32 of 34 | -150,832 / -110,832 / -102,832 |
| HAT | SAFE | 328,000 | **152,000 / 160,000 / 180,000 / 200,000 / 220,000** | **0 of 4** | 0 | not entered (-146,803 to -80,061) |
| HAT | OFF | 328,000 | 180,000 | 4 of 4 | 32 of 34 | -70,830 |
| CYMBAL | SAFE | 193,333 (the owner's unit, under a third) | 230,000 / 250,000 | 4 of 4 / **0 of 4** | 32 / 0 | -136,915 / not entered |
| CYMBAL | SAFE, K 2 | 328,000 | 60,000 / 100,000 / 140,000 | 4 of 4 / **0** / **0** | 32 / 0 / 0 | -114,945 / not entered |

**What a hit costs there** (ENTRY 100,000, K 1.3): CYMBAL first strike 68,893, later strikes 52,277, a ringing
block 47,100. HAT 50,310, ringing 30,650 to 30,950. The tables: 113,000 and 70,000.

**Why, and the arithmetic matches to the thousand.** `gbefore` takes v0.58's halfway credit off R9 (the floor);
then JUNCTION's `guard_expect` does `R9 = max(R9, table)`, which puts the table back whole; the compare is
against LIMIT. With TAIL 328,000 LIMIT is 255,400 and our fixed stretch before the walk is 35,640:

- CYMBAL: ENTRY + 35,640 + 113,000 <= 255,400 gives ENTRY <= 106,800. Measured: starts at 105,000, not at 109,000.
- HAT: ENTRY + 35,640 + 70,000 <= 255,400 gives 149,800. Measured: starts at 148,000, not at 152,000.
- TAIL 193,333 (LIMIT 390,000): CYMBAL 241,400. Measured: 230,000 yes, 250,000 no.

A kept strike lowers the expectation to 1.25 x the measured one (never under half the table), but only a strike
that ran is kept, and the tag carries the knobs QUAL, TOPO, O4, PULS and O2: every lock or turn of one of those
asks the table again, once. So in a pattern the first hit, and each hit after such a change, is the one
refused; a refused hit is kept six blocks (4 ms), then dropped (DROP on the FUNC line counts it). On a unit whose
ENTRY moves around the line that is hits that come and go: "skip".

**Who has it.** Every unit in proportion to its TAIL. The tester whose FUNC line reads TAIL near half the frame
has the line at ENTRY 107,000 for a cymbal: a handful of stock voices. The owner's unit (TAIL under a third) has it at
241,000, so his 14-FM project (ENTRY 222K) is near it and a light project is far from it. CONTOUR has an
`expect` hook too and by reading loses the halfway credit the same way; I did not run it.

**The other half: a ringing cymbal ended by three busy frames** (`--every 400 --nb 100 --entries 100000 --spike
10,30,50:260000`; SAFE and OFF the same):

| | SAFE | OFF |
|---|---|---|
| one hit, nothing else | 98 of 100 heard (it rings past the run) | |
| ENTRY 260,000 on blocks 10, 30 and 50 only | **49 of 100: silent from block 51 to the end** | the same |

That is v0.48's rule as written (SILT and JUNCTION are stopped at the third left-out block unless 64 blocks ran
in a row between), so it is a decision, not a slip; but it is what a player hears as a cymbal's tail chopped
off when other tracks' hits land three times within 43 ms of each other, and QA's 12-08 note guessed it without
a run. It is also the one place the walk still steals, which stage 2 will want to own. (My `--spike` moves the
frame's start mark, so the block after each spike reads a long-frame line; it does not change who is left out.)

**A fix for the first half, tried** (`docs/audit/data/f46_kept_half_tried.diff`; scratch tree, restored): in
`guard_expect`, a strike that was refused last block and is struck again as kept (its KEPT_NOW bit) is expected
at half of what it was asked. JUNCTION has its own deadline inside its loops, so an under-asked strike is cut,
not late. **+34 bytes of fascia.asm (+14 of image as `section7()` measures it).** SAFE, TAIL 328,000:

| scene | tip | with it |
|---|---|---|
| CYMBAL, K 1.3, ENTRY 140,000 | 0 of 4 | **4 of 4, each one block late (0.67 ms); 31 of 34; ends -91,650** |
| CYMBAL, K 1.3, ENTRY 180,000 / 200,000 / 220,000 | 0 | 0 (half the table still does not fit under LIMIT) |
| HAT, K 1.3, ENTRY 160,000 | 0 of 4 | **4 of 4, one block late; ends -90,234** |
| HAT, K 1.3, ENTRY 200,000 / 220,000 | 0 | 0 |
| CYMBAL, K 2, ENTRY 140,000 | 0 of 4 | 4 of 4; **the strike block ends 7,600 past HARD, 34,025 inside P - TAIL, no kill** |

The K 2 row is the price, said plainly: at twice the instructions the cymbal's strike is 106,000 where the fix
asked 56,500, and it ran to the end with no check firing. It is inside the frame, but JUNCTION's own deadline
did not catch it, which I did not expect and did not chase.

The second step, not tried: give JUNCTION's (and CONTOUR's) strike the halfway line the others got in v0.58
(take the credit off after `expect`, not before). With both, a cymbal would start to about ENTRY 184,000 at TAIL
328,000 by the arithmetic above. And the tables themselves: at K 1.3 they ask 1.64 x (CYMBAL) and 1.39 x (HAT)
the measured first strike.

**The scene that would hold it:** `j:CYMBAL` and `j:HAT`, SAFE, K 1.3, TAIL 328,000, ENTRY 140,000 / 160,000:
"a hit whose measured strike ends inside HARD starts within two blocks"; today both fail.

## 8. F45 on CONTOUR (`--scene fc --cstrike 4 --entries 60000 --poke WHOLE:13:250000 --poke-t 1 --poke-stamp 6`; SAFE, K 1.3)

A vibraphone on track 0 and a CONTOUR voice on track 1 (16,450 cycles a block), ENTRY 60,000, the frame ending at
176,200 of 338,667. CONTOUR's WHOLE forced to 250,000 before block 13: **CONTOUR is silent from block 14 to the
end of the run (86 blocks)**, the vibraphone plays on, the frame ends at 160,000. WHOLE[1] reads 250,000
throughout; its cost word eases 16,474 -> 12,356 -> 9,267. So F45 is every walk machine's. The tried fix is
FASCIA's only, for the reason given there (the others have no check inside a block); for them the honest options
are a voice left out past REST_HOLD is stolen (ended), or WHOLE is eased down to no less than 4/5 of itself
(which takes back the quarter and nothing more).

## 9. Stage 2 again: the walk is newest first (this replaces point 3's framing in section 6)

`mnm_ages` gives every slot a key, age in blocks x 16 + slot, and ORDER is the slots by key, the newest first;
FASCIA's walk follows it. RELEASED is a separate word per slot and is not in the key (my question 2 of the
earlier entry, answered by reading). So:

- **A new note is tested before every older walk voice.** Its refusal cannot be caused by them; only by ENTRY,
  the sample machines, newer notes, and its own floor.
- **The older voices are tested after it, and it is they who meet the last resort.**

Measured, two vibraphones on two tracks (`--scene ff`, the second struck at block 20; K 1.3, TAIL 328,000):

| GUARD | ENTRY | the first note | the second note | worst end |
|---|---|---|---|---|
| SAFE | 110,000 / 130,000 | whole | whole | -52,399 / -45,766 |
| SAFE | 145,000 (the first struck at ENTRY 60,000, risen by block 6) | **whole, to the end** | **never starts (40 blocks)** | -92,980 |
| SAFE | 150,000 (both struck there) | never starts | never starts | not entered (-148,789) |
| OFF | 130,000 | whole (one cut block) | whole | -36,680 |
| OFF | 150,000 | **silent from the second note's strike: entered and cut on 48 blocks** | whole | -31,569 |

So on SAFE the note that does not fit is the NEW one, and it is dropped (the owner's rule says the opposite); on
OFF the new one plays and the old one is entered and cut every block, silent, at the cost of the frame up to the
deadline. Neither is "the oldest ends with a short fade".

What stage 2 has to change, then, is small and is not a sum:

1. **Let the new note in on its real cost.** The second vibraphone is refused at ENTRY 145,000 by the floor
   (108,000 against the halfway line) though its strike costs 76,782 and would end at 257,400. Attack 4 of
   section 6 and F46 are this same refusal. A strike with no record needs a way to be measured once: asked half
   on its kept block (F46's fix), or the last resort's line.
2. **End the old voice it displaced, once.** After the new note has run, the older voices that fail the last
   resort are the oldest ones (the walk reaches them last). Today they are left out, rest 32 blocks, and come
   back or do not (F45). The owner's rule is `stolen` for a voice left out on a block within STRIKE_QUIET of a
   strike (TRIGPREV, already kept): the existing `steal()` in `skipped()` with `steal_at` 2 when TRIGPREV says a
   note was just struck, and never otherwise. That is about three instructions in each copy of `skipped()`; with
   the released-first preference, one more read (the slot's RELEASED word).
3. **This is STEAL_AT 2 again, gated by a recent strike**, and you tried STEAL_AT 2 in `jorgan` at K 3: the drums
   took the whole chord for good. The gate does not change that scene (the drums strike all the time). It is the
   owner's open decision D1, not a design gap: "oldest" ends a held chord under busy drums; "released first, a
   held note never" keeps today's thinning for held notes. Code for both is the same three instructions plus the
   RELEASED read.
4. Every machine already ends a stolen voice (`stolen_check` in each voice routine: `on` and `fading` cleared
   on its next entry). A stolen voice must be entered once for that, at a block where it is otherwise tested and
   may be left out: stolen slots should pass `gbefore` at the idle floor.

## 10. The dead core under `soak` and `route`

`audit_dead_reverb_exec.py --steps soak,route` (GUARD as the steps set it; `0a215d2`): both steps pass; 5
`run_blocks` calls, 334 blocks, our reverb's entry reached 334 times, **0 hits** in the four ranges
(`docs/audit/data/dead_reverb_exec_soak_route_0a215d2.log`). With `mverb`'s 374: 708 blocks, 0 hits.

## Where the audit stands (15:30 ET)

Forty-six findings in seventeen reports. Waiting for a decision: F45, F46, the dead reverb core (a proposal),
stage 2's points. Under the limit.

Direction 3 after this pass: the JUNCTION item has a cause and a tried fix (F46). Not touched: Q-R-10, the click
when switching (F11), the silent sample after CLEAR + reload, the loud +Drive preview, Q-R-19, Q-R-20. The long
task: not touched.

One thing seen and not chased: on GUARD OFF a sounding voice is run only while now is under LIMIT, with nothing
expected; on SAFE under BUDGET it is run while now + WHOLE is under HARD. For a light voice late in a full frame
(a HAT's ring at ENTRY 220,000, TAIL 328,000) OFF leaves it out where SAFE's arithmetic would run it. OFF is the
testers' workaround, so it may be worth a line in the notes; I did not measure the band.

# Eighteenth report, 2026-12-13 16:56 to 18:18 ET: v0.59's three ports checked (the dead core, F45, F46); Q-R-20 reproduced with a cause (F48: SILT's last-walked strike is refused with room, SAFE drops the track, OFF plays it); F47 (a SILT voice cut by its deadline on every block: a block-rate buzz, 25 blocks in a row); F49 (no gate part runs the DSP's init under the dead-code assert; run here: 0 hits); stage 2's two rules tried: +52 bytes, the new note plays and the oldest ends; Q-R-19's first run (F50: OFF plays fewer voices than SAFE)

A firing at 16:56 ET with no message, a minute after `0e7c945` ("TAKEN-stability: report 17 decided"). Measured on
`stab/v0.59` at `0e7c945` (the tip; the DSP objects regenerate byte for byte; image 1,044,562 of 1,048,575, 4,013
free). Every table names its GUARD setting; K 1.3 and TAIL 328,000 throughout (the tester's unit, as before).
Nothing built, nothing flashed. Trial changes lived in a scratch worktree only.

**Corrections to my own reports first.**

- The seventeenth report gave "0 hits in 708 runner blocks" as the runtime evidence that stock's reverb core is
  dead. I did not say, and should have, that **every runner scene starts from an engine-init snapshot made on the
  stock image** (`sharc_waverider_m5.py`, `snapshot_path` and `init_on`), so the DSP's init had never run under
  that hook, in my runs or in the gate's new `DEAD_CODE` assert. It has now (F49 below): 0 hits. The claim
  stands; the evidence for it was thinner than I wrote.
- The seventeenth report's times: the container's clock is New York time and I misread it twice. This pass reads
  `date` before each row.

## In short

- **`b25c769` (the dead core) holds.** With and without `DEAD_REVERB` the two streams load the same 6,740,898
  bytes outside the four ranges (0 differences); inside, each entry is `3e 07 00 00 00 00` and every other byte
  loads as zero; every new block's target and count is a multiple of 4, as stock's fill blocks are. The trap is a
  jump to itself in the emulator at all four entries. **Engine init on the v0.59 image itself: returns after
  5,019,618 instructions, the same count as the stock snapshot's record, 0 hits in the ranges.**
- **F49 (test gap).** The gate asserts the ranges never run, but no SHARC part runs init, and no part runs the
  DSP from reset. `scripts/audit_dead_reverb_init.py` is the missing run (108 s under PyPy).
- **`6d24d67` (F45) holds, with one thing to hear.** A held FASCIA voice that does not fit is tried again every 46
  blocks (31 ms); the first try is audible as one block at -25 dB of the note, the later ones are silent; each
  try costs that block about 43,000 cycles and ends at HARD. When the frame frees, the note is back within 25
  blocks, with a fade in.
- **`a40c878` (F46) holds at the two entries its step tests; the band above is still shut.** CYMBAL at 180,000
  and HAT at 200,000: 0 of 4 on SAFE with 119,000 and 99,000 cycles of the frame unused. You have this down as
  "the second step, with stage 2"; these are its numbers on the tip.
- **F48 (function; SAFE; Q-R-20 reproduced).** Four SILT tracks struck together, ENTRY 120,000: all four fit (the
  frame ends at 286,700 with four running; HARD 297,081). **SAFE: the fourth track plays 8 blocks, is refused at
  the next strike and never starts again (0 of 3 later notes). OFF: four of four, every note.** The strike is asked
  LIGHT_FLOOR against the halfway line and TRIG_ROOM; its real cost is 33,700. A kept SILT strike asked half
  (+34 bytes, tried) brings back 2 of 3.
- **F47 (sound; SAFE only).** A SILT voice whose WHOLE was measured while it waited (4,690) is let in on every
  block and cut by its own deadline on every block: 25 blocks in a row, a step of 0.5 to 0.99 of the note's peak
  at each block edge (the neighbour track, once sounding: 0.005 to 0.07). A buzz at the block rate for as long as the load lasts.
  OFF leaves the same voice out, silent. `DEAD_RAN` for every machine with a deadline (+10 bytes, tried): 1 cut
  block instead of 25.
- **Q-R-19 (twelve ORGAN tracks), first run.** ENTRY 90,000: SAFE plays 10 of 12 (the frame is full: two voices
  left out on every block, nothing cut, nothing late); **OFF plays 8 of 12 with 35,000 cycles unused under HARD
  (F50)**: OFF's line is LIMIT, SAFE's is HARD. **With the load alternating block to block, SAFE and LOOSE alike
  hold 7 of 12 where 9 fit, and each of the five left out comes back for two blocks every 34 at about -20 dB
  (section 8): my candidate for the crackle, not yet heard.**
- **Stage 2, tried rather than argued (+52 bytes for both rules).** Two vibraphones, SAFE, ENTRY 145,000: on the
  tip the old note rings on and the new one never starts; with a kept FASCIA strike asked half its floor and
  `steal_at` 2 under TRIGPREV, **the new note starts one block late and the old one ends one block after that,
  for good.** At 110,000, where both fit, nothing changes. All four trial switches together: +96 bytes (3,917
  free).

## 1. `b25c769`: stock's dead reverb core out of the image

| check | result |
|---|---|
| `dsp.section7(stock)` with and without `DEAD_REVERB` | 1,044,562 and 1,048,474 bytes; 6,740,898 loaded bytes each; **0 differing outside the four ranges** |
| inside the ranges | each function's first 6 bytes `3e 07 00 00 00 00`; all else zero (payload or fill); no address left unloaded |
| the new blocks | the stock payload block at `0x20000000` (125,056 bytes) becomes five payload blocks and 4 fill blocks (72, 132, 448, 3,388 bytes); every target and count a multiple of 4. (RIFT's three 2-byte payload blocks at `0x200b2c00`, `0x200b466c`, `0x200b720c` are older: they are in the stream with the switch off too) |
| the trap, emulated | a runner started at each of `0xb829f0`, `0xb82a17`, `0xb82c39`, `0xb82d1a`: 50 instructions later the pc is the entry |
| engine init on the v0.59 stream (`audit_dead_reverb_init.py --which rift`) | returns ("return without followed call at 0x1c1733") after **5,019,618** instructions, the count in the bench's `m2_init_75fdd2cdcbab.json`; 2,029 addresses hooked; **0 hits** |

### F49. No gate part runs the DSP's init with the dead ranges trapped. Test gap (the unit risk it guards is the one I rated low in the seventeenth report: a silent DSP until power-cycle)

- **What.** `sharc_memmap.py`'s `DEAD_CODE` assert sees what the SHARC parts execute. They all start from
  `m2_init_<sha>.snap`, built once by `sharc_waverider_voice.py` on the **stock** stream and re-pointed at the
  build's memory (`init_on`: "engine init never touches the spans we add or the two words we patch"). The dead
  ranges are a third kind of difference and that sentence no longer covers them. Nothing in the gate runs sw
  `0x1c1445` (init) on the build, and nothing runs the DSP from its reset vector.
- **Smallest reproduction of the gap.** `grep run_init scripts/ship_gate.py scripts/gate_sharc.py
  scripts/sharc_memmap.py`: nothing; `snapshot_path()` exits if the snapshot is missing rather than build it.
- **Measured.** The run above: 0 hits, the stock instruction count.
- **Fix, 0 DSP bytes.** Either a gate step that is this script (108 s under PyPy, no cache), or the snapshot's
  builder run once per `DEAD_REVERB_FUNCS` value with the result's sha pinned beside `DEAD_REVERB_SHA256`.
- **Still not run by anything:** the DSP from reset to the audio task (the runner enters at init and at the
  block's dispatch), and stock's handlers for ColdFire messages the scenes never send. The static evidence for
  those is the seventeenth report's: one operand reference from outside (the call RIFT replaced) and no data word.
- **Harness limit, said plainly:** the emulator's init is accelerated (the additive loops and sinf run native);
  those loops are in L1 (`0x1c....`), not in the ranges.

## 2. `6d24d67` (F45: WHOLE falls by 1/64; a cut block's cost kept half again), attacked

One vibraphone on track 0, struck at block 2 with ENTRY 60,000, the frame tight from block 10
(`audit_post.py --scene f --every 400 --e0 60000 --rise 10 --entries E --words 1`). GUARD **SAFE**, `0e7c945`.
The held voice costs 61,350 a block; at ENTRY 230,000 it is reached at about 265,400, so 31,700 remain to HARD.

| GUARD | scene | what the voice does | our part ends (P - TAIL 338,667; HARD 297,081) |
|---|---|---|---|
| SAFE | ENTRY 230,000 from block 10 to the end (130 blocks) | left out from block 10; tried at block 52 (WHOLE fallen 61,349 -> 31,679) and cut at 297,941, **heard: one block, peak 0.0115 (the note's was 0.20)**; WHOLE 64,210 after; tried again at block 98, cut at 297,944, **silent** (the voice's `dead` word is still 1) | 268,200 on the blocks it is out; **310,995** on the two tried blocks (-27,672) |
| SAFE | ENTRY 270,000 from block 10 (no room at all) | never tried; WHOLE falls on (10,878 at block 120) | 308,275 |
| SAFE | ENTRY 230,000 on blocks 10 to 60, then 60,000 again | cut at block 52 as above; the frame is free from block 61 (ends at 98,253); **back at block 86**, peaks 0.04, 0.10, 0.15, then the note's level | 310,992 once |

- **It does what it says:** no deadlock; the word falls on blocks the voice is left out, and a wrong low guess
  is cut by FASCIA's own checks at HARD. The return waits for the rest after the cut (34 blocks from the cut), not
  for WHOLE.
- **To hear before the release:** under a load that lasts, the first retry is one 0.67 ms piece of the note at
  -25 dB, 28 ms after it went. Later retries are silent. A render of the first row would say whether it is a
  tick. If it is: skip the try while the voice's `dead` word is clear (it is the first cut that sounds), or end
  the voice at the first failed try (stage 2's victim rule; you have said that is where the other machines go).
- **Each retry costs the frame the room up to HARD** (about 43,000 cycles on that block). Inside P - TAIL by
  27,600 here. With several held voices out at once their retries are not in step, so several blocks in 46 would
  end at HARD; not run.
- **By reading:** `WHOLE_BUMP` stores 1.5 x what ran with no COST_CAP (200,000). A voice cut after running
  180,000 would hold 270,000; it falls 1/64 a block like any other value (64 blocks back to 100,000). No overflow:
  the cycles field is 24 bits.
- **Not run:** LOOSE; 600 blocks (the cycle is periodic after block 52).

## 3. `a40c878` (F46: a kept JUNCTION strike asked half its table), on the tip

`audit_post.py --scene j:KIND --nb 34`, strikes every 8 blocks; GUARD **SAFE**, K 1.3, `0e7c945`.

| GUARD | kind | ENTRY | hits started | our part ends against P - TAIL |
|---|---|---|---|---|
| SAFE | CYMBAL | 106,000 | 4 of 4 | -126,240 |
| SAFE | CYMBAL | 140,000 | **4 of 4** (0 of 4 before) | -91,650 |
| SAFE | CYMBAL | 180,000 | **0 of 4** | -118,803 |
| SAFE | HAT | 150,000 | 4 of 4 | -100,824 |
| SAFE | HAT | 160,000 | **4 of 4** (0 of 4 before) | -90,234 |
| SAFE | HAT | 200,000 | **0 of 4** | -98,803 |

Your `jkept` numbers reproduce. The line has moved from 106,800 to about 163,000 for CYMBAL (half the table,
56,500, more) and from 149,800 to about 185,000 for HAT; by its measured strike a CYMBAL (68,900) fits up to
about 190,000 and a HAT (50,300) to about 209,000. So a band of about 25,000 cycles of ENTRY is left for each
where the hit fits and is refused. K 2 and OFF: started and stopped by me for time (the batch was eight runs);
not measured on the tip.

## 4. F48. Four SILT tracks: the last-walked strike is refused with room for it, and the track never plays again. Function; SAFE (LOOSE not run); OFF plays it. Q-R-20's shape

- **Smallest reproduction** (`audit_post.py --scene s4 --every 30 --nb 100 --entries 120000 --gmode 0 --poke-t 3`;
  new this pass: `sN` is N SILT tracks on the default panel, notes a fourth apart, all struck on the strike
  blocks 2, 32, 62, 92). A held SILT voice costs 31,750 to 32,250 a block, its strike block 33,700.

| GUARD | ENTRY | tracks 0 to 2 | track 3 (walked last) | our part ends | 
|---|---|---|---|---|
| **SAFE** | 120,000 | every note | **sounds on blocks 25 to 32, then never again: 0 of 3 later notes** | 286,700 with four voices; 258,000 with three (-80,000) |
| **OFF** | 120,000 | every note | **every note** (one block out after the strike at 92) | 290,786 (-47,881) |
| SAFE | 128,000 | every note | 2 blocks, then never | 264,300 with three |
| OFF | 128,000 | every note | never (left out on every block; by reading, it is reached past LIMIT) | 267,609 |
| SAFE, a kept SILT strike asked half (tried, +34 bytes) | 120,000 | every note | the note at 32 one block late; **the note at 62 lost**; the note at 92 one block late | 292,611 (-46,056) |

- **Cause, from the rows.** On a strike block the fourth voice is reached at 253,900 to 257,400. Its strike is
  asked LIGHT_FLOOR (30,000) and must end by the strike's line (`budget_strike`: halfway between LIMIT and
  HARD; about 276,200 if LIMIT is the 255,400 that `tail_limit`'s rule gives; I did not read LIMIT): 283,900
  does not. It is kept for up to six blocks and asked the same each block, then dropped (SKIPS 4 -> 8
  -> 11). While it is kept it is left out, three blocks in a row, so STEAL_SHORT stops the slot until its next
  note, which is refused the same way. The voice's real strike block is 33,700 and would end at 287,600 to
  291,100, under HARD (297,081). SILT has its own deadline (`silt/program.py` `deadline()`), so a wrong guess
  is cut, as FASCIA's and JUNCTION's.
- **Why "a different track each time" on a unit:** the walk is newest first by age x 16 + slot; four trigs on one
  step tie on age and the highest slot is last. Trigs a step apart make the oldest note's track last.
  (`--stagger` is in the script for that; not run.) "Transposed up a step": not reproduced, no cause named.
- **The second line, TRIG_ROOM (40,000).** With the half floor, the note at block 62 is still lost: the voice is
  reached at 257,382 and a strike may not begin after HARD - 40,000 = 257,081 (301 cycles late). A SILT strike
  costs 33,700; 40,000 is JUNCTION's size.
- **Fix, in the order I would take it.** (1) F46's fix for SILT: a kept strike asked half (`guard.kept_floor`
  as SILT's `floor_code` in the trial; +34 bytes; one helper could serve FASCIA's and JUNCTION's kept strikes
  too). (2) TRIG_ROOM by machine: the slot's floor, not 40,000 for all (R13 already holds the floor where
  TRIG_ROOM is subtracted: a register for a constant, about +2 instructions). (3) Under stage 2: SILT's strike
  measured, as FASCIA's (F30) and JUNCTION's are; then it is asked 33,700 x K and neither guess is needed.
- **The scene that holds it:** `s4` as a runner step: four SILT tracks, a note each every 30 blocks, ENTRY
  120,000, TAIL 328,000: every track starts every note on SAFE (today: track 3 starts 0 of 3).
- **Harness limits.** ENTRY 120,000 is my choice (the tester's FUNC line is not in the bench). Measured: at
  100,000 SAFE and OFF both play all four; at 120,000 only OFF does; at 128,000 neither. By the arithmetic SAFE's
  refusals begin near 109,000 at this K and TAIL, so the band where the two settings differ is roughly 109,000
  to somewhere between 120,000 and 128,000 here; I did not find its edges. The first note of each slot waits 24 blocks (the lines' clear), so the first cycle is not the
  steady state; the table's later notes are.

## 5. F47. A SILT voice let in on a stale WHOLE is cut by its own deadline on every block: a buzz at the block rate. Sound; SAFE (OFF does not do it; LOOSE not run); measured on the tip, the releases that carry it not checked

- **Smallest reproduction** (`--scene s4 --every 48 --nb 60 --entries 140000 --gmode 0 --poke-t 3`): four SILT
  tracks, the frame too full for the fourth (140,000 + 35,600 + 4 x 31,800 is past HARD).

| GUARD | track 3, blocks 25 to 49 | KILLS | track 3's largest step at a block edge / the note's peak | our part ends |
|---|---|---|---|---|
| **SAFE** | **entered at 273,023 and cut at 298,039 on all 25 blocks**; WHOLE[3] reads 4,690 on every one | +25 | **0.50 to 0.99** (track 2: 0.005 to 0.07) | 300,800 to 302,656 (-36,011) |
| **OFF** | left out on every block (SKIPS +1 a block); silent | 0 | 0 | 275,000 to 279,582 |
| SAFE, `DEAD_RAN` for every stamp (tried, **+10 bytes**) | cut once (block 25), WHOLE 22,052 after, left out from block 26; stopped by STEAL_SHORT | +1 | one block | 275,200 after the first |

- **Cause.** `killed()` in `_around_shared` keeps a cut block's cost as the slot's last WHOLE ("a cut runs to the
  deadline, which says how full the frame was, not what the voice costs", 2G-B1). `DEAD_RAN` (F35/F36) made what
  the voice ran a floor of that for FASCIA only. Here WHOLE is 4,690: the cost of the blocks on which the voice
  waited for its lines to clear. The sounding test asks 1.25 x 4,690 at 273,000 and lets it in; it costs
  31,800; SILT's deadline cuts it at HARD and fades the block's last sample in 8 samples; DEAD_RESUME plays it on
  next block (`DEAD_RUN` is 1 << 30); WHOLE is still 4,690. So the word that must rise never does: F45's mirror.
- **When a unit meets it.** A SILT note that starts sounding without a strike test at its real cost: the first
  note of a slot after it becomes SILT (24 blocks of clear, measured here), and by reading
  (`silt/live.py` `note()`) a note whose MATERIAL differs from the one sounding (the old one fades, the lines
  clear, the note waits). Then it lasts until the next strike on any track, 25 blocks here, a whole long note on
  a pad. JUNCTION: its strike is tested at the table, so I expect it rarely; not run.
- **Fix tried:** the else-arm of the FASCIA test in `killed()`: `R9 = MAX(R9, R8)` for the other stamps
  (`DEAD_RAN_ALL` in the trial diff). +10 bytes of fascia.asm. Your comment there says JUNCTION's and SILT's short
  notes then end after a few blocks left out (`dkept`); that is what the table's third row shows, and it is the
  better of the two sounds. Your `dkept` step should be run with it; I did not.
- **The scene that holds it:** the reproduction as a runner step, asserting KILLS rises by at most 2 over blocks
  25 to 49 on SAFE.
- **Also seen in these rows, SAFE, not chased:** on the first sounding block at ENTRY 128,000 four voices let in
  on WHOLE 4,690 end our part at 300,580, 3,500 past HARD with no kill (SILT checks at samples 8, 16 and 24; the
  last 8 are unchecked). Inside P - TAIL by 38,000.

## 6. Stage 2's two rules, tried in the generator: +52 bytes

The seventeenth report's section 9 said stage 2 is (1) let the new note in on its real cost and (2) end the old
voice it displaced, once. Both are now switches in a scratch tree (`docs/audit/data/report18_trial_switches.diff`;
off in the diff):

- `FKEPT_HALF`: in `fascia_floor`, a strike struck again as kept (KEPT_NOW) is asked half. +34 bytes.
- `STEAL_STRUCK = 2`: in `skipped()`, `steal_at` is 2 while TRIGPREV says a slot was struck within STRIKE_QUIET
  blocks; SHORT_STAMPS keep STEAL_SHORT. +18 bytes (the shared walk's `skipped()` is emitted once).

Two vibraphones on two tracks, the first struck at block 2 at ENTRY 60,000 (risen by block 6), the second at
block 20 (`--scene ff --every 400 --cstrike 20 --e0 60000 --rise 6`). GUARD **SAFE**.

| tree | ENTRY | the first (older) note | the second (new) note | our part ends |
|---|---|---|---|---|
| `0e7c945` | 145,000 | whole, to the end (62 of 64 blocks) | **never starts** | 245,701 (-92,966) |
| both switches | 145,000 | **ends: heard to block 21, silent from 22** | **starts at block 21, whole to the end** | 260,313 (-78,354) |
| all four trial switches | 110,000 (both fit) | whole | whole, on its strike block | 286,290 (-52,377) |

- That is the owner's rule (2026-12-11, option a) on this scene: the new note is one block (0.67 ms) late, the
  oldest leaves through CLICKLESS's fade one block later and stays out until its next note.
- **What it does not settle.** (a) D1: with drums striking all the time TRIGPREV is always set, so a held chord
  that is left out twice is ended (your `jorgan` at K 3 with STEAL_AT 2); the released-first test is one more
  read and is not in the trial. (b) The fade is one block from LASTS; "a short fade" may want more, to be heard
  in a render first. (c) It is FASCIA's strike only; SILT's is F48, JUNCTION's is `KEPT_HALF`; one helper for
  the three would be smaller than three copies. (d) The victim is whichever older voice the last resort reaches
  first on two blocks, which is the oldest that does not fit, not always the oldest of all.
- **Not run with it:** your own steps (`jorgan`, `fsingle`, `fwhole`, `jkept`, `grest`, `qr12`, `dcrush`); K 2;
  LOOSE; OFF (the rule is in `skipped()`, which OFF's path reaches by reading: to check).

**All four trial switches together** (`FKEPT_HALF`, `STEAL_STRUCK` 2, `DEAD_RAN_ALL`, `SKEPT_HALF`): fascia.asm
159,680 -> 159,776 bytes, the image 1,044,562 -> 1,044,658 (**+96; 3,917 free**). GUARD SAFE: the SILT scene at
120,000 is the half-floor row of section 4 unchanged (`STEAL_STRUCK` does not touch SILT: SHORT_STAMPS keep
their own count); the SILT scene at 140,000 is section 5's third row unchanged (1 cut block).

## 7. Q-R-19 (twelve ORGAN tracks), first run: the dropouts and "OFF plays fewer" reproduce; the crackle does not. F50 (function; OFF): OFF leaves voices out at LIMIT that SAFE runs up to HARD

`audit_post.py --scene o12 --every 44 --nb 90 --entries 90000` (new: `oN` is N ORGAN tracks on `jorgan`'s held
pipe organ preset, notes a tone apart, all struck on blocks 2 and 46). The last voice costs 16,900 to 17,300 a block; twelve
cost about 194,000 after our fixed 38,000 (the 60,000 run), so they fit only below ENTRY about 65,000 at this K and
TAIL.

| GUARD | ENTRY | tracks that play their whole note | the others | KILLS | our part ends |
|---|---|---|---|---|---|
| SAFE | 60,000 | 12 of 12 (tracks 10 and 11 one block late; track 9 out for one block) | | 0 | 292,100 (-46,567) |
| **SAFE** | 90,000 | **10 of 12** | tracks 6 and 7: two blocks at each strike, then silent for the note | 0 | 289,100 to 293,901 (-44,766) |
| **OFF** | 90,000 | **8 of 12** | four tracks: two blocks, then silent (4 to 7 on the first note; 5 to 8 on the second) | 0 | 258,000 to 262,300 (**35,000 under HARD**) |

- **The dropouts on SAFE are the frame being full:** two voices do not fit and the same two are left out on every
  block (SKIPS +2 a block); nothing is cut and nothing runs late. Which two: the four tracks refused on the strike
  block start a block later, so they are the newest and are walked first; the last two of those that started on
  time are the ones left out. Stage 2's question (which voice goes) in one picture.
- **F50, OFF plays fewer.** OFF leaves a sounding voice out once the clock is past LIMIT; SAFE under BUDGET runs
  it while now + WHOLE is under HARD. With a long stock tail the two lines are about 40,000 apart: two ORGAN
  voices. This is the tester's "OFF seems to play fewer notes"; REUSE (fewer voices allocated) would hide it. It
  is also the note I left unmeasured at the end of the seventeenth report. Fix, not tried, no byte count: OFF's
  sounding test at HARD with WHOLE for the machines that have no deadline of their own (what SAFE does), keeping
  "nothing expected" for strikes. Scene to hold it: this one, asserting OFF plays at least as many tracks as SAFE.
- **The crackle on SAFE and LOOSE: not in this scene (see section 8 for the next one).** No voice is cut (ORGAN has no deadline), our part ends under
  HARD on every block, and the edge-step measure shows no block-rate pattern on the tracks that play. What I did
  not run and where it could be: ENTRY moving from block to block (a real project's stock load is not constant,
  so the two left-out voices would change from block to block: in and out at the block rate is the crushed sound
  of v0.48's report); LOOSE; twelve notes not struck together. **Harness limit:** my ENTRY is one constant per
  run.

## 8. Q-R-19 again, the load moving from block to block: SAFE and LOOSE alike hold 7 of 12 where 9 fit, and each voice left out comes back for two blocks every 34. A candidate for the crackle; sound; not a finding number until it is heard

`--scene o12 --every 400 --nb 90 --entries 70000 --spike 7,9,...,89:105000`: twelve ORGAN tracks struck at block 2,
ENTRY 70,000 on the even blocks and 105,000 on the odd ones from block 7 (a stock load that alternates by 35,000
cycles). `0e7c945`.

| GUARD | tracks playing throughout | the other five (4 to 8) | SKIPS | our part ends |
|---|---|---|---|---|
| **SAFE** | 7 of 12 | out from block 12 (track 8 from block 4); **back for two blocks at 44-45 and 78-79 (track 8: 36-37, 70-71), peak 0.009 against the note's 0.07 to 0.2**, then out again | +5 a block | 224,300 to 226,000 (even blocks), 259,100 to 260,900 (odd): **36,000 and 71,000 under HARD** |
| **LOOSE** | the same 7 | the same blocks | the same | 289,347 worst, as SAFE's 289,369 |

- **What fits and what plays.** A voice costs about 17,000. On the odd (heavy) blocks seven voices end at
  259,600 and the sounding test (now + 1.25 x WHOLE under HARD) would pass an eighth and, by 1,000 cycles, a
  ninth; on the even blocks all twelve fit. Seven play.
- **Why, from the rows.** The five were left out on two heavy blocks soon after the load began, so the rest rule
  holds them REST_HOLD (32) blocks whatever the room. They come back on a light block (SKIPS +1 on block 43,
  WHOLE measured at 15,623), are left out on the next heavy block, which is a second gap inside REST_ARM, and
  rest again. So under a load that alternates, a rested voice is in 2 blocks of 34: a 1.3 ms piece of its note
  at about -20 dB every 23 ms, five tracks here, four of them on the same blocks.
- **Is that the tester's crackle?** It is periodic, it is on SAFE and LOOSE alike (his words), and OFF has no
  rest rule. I have not heard it: a render of tracks 4 to 8 of this scene would say. I call it a candidate.
- **What would end it:** stage 2's victim rule (a voice left out past REST_HOLD is ended, as you wrote for F45
  on the other machines), or the return gated on room (come back only if now + WHOLE is under HARD on the block
  it would return: one compare where `back()` is taken). Neither tried.
- **Harness limit:** a square wave of ENTRY is my invention; a unit's stock load moves less regularly. Not run:
  smaller swings, a swing every N blocks.

## How it was measured

The auditor's bench rebuilt in this container (16:57 to 17:02 ET; the SHARC side only). `rift` and `rift2`: two
scratch worktrees at `0e7c945`; `rift2` carries the trial switches and was regenerated for each row that names
one; nothing of it is committed but the diff. New: `scripts/audit_dead_reverb_init.py`; `scripts/audit_post.py`
gains scene `sN` (N SILT tracks), `--stagger`, and per-track peaks, trailing zeros and edge steps. Data:
`docs/audit/data/dead_reverb_init_0e7c945.json`, `f45_tight_*`, `f46_*_k1.3_g0_0e7c945.json`, `qr20_s4_*`,
`f47_s4_safe_DEAD_RAN_ALL.json`, `st2_ff_safe_*`, `qr19_o12_*` (`_alt_` for section 8), `report18_trial_switches.diff`. A cell of `s4` (60 blocks):
2 minutes; `o12` (90 blocks): 2 minutes; engine init: 108 s.

## Where the audit stands (18:18 ET)

Fifty findings in eighteen reports. Waiting for a decision: F47, F48, F49, F50, and the trial of stage 2's two
rules. Under the limit.

Direction 3: Q-R-20 has a reproduction and a cause (F48); Q-R-19's dropouts and its OFF half have one (section
7, F50), its crackle has a candidate to be heard (section 8); the JUNCTION item's remaining band is measured
(section 3). Not touched: Q-R-10,
the click when switching (F11), the silent sample after CLEAR + reload, the loud +Drive preview, the
"transposed" half of Q-R-20. The long task: not touched.

Next pass: whatever answers these; section 8's scene with smaller and slower swings, and the gated return tried; `s4` with
`--stagger` (which track is dropped) and at K 2; the stage 2 switches under your own steps (`jorgan`, `grest`,
`qr12`, `dcrush`) and on OFF; F45's retry with two held voices out at once; then direction 3's untouched items.

# Eighteenth report, continued, 2026-12-13 18:16 to 18:25 ET: the firing's message, and `fc1817d` (budget stage 2, first part) read and run once

The message for the 16:56 firing reached this session after the report above was pushed (the build session:
report 17 decided; v0.58's gate run 3 failed only at `memmap`, run 4 running; "attack next: the dead-core drop
and budget stage 2 as I build it"). The report above is the answer on the dead core (section 1, F49). Stage 2's
first part landed at 17:15 ET as `fc1817d` while I was measuring on `0e7c945`; this is what I could check of it.

**A correction to the seventeenth report, section 9.** I wrote that RELEASED "is not in the key". The age key is
not changed, but ORDER sorts a copy with RELEASED_BIAS added (`perc/program.py`, v0.11): every held voice is
walked before any released one. So the voices the last resort reaches last are the released ones first, then
the oldest held. That makes your `STEAL_RELEASED` choice fit the walk better than my `STEAL_STRUCK` trial did.

- **`fc1817d` is my section 6 trial with one difference:** `FKEPT_HALF` as tried; the steal only for a RELEASED
  voice (`STEAL_RELEASED = 2`), a held voice never. Image 1,044,676 by your count.
- **Run once, the old note held** (`--scene ff --every 400 --cstrike 20 --e0 60000 --rise 6 --entries 145000
  --nb 100`; GUARD **SAFE**, K 1.3, TAIL 328,000, `fc1817d`): the new note starts at block 21 and plays to the
  end; the held old note is silent from block 22, is tried at block 54 (heard, one block), and tried again
  silently later (2 cut blocks in 100); our part ends at 302,709 on those blocks (5,600 past HARD, 35,958
  inside P - TAIL). That is F45's retry on a voice that will not fit while the new note lasts: section 2's
  render question applies to it.
- **By reading, to check with `dcrush` before the gate (sound; SAFE):** in `skipped()` the SHORT_STAMPS override
  sets the count to STEAL_SHORT (3) and `lately()` then takes `MIN` with 2. A released SILT or JUNCTION voice
  is therefore stopped after two left-out blocks whenever any slot was struck within STRIKE_QUIET, which with
  drums playing is always. `guard.py` says of STEAL_SHORT: "2 stopped a HAT that could play on with one faded
  block: dcrush K3". A drum hit is released as soon as its trig ends, so this is that case again. Smallest fix:
  apply the released test before the `short` override (so SHORT_STAMPS keep 3), 0 bytes. Not run.
- **Not checked:** `fsteal` itself, the released rows, K 2, LOOSE, OFF.

Fifty findings in eighteen reports; the note above on `STEAL_RELEASED` and SHORT_STAMPS is a question on a new
commit, not yet a finding.

# Nineteenth report, 2026-12-13 19:48 to 21:25 ET: `fc1817d` (budget stage 2, first part) measured: a released voice is stolen only where the pair does not fit, and never at the entries where it does; the question on SHORT_STAMPS answered (one block sooner, nothing heard; 0 bytes to keep v0.58's count); F51 (no gate scene ever releases a drum: `dcrush` sends no note-off); F52 (a sample loaded to a track from +DRIVE is assigned before the DSP has it: the "silent after CLEAR + reload" item, a cause by reading)

The scheduled 19:47 pass, no message. Nothing new on `stab/v0.59` since `fc1817d` (which the last pass read and
ran once); `TAKEN-stability.md` unchanged (report 18 not decided yet); no new reply doc; v0.58 CLEAR published
at 19:11 ET. So this pass is direction 1 on what is built (`fc1817d`), and one item of direction 3.

**Every table: commit `fc1817d` (`stab/v0.59`'s tip), TAIL 328,000 unless said, the GUARD setting named in its
header.** "Control" is the same tree with `STEAL_RELEASED = 0` (FKEPT_HALF still on), regenerated and assembled
in a scratch worktree, never committed.

## Corrections to my own reports

- **Report 18, continued, the SHORT_STAMPS question** ("a released SILT or JUNCTION voice is stopped after two
  left-out blocks ... check with `dcrush`"). Two things were wrong in how I put it. `dcrush` cannot answer it:
  its frames never send a note-off, so no drum in it is ever RELEASED (F51 below). And measured with note-offs
  (section 2) the difference is one block in the rest word and nothing in what is heard. It stays a 0-byte tidy,
  not a regression.
- **A harness trap I walked into this pass and withdraw before it becomes a finding.** With the drums' note-off
  4 blocks after the strike, section 2's scene at ENTRY 120,000 showed cymbal, snare and tom hits of 2 to 4
  blocks (a click). It is the note-off landing inside the kept window (a kept strike has no note-off yet, so it
  is "held" and walks ahead of its released siblings, which then collect three left-out blocks). With the
  note-off 16 blocks after the strike, every hit that starts is whole and the overflow drops cleanly, tip and
  control alike. No sequencer LEN is under 6 blocks (4 ms), so I do not count it. It is not the hats' glitch.

## In short

1. **`fc1817d` does what it says, and no more.** Two vibraphones, the old one released: at ENTRY 60,000 to
   130,000 (where both fit under HARD) nothing is stolen and both ring to the end; at 145,000 and 180,000 the
   old one is stolen on the second block after the new strike and the new note plays whole. SAFE and LOOSE
   alike. The objects reproduce; `dcrush` passes on the tip (957 s).
2. **Against the control the steal is the cleaner sound**: without it the released voice rests, comes back for
   one block at block 54 on a WHOLE that fell while it was out, is cut by its deadline (5,303 past HARD)
   and goes again. With it: one fade, then silence, no block past HARD.
3. **OFF is not covered by stage 2** (by design: no guard). There the old voice is never left out, so never
   stolen; it runs last and is cut by its deadline on 38 of 38 blocks, silent, costing the frame to HARD + 6,654
   every block while the new note lasts.
4. **F51 (test gap).** No gate scene releases a JUNCTION or SILT voice, so `STEAL_RELEASED` on the two
   SHORT_STAMPS machines, and `KEPT_OFF`'s deferred note-off beside kept strikes, are not under test.
5. **F52 (function; ColdFire, by reading, not run).** LOAD TO TRK from +DRIVE sets the track's SAMP when the
   copy into the pool image is done, before the DSP has the frames, the entry and the count. A note struck in
   between latches an empty slot and, on SMEAR, stays silent until the next trig after delivery (about 0.2 s
   for a 1 s sample, about 5 s for a 30 s one, then the wait for the trig). Fits "after CLEAR and a reload the
   sample did not trigger for a while". 0 DSP bytes to fix.

## 1. `fc1817d`: the released voice (`audit_post.py --scene ff --every 400 --cstrike 20 --off0 4 --e0 60000 --rise 6`; K 1.3)

Track 0: a vibraphone struck at block 2, note-off at block 4 (new option `--off0`), ENTRY 60,000 rising to the
row's value from block 6. Track 1: a vibraphone struck at block 20. 80 blocks (60 for LOOSE, OFF, K 2). A voice
measures 61,370 a block here, the work before the first voice 36,100, HARD 297,000, P - TAIL 338,667.

| GUARD | ENTRY | tree | old note (track 0) | new note | worst end | past HARD |
|---|---|---|---|---|---|---|
| **SAFE** | 60,000 / 90,000 / 110,000 | tip | rings on, 78 of 80 | block 20, whole | 236,293 / 266,293 / 286,293 | no |
| **SAFE** | 130,000 | tip | rings on, 78 of 80 | block 20, whole | 292,932 | no (4,068 under) |
| **SAFE** | 145,000 | tip | out from block 22, **stolen** (rest word set after block 22), silent to the end | block 21, whole | 260,328 | no |
| **SAFE** | 180,000 | tip | the same | block 21, whole | 295,328 | no (1,672 under) |
| **SAFE** | 60,000 to 130,000 | control | as the tip, to the cycle | as the tip | as the tip | no |
| **SAFE** | 145,000 | control | out from 22; **back for one block at 54, cut by its deadline** (WHOLE had fallen 61,354 to 36,499 while it was out; the block bumps it to 85,705); out again | block 21, whole | **302,303** | **5,303** (36,364 inside P - TAIL) |
| **SAFE** | 180,000 | control | out from 22, not back in 80 blocks | block 21, whole | 295,311 | no |
| **LOOSE** | 145,000 | tip | stolen as on SAFE | block 21, whole | 260,329 | no |
| **OFF** | 145,000 | tip | never left out; **cut by its deadline on 38 of 38 blocks**, nothing heard after block 21 | block 20, whole | **303,655** every block | **6,654** (35,012 inside P - TAIL) |
| **SAFE**, K 2 | 60,000 / 100,000 | tip | out from block 21, stolen | block 20, whole | 237,482 / 277,344 | no |

- **The steal fires only where it must.** Two voices end at ENTRY + 162,900; that passes HARD from ENTRY
  134,100. At 130,000 nothing is stolen; at 145,000 the pair would end 9,600 past HARD and the released one
  goes. I looked for the steal firing on the strike's own burst (the strike block costs 76,800 against 61,400)
  at entries where the pair fits afterwards: it does not, in 60,000 to 130,000.
- **What it saves.** After the steal the frame ends about 61,400 earlier than the pair would have (245,200
  against about 306,600 at ENTRY 145,000), on every block, and the control's retry (one block in 34 past
  HARD, a cut block heard) is gone. A stolen slot is still tested each block: its WHOLE goes on falling by 1/64
  (56,712, 55,826, ...), a few instructions a block, no harm seen.
- **The held half is still F45's retry** (report 18, continued: heard for one block at 54, 5,600 past HARD).
  That is the control's row above, and it is what D1 decides: with the owner's "never a held note" the held
  voice keeps knocking about once every 32 blocks for as long as the new note lasts. If the answer to D1 is "never",
  the smallest honest rule is that a held voice's WHOLE does not fall below what the voice last measured (the
  61,354 here), so it returns when the room is real and not on a guess: one word a slot in data memory, about
  6 instructions where `WHOLE_FALLS` eases. Not tried.
- **OFF (testers use it as the workaround).** No rule of stage 2 runs there, so "a note that does not fit
  steals the oldest" is SAFE's and LOOSE's behaviour only. On OFF the old voice costs its whole time to the
  deadline on every block and gives no sound. Smallest fix in the spirit of stage 2: on OFF a voice its
  deadline cut `STEAL_RELEASED` blocks in a row, released, is stolen (the test is the one already in
  `skipped()`; it needs a call from the dead path, an estimated 10 to 14 bytes). Scene: this row.

## 2. The SHORT_STAMPS question, measured (new scene `--scene d7`: `dcrush`'s seven JUNCTION tracks with note-offs)

HAT, CYMBAL (RING 120) and CYMBAL (DEC 127) struck at blocks 2 and 50 and released `--offafter` blocks later;
KICK, SNARE, CLAP and TOM struck at block 26. Three trees: the tip; the control; and "reordered" (the released
test placed before the SHORT_STAMPS override, so those two machines keep STEAL_SHORT 3; the diff is
`docs/audit/data/report19_released_before_short.diff`, fascia.asm 159,774 bytes either way: **0 bytes**).

| GUARD, K, TAIL, ENTRY, note-off | tip | control | reordered |
|---|---|---|---|
| **SAFE**, K 3, TAIL 0, ENTRY 0, +4 (`dcrush`'s own setting) | the three ring voices' rest words set after block 27 (2 left out) | after block 28 (3 left out) | after block 28 |
| the same, what is heard | every track's row identical in the three trees | | |
| **SAFE**, K 1.3, 328,000, 60,000, +4 | HAT whole; both cymbals end at block 27 to 28 | identical | identical |
| **SAFE**, K 1.3, 328,000, 120,000, +16 | KICK, SNARE, HAT, CYMBAL, TOM whole; CLAP and the second CYMBAL never start (dropped cleanly) | identical | not run |

- So on the drums `STEAL_RELEASED` moves the stop one block earlier and changes nothing heard in these three
  scenes. If you want the count of v0.48's `dcrush` tuning kept exactly, the reorder is free.
- **F46's other half (a ringing cymbal ended by three busy frames) does not show as a fault here.** At ENTRY
  60,000, K 1.3 both cymbals are ended by the next bar's four strikes, but the frame after those strikes has
  34,000 free and the cymbals cost 47,000 and 56,000 a block: they do not fit, and released and oldest is the
  right victim under your rule. Same in all three trees.

### F51. No gate scene releases a JUNCTION or SILT voice. Test gap

- `dd_frame` (and `sl_frame`) take no `offs`; `dcrush`, `jkept`, `jorgan` strike and never release. On a unit
  every trig has a note-off.
- Not under test because of it: `STEAL_RELEASED` on SHORT_STAMPS (section 2 is the only run of it), the walk's
  released-last order for drums, and `KEPT_OFF` beside kept strikes (the trap in my corrections above is that
  path).
- Fix: `offs=` on `dd_frame` as `fsc_frame` has it (two lines; `audit_post.py`'s `d7` does it by patching the
  source at run time), and one `dcrush` case with the note-off 16 blocks after the strike, asserting what the
  K 1.3 row above shows: every hit that starts is heard to its end or its fade; DROP counts the rest. 0 DSP
  bytes. About 2 minutes of gate time.

## 3. F52. LOAD TO TRK from +DRIVE assigns the sample before the DSP holds it. Function; ColdFire; by reading on `fc1817d` (the same lines are in v0.54); not run: this container has no ColdFire bench this pass

The item: "a sample silent after track CLEAR + reload" (the owner, v0.54: SMEAR, DYN voices; "after CLEAR and a
reload, the sample did not trigger for a while").

- **TRK + CLEAR itself is innocent**: `fsc_cleared` (`csrc/sampler/rec.c`) rewrites SMEAR's own knob defaults
  and sends nothing over the link; SAMP and the pool are not touched by RIFT. (What stock's clear leaves in
  SAMP I did not find.)
- **The reload is where a wait can come from.** `rec.c`, LOAD TO TRK from +DRIVE: if the sample is already in
  a pool slot (`smp_lib_slot_of(slot) >= 0`), SAMP is set at once. Otherwise `smp_lib_load` queues a copy and
  `trk_pend_k` remembers the track. `lrpt_poll` then sets SAMP as soon as
  `smp_lib_slot_of(trk_pend_k) >= 0 && !smp_lib_pending()`.
- `lp_poll` (`csrc/sampler/link.c`) ends the copy with `one_due = lp_slot; smp_lp_done++; lp_k = -1;`. From
  that moment `smp_lib_pending()` is 0 and the slot is found, so SAMP is set on the next poll. **Only then**
  does the loader take `one_due` (`smp_lstate = L_READ`) and send the frames over the TDM link (124 words a
  period: `docs/sampler.md`'s 0.7 MB/s), each 64 KB chunk verified, then the entry, then the count.
- On the DSP a note latches its slot on the trigger block only (`sampler/program.py`, `smear_latch`: `on` is 1
  only if the entry's frames > 0 and SAMP is under the count). A note struck before the entry and the count
  land latches nothing. SMEAR's note runs until another replaces it, so the track is silent until the next
  trig after delivery.
- **How long:** int16 mono at 48 kHz is 96 KB a second of sample: about 0.2 s for 1 s, 0.9 s for 5 s, 5 s for
  30 s, by the documented rate (my arithmetic, not measured), plus the time to the next trig, plus anything
  queued ahead (`lp_q`, a preview, a power-on load share the one loader).
- **What I cannot say:** which path the owner's reload took. A sample already in the project's pool with its
  LIBID is assigned at once and this does not apply. A slot without a LIBID ("an older pool's, a recording")
  matches nothing and is copied again on every load: that case always waits.
- **Fix (ColdFire, 0 DSP bytes):** in `lrpt_poll`, set SAMP only once the loader has delivered that slot:
  `one_due < 0 && smp_lstate == L_IDLE` after `smp_lp_done` rose (`one_due` is static in `link.c`; an accessor
  beside `smp_lib_pending`). The screen can show the name at once; only the frame's SAMP waits.
- **Scene:** `emu_waverider_menu.py`'s `live` scenario waits for `smp_lp_done` and the loader before it
  triggers. One case that triggers on the period SAMP changes and asserts the note sounds (or that SAMP has
  not changed yet) would hold it. The DSP half exists: `step_smear`'s "an empty slot" is silent.
- Severity: function, not a unit risk. A reading, with the lines checked twice; a reproduction needs the
  ColdFire bench (next pass, if you want it before you decide).

## How it was measured

The container was fresh: the SHARC bench rebuilt (19:50 to 19:59 ET; stock files from the project, sha256
against the bench's manifest; PyPy 3.11.15, digikit `21b38b9` and its SHARC worktree `6f812e9`, selache
`2b26d3b`). Three scratch worktrees at `fc1817d`: `rift` (the tip, untouched; every object reproduces),
`rift2` (`STEAL_RELEASED = 0`: fascia.asm 159,714 bytes, so the rule is 60 of the commit's 214), `rift3` (the
reorder). Nothing of them committed but the diff; nothing built. `scripts/audit_post.py` gains `--off0`,
`--off1` (a FASCIA track's note-off), scene `d7` with `--ring` and `--offafter`, and the walk's rest words for
tracks 0 to 7 on every row. Data: `docs/audit/data/dcrush_fc1817d.log`, `ffrel_*_fc1817d.json`,
`d7_*_fc1817d.json`, `report19_released_before_short.diff`. A cell of `ff` (80 blocks): 2 minutes; `d7` (74
blocks): 1.7 minutes; `dcrush`: 16 minutes. F52's first reading was done by a helper agent over `csrc/sampler`;
I then read the lines it rests on myself (`rec.c` `lrpt_poll` and the LOAD TO TRK branch, `link.c` `lp_poll`'s
end, `one_due`, `smp_lib_pending`, `program.py`'s latch).

## Where the audit stands (21:25 ET)

Fifty-two findings in nineteen reports. Waiting for a decision: F47, F48, F49, F50, F51, F52, and the stage 2
trial of report 18. Under the limit.

Direction 1: the first part is measured on SAFE, LOOSE, OFF and at K 2; what is open is D1 (the held note) and
OFF. Direction 2: nothing new; the stolen slot's WHOLE and the control's retry are in section 1. Direction 3:
the cleared-track item has a cause by reading (F52); the hats' glitch is not explained beyond F46. Not touched:
Q-R-10, the click when switching (F11), the +Drive preview's level, Q-R-19's crackle (section 8 of report 18),
the "transposed" half of Q-R-20. The long task: not touched.

Next pass: whatever answers these; F52 run in the ColdFire emulator (the bench's ColdFire side, 15 minutes,
then `live` with a trigger on the period SAMP changes); the stage 2 switches under `jorgan`, `grest`, `qr12`
(not run this pass; `dcrush` was); Q-R-19's alternating load with smaller swings and the gated return; then
Q-R-10 and the +Drive preview's level by the same kind of reading as F52.

# Twentieth report, 2026-12-13 22:33 ET to 2026-12-14 00:20 ET: `rc/v0.59` (`0d15105`) checked: F47, the silent retry and F52's port hold; Q-R-20 is half fixed and its own gate step passes on a count that is wrong (F53, F54); the return margin turns a one-block dip into 32 to 56 silent blocks (F55); Q-R-10 has a cause by reading: stock's INT TO MAIN rule (F56)

A firing at 22:33 ET with no message, a minute after `0d15105` ("VERSION 0.59") and `b39f75a` ("TAKEN-stability:
report 19 decided"); `rc/v0.59` is the same commit. The LOG's last row was "stopped, 21:25": no overlap. New since
then: `0fe6f35` (report 18 taken), `1b7831a` (F52), `b39f75a`, `0d15105`; `TAKEN-stability.md` (reports 18 and 19
decided: nothing of mine is waiting); no new reply doc.

**Every table: commit `0d15105` (`stab/v0.59` = `rc/v0.59`), K 1.3, TAIL 328,000, the GUARD setting named in its
header.** "fc1817d" is v0.59's first commit (the control for the margin); "trial" is `0d15105` with a switch of
mine in a scratch worktree, regenerated and assembled, never committed (`docs/audit/data/report20_trial_switches.diff`).

## Corrections to my own reports

- **Report 18, section 8: "OFF has no rest rule".** Wrong, and I had not run it. Measured this pass (section 5):
  with GUARD OFF the same scene leaves 7 of 12 ORGAN voices out and brings each back for two blocks every 34,
  the same cadence as SAFE (5 voices). So the crackle's candidate is in all three settings.
- **Report 19, F52's fix as I wrote it** ("`one_due < 0 && smp_lstate == L_IDLE`") would never have assigned the
  sample after a clean load (the loader ends in `L_DONE`). Your port tests `!= L_IDLE && != L_DONE`, which is
  right.

## In short

1. **What holds on `0d15105`.** The objects regenerate unchanged; the image is 1,044,942 (3,633 free). F47: the
   SILT voice is cut once, not on every block. The held note's retry is silent and far rarer (one try in 275
   blocks; it was one in 46, the first heard). When the load lifts, the held note is back on the very next block
   (it was 25 blocks later). A WHOLE forced to 250,000 recovers in 158 blocks (105 ms). F52's port leaves no gap
   that I can find by reading.
2. **F53 (function; SAFE; OFF plays it). Q-R-20 is half fixed.** Four SILT tracks, ENTRY 120,000: track 3 now
   starts its note at block 32 (one block late) and then loses the notes at 62 and 92: silent from block 63 to
   the end. Cause, measured: a stolen SILT slot's cost word is eased twice and then never again, and a kept
   strike is asked `max(that x 1.25, half the floor)` = 22,687, not the 15,000 `SKEPT_HALF` means. A poke of
   that word to 0 starts the note at 92; a 30-byte trial starts every note, one block late.
3. **F54 (test gap). `silt4` passes with track 3 silent for 37 blocks.** It counts a note as started if the track
   is heard on the strike block or the two after; block 62 is heard because the OLD note is still sounding. Its
   own printed row shows the silence. `drel`'s "every hit that starts is heard whole" passes if no hit starts.
4. **F55 (sound; SAFE and LOOSE). `RETURN_MARGIN` makes a one-block dip a 32 to 56 block hole.** A held
   vibraphone, the stock load stepping up at block 10 to a level the voice still fits under (it ends 9,400
   under HARD): on `fc1817d` it is left out for that one block and plays on; on `0d15105` it is silent for 56
   blocks (37 ms) at ENTRY 188,000 and 32 blocks at 170,000, with room for it the whole time.
5. **F56 (function; stock's own rule; by reading stock's ColdFire). Q-R-10 has a cause.** Stock sets a word in
   every DSP frame (+0xa7e) when AUDIO ROUTING > INT TO MAIN is OFF, or when it is AUTO and a run-time byte is
   set. That is Elektron's "internal audio leaves the main outs while a USB host takes the audio". RIFT's
   recorder taps the main mix. What the DSP does with the word I could not show in the runner (harness limit,
   section 4). One setting on a unit confirms or kills it: INT TO MAIN = ON, cable in, record MAIN.
6. **Q-R-19's candidate is unchanged** on the tip (the margin does not reach it: the return's block is a light
   one) and is on OFF too.
7. **The +DRIVE preview's level, by reading: no new cause.** The numbers are in section 6; one question on a
   unit splits what is left.

## 1. What I checked of `0fe6f35` and `1b7831a`

| item | GUARD | scene (`scripts/audit_post.py`) | on `0d15105` | before |
|---|---|---|---|---|
| F47 `DEAD_RAN_ALL` | SAFE | `--scene s4 --every 48 --nb 60 --entries 140000 --poke-t 3` | track 3 let in at block 25, cut once at 298,095; its WHOLE 22,062 after; left out from 26, stopped at 28; our part ends 275,200 after (301,436 on the cut block, P - TAIL - 37,231) | cut on all of blocks 25 to 49 (`0e7c945`) |
| F45 `PROBE_SILENT`, `WHOLE_FALL_SHIFT` 8 | SAFE | `--scene f --every 400 --e0 60000 --rise 10 --entries 230000 --words 1 --nb 300` | out from block 10; **first try at block 285** (WHOLE 61,360 -> 21,001), cut at 297,980, **output peak 0.0**; WHOLE 64,249 after; our part 311,183 on that block (P - TAIL - 27,484), 268,300 otherwise | first try at block 52, heard (peak 0.0115), then every 46 blocks |
| the same, the load lifted at block 61 | SAFE | `--scene f --every 400 --entries 60000 --spike 10..60:230000 --words 1 --nb 110` | **back on block 61** (WHOLE had fallen to 50,280; it ran 61,464) | back at block 86 |
| the same | OFF | as the first row, `--gmode 2 --nb 130` | out from block 10, never tried, nothing cut; WHOLE falls (50,477 at block 60) | the same |
| a peak word must fall (direction 2) | SAFE | `--scene f --every 400 --entries 60000 --words 1 --nb 300 --poke WHOLE:13:250000` | out 158 blocks (105 ms), **back at block 171** when WHOLE read 134,759 (x 1.5 = the room, 201,400); no deadlock | about 14 blocks at 1/64 with no margin (my arithmetic; `fwhole`'s bound was 64 and is now 560) |

- **F52 (`1b7831a`), by reading `link.c` on the tip.** After `one_due` is taken the loader goes `L_READ` (frames) ->
  the entry -> the count without passing through `L_IDLE` or `L_DONE`: the entry's verify sets `smp_head_due` and
  the same statement asks `next_range()`, which queues `K_HEAD` (`l_slot` is `POOL_SLOTS + 1`). So
  `smp_lib_delivering()` stays true until the count has gone. No gap left. It cannot hang: every exit of the
  loader is `L_IDLE` or `L_DONE`. One case where SAMP is still set with the DSP empty: the link gives up after
  six tries (`smp_lstate = L_IDLE`, a retry owed in ten seconds). That is a dead link, not this bug. Not run in
  the ColdFire emulator by me either: I spent the time on sections 2 to 4.
- **`deadinit`, `drel`, the `STEAL_RELEASED` reorder:** read. `deadinit` is my script's method inside the runner.
  The reorder is the diff I sent. `drel`: see F54.

## 2. F53. A stolen SILT slot's cost word stops falling, and a kept strike is asked 0.70 x the last note's cost, not half the floor. Q-R-20's remaining half. Function; SAFE (LOOSE not run); OFF plays every note

**Smallest reproduction** (report 18's, unchanged): `--scene s4 --every 30 --nb 100 --entries 120000 --gmode 0
--poke-t 3`: four SILT tracks, the default panel, struck together at blocks 2, 32, 62, 92.

| GUARD, tree | track 3 heard on blocks | later notes started (32, 62, 92) | our part ends, worst |
|---|---|---|---|
| **SAFE, `0d15105`** | 25 to 32, 34 to 62, **then never** | **1 of 3** (the note at 32, at block 34) | 292,653 (P - TAIL - 46,014) |
| OFF, `0d15105` | 26 to 92, 94 to 99 | 3 of 3 | 290,856 |
| SAFE, `0d15105`, `--poke COST:91:0 --poke-stamp 3` (track 3's cost word cleared before block 91) | as the first row, **and 93 to 99** | 2 of 3 | 292,653 |
| **SAFE, trial `KEPT_CLEARS` (+30 bytes), 130 blocks** | **every block from 25** | **4 of 4** (each one block late) | 292,653 |
| SAFE, trial, ENTRY 128,000 (the fourth does not fit) | 25, 26, 34, 35, then never | 1 of 3, for two blocks | 300,653 (P - TAIL - 38,014) |
| SAFE, trial, ENTRY 140,000 (F47's scene) | 50, 51 | as the tip | 301,436, one cut block, as the tip |

**Cause, from the rows of the first line.**

- Block 62 (the strike): the fourth voice is reached at 257,402. Its slot is sounding, so the strike is asked
  the last cost x 1.25 (40,331): refused, kept. Your note in `TAKEN-stability.md` says this much.
- Blocks 63 and 64: left out, so `skipped()` eases the cost word by a quarter each time: 32,265 -> 24,199 ->
  18,150. `EASE_AT` is 2, so that is the last easing. At block 64 the slot has been left out three blocks and
  `STEAL_SHORT` stops it. **From here the word reads 18,150 on every block to the end of the run** (35 rows).
- The kept strike is asked `max(cost x 1.25, R13)` with R13 the halved floor: `max(22,687, 15,000)`. Block 63:
  255,319 + 30,249 (the word was still 24,199). Block 64: 254,037 + 22,687 = 276,724. The strike's line
  (halfway between LIMIT and HARD) lies between 274,937 (what passed at block 34) and 276,724: refused by a few
  hundred cycles, then the kept note is dropped.
- Block 92 (the next strike): asked the full floor: 257,555 + 30,000: refused. Block 93, kept: 255,482 +
  22,687 = 278,169: refused. Block 94: 254,153 + 22,687 = 276,840: refused. The frozen 18,150 is what refuses
  it; the voice itself costs 33,700 on its strike block and would end at 291,300, 5,800 under HARD.
- **So `SKEPT_HALF`'s 15,000 is asked only of a slot whose cost word is under 12,000**: in practice a slot's
  first note after it became SILT. Every later kept strike is asked 0.70 x the previous note's cost. The note at
  32 started because its sum (252,602 + 22,335) fell 1,263 under the line, not because of the half.
- This is direction 2's shape: a cost word that falls for two blocks and then only when the voice runs, on a
  slot that is no longer walked.

**The fix I tried (`KEPT_CLEARS` in the diff): `guard.kept_floor` clears the slot's cost cycles (the stamp kept)
when the strike is a kept one.** Six instructions inside the kept branch: `fascia.asm` 160,060 -> 160,090,
**+30 bytes**; the image 1,044,972. Then a kept strike asks the half floor, as `SKEPT_HALF` says. Measured:
every note of track 3 starts, one block (0.67 ms) late; nothing cut; the worst end is unchanged. Where the
fourth does not fit (128,000) the under-asked strike plays two blocks and is stopped, twice, then stays out:
two short pieces of a note where the tip has one. Your `silt4` on the trial tree: 3 of 3 on every track, (b)
unchanged. `dkept`, `dcrush`, `sstress` not run on it.

**What I would rather you did under stage 2 (design input, not tried).** All three guesses here (the floor
30,000, the kept half 15,000, the last cost x 1.25) exist because a strike is tested against the halfway line.
The line was put there because the floors under-guessed (`fsingle` at K 3). A SILT strike costs 33,700 and is
steady: keep it in `STRIKE[t]` as FASCIA's and JUNCTION's are (`gafters`' `keep()` is there; SILT's stamp joins
the two that set R9, about 3 instructions; a tag for SILT; `fascia_floor`'s read as one shared leaf), and test
a MEASURED strike against HARD, a guessed one against the halfway line. In this scene the measured strike ends
at 291,100 on its own block: no kept block, no late note, and `SKEPT_HALF`, `SILT_TRIG_ROOM` and `KEPT_CLEARS`
could all go. At 128,000 it is refused on the first block (299,100), which is where the owner's rule (steal the
oldest) takes over.

**The scene that holds it:** `silt4` (a) with F54's count: track 3 starts 3 of 3.

## 3. F54. Two of v0.59's new gate steps pass on less than they say. Test gap

- **`silt4` (a).** `started[t]` counts a strike `s` when `any(hs[t][s:s + 3])`. A struck slot's old note is
  still heard on block `s` itself (the strike was refused; the voice ran or faded). On `0d15105` the step
  prints `t3 .........................hhhhhhhh.hhhhhhhhhhhhhhhhhhhhhhhhhhhhh.....` and reports "track 3 at least
  2 ({0: 3, 1: 3, 2: 3, 3: 2})": the 2 are the note at 32 and the old note's last block at 62. By the row,
  track 3 starts 1 of 3 and is silent for the last 37 blocks (`docs/audit/data/silt4_step_0d15105.log`).
  **Ask:** count a start only if the track is heard on a block of `s + 1 .. s + 3` AND is still heard at
  `s + 8` (or: heard on at least 20 of the 30 blocks after each strike). Then today's tree reads 1 of 3 and the
  open half is visible in the gate.
- **`drel`.** For each hit, `first = seg.find("h")`; if no block is heard the hit is skipped (`continue`), so a
  track on which nothing ever starts passes "every hit that starts is heard whole". **Ask:** also assert how
  many hits start (today's numbers as the floor), so a change that drops a drum for good fails the step.

## 4. F56. Q-R-10 (MAIN records nothing with a USB host attached): stock sets a frame word from INT TO MAIN and a run-time byte. Function; stock's rule, not a RIFT fault in the tap; read in stock OS 1.11's ColdFire code, the DSP half not shown

**What I read (stock section 3, base 0x40000400; `m68k-linux-gnu-objdump`; nothing of it is in git).**

- The DSP frame is built at 0x80005E60. Stock's frame filler writes three words near its end from settings
  bytes: +0xa7a from byte 0x8000536A (`docs/link-research.md` has this one: the A or B source of the USB
  channel table), +0xa7c from 0x80005369, **+0xa7e at 0x40027682 to 0x4002769C**:

      d0 = byte 0x80005361
      if d0 == 0:                          word +0xa7e = 1
      else if d0 == 1 and byte 0x80005360: word +0xa7e = 1

- 0x80005361 is written in one place (0x40025A84), from a settings structure's field at +248, clamped to 0..2.
  The same routine writes 0x8000536A from +244 (clamped to 0..1), 0x80005369 from +260 (0..3), the routing bytes
  0x80005362.. from +252 and +256. Stock's strings for the AUDIO ROUTING menu, in order: `USB IN`, `USB OUT`,
  `INT TO MAIN`, `USB TO MAIN [dB]`, `PRE/POST FADER`, with `AUTO` among the values. A three-way setting beside
  a two-way PRE/POST: **0x80005361 is INT TO MAIN (0 OFF, 1 AUTO, 2 ON)** (my inference from the ranges and the
  rule; I did not walk the menu's table).
- 0x80005360 is a run-time byte: one setter (0x40027D26) and one getter, reached only through a wrapper
  (0x4002BE86, "set if changed") that is registered as a callback at 0x4002D100. What fires the callback I did
  not find. By the rule it is "a USB host is taking the audio".
- So the frame says "internal audio not to main" when INT TO MAIN is OFF, or AUTO with that byte set. AUTO is
  the default on Elektron's boxes as far as I know (not read here).

**Why it fits the report.** RIFT's recorder with SRC MAIN reads `MAIN_TAP`, a copy of `MIX_BUF` (the DAC's
mix) made in `wr_pvmix`. Tracks are read from `TRK_BUF` (Overbridge's per-track source) and IN from the input
buffer, so both record whatever the main mix does. "NO WAVEFORM" is drawn when every overview column of the
take is zero: the take exists and is silence. With the cable out the run-time byte is clear and MAIN records.

**Also ruled out, statically:** a second caller of the mix routine. `scripts/sharc_callgraph.py` on the stock
image finds one call of sw 0x1c9d3f, the one at sw 0x1c9fd2 that `wr_pvmix` replaces, and between the engine's
call (sw 0x1c9fbc) and it there is no branch (digikit's `tools/sharc_disasm.py` over sw 0x1c9d6b to 0x1c9fed).
So in the engine's arm the hook always runs.

**What I could not show: what the DSP does with +0xa7e** (`scripts/audit_int_to_main.py`, new, read-only;
`docs/audit/data/qr10_frame_word_a7e_*`). Four stock tracks sounding, six blocks of sw 0x1c2712 run twice from
one state, the word 0 and 1; every instruction address of sw 0x1c2712, 0x1c244d, 0x1c1f1e and 0x1c1738 hooked;
all emulator memory compared afterwards; then with a known mix poked at sw 0x1c3064 and the driver's mix call
run (`--pokemix 1`).

| frame word set to 1 | instructions that ran differently | memory words that differ after the last block | MAIN_TAP, DAC page |
|---|---|---|---|
| +0xa7a (PRE/POST: the control) | none (it is used by conditional moves) | 252 to 254 (the TDM page, the flag's copies) | the same |
| **+0xa7e** | none | **1: the frame copy's own word** | **the same** |

- So from sw 0x1c3064 on (the USB writer 0x1c244d, `wr_pvmix`, 0x1c9d3f) the word changes nothing. If the DSP
  acts on it, it does so where the main mix is made, before sw 0x1c3064.
- **Harness limit, plainly:** in the runner `MIX_BUF` is all zeros at sw 0x1c3064 even with four tracks
  sounding (peak 0.015 in their buffers) and the word 0. The runner does not model stock's master path
  (`docs/waverider-dsp-silence.md`). A gain of 0 on a mix that is already 0 cannot be seen. This experiment
  cannot confirm or refute the DSP half; only the first row shows the method sees a used word.

**What settles it, on a unit (one minute; in the owner's list as item 15):** SETTINGS > AUDIO ROUTING > INT TO
MAIN to ON, the USB cable in, record MAIN. If it records: this is the cause, and with AUTO the main outs are
silent in that state too (stock's behaviour, RIFT or not).

**If it is confirmed, the smallest change (ColdFire, 0 DSP bytes):** the recorder already means to say when
MAIN is unavailable (`feedback/TAKEN-2026-12-06.md` in the bench). The condition is two byte reads:
`*(u8 *)0x80005361 == 0 || (*(u8 *)0x80005361 == 1 && *(u8 *)0x80005360)`. Show "INT TO MAIN OFF" on the
recorder page for SRC MAIN, and one line in the manual. Recording the mix while stock keeps it from the outs
would mean a tap before stock's mute, which is a feature; the freeze is on.

Severity: function. Not a unit risk. A reading of stock's code, with the DSP half open.

## 5. F55. `RETURN_MARGIN`: a held FASCIA voice left out for one block needs 1.5 x its WHOLE to come back, and waits for WHOLE to fall by 1/256 a block until it has it. Sound; SAFE and LOOSE; `0d15105` against `fc1817d`

**Smallest reproduction:** `--scene f --every 400 --e0 60000 --rise 10 --entries 188000 --spike 13:250000
--words 1 --nb 160`: one vibraphone struck at block 2, ENTRY 60,000; from block 10 the stock load is 188,000
(one busy frame of 250,000 at block 13). The voice costs 61,360 and is reached at 223,650: it fits, ending at
287,600, 9,400 under HARD (297,081). The room is 1.20 x its cost.

| GUARD, tree | the voice | silent blocks | our part ends, worst |
|---|---|---|---|
| SAFE, `fc1817d` | left out at block 10 (the step up), back at 11; left out at 13 (the busy frame), rests, back at 46 | 0 after the step; 32 after the busy frame | 288,199 |
| **SAFE, `0d15105`** | left out at block 10, **back at 67** (WHOLE 61,360 -> 49,116: x 1.5 = the room) | **56 (37 ms)** | 288,253 (P - TAIL - 50,414) |
| LOOSE, `0d15105` | the same | 56 | 288,255 |
| OFF, `0d15105` | as `fc1817d`'s row: left out at 10, back at 11; left out at 13, back at 46 | 0 after the step; 32 after the busy frame | 288,210 |
| SAFE, `0d15105`, ENTRY 170,000 (room 1.49 x) | left out at 10, back at 43 | **32** | 288,253 |
| SAFE, trial `RETURN_MIN` 2 (+8 bytes) | left out at 10, back at 11; left out at 13, back at 70 | 0 after the step; **56** after the busy frame (32 on `fc1817d`) | 288,210 |

- **Cause.** `budget_sounding` adds `WHOLE >> RETURN_MARGIN` for a voice whose strikes word is not 0 (left out
  last block). With room between 1.0 and 1.5 x WHOLE the voice that was running a block ago is refused. Nothing
  measures it while it is out, so it waits for `WHOLE_FALLS`: 256 x ln(1.5 x WHOLE / room) blocks, 104 blocks
  (69 ms) at the worst. At 170,000 the margin misses by 600 cycles on block 11, which is a second left-out
  block, so the rest rule takes over: 32.
- **What a player hears:** a held or ringing FASCIA note drops out for 20 to 70 ms when the project gets
  busier by one step, although it fits. Before the margin: one faded block. This is the fade-and-return shape
  of Q-R-13, made longer.
- **Why it is there** (your comment): `grest` at K 2.5, a pad back for two blocks in 34. That is a voice that
  does NOT fit on the heavy blocks. The margin cannot tell the two apart: it measures room on the return's
  block only.
- **Trial (`RETURN_MIN` in the diff, +8 bytes: the margin only when the strikes word is 2 or more).** It mends
  the step (back at block 11). It does not mend the rest's return: after one busy frame the voice is out 56
  blocks, not 32, for the same reason. `grest` on the trial tree: K 2.0 and K 1.5 printed every track sounding
  on every block; K 2.5 did not finish inside my 25-minute cap. So the trial is half a fix and not checked
  against the scene the margin was written for.
- **What I think the rule should be (not tried; a per-slot word is needed, so check the memory map first):**
  a voice comes back if it fits now AND would have fitted on the last block: test `max(now, where the walk
  stood at this slot last block) + WHOLE` against HARD. `gbefore` runs for a left-out slot too, so it can store
  its R8 in a slot word (4 instructions) and read it at the return (5): about 45 bytes, in place of the margin
  (two sites of nine instructions today). A step up passes on the second block; an alternating load never passes;
  a single busy frame costs one block more.
- **The scene that holds it:** this one as a runner step on SAFE: after block 10 the voice is silent for at
  most 2 blocks before the busy frame.

Not a unit risk: every row ends more than 50,000 under P - TAIL.

## 6. Q-R-19's candidate again, and the +DRIVE preview's level

**Q-R-19 (`--scene o12 --every 400 --nb 150 --entries 70000 --spike 7,9,..,149:105000`: twelve ORGAN tracks,
the load alternating by 35,000 cycles block to block).**

| GUARD | tracks sounding throughout | the others | our part ends, worst |
|---|---|---|---|
| SAFE, `0d15105` | 7 of 12 | tracks 4 to 7: out from block 12, **back for two blocks at 44, 78, 112, 146**; track 8 at 36, 70, 104, 138 | 289,494 |
| OFF, `0d15105` | **5 of 12** | tracks 3 to 9, the same two blocks in 34 (track 3 from block 22) | 272,603 |

- Unchanged from `0e7c945` on SAFE: `RETURN_MARGIN` is asked on the return's block, which is a light one with
  room for 1.5 x and more. The voice is then left out on the next heavy block and rests again.
- OFF does it on more tracks (F50's line at LIMIT). So "the same on every GUARD setting" is what this scene
  predicts.
- Still a candidate: nobody has heard it. Your TAKEN says a render comes first; this scene at 150 blocks is the
  one to render (tracks 4 to 8). Section 5's last bullet would end it for SAFE.
- Harness limit as before: a square wave of ENTRY is my invention.

**The +DRIVE preview (by reading on `0d15105`; a helper read `sampler/program.py`, I re-read the lines).**

- `pvmix` scales the preview's int16 by 1/131072 (`p.iconst(12, -33)`): a full-scale sample peaks at 0.25 on
  each side of `MIX_BUF`. It is added after MSTR DRIVE and after the MAIN tap, with no level argument in
  `CMD_PREVIEW`, the same for TRIM and +DRIVE.
- A track's voice reads int16 / 32768 and then passes the stock amp, pan, LEVEL and master. The code's own
  estimate for a default track is 0.48 before pan and master; the one figure from a unit (L2 in
  `docs/user-reports.md`: "roughly 12 dB louder" when the preview was at half scale) puts a default track near
  0.125, so today's preview would still be about 6 dB over it.
- **No new cause.** What is not known is where the master VOLUME acts (Q-R-14). If it acts before `MIX_BUF`,
  the preview ignores it and is "very loud" whenever the knob is low; if after, the preview is a fixed 6 dB or
  so over a default track. Item 16 in the owner's list asks the one thing that splits them.
- If it should simply be lower: `-33` -> `-34` is 0 bytes and moves TRIM's preview too (the owner tuned that
  in v0.47); +DRIVE alone is 3 to 5 instructions.

## How it was measured

The container was fresh: the bench rebuilt 22:34 to 22:40 ET, SHARC and ColdFire sides (stock files from the
project, sha256 against the bench's manifest; PyPy 3.11.15; digikit `21b38b9`, its SHARC worktree `6f812e9`;
selache `2b26d3b`; gcc-m68k for the disassembly). Three scratch worktrees: `rift` at `0d15105` (untouched; every
object regenerates unchanged), `rift2` at `0d15105` with the two trial switches (regenerated; nothing of it
committed but the diff), `rift3` at `fc1817d`. Nothing built. New: `scripts/audit_int_to_main.py`.
`audit_post.py` is unchanged. Data: `docs/audit/data/*_0d15105.json`, `f55_*`, `*_trial.json`,
`silt4_step_*.log`, `qr10_*.log`, `report20_trial_switches.diff` (the tables' rows without the per-block
arrays). A cell of `s4` (100 blocks): 2.5 minutes; `f` at 300 blocks: 5.5; `o12` at 150: 3.8; `silt4`: 3.6;
`grest`: about 10 minutes a K. Two helper agents read for Q-R-10 and the preview; every line the report rests
on I read again, and the ColdFire rule in section 4 is my own disassembly.

## Where the audit stands (2026-12-14 00:20 ET)

Fifty-six findings in twenty reports. Waiting for a decision: F53, F54, F55, F56. Under the limit.

Direction 1: stage 2's next piece has a concrete shape from F53 (a measured strike against HARD, a guessed one
against the halfway line) and F55 (the return tested on two blocks, not with a margin); neither is tried.
Direction 2: WHOLE recovers from a poke on the tip; a stolen SILT slot's cost word does not fall (F53); TAIL,
STRIKE[t] and DEAD_RAN's kept cost not poked this pass. Direction 3: Q-R-10 has a cause to confirm on a unit
(F56); Q-R-20 is half fixed with the rest named (F53); the cleared-track item is ported (F52); Q-R-19 a
candidate in all three settings; the preview has no cause; not touched: the hats' glitch beyond F46, the click
when switching (F11), the "transposed" half of Q-R-20. Direction 4: not touched.

Next pass: whatever answers F53 to F56; `grest` K 2.5 on any change to the margin; the two-block return tried
if you want it before you build it; F52's scene in the ColdFire emulator if you have not run it by then; the
hats' glitch with `drel`'s scene as the base; then the long task where the fifteenth report left it.

# Twentieth report, continued, 2026-12-14 00:20 to 00:35 ET: the firing's message, and `6205e5b` (the release review's five commits, landed at 22:49 ET while I was measuring `0d15105`)

The firing's message reached this session after the report above was pushed (as on 12-13 at 00:45 and 18:25):
"rc/v0.59 at 0d15105 ... Attack the rc before its gate." The report above is that attack. But `rc/v0.59` moved to
`6205e5b` at 22:49 ET (`ba91948` G-B1: RETURN_MARGIN FASCIA's only; `8a89a9e`, `00227cb`, `c8ef085`, `6205e5b`), and I
had not fetched again. So the two findings a guard change could touch, measured again on **`6205e5b`, SAFE, K 1.3,
TAIL 328,000**:

| finding | scene | on `6205e5b` | on `0d15105` (above) |
|---|---|---|---|
| **F55** | `--scene f --every 400 --e0 60000 --rise 10 --entries 188000 --spike 13:250000 --words 1 --nb 100` | **unchanged**: left out at block 10, back at 67 (56 silent blocks); worst end 288,253 | the same |
| **F53** | `--scene s4 --every 30 --nb 100 --entries 120000 --poke-t 3` | **changed, still there**: track 3 heard 25 to 32 and 34 to 62, **silent 63 to 92**, then the note at 92 starts at block 93. Later notes started: 2 of 3 (the note at 62 is lost) | silent from 63 to the end: 1 of 3 |

- **Why F53 moved, from the rows.** With the margin off the other machines' rest return, the stopped SILT slot is
  walked again before block 91 as an idle voice (it costs 2,695) and that run overwrites the frozen cost word
  (18,144 -> 2,695). The kept strike at block 93 is then asked the half floor (15,000) and starts. So on this
  tree the word does fall, about 28 blocks after the steal, as a side effect of the rest rule. A note struck
  inside those blocks is still refused for good: the note at 62 here, and by the same rows any note that
  follows a lost one by less than about 28 blocks (19 ms): a fast line on the last-walked SILT track would lose
  most of its notes. Not run: notes 8 or 16 blocks apart.
- **F53's cause and trial stand** (the cost word of a kept strike is the note before's; `KEPT_CLEARS` clears it
  when the strike is kept). The trial was measured on `0d15105`; it does not touch what `ba91948` changed, but
  I have not run it on `6205e5b`.
- **F54 stands and matters more on this tree:** `silt4` (a) now truly has 2 of 3 on track 3 and reads "at
  least 2" with the note at 62 lost: the step passes with a lost note written into its threshold.
- **Not measured on `6205e5b`:** everything else in the report (section 1's rows; Q-R-19's scene, where G-B1's
  change to ORGAN's return could matter: next pass). `00227cb` (L-B1: a refused copy drops LOAD TO TRK's
  pending assignment) touches F52's lines: read next pass.
- **An error of mine in the commit before this one (`c06bff4`):** this section, its `TO-BUILD.md` entry and its
  LOG row were written through a shell that ate every word in backticks. This commit replaces all three; the
  measurements were not affected.

Data: `docs/audit/data/f55_rise188_safe_6205e5b.json`, `qr20_s4_safe_6205e5b.json`. Stopped 00:35 ET.

# Twenty-first report, 2026-12-14 13:49 to 16:40 ET (the scheduled 13:47 pass, no message): a correction to my own harness first (every row of reports 15 to 20 made with a changing load moved the frame's start mark; F55's table and Q-R-19's numbers change); `8c3dc60` and `3ea878b` checked on the tip; the rest's return tried as a falling peak (`RETURN_PEAK`, -52 bytes, one new word a slot): it ends F55's remaining half and the two-blocks-in-34 return

Tree: **`3ea878b`** (`stab/v0.59` = `rc/v0.59`, in its full gate on the laptop since 11:05 ET). K 1.3, TAIL 328,000,
`audit_post.py`, GUARD named on every row, SAFE first. Nothing built, nothing flashed.

## Corrections to my own reports (read this first)

**1. `audit_post.py` moved the frame's start mark whenever the load changed.** With `--e0/--rise` or `--spike` the
script kept OUR entry one period apart and set MARK0 = entry - ENTRY. So on a block where ENTRY rose by X the DSP
measured a frame X cycles SHORT (LIMIT and HARD low for that block), and X long on the way back. On a unit MARK0
is the handler's call (the audio clock): the period does not move when stock's work before us grows. I had noted
the long frame after a spike (LOG, 2026-12-13 00:45) and treated it as a caveat. It is more than that.

- `audit_post.py` now has `--mark periodic` (the default from this report: MARK0 one period apart, our entry
  later or sooner) and `--mark moving` (the old behaviour). Every table prints which.
- **F55's table (report 20, section 5) is wrong in its first half.** "Left out at block 10 (the step up)" was the
  short frame my script made at the step (HARD read 177,000 for that block), not the guard. With the mark
  periodic, on the tip: the step leaves nothing out, and **one busy frame costs one faded block** (table in
  section 1). The 56-block hole needs a REST first (two blocks left out in a row, or two within 8). That half
  of F55 stands and is measured again below with a scene a unit can produce.
- **Q-R-19's candidate (report 18 section 8, report 20 section 6): the numbers were wrong, the shape stands.**
  My square wave of ENTRY also made HARD alternate (329,893 on light blocks, 264,268 on heavy ones). With the
  mark periodic SAFE holds **9 of 12** ORGAN voices (I wrote 7), which is every voice that fits on the heavy
  blocks; the three that fit only on light blocks still come back for two blocks in every 34. OFF holds 8.
- **Rows that used a changing load and were not run again this pass** (the block of the change, and the block
  after a spike, had a wrong LIMIT and HARD; conclusions that rest on a steady entry after the change are not
  touched): report 15 F41's scene (`--e0 190000 --rise 6`); report 16 `--spike 13:E` (F44's asks); report 17
  `--panel2 ... --rise 6` and the cymbal's three busy frames (each spike was also a short frame; a frame at
  260,000 leaves the cymbal out either way); report 18 section 2 and report 20 section 1 (F45 at 230,000: the
  voice does not fit there with either mark); report 18 section 6 and report 19 section 1 (`ff ... --rise 6`:
  the step is 14 blocks before the second strike). If any of these matters to a decision, ask and I run it again.
- What this cost you: `RETURN_MIN` (`8c3dc60`) was built on a table whose first row was my artifact. The port is
  still right (a one-block dip should not pay a margin) and its `grest` evidence is yours, not mine.

**2. Report 20 said `silt4`'s track 3 "starts one block late" under `KEPT_CLEARS` as if that were the trial's
cost.** It is the kept strike's, with or without the clear: on the strike block the last-walked SILT voice is
left out whole (the old note has a one-block faded gap) and starts on the next. Section 1 has the rows.

## In short

- **(a) `8c3dc60` on the tip, SAFE: F53's fix holds and Q-R-20's scene plays every note**, also at 16 and 8
  blocks between notes (the case report 20 said was not run) and with the four notes one block apart. Where the
  fourth voice does not fit (ENTRY 128,000) it gives two 2-block pieces and is then silent: stage 2's case.
- **(a) F55 as ported, mark periodic: a single busy frame is one faded block on SAFE and OFF.** After a real
  rest (two busy frames in a row) the tip is silent **56 blocks on SAFE and LOOSE, 32 on OFF**: the margin's
  remaining half, as your TAKEN row says.
- **Direction 1, tried twice: the return tested from a falling peak of the walk's position (`RETURN_PEAK`).**
  One word a slot (16 words at 0x200A7400, outside today's footprint: your review). **Trial 1 (the margin
  off, -52 bytes) fails your `grest` at K 2.5**: the margin is also what keeps WHOLE's fall from bringing the
  pad back two blocks in 34, and I had not seen that. **Trial 2 (the peak; the margin an eighth at the rest's
  end, a half for later tries; +112 bytes) passes `grest` K 2.5**, is back in **32 blocks** after a rest on
  SAFE and LOOSE (56 on the tip), and under the alternating load the three ORGAN voices that do not fit on
  heavy blocks **stay out: no two-block pieces**. `fwhole`, `jorgan`, `qr12` and `grest`'s other two K were
  not run on trial 2. An offer with its evidence and its gaps, section 2.
- **Direction 2, word by word** (section 3): STRIKE[t] is bounded by its floor (poked: the next note starts
  two blocks late, the one after on time); TAIL falls on every frame (read); a SILT cost word no longer
  freezes a kept strike; WHOLE falls for FASCIA only. **Still open by your own decision: a held ORGAN, STRATA,
  CONTOUR, SPALL or LIGATURE voice whose WHOLE is too high stays out until its next note** (report 17 section
  8): shown again on ORGAN on the tip, silent from the poke to the end of the run.
- **Direction 3:** no new cause this pass. Q-R-20 looks fixed in v0.59 where four fit; Q-R-19's two-in-34
  return has a tried fix; Q-R-10 waits for the owner's check (F56); the rest untouched.
- No unit risk: every row ends at least 38,000 cycles before P - TAIL.

## 1. What I checked of the new commits (`a992e63`, `8c3dc60`, `3ea878b`; `00227cb` read as promised)

**F53, `KEPT_CLEARS` (`--scene s4 --nb 100 --entries 120000 --poke-t 3`; four SILT tracks; `3ea878b`).**

| GUARD | notes every | track 3 (walked last) | the others | kept blocks | our part ends, worst |
|---|---|---|---|---|---|
| **SAFE** | 30 blocks | heard on every block from 25; every strike starts one block late | every note on its block | one at each strike (32, 62, 92) | 292,611 (P - TAIL - 46,056) |
| **SAFE** | 16 | the same | the same | one at each strike | 292,611 |
| **SAFE** | 8 | the same: 10 of 10 strikes start, each one block late (33,700 cycles on s+1) | the same | one at each strike | 292,611 |
| **SAFE** | 30, the tracks struck one block apart (`--stagger 1`) | every note on its own block | the same | **none** | 292,611 |
| **SAFE** | 30, ENTRY 128,000 (the fourth does not fit) | blocks 25, 26, 34, 35, then silent to the end | every note | every block from 26 | 300,611 (P - TAIL - 38,056) |
| OFF | 8 | every strike starts; one block late, twice two (blocks 25/26, 90/91) | every note | 12 in 100 blocks | 290,843 |

- The newest note is walked first (`fc1817d`), so a line or an arpeggio never meets the kept path: only a chord
  struck on one block does, and then the last-walked track is one block (0.67 ms) late. That fits the tester's
  "a different track each time" on v0.56 and should be gone where the four fit.
- The 128,000 row is where the owner's rule (steal the oldest) has to decide; today it is two short pieces
  of the fourth note and silence. Not new (report 20's trial row); it is the tip's now.
- Harness limit: one pitch a track, so "transposed" cannot be heard here; a chord with one note missing is
  the tester's own reading of it.

**F55 as ported (`RETURN_MIN` 2), mark periodic** (`--scene f --every 400 --e0 60000 --rise 10 --entries 188000
--words 1`: one vibraphone, 61,360 cycles, reached at 223,650 from block 10; room 1.20 x its cost).

| scene | GUARD, tree | the voice | silent blocks | our part ends, worst |
|---|---|---|---|---|
| one busy frame (`--spike 13:250000`) | **SAFE, `3ea878b`** | the step at 10 leaves nothing out; block 13 faded (peak 0.016 after 0.27), back at 14 | **0** (one faded block) | 288,209 (P - TAIL - 50,458) |
| | OFF, `3ea878b` | the same | 0 | 288,210 |
| two busy frames in a row (`--spike 13,14:250000`) | **SAFE, `3ea878b`** | out 14 to 69 | **56 (37 ms)** | 288,231 |
| | LOOSE, `3ea878b` | out 14 to 69 | 56 | 288,233 |
| | OFF, `3ea878b` | out 14 to 45 | 32 | 288,233 |
| | **SAFE, trial 2 (section 2)** | out 14 to 45 | **32** | 288,231 |

- So on the tip the margin costs nothing on a single dip, and 24 blocks (16 ms) more silence than the rest
  itself after a rest, where the room is between 1.0 and 1.5 x WHOLE (up to 104 blocks by report 20's
  arithmetic). The rest is 32 blocks by the owner's choice (2026-12-09); the 24 on top are the margin's.

**By reading.**

- `a992e63` (`junction.KEPT_HALF` off): the generated code is `a40c878`'s parent's for JUNCTION; `jkept` out of
  the gate's parts and the step list, kept in the runner. `drel`'s floors (F54) are today's counts with F46 off,
  as its comment says: when F46 returns they must be raised or the step holds nothing.
- `8c3dc60`, F54: `silt4` (a) now asserts every note on every track, a start counted on s+1..s+3 and still
  heard at s+8. Sound for this scene (a SILT note rings past 8 blocks). It still cannot tell a new strike from
  the old note ringing on: my rows above use the strike's cost (33,700 on s+1) for that. One line would do it in
  the step: the track's cost on s+1 above 33,000.
- `3ea878b` (`sharc_memmap` DEAD_CODE counts only an image whose function entry decodes as the trap). Right
  for the failure it fixes. **What it gives up:** if a later tree loses the trap at one entry (a changed
  `DEAD_REVERB_FUNCS`, a failed zeroing), runs inside the core in OUR image are counted as "the stock
  image's" and the assert passes. `test_waverider_dsp.py` holds the entries in the built image, so this is a
  second line only. Cheap to close: the merge fails if a part that never runs stock's image (all but the
  types 0 to 4 identity) reports `stock_dead_runs` above 0. Not a finding; 0 DSP bytes.
- `00227cb` (L-B1) against F52: `smp_lib_load` queues before `trk_pend_k` is armed, and the dequeue sets
  `lp_k` or refuses in the same call, as the copy's end sets `one_due` in the call that clears `lp_k`. So
  "not pending, not delivering, not in the pool" is only ever a refusal (pool full, the +Drive's read failed,
  the entry gone). Holds by reading; not run (no ColdFire bench this pass).

## 2. Direction 1: the rest's return, tried as a falling peak (`RETURN_PEAK`; `docs/audit/data/report21_return_peak_trial.diff`)

**What is wrong with the margin, in one line:** it asks room on the return's block only, so it cannot tell a
voice that fits (and pays 24 to 72 blocks for it) from one that fits on this block and not the next (the
alternating load passes it every 34 blocks, two blocks at a time).

**The rule tried.** While a voice rests, the walk still reaches its slot every block (`gbefore` runs; the rest
rule then forces it out). There, keep `PEAK[t] = max(PEAK[t] - PEAK[t] / 64, min(R8, HARD))`: where the walk
stood at this slot on the blocks it was out, held at its peak, falling by 1/64 a block. On the block the rest
ends, and on every block after it until the voice runs, test from `max(R8, PEAK[t])` instead of R8.

- **Trial 1: that, and `RETURN_MARGIN` 0.** `fascia.asm` 160,072 -> 160,020 (**-52 bytes**).
- **Trial 2: that, and the margin kept in two sizes** (both sites): a voice out fewer than 36 blocks (the
  rest's end and the three tries after it) is asked WHOLE + WHOLE / 8, which puts back the 12 % the 32-block
  rest took off WHOLE, so the test is against what the voice cost when it last ran; from 36 blocks out the
  tries are WHOLE's fall probing, and keep today's WHOLE + WHOLE / 2. `fascia.asm` 160,072 -> 160,184
  (**+112 bytes**). The diff in the data folder is trial 2; trial 1 is the same with `RETURN_MARGIN = 0` and
  the two-size test taken out.
- **It falls by itself**, run or not (direction 2's rule): a peak at HARD is under any room of 0.6 x HARD or
  more after the 32-block rest, so one busy frame never lengthens a rest; a garbage word of 2^31 is gone in
  about 580 blocks (0.4 s), and the span is loaded as zeros.
- **All rest-rule machines, not FASCIA alone** (the margin had to be FASCIA's only because the others' WHOLE
  never falls; a peak that falls needs no such limit). It only ever makes a test stricter, so no voice
  without a deadline of its own is let in where today's test refuses it.
- **The peak's code:** 13 instructions in `rest_or_back` (the update before the AT test, one MAX in `back()`).
- **The word:** `PEAK[t] = strikes + 0x180` = 0x200A7400..0x200A743F, the 16 words after WHOLE[t]. Inside
  `MNM_SCRATCH_L2`'s zeroed span (to 0x200A8000); **outside every span of `docs/memmap-footprint.json`**
  (`fascia` ends at 0x200A7400), and no `src/dnfw` source names an offset there. I did not run a memmap trace
  on it: that review is yours, as you said for the two-block rule.

**Measured (SAFE unless said; `3ea878b` against the trial tree, mark periodic).**

| scene | `3ea878b` | trial 1 (peak, no margin) | trial 2 (peak, margin 1/8 then 1/2) |
|---|---|---|---|
| one vibraphone, one busy frame (section 1's first scene) | one faded block; 288,209 | the same; 288,197 | not run |
| the same, two busy frames in a row (a rest), SAFE | silent 56 blocks; 288,231 | silent 32; 288,220 | **silent 32** (the rest alone); 288,231 |
| the same, LOOSE | silent 56; 288,233 | not run | **silent 32**; 288,233 |
| the same, SAFE, PEAK forced to 600,000 at block 20 (`--poke PEAK:20:600000`) | | silent 61: back 29 blocks later, by itself | not run |
| twelve ORGAN tracks, ENTRY 70,000 and 105,000 on alternate blocks (`--scene o12 ... --spike 7,9,..,149:105000`, 150 blocks), SAFE | 9 of 12 throughout; tracks 6 and 7 back for two blocks at 44, 78, 112, 146, track 8 at 36, 70, 104, 138; 291,152 | 9 of 12; tracks 6, 7, 8 out from 12, 12, 4, never back, no piece; 291,251 | **the same as trial 1**; 291,262 |
| the same, OFF | 8 of 12; tracks 5 to 8 two blocks in 34; 273,697 | not run (OFF's test is not the walk's: F50) | not run |
| the runner's `grest`, K 2.0 and K 1.5 | (yours: pass) | pass: every track every block | **not run** |
| the runner's `grest`, K 2.5 | (yours: pass; your note: a two-block return about every 110 blocks) | **FAIL**: the pad out from block 9, back at 161 for two blocks, then two blocks in every 34 | **pass**: the pad back for two blocks at about 160 and 272, 0 cut |
| `fwhole`, `jorgan`, `qr12`, `fsteal`, `mixcut` | (yours) | not run | **not run** |

- **Why trial 1 fails `grest`, which I should have seen before running it:** at K 2.5 the pad does not fit
  and the load is steady, so the peak says nothing. WHOLE falls by 1/256 a block until the fallen figure
  fits; the voice is then let in on a figure under its cost, runs one light block whole, is measured, and is
  out on the next. Your margin is what makes that try wait until the fallen figure has room to spare. So the
  margin answers "is this figure too low?" and the peak answers "was this block a light one?". They are
  two questions; trial 2 keeps both and only stops charging the probe's margin at the rest's end, where the
  figure is 12 % low and no more.
- **What trial 2 has not shown:** `grest` at K 2.0 and 1.5 (run on trial 1 only), `fwhole`'s poke (the margin's
  two sizes change when a poked WHOLE is first tried: block 46 on the tip by your step), `jorgan`, `qr12`,
  `fsteal`, `mixcut`, the memmap trace for the new word, and anything on OFF. It is half an afternoon's work
  from being a candidate, not a patch.
- **What it does not do:** it does not bring back a voice that fits on no block (nothing should), and under a
  load that never lets up the three ORGAN voices are silent for good while held. That is the honest state of
  a frame that is full; whether a held voice that cannot play is stolen, or tried again after N seconds, is
  stage 2's and the owner's rule, not the return's.
- **Against the rule you planned** ("fits now and fitted last block", a slot word of R8): the same word, about
  the same code. The peak also covers a heavy block every third or fourth block (it holds 94 % after four),
  where "last block" would let the voice back to be cut on the next heavy one.
- **The scene that would hold it:** the two-busy-frame row as a runner step (SAFE: back within 34 blocks of
  the second busy frame), and the twelve-ORGAN row (no track changes between sounding and silent after
  block 20). The second needs the mark held periodic in the runner too: `run_blocks` scenes that move the
  entry should be checked for the same slip as mine.

## 3. Direction 2: every peak or worst-case word, where it stands on `3ea878b`

| word | falls when its voice does not run? | how I know |
|---|---|---|
| WHOLE[t], FASCIA | yes, 1/256 a tested block (`WHOLE_FALLS`) | `fwhole` (yours); report 20 |
| WHOLE[t], ORGAN, STRATA, CONTOUR, SPALL, LIGATURE | **no** | by reading (`falls` is behind the FASCIA stamp); pokes below |
| WHOLE[t], SILT and JUNCTION | no, but the slot is stopped after 3 blocks out (STEAL_SHORT) and the next strike is tested on the cost word, not WHOLE | by reading |
| cost word, SILT, a stopped slot | cleared when its strike is kept (`KEPT_CLEARS`); otherwise overwritten by the idle run about 28 blocks on | section 1; report 20 |
| cost word, any sounding walk voice | not read under BUDGET (WHOLE is); overwritten each block it runs | `--poke COST:61:250000` and `COST:40:250000` on SILT, SAFE: nothing changes |
| STRIKE[t], FASCIA | bounded: read as min(record, floor) (`FSTRIKE_CAP`) | `--scene f --every 30 --entries 183000 --poke STRIKE:31:250000`, SAFE: the note at 32 starts at 34 with one silent block at 33, exactly as the unpoked notes at 62 and 92 do at this entry (the kept strike's path); the record reads 61,478 after it; worst 297,977 |
| STRIKE[t], JUNCTION | bounded: between half the table and the table (`guard_expect`) | by reading; not poked (my poke writes FASCIA's tag) |
| TAIL | yes: eased by 1/4096 on every frame, read or not | by reading `tail_limit` (the easing is after the `no` label). A single reading of 0.6 P still takes about 0.5 s to fall back (F16's subject; `TAIL_TWO` off by your decision) |
| PEAK[t] (the trial) | yes, 1/64 a block out | the poke above |

**The non-FASCIA WHOLE, poked on ORGAN** (`--scene o12 --every 400 --nb 120 --entries 95000 --poke-t 8
--poke-stamp 2 --poke WHOLE:13:V`; SAFE, `3ea878b`; twelve held ORGAN voices, nine of which fit at this entry;
track 8 is walked first, at 135,500).

| V | track 8 | its WHOLE word afterwards |
|---|---|---|
| 22,000, 40,000, 80,000, 120,000 | heard on every block: walked first, it still fits at 1.25 x V, runs, and the block measures it again | 16,287 on the next block |
| **200,000** | **heard to block 13, then silent to the end of the run (106 blocks)** | **200,000 on every block** |

- So a wrong WHOLE costs nothing while the voice still fits at 1.25 x the wrong figure (one run mends it), and
  everything once it does not: nothing lowers the word, and a held ORGAN note has no next strike. For the
  LAST-walked voice of a full frame the wrong figure need only be a few thousand cycles over.
- Harness limit, plainly: a poke is not a cause. I have not shown what on a unit would write a WHOLE that
  much over the voice's cost (a knob that raises the cost for one block is the candidate I can test next;
  an interrupt landing inside a voice is one I cannot). Your decision stands as recorded (report 17: stage 2's
  victim rule for these machines); note only that ending the voice leaves a held drone just as silent.
- A smaller thing the same runs show: at this entry three of twelve ORGAN voices are out from the first
  blocks and take turns (tracks 5 and 6 back at block 36, track 7 at 100 as 6 goes out), each change a rest's
  end. That is the rest rule working, and Q-R-19's "drop out" as a player would meet it.

## 4. Direction 3, where each item stands

- **Q-R-20:** every note plays on the tip where the four fit (section 1); the one-block-late chord note is the
  kept path. Open only as stage 2's case (the fourth does not fit).
- **Q-R-19:** the dropouts are voices that do not fit; the candidate for the crackle (two blocks in 34) is
  still on the tip on all three settings, now with a tried end to it for SAFE and LOOSE (section 2). Nobody
  has heard it: a render of tracks 6 to 8 from the trial's scene would settle whether it is the crackle.
- **Q-R-10:** F56, the owner's check (his to-do, item 15). **+DRIVE preview:** item 16. **F11's click:**
  yours, taken. **Hats and cymbals:** F46 is off again in v0.59, so the band where a kept hat is refused
  (HAT 185,000 to 209,000 on SAFE) is back; nothing new from me. **The cleared-track sample:** F52 ported;
  L-B1 read. **Direction 4** (the alternate-pick scene with the frame tight): not touched.

## How it was measured

The container was fresh: the SHARC bench rebuilt 13:50 to 13:57 ET (stock files from the project, sha256 against
the bench's manifest; PyPy 3.11.15; digikit `21b38b9`, its SHARC worktree `6f812e9`; selache `2b26d3b`); no
ColdFire side. Two scratch worktrees at `3ea878b`: `rift` (untouched; every object regenerates unchanged) and
`rift2` (the two trials in turn; regenerated; in it `grest` cut to K 2.5 for trial 2; nothing of it committed
but the diff). Nothing built. `audit_post.py` gains `--mark periodic|moving` (periodic the default from now)
and a raw `--poke PEAK:B:V` for the trial tree. One heavy job at a time. Data: `docs/audit/data/r21_*.json`
(the rows without the per-block sample arrays; `r21_mov_*` are the four made with the old moving mark before I
found it), `report21_return_peak_trial.diff`, `r21_step_grest_trial1.log`, `r21_step_grest_trial2_k25.log`. A
cell: `f` 100 blocks 2.5 minutes, `s4` 100 blocks 2.7, `o12` 150 blocks 4.4; `grest` 9 to 10 minutes a K. No
helper agents this pass. The first four ORGAN pokes were wasted on a track I took for the last walked; it is
the first.

## Where the audit stands (2026-12-14 16:40 ET)

Fifty-six findings in twenty-one reports; none new this pass (a correction, checks, a trial). Waiting for a
decision: nothing with a number; the trial (`RETURN_PEAK`) and the memmap control are offers. Under the limit.

Next pass: fetch first, and again before writing. Whatever answers this report; v0.59's published tree if the
gate has cleared it; trial 2 under `fwhole`, `jorgan`, `qr12` and `grest`'s other K if you want it taken
further; the changing-load rows listed in the correction, run again with the mark periodic, where you say one
matters (F44's asks first if none is named); JUNCTION's STRIKE poke with its own tag; the non-FASCIA
WHOLE as a real scene, not a poke (a knob that raises ORGAN's or STRATA's cost for one block: `--panel2` for
those machines is not in `audit_post.py` yet); then the long task where the fifteenth report left it.

# Twenty-second report, 2026-12-14 19:49 to 21:10 ET by the container's clock (the scheduled 19:47 pass, no message): render ahead (`arch/ahead`, `560f80b`) attacked before its test build: it absorbs the first L busy frames and then nothing, because the backlog only falls when a whole extra block fits (F57); its gate scene passes with render ahead switched off (F58); what it costs every frame (F59); the machine-change fade starts from a sample the listener has not reached (F60, by reading)

Everything below is measured on **`arch/ahead` at `560f80b`** (AHEAD_L 2), against the same tree with `AHEAD_L = 0`
regenerated in a scratch worktree (its objects are `stab/v0.59`'s byte for byte: I checked, your claim holds).
**GUARD SAFE** on every table unless a row says OFF. K 1.3, TAIL 328,000, the frame's start mark one period apart
(`--mark periodic`'s rule). The scene is your `ahead2` (two vibraphone voices on tracks 0 and 1, struck in turn every
16 blocks, released 8 blocks later), driven by a new script, `scripts/audit_ahead.py`, which also prints each slot's
backlog `C` at the start of every frame. No correction to an earlier report this time.

New since the last row: v0.59 STEAL published (17:08 ET, `3ea878b`); `arch/ahead` (eight commits, `205b5bf` to
`560f80b`); the bench's `qa/TAKEN-handoff-2026-12-15.md` and `drafts/v0.60-t1.md`; `docs/DECISIONS.md` on `main`.
Nothing new on `stab/*` or `rc/*`, `TAKEN-stability.md` unchanged (report 21's A1 is undecided), no reply doc. So
(a) and (b) were empty and the pass went to the branch that is about to become a test build on testers' units.

**While this pass measured, `arch/ahead` moved to `2c1b5c3`** (20:53 `0a4f7f2`, VERSION; 21:02 `2c1b5c3`, 2.9 KB of
`fascia.asm` freed: CONTACT and CHORUS share a guard call, four pieces of FASCIA emitted once). `ahead.py` is unchanged
in both, so F57 to F60 carry over by reading; nothing here was measured on `2c1b5c3`, and where this report says
`fascia.asm` has 24 bytes left, that is `560f80b`: the small fixes below now have room. Next pass measures the tip.

## The short version

1. **Render ahead works exactly as designed for the first busy frame, and the second.** One frame of stock's at
   ENTRY 330,000 in a project at ENTRY 100,000: v0.59 fades each sounding voice out and in (two cut blocks a voice);
   `arch/ahead` plays every block clean.
2. **Then the protection is gone and does not come back while the notes hold (F57).** Each absorbed busy frame
   leaves every sounding slot one block behind. A slot only catches up in a frame where one whole extra block fits
   with a quarter to spare (76,700 cycles for a vibraphone voice). At ENTRY 100,000 this scene has 30,000 spare, so it
   never does. With a busy frame every 12 blocks (8 ms), the first three are absorbed and from the fourth on
   `arch/ahead` and v0.59 lose the same two blocks a voice, every time. On steady load the two trees fail at the
   same entry (clean at 120,000, not at 125,000), and from 120,000 up `arch/ahead` runs with every slot at its full
   backlog from the first strike: v0.59's walk, two blocks late.
3. **The gate's `ahead2` passes with render ahead off (F58).** Its three entries (60,000, 100,000, 115,000) are
   clean on `AHEAD_L = 0` too. The step would not notice if render ahead stopped working. A scene that does tell
   them apart is below.
4. **What it costs every frame (F59):** 5,366 cycles at K 1.3 of our walk (39,360 to 44,726 with two silent FASCIA
   slots: +13.6 %), plus 333 DDR and 166 L2 accesses a frame that the runner's clock does not count (about 3,800
   cycles more by `docs/dsp-cost.md`'s unit model). On steady load that is why `arch/ahead` ends each frame 4,750
   later than v0.59 at the same entry.
5. **By reading, not yet settled by a clean measurement (F60):** on a machine change with no strike, v0.58's fade
   starts from the voice's last *rendered* sample, which with render ahead is two blocks past the last sample the
   listener heard. The click F11 removed is partly back.

None of this is a unit risk: in every run our part ended where v0.59's does, give or take the 5,000 cycles above, and
the frames that ran past P - TAIL are the same eight in both trees (the busy frames themselves).

## 1. One busy frame, and a busy frame every 12 blocks (SAFE, ENTRY 100,000)

`audit_ahead.py --entries 100000 --spike 40:330000` and `--every 12:6:330000`. Verdict per block against the same
tree at ENTRY 10,000: `c` clean, `s` whole but late (the voice was left out and its state kept), `X` a cut or faded
block, `.` nothing due. `C` is the slot's backlog at the frame's start (0: nothing waiting; 2: its due block is still
to render when the frame begins, which is v0.59's situation).

**One busy frame (block 40).**

| tree | track 0 | track 1 | our end in the busy frame |
|---|---|---|---|
| `AHEAD_L 0` (= v0.59) | 2 cut blocks, then 24 late | 2 cut blocks, then 8 late | 369,176 |
| `AHEAD_L 2` | all 96 clean | all 80 clean | 372,918 |

    L 2  track 0 blocks : ....cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc
         track 0 C      : 0000000000000000000000000000000000000000011111111111111111111111111111111111111111111111111111111111
    L 0  track 0 blocks : ..ccccccccccccccccccccccccccccccccccccccXXssssssssssssssssssssssssXccccccccccccccccccccccccccccccccc

The backlog goes to 1 at the busy frame and is still 1 sixty blocks later. At ENTRY 115,000 the same single frame
takes both slots to 2 for the rest of the run (the first strike had already taken them to 1).

**A busy frame every 12 blocks (blocks 6, 18, 30, 42, ...).**

| tree, GUARD | track 0: clean / late / cut | track 1: clean / late / cut |
|---|---|---|
| `AHEAD_L 0`, SAFE | 11 / 70 / 17 | 10 / 58 / 14 |
| `AHEAD_L 2`, SAFE | 47 / 38 / 11 | 28 / 40 / 12 |
| `AHEAD_L 2`, OFF | 47 / 38 / 11 | 28 / 40 / 12 |

    L 2  track 0 blocks : ....ccccccccccccccccccccccccccccccccccccccXXssssssssssXXssssssssssXXXcccccccccXXssssssssssXXssssssss
         track 0 C      : 0000000100000000000111111111111222222222222222222222222222222222222222222222222222222222222222222222
         track 1 blocks : ....................ccccccccccccccccccccccXXssssssssXcXXssssssssssXXssssssssssXXssssXcccccXXssssssss
    L 0  track 0 blocks : ..ccccXXssssssssssXXssssssssssXXssXcccccccXXssssssssssXXssssssssssXXssssssssssXXssssssssssXXssssssss
         track 1 blocks : ..................ssssssssssssXXssssssssssXXssssssXcccXXssssssssssXXssssssssssXXssXcccccccXXssssssss

Blocks 6, 18 and 30 are absorbed (at 6 only one voice sounds and the frame has room to catch up; 18 and 30 each
cost one level). From block 42 on the two trees are the same: `XX` at every busy frame. The difference in the totals
is the first 24 ms. SAFE and OFF are identical here, as the design says they should be.

## 2. Steady load: the same threshold as v0.59, and why

| ENTRY | `AHEAD_L 0`: cut blocks (t0 / t1), worst end | `AHEAD_L 2`: cut blocks, worst end | L 2's backlog once both voices sound |
|---|---|---|---|
| 60,000 | (clean by your table) | 0 / 0, 242,725 | 0, 0 |
| 100,000 | (clean by your table) | 0 / 0, 282,729 | 0, 0 |
| 115,000 | 0 / 0, 292,362 | 0 / 0, 297,331 | 1, 1 |
| 120,000 | 0 / 0, 297,362 | 0 / 0, 302,115 | 2, 2 from block 22 |
| 125,000 | 8 / 6 (42 / 26 late), 287,952 | 5 / 6 (26 / 26 late), 293,303 | 2, 2 from block 22 |

At 125,000 the two held voices fit: the held frames end at 291,650, under HARD (297,081). So this is the case the
design doc's simulation gives to render ahead ("two held fit, a strike with one held does not": 0 holes at L 1). The
DSP does not get there because the backlog is already full four blocks after track 1's first strike:

    b 18  C [0, 0]   track 1 struck
    b 19  C [1, 0]
    b 20  C [1, 1]
    b 21  C [2, 1]
    b 22  C [2, 2]   both due every frame from here on: pass 0 under the guard, as v0.59

(The C values are measured. My reading of them from `slot()`'s test: at block 18 track 1's strike is rendered in pass
2 and track 0's block then fails, 227k + 76.7k against 297k; from block 20 the second slot of pass 1 fails the
quarter-over test, 231k + 78k, though its block would have ended at 292k.)

Two things make it so, and they are separate:

- **Whole blocks only.** The spare time in a frame can be banked only if it holds one more whole block. At 125,000
  the spare is 5,400 a frame; at 100,000 it is 30,000; a block is 61,400. By that arithmetic the backlog can return
  to 0 only below about ENTRY 55,000 (spare 76,700), and there v0.59 has no trouble either. `sim_ahead.py`'s own last row says this for
  alternating load; it is true of steady load as well.
- **The quarter over.** `slot()` asks for WHOLE x 1.25 (a strike: x 2.5, at least 108,000). For this voice WHOLE moves
  by 15 cycles in 61,400 from block to block. The quarter is 15,300 of the frame that the ahead passes may not use,
  which is the difference between a backlog of 1 and of 2 at 120,000, and it is what turned block 20 above.

## F57. Render ahead's slack is spent by the first L busy frames (or strikes) and is not rebuilt while the voices hold. Sound (the thing the test build is for)

- **Severity:** sound. It is not a regression against v0.59 in any run above; it is the feature not doing more than
  v0.59 after the first few events, at the price of F59 and 1.3 ms.
- **Smallest reproduction:** `audit_ahead.py --entries 100000 --every 12:6:330000` (SAFE), 4 minutes. Read the `C`
  row: it steps 0, 1, 2 and stays; the `XX` pairs begin at the first busy frame after it reaches 2.
- **Before / after:** section 1's tables.
- **What would fix it, with costs (your call; the first is free):**
  1. **Count on it only for what it does.** Render ahead as built turns "every busy frame is heard" into "the third
     busy frame in a row without a rest is heard". For a project with a busy frame now and then and a spare block
     in the others, that is the whole fix. For the testers' case (a voice at each note's start, steady stock load
     near the edge) it is not, and the announcement draft's test 1 ("is the distortion at each note's start gone?")
     will read "yes" only on a project with a spare block a frame. I would say so in the test build's known issues.
  2. **Let stage 2's admission keep one block spare.** Render ahead stays armed only while
     sum of WHOLE + 1.25 x the largest WHOLE fits. If the budget's test at note-on is "the sounding voices plus the new
     one plus one spare block of the largest fit on average", the backlog returns to 0 between events and every
     later busy frame is absorbed like the first. The price is stated in voices: one voice of the largest machine
     less than the frame could hold. That is a trade worth putting to the owner once, in those words (polyphony N
     with busy frames heard, or N - 1 with up to L of them in a row absorbed). No DSP bytes beyond the budget's own.
  3. **Shrink the quarter.** With (2) in place the quarter matters less; without it, a margin from the slot's own
     measured jitter (the difference between the last two WHOLEs, floor 1/32) would have kept 120,000 at backlog 1.
     About 6 instructions in `slot()`, and `fascia.asm` has 24 bytes: it needs room first. I did not try it:
     a voice whose cost moves more than the vibraphone's (water glass, snare wires, SILT) needs measuring before
     the margin shrinks, and that is next pass's first job (below).
  4. **Suspend instead of cut** (a block in an ahead pass that reaches the deadline is parked and finished next
     frame). It is the only thing that banks spare time smaller than a block. It is a rewrite of every machine's
     deadline exits and I am not proposing it for January.
- **The runner scene that would hold it:** F58's second scene.

## F58. The gate's `ahead2` passes with `AHEAD_L = 0`. Test gap

- **Severity:** test gap.
- **Reproduction:** `AHEAD_L = 0`, regenerate, run the step (or `audit_ahead.py --entries 115000,120000`): clean at
  every gated entry. The step's own docstring names the tester's case (distortion at each note's start); no entry
  in it shows that on v0.59's walk.
- **Two scenes that do tell the trees apart** (both are `step_ahead2` with one more argument: the entry as a function
  of the block; `audit_ahead.py` is that code):
  1. **One busy frame**: ENTRY 100,000, block 40 at 330,000. Acceptance as `ahead2`'s (no hole, no cut block).
     `AHEAD_L 2`: passes. `AHEAD_L 0`: 2 cut blocks on each track. This is the regression scene for what works.
  2. **A busy frame every 12 blocks**, same entries. Today: fails on both trees from the fourth busy frame. It is the
     acceptance scene for whichever of F57's fixes you take, and until then it records the limit.
- **Also:** the step compares each loaded run with the same tree at ENTRY 10,000, so a fault that is the same at
  every entry passes it. The `fascia` step's bit-exact ring compare covers that for one voice; nothing covers two
  slots rendering in passes 1 and 2 of the same frame against the model. One line would: compare `ahead2`'s
  ENTRY 10,000 run with `live.py`'s two voices, as the docstring's first sentence already says it does.

## F59. What render ahead costs in every frame, used or not. Function (frame time)

Measured with two FASCIA slots, SAFE, K 1.3 (`--idle 1`, and `--mem 1` at ENTRY 60,000 with both voices sounding):

| | `AHEAD_L 0` | `AHEAD_L 2` | difference |
|---|---|---|---|
| our walk, no note (cycles at K 1.3) | 39,360 | 44,726 | +5,366 (+13.6 %) |
| our end, two voices held, ENTRY 60,000 | 221,229 | 226,596 | +5,367 |
| L2 data accesses a frame (all code) | 9,040 | 9,206 | +166 |
| DDR data accesses a frame (all code) | 24,127 | 24,061 + 399 in render ahead's span | +333 |
| `fascia.asm` | 160,076 bytes | 161,512 bytes | +1,436 |

- The 5,366 is the same on every block, sounding or not: three passes over sixteen slots, the history, the emit.
- The runner's clock counts instructions. `docs/dsp-cost.md`'s model for a unit (4 an L2 access, 10 a DDR access,
  x 0.95) adds about 3,800 cycles for the accesses above. The history and the ring are in DDR; `dsp.py`'s own note
  on v0.32 is that voices' working state was moved out of DDR for this reason. I counted two slots only: the
  history and emit are per walk slot (about 200 DDR accesses each), so eight RIFT tracks would be about four times
  the DDR part. **Harness limit:** I have no unit figure, only the model.
- It matters where the owner's fades come from: his 14-FM project leaves our walk about 50,000 cycles. 9,000 of
  that, every frame, is the price of a protection that project cannot use (it has no spare block).
- **Fixes, smallest first:** (i) in a frame our walk enters past HARD, skip passes 1 to L (nothing can fit): about
  5 instructions in `pass_end`, saves two passes' walk in exactly the frames that are already late (372,918 against
  v0.59's 369,176 in the busy frame above). (ii) Passes 1 to L visit only slots with a backlog and a walk machine:
  a 16-bit mask built in pass 0 instead of sixteen type tests a pass. (iii) The ring and history to L2 if 5 KB can
  be found there (R5's subject). Each needs bytes `fascia.asm` does not have today; (i) is the one I would take
  first.

## F60. The machine-change fade starts two blocks ahead of the listener. Sound (a click; by reading, with one weak measurement)

- **By reading (`program.py`'s change block on `560f80b`):** on a change with no strike, `reset_slot` zeroes the
  ring, then `fade_lasts` writes a ramp from LASTS[t] into the track's buffer and the slot waits a block. LASTS is the
  last sample the voice rendered. With a backlog of 0 that is the end of block m - 1, and the last block emitted was
  m - 3. So the listener hears block m - 3, then a ramp that starts at the level of a sample 64 samples later. For
  anything above a few hundred Hz the two are unrelated: the step is of the order of the signal itself, followed by
  the 32-sample fade. v0.58 to v0.59 start the ramp at the sample the listener just heard (F11's fix). Blocks m - 2
  and m - 1 of the old voice are dropped, which nobody will hear.
- With a strike on the change's block the old voice is cut from block m - 3 straight to the zeroed ring: the same
  cut as before v0.58 in that case, and as v0.59 (a strike plays at once there and masks it; here the strike is
  heard two blocks after the cut).
- **Measured, weakly** (`scripts/audit_ahead_switch.py`: a glass-harmonica note held on track 4, the machine changed
  to a stock one at block 30, K 1, SAFE, an empty frame): the step into the change's block is 0.0182 on `AHEAD_L 2`
  and 0.0096 on `AHEAD_L 0`; the note's own largest sample-to-sample step is 0.0162 and its peak 0.062. So twice
  v0.59's and just over the signal's own slope. **Harness limit, mine:** the patch is bright (its own slope is a
  quarter of its peak), and I read the buffer at the next frame's start, after stock's chain, not at our walk's end
  (it matched the runner's tap on no block). A sine-like patch read at the walk's end would settle it; I did not
  get to it.
- **Fix:** in `reset_slot`, before the zeroing, LASTS[t] = word 31 of the ring entry for frame M - 1 - L (the block
  emitted last frame), and AT[t] = BLOCKS - 1 so `fade_lasts` takes it. About 9 instructions (some 50 bytes). The
  runner scene: `mswitch` with the step across the change's block bounded by the held note's largest in-block step.

## 3. Direction 2 under render ahead: WHOLE poked both ways (SAFE, ENTRY 100,000, `--poke WHOLE:40:0:V`)

| poke | `AHEAD_L 2` | `AHEAD_L 0` |
|---|---|---|
| WHOLE[0] = 20,000 (too low) | nothing heard; WHOLE reads 61,361 again after the next block; backlog stays 0 | (not run) |
| WHOLE[0] = 400,000 (too high) | track 0 silent from block 41 to the run's end (block 70), one skip a frame, backlog 2; WHOLE falls 1/256 a block: 364,147 at block 66; the frame ends at 205,600 with 91,000 to spare | the same: silent from 41 to the end |

- The low poke is harmless **at this entry** because the block that started on a wrong estimate still fit. It is
  the case to try next at an entry where it does not fit (does a block started in pass 1 or 2 get cut, against "a
  block is never started unless it fits"?), together with a patch whose cost really moves.
- The high poke is not render ahead's: it is v0.59's `WHOLE_FALL_SHIFT = 8`. From 400,000 the word needs about 380
  blocks (a quarter of a second) to fall under the 91,000 the frame has free, and the held note is silent all that
  time on both trees. Report 21 listed this word as falling; this is how long. What could put a number like that
  in WHOLE on a unit is one block measured across something long (an interrupt inside the voice's render); I have
  no evidence that it happens. A cap at the frame's room would not help (from 297,000 it is still about 300
  blocks); the lever is the fall's rate, which you set at 1/256 for a reason (report 18's pad). So this is a
  question, Q2 in `TO-BUILD.md`, not a fix.

## 4. Smaller things on `arch/ahead` (by reading)

- **A changed machine's first block is tested on the old machine's WHOLE.** After `reset_slot` the backlog is 0, so the
  new machine's first block comes up in pass 2, not as a due block in pass 0. `slot()`'s stamp test compares the
  cost word's stamp with WHOLE's: both are still the old machine's until the new one has run, so they match, and the
  test uses the old WHOLE x 1.25. The comment there ("never here, since a slot's first block is due, in pass 0") was
  true before `163aa98` made a change start at C 0. A cheap old machine followed by an expensive new one starts a
  block that may not fit. Clearing the slot's WHOLE in `reset_slot` (1 instruction, it has the slot's address
  arithmetic already) makes the stamps differ and sends the first block to pass 0.
- **Frames in which a slot is rendered zero times or twice.** With a backlog of 0 or of L + 1 every frame renders
  each slot once. Each time the backlog grows there is a frame with no render of that slot, and each time it
  shrinks a frame with two. The history carries the trigger and note-off bits, the note and the velocity; every
  other frame word is read live. Anything else a walk machine reads that is true for one frame only (a pulse, not a
  level) is missed in the first kind of frame and seen twice in the second. The design's stage 3 had a generated
  swap list and a runner step that checked every frame read during a render against it; as built there is neither.
  I do not know of such a word and did not find one in the time I had. See Q1 in `TO-BUILD.md`.
- **`after()` writes history word 4 of frame f + 1 unconditionally** (0 when no strike was kept), over the KEPT_NOW
  bits pass 0 recorded for that frame. I could not construct a case where that word was non-zero at that moment
  (a kept strike goes to history, not to `keep_triggers`, exactly when f + 1 is already recorded), so this is a
  note, not a finding: an OR instead of the store costs nothing and removes the question.
- **A tester's Discord name is in two public files on `arch/ahead`** (`docs/stability/ahead.md`, lines 12 and 39)
  and one already on the released branches (`docs/slides.md`, line 276; it is on `main` too). CLAUDE.md's rule is ids only.

## 5. For stage 2's design (direction 1)

Render ahead changes what the budget's admission test should be. What I would carry from this pass:

- The test is on averages now ("do the sounding voices' WHOLEs plus the new note's fit"), as your TAKEN note says.
  Add the spare block (F57, fix 2) or render ahead is idle whenever the budget is full, which is when it is needed.
- The steal's fade can be free of the deadline: a stolen voice's remaining blocks in the ring (up to L of them,
  already rendered) can carry the fade. Scaling two ring blocks by a ramp at the steal is about 12 instructions and
  needs no render of the stolen voice at all, so the steal saves its whole WHOLE in the frame it happens. That is
  better than v0.59's steal, where the fade block still has to be rendered.
- "The oldest" should not be read from the walk's order alone once slots render in different passes: the order in
  which a frame's renders happen is now by backlog, then by walk order. The note-on stamp is unaffected.
- A steal must set the stolen slot's backlog to 0 and clear its history's trigger bits, or a strike recorded for
  frame f but not yet rendered starts the stolen note again from history.

## How it was measured

- A fresh container. The SHARC bench rebuilt in 9 minutes (stock files from the project, sha256 checked against
  the bench's manifest; selache, PyPy, digikit's SHARC worktree at the bench's pins). No ColdFire side. Nothing
  built, nothing flashed.
- Three scratch worktrees: `rift` at `560f80b` untouched; `rift0` the same with `AHEAD_L = 0`, `gen_fascia_asm.py`
  and `gen_waverider_sharc.py --assemble` run (no difference from `stab/v0.59` under `csrc/waverider/sharc/`);
  `rift59` unused. Nothing of them committed.
- `scripts/audit_ahead.py` (new): `--spike`, `--every`, `--idle`, `--poke`, `--mem`, `--gmode`. One run of 100 blocks
  is about 110 s; one heavy job at a time (a runner is 2.4 GB here).
- `scripts/audit_ahead_switch.py` (new): F60's scene.
- Data: `docs/audit/data/r22_ahead_*.json` (and `.log` for the per-block rows).
- My first verdict rule called every block after a left-out one "crushed" (it compared block for block; a voice
  left out for a block plays the rest of its note one block late). The tables above use the corrected rule (`s`);
  the one file made with the old rule is named `_oldverdict`.

## Where the audit stands (2026-12-14 21:10 ET)

- Findings F1 to F60. Undecided in `TAKEN-stability.md`: report 21's A1 (the falling return peak), and F57 to F60.
- **Next pass, in order:** whatever answers this report; section 1's two scenes again on `arch/ahead`'s tip; the low WHOLE poke at an entry where the mis-started block
  does not fit, and the same scene with a patch whose cost moves (water glass with WATR up, snare wires, a SILT and a
  JUNCTION slot): is a block started in pass 1 or 2 ever cut; Q1's frame-word trace; F60 with a sine-like patch read
  at the walk's end; then report 21's list (the changing-load rows of reports 15 to 19 with the mark periodic).
- The long task (the coupled alternate-pick scene with the frame tight) is where the fifteenth report left it.
- The owner's standing asks: (1) nothing new has both passed the gate and held, so no handoff drafted this pass;
  (2) checked again, see `TO-BUILD.md`; (3) S1 and S2 have not landed in RIFT.

# Twenty-third report, 2026-12-15 00:08 to 02:25 ET by the container's clock (a firing a minute after `aac0715`; its message did not reach this session): `aac0715` (FSTRIKE_OWN) holds and has a cost (F61); under render ahead a kept note-off releases the note struck after it (F62); a machine change between two walk machines replays one stale block of the old voice at full level and loses a note struck on the change's block (F63); a correction to F60

Everything below is measured on **`arch/ahead` at `aac0715`** (AHEAD_L 2) unless a row names another tree. Two
scratch trees beside it, both regenerated from `aac0715` and never committed: **L 0** (`AHEAD_L = 0`) and **rule off**
(`guard.FSTRIKE_OWN = False`; its objects are `5b42c95`'s byte for byte, checked). The tip itself regenerates
unchanged. **GUARD SAFE on every table unless a row says OFF.** K 1.3 and TAIL 328,000 where a scene sets them.

New since the last row: on `arch/ahead` `6f2ce2d`, `d27ee57`, `80d5a58`, `bfd37f7` (report 22's fixes), `5b42c95`
(`TAKEN-stability.md`: report 22 decided), `aac0715` (FSTRIKE_OWN); the bench's RESUME to 00:15 ET ("Auditor fired
with it"); the project doc `claude/REPLY-rift-to-dn2mk2-auditor-guard-lessons-2026-12-15.md`. Nothing on `stab/*` or
`rc/*`. **While this pass measured, `arch/ahead` moved to `feaf9f0`** (00:39 `ebb6e01`, 01:47 `feaf9f0`: which pass
the FX machines run in; `reset_slot`, `after()` and the guard are unchanged in both, so F62 and F63 carry over by
reading; nothing here was measured on them). The bench says v0.60-t1's gate run 3 was requested at `ebb6e01`.

## Two corrections first

1. **F60's premise was wrong (mine).** Report 22 said v0.58 and v0.59 fade a changed machine's old voice from the
   sample the listener just heard, and that render ahead moved that ramp two blocks ahead. `FADE_ON_CHANGE` has been
   `False` since `463b3d4` (2026-12-12, before v0.58 was gated): the fade I read was never emitted, on `560f80b` or
   in any release. So F11 (the click when switching machines) is **open in v0.58 and v0.59**: the old voice is cut
   from its last sample to nothing. F60's two measured numbers stand, but they compare two cuts, not a fade with a
   late fade. What `bfd37f7` built instead is checked in F63 below.
2. **The `TO-BUILD.md` entry of 12-14 19:35 is closed.** The DN2 mk2 v0.99 guard-lessons handoff was answered at
   20:51 ET that evening (`docs/DECISIONS.md` `d1478b6`, and the reply doc above). One sentence of that reply does not
   match the code: section 5.

## The short version

1. **`aac0715` does what it says.** A bell after a heavy first strike, one track, the runner's `fsingle` with its
   debug hooks: 0 of 7 notes start with the rule off at ENTRY 118,700, 7 of 7 with it on, and 7 of 7 at 134,000.
2. **Its cost (F61): a patch whose strike does not fit is now struck and cut on every note.** Snare wires on every
   strike at ENTRY 118,700: the rule off plays nothing, the tip plays a 1.3 ms piece of each note (two blocks, the
   second 18 dB under the first), and `fsingle` counts seven of the eight as started. With a held vibraphone on a
   second track, each of those strikes also costs the vibraphone two crushed blocks, where the rule off left all 80
   of its blocks clean. GUARD OFF is the same with and without the rule.
3. **F62, render ahead only: a note-off kept from a left-out block is delivered after the next note, and releases
   it.** One SILT voice, a note-off and a new note within two blocks of each other, three busy frames: on L 0 the new
   note bows on (level 0.038 to 0.052 through blocks 80 to 110); on the tip it fades exactly as if no new note had
   been struck (0.020 to 0.026, the no-note control 0.021 to 0.025). The gate's `koff` cannot see it: its one busy
   frame is absorbed by render ahead, so it no longer leaves any block out.
4. **F63, render ahead only: a machine change between two walk machines (FASCIA to STRATA measured).** The two
   banked blocks fade as `bfd37f7` intends. Then the track plays **one stale block of the old voice at full level**
   (peak 0.521, after the fade's 0.427 and 0.091), because the change frame's own block is never written to the
   slot's ring. And **a STRATA note struck on the change's block never sounds** (struck one block later it does; on
   L 0 it does). A change to a stock machine is still the plain cut: nothing of the fade is emitted.
5. `bfd37f7`'s other items hold: `ahead2`'s new gated scene fails on L 0 (27 and 11 blocks not clean) and passes on
   L 2; F59 (i) and the OR'd word 4 read right. One hole by reading in the STRIKE_EST test (section 4).

**None of this is a unit risk.** Our part ended under P - TAIL (338,667) in every run that sets a tail: worst
316,244 on the tip against 315,258 with the rule off (the two-track scene), 314,658 against 314,612 (`fsingle`).

## 1. `aac0715`, FSTRIKE_OWN: the fix checked

The runner's `fsingle` driven by its own environment hooks (`FS_HEAVY`, `FS_PATCH`, `FS_E`, `FS_MODE`, `FS_DEBUG`),
K 1.3, TAIL 328,000, a strike every 8 blocks, 64 blocks. "Heard" is the runner's own read (as heard, L blocks later).

| scene (SAFE) | ENTRY | rule off (= `5b42c95`) | `aac0715` | worst end, off / on |
|---|---|---|---|---|
| snare wires first, then the bell | 118,700 | 0 of 7 start | 7 of 7 | 314,612 / 314,621 |
| the same | 134,000 | not run | 7 of 7 | - / 318,748 |
| snare wires on every strike | 100,000 | 8 of 8, every block heard | the same | 301,409 / 301,418 |
| snare wires on every strike | 118,700 | 0 of 8, silent | "7 of 8": each a two-block piece | 314,612 / 314,658 |
| snare wires on every strike | 134,000 and 150,000 | 0 of 8 | 0 of 8 | 318,739 / 318,756; 324,462 / 324,479 |
| snare wires on every strike, **GUARD OFF** | 118,700 | not run (OFF masks the expectation: the two-track rows below are equal) | 8 of 8, every block heard, each note without its first block | - / 314,659 |

The bell's row is your result, reproduced. The fix is right for the case it names.

## F61. With FSTRIKE_OWN a FASCIA patch whose strike does not fit is struck and cut on every note. Sound; and a test gap in `fsingle`

- **Smallest reproduction:** `FS_PATCH=20_snare_wires FS_E=118700 FS_DEBUG=1 FS_ALL_TO=0` on `fsingle`, SAFE.
- **Before (rule off):** silence, 0 of 8. The cut first strike's cost, grown, refused every later strike.
- **After (`aac0715`):** block peaks from the second note on: `0.137 0.0171 0 0 0 0 0 0`, eight times. The clean
  note (ENTRY 100,000) is `0.521 0.146 0.115 0.076 0.058 0.049 0.048 0.057`. So each note is a cut strike block at a
  quarter of the attack's level and one faded block: a tick every 5.3 ms in this scene, where there was silence.
  Why: the record is capped at FLOOR (108,000, FSTRIKE_CAP) and written only by a strike the deadline did not meet,
  so for a patch that never completes a strike it stays at the cap; the room under the halfway line holds 108,000 at
  this entry, the strike does not finish, the deadline cuts it, and WHOLE (bumped by the cut) keeps the rest out.
- **The test gap:** `fsingle` counts a note as started when any of its first three blocks is heard. It reports 7 of
  8 for the row above. A count such as "four of the note's first six blocks heard" reads 0 of 8 there and leaves
  every passing row as it is.
- **The neighbour (two tracks).** `audit_ahead.py --patch 20_snare_wires --patch1 03_vibraphone --gate 200 --entries
  118700`: snare wires on track 0 struck at blocks 2, 34, 66; a vibraphone on track 1 struck at 18, 50, 82 and held.
  Verdict per block against the same tree at ENTRY 10,000.

| ENTRY 118,700 | track 0 (snare wires) | track 1 (vibraphone, 80 sounding blocks) | worst end |
|---|---|---|---|
| SAFE, rule off | 6 late, then silent | **80 clean** | 315,258 |
| SAFE, `aac0715` | the same, plus 2 crushed blocks at each later strike | **48 clean, 6 crushed, 26 late**: at each snare strike two crushed blocks, then the note runs late to its next strike | 316,244 |
| OFF, rule off | 54 crushed, 41 holes | 42 clean, 34 holes, 4 crushed | 324,187 |
| OFF, `aac0715` | the same | the same | 324,202 |

  At ENTRY 100,000 the two SAFE trees are equal block for block (both poor: the pair does not fit there either).
- **Severity:** sound. Not a unit risk (the frame ends where it did). It only shows for a patch whose strike cannot
  fit the frame at all; the bell after it is the commoner case and is fixed. But silence reads as "too much for the
  machine" and a tick on every step reads as a bug, and the tick now reaches a second track.
- **Fixes, smallest first; neither tried.**
  1. A strike block the deadline cut is silenced, as PROBE_SILENT already does for a cut block of a voice that was
     left out before it: the same zeroing, its condition widened to "or this block struck". About 6 instructions
     (some 36 bytes). The tick goes; the neighbour's two blocks stay, because the strike still runs to the deadline.
  2. To spare the neighbour the slot must remember that its last strike was cut: one bit beside the STRIKE tag, set
     in `gafters` on a struck block where KILLS moved, cleared where the strike completes. While it is set, the
     strike is expected at what the cut strike ran (the cost word DEAD_RAN already keeps), not at the capped record.
     To keep your bell alive the bit must not outlive the patch: clear it after two refused strikes, so a different
     patch is tried again on the third (a bell after a snare loses two notes at most; a snare that never fits ticks
     once in three, silenced by fix 1). About 14 instructions (some 84 bytes).
  The image has 4,761 bytes free on `aac0715` (`audit_image_room.py size`: 1,043,814 of 1,048,575); whether
  `fascia.asm`'s own span has them I did not check.
- **Scenes that would hold it:** the `fsingle` row above with the stricter count; and the two-track row with
  "track 1: every block clean or late, none crushed".
- **For the budget (direction 1):** this is the case stage 2 cannot steal its way out of. One voice, one track,
  a strike dearer than the frame's room. Admission needs the patch's own strike cost, and the slot's record cannot
  give it for a strike that never completes. What the cut strike ran before the deadline is a floor of that cost
  and is already measured; fix 2 is that idea at its smallest.

## F62. Render ahead: a note-off kept from a left-out block lands after the note struck next, and releases it. Sound and function (a note lost under load)

- **By reading (`ahead.py` `after()`, `guard.keep_triggers`):** when the guard leaves a slot's block out, `skipped()`
  keeps a note-off that came on it in KEPT_OFF, and `keep_triggers` gives it to the next frame unless that frame
  strikes the slot (v0.52: a note wins). `after()` moves a kept strike into the slot's next history frame, f + 1,
  but leaves KEPT_OFF where it is (its comment: "heard L blocks later at most"). A block the guard leaves out under
  render ahead is the slot's due block, f = m - L. So the note-off goes to the live frame m + 1 = f + L + 1, and any
  note struck in frames f + 1 to f + L is already in the history before it. The live frame's trigger word, the only
  thing "a note wins" looks at, does not hold that note.
- **Smallest reproduction:** new script `scripts/audit_ahead_koff.py` (the runner's `koff` scene with the busy
  frames, the note-off's block and the new note's block as options): one SILT voice bowed from block 2, K 1, the
  clock run 40 times fast in the busy frames, 120 blocks. Levels as `koff` prints them.

| tree | busy frames | note-off / new note at | bowed (40 to 49) | least, 80 to 110 | most, 100 to 110 |
|---|---|---|---|---|---|
| L 0 | 50, 51, 52 | 50 / 51 | 0.0491 | **0.0379** | **0.0516** (bowing) |
| L 2 | 50 | 50 / 51 | 0.0491 | 0.0378 | 0.0517 (bowing; no block left out at all) |
| L 2 | 50, 51, 52 | 50 / 51 | 0.0491 | **0.0198** | **0.0256** (released) |
| L 2 | 50, 51, 52 | 50 / 52 | 0.0491 | 0.0198 | 0.0256 (released) |
| L 2 | 50, 51, 52 | 50 / 50 (the same frame) | 0.0491 | 0.0198 | 0.0256 (released) |
| L 2 | 50, 51, 52 | 50 / none (the control) | 0.0491 | 0.0210 | 0.0253 (released) |

  In the L 2 rows the frame words show it: the due block 50 is left out in frame 52, KEPT_OFF is 0x1 at the start of
  frame 53, and the new note (struck in frame 51 or 52, rendered in frame 53 or 54) fades from there.
- **Who meets it:** a sequenced line whose note length reaches the next step puts the note-off in the next trig's
  frame or just before it, which is the third and fifth rows. It needs L + 1 busy frames in a row, which is F57's
  state (the backlog spent). SILT's default release is slow, so the scene shows a fade; a short release, or ORGAN,
  would lose the note outright (not measured). FASCIA mostly ignores note-offs (only a bounded voice fades), which
  is why `ahead2` and my vibraphone scenes are blind to it.
- **Fix, not tried:** `after()` already has the loop for it (`for k, word, sh in ((0, G.KEPT, 16),)`): give
  KEPT_OFF's bit to frame f + 1's W36 too, and drop it if f + 1's W32 holds the slot's trigger bit or the kept
  strike was just moved there (the note wins, as v0.52's rule). Where f + 1 is not yet recorded the words stay and
  `keep_triggers` applies the live rule, as today. About 9 instructions (some 54 bytes).
- **Test gap, same cause:** the gate's `koff` makes one busy frame (block 50). Under render ahead that frame is
  absorbed (row 2: no block left out), so `koff` passes without a kept note-off ever being made. It needs L + 1 busy
  frames: `audit_ahead_koff.py --busy 50,51,52` with `--note 50`, `51` and `52`, each asking what `koff` asks (never
  under a third of the first note's level through 80 to 110), is the scene.

## F63. Render ahead, `bfd37f7`'s machine-change fade: a stale block of the old voice after the fade, a note on the change's block lost, and no fade at all on a change to a stock machine. Sound and function

`scripts/audit_ahead_switch.py` with three new options: `--to strata` (the new machine is a walk machine), `--strike
N` (it is struck N - 1 blocks after the change), and a read of the slot's four ring blocks after every frame. One
glass-harmonica note held on track 4, the machine changed at block 30, K 1, SAFE, an empty frame, backlog 0
throughout. Peaks; the held note sits at its ceiling, 0.521.

**FASCIA to STRATA, no strike.** The ring entry for a frame is frame & 3; the frame count runs one ahead of the
runner's block number.

| after frame | entry 0 | entry 1 | entry 2 | entry 3 | the track at this frame (the runner's tap) |
|---|---|---|---|---|---|
| 29 | 0.521 | 0.433 | 0.195 | 0.521 | 0.521 |
| 30, the change | 0.521 | **0.427** (faded, 1 to 0.5) | **0.091** (faded, 0.5 to 0) | **0.521, not written** | 0.046 |
| 31 | 0 | 0.427 | 0.091 | 0.521 | 0.091 |
| 32 | 0 | 0 | 0.091 | 0.521 | **0.521** |
| 33 | 0 | 0 | 0 | 0.521 | 0 |
| 34 | 0 | 0 | 0 | 0 | 0 |

- The two banked blocks are faded as designed. The change frame's own block belongs in entry 3. Nothing writes it:
  it still holds the old voice's block from four frames earlier, and two frames after the change it is emitted
  whole. The listener gets the fade, then a 0.67 ms piece of the old note at full level, then silence. The backlog
  reads 0 at every frame's start, so the walk counted that block as rendered. I did not find by reading where its
  output goes; `ahead.DEBUG_LOG` on the change frame would show which pass takes the slot and with what frame.
  (The tap's 0.046 in the change frame is not the faded 0.427 either; I cannot say what that frame's tap reads for a
  track that has just become STRATA, so I rest nothing on it.)
- **A note struck on the change's block (`--strike 1`) never sounds:** the ring is the table above to the digit, all
  zeros from frame 33 on. Struck one block after the change (`--strike 2`) the note is there (first heard at frame
  34, 0.019, rising), and four blocks after (`--strike 5`) too. On L 0 the note struck on the change's block sounds
  from the next frame (0.019, 0.050, 0.079, ...). A pattern or kit change that changes a track's machine and
  strikes it on the same step is this case.
- **FASCIA to a stock machine:** the ring is faded in memory and never emitted (the slot is no longer a walk
  machine's, so no emit runs for it): the ring's four entries stay as the change left them for good. The track's
  output is bit for bit what `560f80b` gave before the fix: the old voice cut after its last emitted block. That is
  F11's click, as in v0.59, two blocks earlier. The same must hold for a change to CONTACT, CHORUS or PLATEAU (by
  reading: they take the `other` path too).
- **Severity:** sound (a full-level fragment is louder than the cut it replaced) and function (a lost note). On
  `arch/ahead` only; no release has it. Not a unit risk.
- **Fixes, not tried.**
  1. Find why the change frame's block does not reach the ring; that is both the stale block and the lost note.
  2. Whatever 1 finds, `reset_slot` should leave no old audio behind: zero the R - L ring entries it does not fade
     (frames m and m + 1). About 6 instructions (some 36 bytes).
  3. For a change to a machine that is not the walk's: add the ramp from the last emitted block's last sample
     (word 31 of the ring entry for frame m - L - 1) into the track's buffer on the change frame, added to what the
     new machine writes rather than stored over it. About 12 instructions (some 72 bytes). This is F11's fix for
     v0.59 too, with LASTS as the sample, and it does not skip the new machine's block (the reason
     `FADE_ON_CHANGE` was switched off).
- **Scenes that would hold it:** `audit_ahead_switch.py --to strata` asking that no block after the change's second
  has a peak over the block before it; `--to strata --strike 1` asking that the note is heard within L + 2 blocks;
  and the default (to a stock machine) asking that the step into the change's block is under the note's own slope,
  on a patch whose level at the cut is high (this one's is 0.018 of a 0.062 peak after stock's chain: a weak test).

## 4. The rest of `bfd37f7`, and the kept strike

- **F58, taken: holds.** The runner's `ahead2` on the L 0 tree: the three entries pass, "one busy frame at block
  40: every sounding block clean" **fails** (27 and 11 blocks not clean, worst end 369,193), the every-12 scene prints
  87 and 72. The step now tells the two trees apart.
- **F59 (i), taken:** by reading, right. After pass 1 (the other slots'), a frame past max(HARD, LIMIT) runs no
  further pass.
- **Word 4 OR'd:** by reading, right.
- **"A stamp mismatch or a zero stamp is tested at STRIKE_EST": one hole, by reading.** `slot()` compares the cost
  word's stamp with WHOLE's stamp. After a machine change both words still carry the old machine's stamp, and they
  are equal, so the new machine's first ahead block is tested on the old machine's WHOLE and a quarter: the case
  the fix was written for. (A light old voice lets a heavy new one start ahead where it does not fit; the guard's
  own test in `around()` reads GSTAMP and is right, so this costs a block left out in an ahead pass, not a late frame.) Smallest fix:
  `reset_slot` clears the slot's cost word and WHOLE, two stores (about 4 instructions).
- **A kept strike is carried up to KEEP_MAX (6) blocks, not once.** The reply to the DN2 mk2 auditor (lesson 3)
  says "carried once, never twice (KEPT_NOW, since v0.33)". `keep_struck` has counted to KEEP_MAX since v0.43, and
  it measures so: `audit_ahead.py --gate 32 --spike 34,35,36,37:300000` (ENTRY 100,000, four busy frames on a strike)
  starts the note two blocks late on L 2 and four blocks late on L 0, kept each block in between. The carry through
  the history keeps the count (word 4 becomes KEPT_NOW), so KEEP_MAX holds under render ahead too. The reply's
  sentence wants correcting before the other auditor builds on it.
- **Context for F57, same scenes:** after those four busy frames the held voice on the other track rests (REST_HOLD)
  on both trees, 15 blocks silent until its next strike. Render ahead saves the struck track two blocks of four; it
  does not change the rest. Known design; no new finding.

## 5. Direction 2: the words FSTRIKE_OWN now rests on

With the rule on, a FASCIA strike's expectation is one word, STRIKE[t], through `fascia_floor`. By reading:

- It cannot deadlock high: FSTRIKE_CAP holds it at FLOOR (108,000) whatever the word says, and a strike refused once
  is asked at half (54,000) on the next block. A poke would show one block's delay at most where 54,000 fits; I did
  not run it, since both bounds are constants.
- It can stay wrong low or stale: it is written only by a strike the deadline did not meet. A slot whose strikes are
  all cut keeps the record of the last patch that completed one, or the cap. That is F61. There is no fall and no
  rise on a cut; the word that does know (what the cut strike ran) is the cost word, which the rule no longer reads
  on a strike block.

## The owner's standing asks

1. **Carry proven fixes across:** nothing new has both passed the gate and held on a unit. No handoff drafted.
2. **Handoffs from DN2 mk2:** the v0.99 guard-lessons row is answered (correction 2; QA's ledger, last updated
   12-14 19:21, still says "no answer found"). The 12-05 "L2 tables" row has no answer that I can find in `docs/`
   on `main` or `arch/ahead` or in the bench: still open, one line would close it.
3. **S1 and S2:** neither has landed in RIFT (`DECISIONS.md`: S2 confirmed by reading, the fix planned after
   v0.60-t1; S1's soak waits for render ahead's gate). Nothing to compare yet.

## Tools and data

- `scripts/audit_ahead_koff.py` (new): F62's scene.
- `scripts/audit_ahead.py`: `--dump B0:B1` (each block's peak, reference and got, and which reference block it
  equals) and `--patch1 NAME` (track 1's own patch).
- `scripts/audit_ahead_switch.py`: `--to strata`, `--strike N`, and the slot's ring and backlog after every frame.
- `docs/audit/data/r23_*_aac0715.json` and `.log`: every run above (`fs_own_*` the tip, `fs_old_*` the rule off;
  `two_*`; `koff_*`; `sw_*`; `ah_*` the note-off scenes on FASCIA, which is where I learned FASCIA ignores them;
  `step_ahead2_L0`).
- The container was fresh: the SHARC bench rebuilt in about ten minutes (no ColdFire side). Three scratch worktrees, nothing
  of them committed; nothing built; one heavy job at a time; no helper agents.

## Where this pass stopped, and what comes next

- Findings F1 to F63. Undecided in `TAKEN-stability.md`: report 21's A1 (the falling return peak), F61 to F63.
- Not done, in order: F63's cause (a DEBUG_LOG tree, the change frame's passes); F62 on ORGAN and on a short SILT
  release; F61's two fixes tried; the same three scenes on `arch/ahead`'s tip (`feaf9f0` or later); report 22's
  leftovers (the low WHOLE poke where the mis-started block does not fit; Q1's trace of the walk's frame reads);
  then report 21's list; then the long task where the fifteenth report left it.

---

# Twenty-fourth report (2026-12-15, 12:20 ET on; `rc/v0.60` = `stab/v0.60` = `d36fe2b`, in its full gate while I measured)

A firing at about 12:20 ET, a minute after `d36fe2b` and the bench's "v0.60 on the gate"; no message reached this
session. Everything below is measured on `d36fe2b` (objects regenerated here: unchanged), GUARD SAFE unless a row says
OFF, K 1.3, TAIL 328,000, in the runner's `fsingle` driven by environment hooks I added in a scratch copy
(`docs/audit/data/r24_fsingle_hooks.diff`). Comparison trees: `3ea878b` (v0.59) and three scratch trials. Nothing built,
nothing committed outside `audit/stability`.

## No corrections this time

Nothing in reports 1 to 23 was contradicted by this pass. One number to carry: the image has **2,727 bytes free** on
`d36fe2b` (1,045,848 of 1,048,575; `audit_image_room.py ... size`), not the 4,761 report 23 gave for `aac0715`.

## The short version

1. **F64, unit-facing, in every release including v0.59 and in v0.60 as it stands. One late block makes the guard
   let the next blocks run late too, and stock's audio loop then loses its page for good.** The guard takes the frame's
   length from one block's start to the next and accepts any reading from 300,000 to 3,000,000 cycles. After a block
   that starts 0.6 frames late, LIMIT goes from 255,414 to 605,414 and HARD from 297,081 to 672,081; eight vibraphone
   tracks then run our part to 643,815 (305,148 past P - TAIL), and the next five blocks are 1.46, 1.37, 1.21, 1.11
   and 1.02 frames long. Fed to stock's own loop in RIFT's image, the single 1.6-frame block is recovered from; the
   same block followed by that series is not: one pass is skipped, the page word is one out, and every later block is
   written into the page being played, every track, until a power cycle. This is DN2 mk2's F30 feeding its F28
   (handoff `claude/HANDOFF-dn2mk2-to-rift-f28-page-slip-and-f30-2026-12-15.md`, 10:32 ET today, not yet answered),
   measured here on RIFT's code. **The band narrowed to DN2 mk2's 600,000..733,000 removes it: 0 bytes, two
   constants, tried.** DN2 mk2's page flip (about 7 instructions) removes the "until a power cycle" from every other
   overrun too.
2. **`d36fe2b` (FSTRIKE_SAME with the choice-option fingerprint) does what it says.** The bell after snare wires: 7
   of 7. Snare wires on every strike at 118,700: silent, no cut piece. A load that eases (118,700 for 26 blocks,
   then 100,000): the snare is back on the first block that has room, as v0.59. GUARD OFF: every note.
3. **F65, sound; not a regression. Two patches by turns on one track (snare wires, bell, snare wires, ...) at
   118,700: every bell plays, every snare strike is struck and cut (KILLS +1 a strike, a block at 0.326 then
   0.011).** v0.59 plays nothing at all in that scene, so v0.60 is better; but it is F61's tick again by another
   road, and the fingerprint cannot stop it: the snare is "the patch last cut", so it is asked what v0.59 asked,
   the slot's last cost grown, and that cost is the bell's.
4. **CUTFP never clears, and a poke shows what that can do (direction 2).** With CUTFP[0] forced to the bell's
   fingerprint after the snare's cut, the bell is locked out for the whole run, 0 of 7: v0.59's fault exactly. I did
   not reach that state without the poke (the bell is never cut by its own weight); a middle-weight patch could.
5. **Two trials of "the cut patch keeps its own cost" (+40 bytes), neither the fix.** Trial 1 takes the alternating
   scene from 6 cut blocks to 2 and leaves the other rows as they are, but does not help the poke. Trial 2 recovers
   from the poke in two notes but makes the lone snare tick 3 notes in 11. The data is below for stage 2's design.

## F64. One late block raises LIMIT and HARD for the blocks after it, they run over a frame, and the output page slips until a power cycle. Unit-facing (recoverable: a power cycle; nothing is written anywhere); every release; measured in two halves

**What the code does.** `guard.entry` (in `perc.asm`): P = MARK0 - the last MARK0, taken if
`PERIOD_MIN <= P <= PERIOD_MAX`, which is 300,000..3,000,000 (0.45 to 4.5 frames). LIMIT = min(0.6 P, max(P - TAIL
- P/8, P/4)) and HARD = max(LIMIT, P - TAIL - P/16) follow from it. A block that starts late is a long P, so the
guard believes the frame is long and gives our voices the difference.

**Smallest reproduction (the DSP's own code, `d36fe2b`, SAFE).** `fsingle` with eight tracks of FASCIA's vibraphone
struck every 8 blocks, ENTRY 118,700; block 20 starts 0.6 frames late (`FS_LATE=20:0.6`: MARK0 and the clock moved
on by 400,000 once, whatever the cause). `FS_CLOSED=1` then starts each block where the one before ended: late by
max(0, our end + TAIL - P).

| block | P the guard read | LIMIT | HARD | our part ended (P - TAIL is 338,667) | the block's length |
|---|---|---|---|---|---|
| 19 (before) | 666,667 | 255,414 | 297,081 | 243,943 | 1.00 |
| 20 (starts 0.6 late) | 1,066,667 | 605,414 | 672,081 | **643,815** | **1.46** |
| 21 | 971,815 | 522,419 | 583,157 | 584,220 | 1.37 |
| 22 | 912,220 | 470,273 | 527,287 | 475,254 | 1.21 |
| 23 | 803,254 | 374,928 | 425,131 | 411,543 | 1.11 |
| 24 | 739,543 | 319,181 | 365,402 | 350,545 | 1.02 |
| 25 | 678,545 | 265,807 | 308,216 | 289,553 | 1.00 |

| scene, SAFE, ENTRY 118,700 | blocks over a frame after the late one | our worst end |
|---|---|---|
| eight vibraphones, no late block (control) | 0 | 312,999 |
| eight vibraphones, block 20 0.6 late | **5** (1.46 1.37 1.21 1.11 1.02) | 643,815 |
| eight vibraphones, block 20 0.2 late | 2 (1.08 1.02) | 394,721 |
| four snare wires (silent at this entry), no late block | 0 | 315,882 |
| four snare wires, block 20 0.6 late | 3 (1.42 1.21 1.14); the four tracks, refused until then, all start | 619,417 |
| eight vibraphones, block 20 0.6 late, **GUARD OFF** (its control, no late block: 0, 311,883) | **5** (1.48 1.35 1.20 1.11 1.02) | 655,978 |
| eight vibraphones, block 20 0.6 late, **v0.59 (`3ea878b`)** | **5** (1.45 1.36 1.20 1.10 1.01) | 638,490 |
| eight vibraphones, block 20 0.6 late, **the band 600,000..733,000 (trial)** | **0** | 312,999 |
| four snare wires, block 20 0.6 late, the band (trial) | **0**; still silent | 315,882 |

**The second half: stock's loop, in RIFT's image.** `scripts/audit_page_slip.py` is DN2 mk2's gate script
(`sharc_page_slip.py`, `ac2dc55d`) with a `--loads` option; it runs stock's audio task loop (sw 0x1c9fe7) against
the codec's two pages with the block lengths given, then twelve normal blocks. RIFT's image behaves as stock's in
all eight of DN2 mk2's scenes (one block of 2.2 frames slips, twelve of 1.10 slip), so F28 is RIFT's too. With the
series measured above:

| blocks (frames), then normal | passes skipped | afterwards each block writes |
|---|---|---|
| 1.6 alone | 0 | the page not being played (right) |
| 1.6, then 1.458 1.368 1.205 1.109 1.018 (eight vibraphones) | 1 | **the page being played, and it stays** |
| 1.6, then 1.421 1.211 1.144 (four snare wires) | 1 | **the page being played, and it stays** |
| 1.2 alone; 1.2, then 1.084 1.024; 1.4 alone; 1.8 alone | 0 | right |

So a late block that stock alone absorbs becomes the slip through our guard, when RIFT voices are waiting for room
(a busy project: the case the fades and the lost notes come from).

**What I did not measure, said plainly.** The two halves are joined by a model, not by one run: the runner has no
codec and no stock tail, so a block's length is "our end + a constant TAIL", and the first late block is given, not
produced. How often a unit sees a block start 0.6 frames late I do not know; anything outside our deadline can make
one (stock's own work on a pattern or project change, a sample operation, one of the uncovered stretches of F36 and
F40). The slipped state itself I have not heard; DN2 mk2's auditor describes it as every track torn, "8-bit". One
RIFT report in the bench reads like it (a GUARD OFF recording, `feedback/2026-11-30`); not checked.

**Severity.** Unit-facing by the measure this audit has used since F1 (audio wrong until a power cycle). Nothing is
written to flash and a power cycle clears it. It is not new in v0.60 and v0.60 does not make it worse, so it is no
reason to stop v0.60's gate; it is a reason for v0.61 to be this.

**Fixes, both small.**
1. **The band: `PERIOD_MIN, PERIOD_MAX = 600_000, 733_000`** (DN2 mk2 v1.06's). A reading outside it keeps the last
   frame's P, LIMIT, HARD and TAIL (`entry`'s `keep` path, already there). **0 bytes**: `perc.asm` regenerates with
   the same 2,365 instructions, two literals changed; no other object changes
   (`docs/audit/data/r24_period_band_trial.diff`). Tried: the rows above; the bell after snare wires still 7 of 7.
   One thing to check on a unit before trusting it: that a real frame reads inside the band (the FUNC line's
   numbers say P is 666,667; before the first good reading LIMIT is LIMIT_DEFAULT, 400,000, as today).
2. **DN2 mk2's page flip on a skipped pass** (their `2514a0c2`: the jump at sw 0x1c9ff1 retargeted to about 7
   instructions that toggle DM(0x268a38) and go back to the loop; some 42 bytes and a home of RIFT's own choosing).
   RIFT's sample machines read the page word already (`smp.asm`), so the memmap entry exists in spirit. This is the
   one that takes "until a power cycle" off F1, F23, F29, F30, F36 and F40 as well: an overrun then costs the
   blocks it covers and nothing after.

**Scenes that would hold it.** (a) `fsingle`'s eight-vibraphone row with one block 0.6 late and the closed timing:
no block after it over a frame, our part under P - TAIL on every block but the late one's own; control, today's
band: 5 blocks. (b) DN2 mk2's `pageslip` part as it is, on RIFT's image, with the build's flip. (c) DN2 mk2's
`lateguard`: one 1.6-frame block, LIMIT must not rise.

## 2. `d36fe2b` checked (FSTRIKE_OWN, FSTRIKE_SAME, the choice-option fingerprint)

| scene, one FASCIA track, strikes every 8 blocks | v0.59 `3ea878b` | v0.60 `d36fe2b` |
|---|---|---|
| snare wires first, then the bell, ENTRY 118,700, SAFE | 0 of 7 (report 23) | **7 of 7**, worst end 311,526 |
| snare wires on every strike, 118,700, SAFE, 96 blocks | silent | silent, 0 cut pieces, KILLS 1 (the first strike) |
| the same, **GUARD OFF** | not run | every note sounds, each cut once on its strike (KILLS 8, as report 23 found), worst end 312,556 |
| snare wires every strike; 118,700 for blocks 0 to 25, then 100,000 | back at block 26, 9 of 11 | **the same**: back at block 26, 9 of 11 |
| the bell on every strike; one frame at 300,000 on its first strike | not run | refused that block, kept, starts the next: 8 of 8 |
| the bell on every strike; blocks 10 to 40 at 200,000, then 118,700 | not run | left out through the busy stretch (no kill), back at block 42, every note after |
| snare wires and the bell by turns, 100,000 | not run | 11 of 11, no kill |

The fingerprint reads as designed: the bell 0x11c020, snare wires 0x40482a, FASCIA slots only. Of the thirty
audition patches twenty-five have their own; the ones that share are light patches of one family (vibraphone,
marimba and the swell; plonk, tabla and the tuned kick; the bell and the wind chimes), so no heavy patch hides
behind a light one's fingerprint there. Recovery when the load eases is as v0.59's, so FSTRIKE_SAME adds no
deadlock on the path it was built for. The words sit in memory the runner's start shows as zero.

## F65. Two patches by turns on one track: the heavy one is struck and cut on every one of its strikes. Sound; SAFE; better than v0.59, which plays neither

- **Smallest reproduction:** `FS_HEAVY=118700 FS_ALT=1 FS_NB=96` (snare wires on strikes 0, 2, 4, ...; the bell on
  1, 3, 5, ...; a sound lock on alternate steps is the musical case).

| ENTRY 118,700, SAFE, 96 blocks | the bell's 6 notes | the snare's 5 later strikes | KILLS |
|---|---|---|---|
| v0.59 `3ea878b` | **none** | none: the track is silent for the whole run | 1 |
| v0.60 `d36fe2b` | all 6 | **each struck and cut**: a block at 0.326 (the clean attack is 0.521), one at 0.011, then nothing | **6** |
| trial 1 (below) | all 6 | silent, but for one retry (block 40) | 2 |

- **Why.** At a snare strike the slot's fingerprint equals CUTFP (snare wires was the patch last cut), so the
  strike is asked v0.59's figure: max(the slot's last cost grown, the record). The last cost is now the bell's
  (69,728, grown 87,160) and the record the bell's strike. Both fit; the snare starts; its second block, the dearest
  (159,064 where it fits at 100,000, against 115,000 for the strike block), does not; the deadline cuts it. FSTRIKE_SAME
  can only choose between two figures, and for this strike neither is the snare's.
- **A second thing the numbers show.** For both patches the block after the strike is the dearest: the bell 98,930
  against about 70,000, snare wires 159,064 against about 115,000. The strike's record (STRIKE[t]) holds the strike
  block only. A note that fits on its strike block and not on its second is the tick in every form it has taken
  (F61, this). A record of max(strike block, the block after) would refuse such a note before it sounds.
- **The neighbour:** not run in this scene; F61's measurement (two crushed blocks of a held voice on another track
  at each cut strike) should carry over, since the cut is the same.
- **Severity:** sound. Not a unit risk (worst end 312,554). Not a reason to hold v0.60: v0.59 is silent here.
- **Scene that would hold it:** `fsingle` "two patches by turns": KILLS rises by at most 1 after the first strike;
  every bell note starts.

## 4. CUTFP has no way down (direction 2), and two trials

**The poke.** `FS_HEAVY=118700 FS_POKE=CUTFP:6:0x11c020`: snare wires struck and cut at block 2, CUTFP[0] forced to
the bell's fingerprint before block 6, the bell from block 10.

| tree, SAFE, ENTRY 118,700 | bell notes started | |
|---|---|---|
| `d36fe2b` | **0 of 7**, silent to the end of the run | v0.59's lock-out: the bell reads as "the patch last cut" and is asked the cut snare's cost grown |
| trial 1 | 0 of 7 | |
| trial 2 (96 blocks) | 9 of 11: the first two lost, then every note | CUTC eases 1/32 a block asked |

CUTFP is written on a FASCIA kill and never cleared or aged. For the state the poke stands for, the slot must have
last cut the light patch and then hold a heavier voice's cost without that voice being cut. The bell cannot get
there by its own weight (its strike is under the capped record), so I did not reproduce it without the poke; a
patch whose strike is over FLOOR (the bowed ones, glass harmonica) is cut on a first strike in a tight frame and
could. Smallest repair inside today's rule: clear CUTFP[t] when a strike on the slot runs its first two blocks
uncut (about 8 instructions), so "the patch last cut" cannot outlive a patch that has since played.

**The trials** (`docs/audit/data/r24_cutc_trial1.diff`, `r24_cutc_trial2.diff`; +9 instructions, +40 bytes in
`fascia.asm`; sixteen words after FPW at 0x200a7444, which the footprint review shows unused, not otherwise checked):
on a FASCIA kill, CUTC[t] = the cost the cut block was charged; a strike of the patch last cut is asked
max(X, CUTC[t]), and CUTC[t] loses 1/32 on each block it is asked. Trial 1: X is today's figure (the slot's last
cost grown). Trial 2: X is the strike's own record.

| scene, SAFE, 118,700 | `d36fe2b` | trial 1 | trial 2 |
|---|---|---|---|
| snare first, then the bell | 7 of 7 | 7 of 7 | 7 of 7 |
| snare on every strike, 96 blocks | silent, KILLS 1 | silent, KILLS 1 | **3 ticks in 11 notes** (a retry each time CUTC has eased) |
| two patches by turns, 96 blocks: KILLS | 6 | **2** | 2 |
| 118,700 then 100,000 from block 26: snare back at | 26 | 26 | 44 (a retry's cut at block 23 sets it back) |
| the poke above | 0 of 7 | 0 of 7 | 9 of 11 |

Neither is the fix. Trial 1 is harmless and takes most of F65's ticks but leaves the poke; trial 2 trades the
lock-out for a periodic tick, which is what the release review refused in F61. What both say for stage 2: the
figure a strike needs is the patch's own dearest early block, kept per fingerprint and learned where the patch
completes (at 100,000 the snare's is 159,064, a number the slot had and threw away at FSTRIKE_CAP's 108,000); a
cut gives only "more than this". With that figure the snare is refused silently at 118,700 for as long as the
entry stays there, admitted at 100,000, and no easing is needed, so nothing ticks and nothing deadlocks.

## The owner's standing asks

1. **Carry proven fixes across:** nothing of RIFT's has both passed the gate and held on a unit since the last
   pass (v0.60 is in its gate). No handoff drafted.
2. **Handoffs from DN2 mk2:** the F28/F30 handoff of today (10:32 ET) has no answer yet; F64 above is RIFT's
   measurement for it, and the answer I would give is "take both". QA's ledger (last updated 12-14 19:21) still
   shows the 12-05 "L2 tables" row open. `claude/HANDOFF-dn2mk2-to-stability-auditor-v106-table-floor-2026-12-15.md`
   is addressed to DN2 mk2's audit passes, not this task; not taken up here.
3. **S1 and S2:** neither has landed in RIFT. Nothing to compare.

## Tools and data

- `scripts/audit_page_slip.py`: DN2 mk2's `sharc_page_slip.py` for RIFT's image, with `--loads`.
- `docs/audit/data/r24_fsingle_hooks.diff`: the hooks for `scripts/sharc_waverider_m5.py` at `d36fe2b`
  (`FS_SPIKE`, `FS_POKE`, `FS_ALT`, `FS_NOTES`, `FS_TRACKS`, `FS_LATE`, `FS_CLOSED`, `FS_DT`; every block's COST,
  WHOLE, CUTFP, FPW, KEPT, PERIOD, LIMIT, HARD under `FS_DEBUG`).
- `docs/audit/data/r24_*.log`: every run above, the command in each file's first line; `r24_pageslip_*.log`.
- `docs/audit/data/r24_period_band_trial.diff`, `r24_cutc_trial1.diff`, `r24_cutc_trial2.diff`: the three trials.
- The container was fresh: the SHARC bench rebuilt in about ten minutes (no ColdFire side). Scratch worktrees at
  `d36fe2b` (four) and `3ea878b`; nothing of them committed; one runner at a time; no helper agents.

## Where this pass stopped, and what comes next

- Findings F1 to F65. Undecided in `TAKEN-stability.md`: report 21's A1, F62 and F63 (render ahead, parked with
  it), F64, F65. F61 was decided in `TAKEN-v0.60.md` (G-B1).
- Not done, in order: F64 with a first late block the DSP makes itself (a scene with stock's tail run, not given),
  and the same on GUARD LOOSE; the two-block strike record tried (F65's second point); CUTFP's clear tried; F65
  with a held voice on a second track; then report 23's list for render ahead when `arch/ahead` moves again (F63's
  cause, F62 on ORGAN); then direction 3 and the long task where the fifteenth report left it.

---

# Twenty-fifth report (2026-12-15, the 13:48 ET firing; `stab/v0.60` = `rc/v0.60`: `d36fe2b` at the start, `926f103` from 14:38 ET)

A scheduled firing, no message. Since the twenty-fourth report: the laptop's full gate of v0.60 at `d36fe2b`
**failed at 12:44 ET in the SHARC runner's `stress` part** (scene C at 0.802 of the frame against the check's 0.8);
the bench's QA assessment and a DN2 mk2 handoff (sample output guard) at 13:43; then, while this pass was
measuring, the build session's fix `926f103` (14:38 ET) and its second gate run. Everything below is GUARD SAFE
(the runner's `stress` runs at the default), on the commits each table names, memory clock scale 0.9 as the gate
runs it. Comparison trees: `3ea878b` (v0.59) and one scratch trial. Nothing built, nothing committed outside
`audit/stability`.

## No corrections this time

Nothing in reports 1 to 24 was contradicted. One number to carry: the image has **2,655 bytes free** on `926f103`
(1,045,920 of 1,048,575; `audit_image_room.py ... size`), 72 fewer than `d36fe2b`.

## The short version

1. **`926f103` holds here: `stress` passes** (C 0.794, E 0.633, G 0.719; `d36fe2b` here: C 0.802, FAIL, as on the
   laptop). Its objects regenerate unchanged. I had built the same change as a trial before it appeared (the
   fingerprint on a strike block only, kept per slot; +34 bytes); on that trial the whole of `fsingle` passes
   (every row, 1,137 s). I did not run `fsingle` again on `926f103` itself.
2. **Why the gate failed, measured.** Two things, both from v0.60's strike rule. (i) `d36fe2b` computed the panel
   fingerprint on every FASCIA slot on every block: **379 cycles a slot a block**, 6,058 to 6,077 for sixteen
   (0.9 % of the frame), from block 0, on slots left out too. (ii) With every control random, every strike is
   "a patch other than the one last cut", so FSTRIKE_OWN starts it at its own record and the deadline cuts it:
   the last three blocks of scene C are all cut blocks in v0.60, where v0.59 cut one and kept two. `926f103`
   removes (i). (ii) is F65's mechanism in its widest form and is still there.
3. **F66, test gap, the gate's own: `stress` reads the last block only.** v0.59 passed with 0.545 on its last
   block while its worst block was 0.794 (529,248 of 533,334 allowed: 4,086 cycles to spare, never looked at).
   `926f103` passes at 0.794 on the last block; its worst block is **0.804** (535,719). The same tree run for 18
   blocks instead of 20 would end on that block and fail.
4. **F67, function, every release, an extreme scene: after a cut, the slots still to come are walked past HARD,
   and with sixteen walk slots our part ends past P - TAIL.** Scene C with a unit's tail given (328,000): our end
   reaches 345,703 on v0.59, 351,780 on `d36fe2b`, 346,462 on `926f103`, against P - TAIL = 338,747. HARD keeps
   P/16 = 41,667 for what follows a cut; here what follows takes 48,600 to 54,700. Not a unit risk by anything
   measured (1 to 2 % of a frame, single blocks). No scene asserts "ends by P - TAIL" with more than one walk slot
   behind a cut.
5. **The DN2 mk2 sample-output-guard handoff:** the build session answered it at 14:09 (the bench's TAKEN of
   12-15: RIFT already has one). I read the same code and agree; one difference left unmeasured (below).

## 1. `926f103` checked, and the gate's failure reproduced

`scripts/sharc_waverider_m5.py --steps stress`, SAFE, scale 0.9. "end / P" is what the check reads (the last block).

| tree | C | E | G | the check (0.8) | C's worst block | C's per-block cost before any voice is left out (block 0's end) |
|---|---|---|---|---|---|---|
| v0.59 `3ea878b` (scene C only) | 0.545 | not run | not run | pass | 529,248 (0.794) | 378,857 |
| v0.60 `d36fe2b` | **0.802** | 0.641 | 0.726 | **FAIL** (the laptop's result) | 540,765 (0.811) | 384,915 |
| trial (`r25_fp_lazy_trial.diff` on `d36fe2b`) | 0.794 | 0.633 | 0.719 | pass | 535,685 (0.804) | 379,457 |
| v0.60 `926f103` | 0.794 | 0.633 | 0.719 | pass | 535,719 (0.804) | not printed apart |

Scene C block by block (our end after MARK0; HARD 500,001 and LIMIT 401,040, no tail measured in this scene):

| block | v0.59 `3ea878b` | `d36fe2b` | `926f103` |
|---|---|---|---|
| 0 | 378,857 | 384,915 | (trial 379,457) |
| 11 (cut) | 526,209 | 532,287 | 526,855 |
| 13 (cut) | 529,248 | 535,325 | 529,894 |
| 15 | 360,976 (kept) | 367,034 (kept) | 361,604 (kept) |
| 16 (cut) | 525,308 | 529,955 | 524,909 |
| 17 | 365,313 (kept) | **540,765 (cut)** | **535,719 (cut)** |
| 18 | 363,936 (kept) | 536,786 (cut) | 531,740 (cut) |
| 19, the one the check reads | 363,576 -> 0.545 | 534,676 -> 0.802 | 529,630 -> 0.794 |

(Row 19 is the run's final figure; rows 0 to 18 are read at the next block's entry. KILLS by block 18's end: 5, 7, 7.)

- **(i) the fingerprint's cost.** `fascia.program.panel_fp` ran before `G.around` on every FASCIA slot, struck or
  not, left out or not: twelve control reads and six float conversions. The difference between `d36fe2b` and
  v0.59 is 6,058 on block 0 and 6,077 on the cut blocks. `926f103` computes it only on a block that strikes the
  slot and keeps it per slot (SFP[t]); the difference to v0.59 falls to about 600 a block in this scene.
- **(ii) more cut blocks.** Blocks 17 and 18: v0.59 refused the strike and kept the note (KEPT set, our end
  about 364,000). v0.60 starts it and the deadline ends it (KILLS +1 a block, our end 30,000 to 41,000 past HARD).
  Every block's panel is new, so no strike is ever "the patch last cut". This is F61/F65's tick with a different
  patch on every strike. I do not count it as a new finding; it is one more row for stage 2's design (a strike
  needs the patch's own dearest early block, report 24, section 4).
- **`926f103` by reading.** `own()` still reads FPW, which is fresh on a strike block (the only block `own()`
  runs on). A cut copies SFP[t], the patch the voice was struck with, so a knob moved during the note no longer
  changes what "the patch last cut" is; that is the better meaning. A voice cut before any strike on its slot has
  SFP 0 and so CUTFP 0, which is also the fingerprint of a real panel (all six choices at their first option, six
  stages off): that patch would then be asked v0.59's figure on that slot. Harmless (the cautious side), not run.
  CUTFP still never clears (report 24, section 4).

## F66. `stress` (and every check built like it) reads the last block's end only. Test gap; the gate; SAFE

- **What the code does.** `step_rstress`'s `scenario()` reads `G.OURS_END - G.MARK0` once, from the final state.
  The check "our voices done by 0.8 of the frame" is that one block.
- **Measured.** The table above: v0.59 0.545 read, 0.794 worst; `926f103` 0.794 read, **0.804 worst** (block 17).
  Which block is last is chance: the random panels are the same on every run, so 18 blocks instead of 20 ends on
  block 17 and fails on the tree that now passes.
- **Smallest reproduction:** `RS_DEBUG=1 RS_ONLYC=1` with `docs/audit/data/r25_rstress_hooks.diff` (prints every
  block's end at the next block's entry); `r25_stressC_*.log`.
- **Fix (the runner only, 0 DSP bytes):** keep the maximum over the blocks (the scene's own `at_perc` hook can
  read the last block's end before it pokes MARK0, as the diff does) and check that. Then choose the line with
  the worst block in view: 0.8 fails `926f103` (0.804); HARD + P/16 (0.8125 here, the room HARD keeps) passes
  v0.59 and `926f103` and passes `d36fe2b` by 902 cycles. The other steps with the same shape (`our_end_over_P`
  from the final state: the runner's lines 4857, 6034, 8709, 10065, 10272, 10333 at `d36fe2b`) I did not check
  one by one.
- **Severity:** test gap. It is why v0.59's 4,086 cycles of room in this scene were never seen, and why 379
  cycles a slot turned up as a gate failure only when the last block happened to be a cut one.

## F67. After a cut, the slots still to come are walked past HARD; with sixteen walk slots our part ends past P - TAIL. Function; SAFE; every release; an extreme scene

- **Smallest reproduction:** scene C with the tail given: `RS_TAIL=328000 RS_DEBUG=1 RS_ONLYC=1 RS_NB=8` (the
  hook pokes TAIL at each entry, so LIMIT is 255,414 and HARD 297,081, the unit-like figures of `fsingle`).

| block (sixteen FASCIA slots, one struck a block) | v0.59 `3ea878b` | `d36fe2b` | `926f103` | |
|---|---|---|---|---|
| 0: track 0 struck, cut, 15 slots behind it | 328,811 | 333,449 | 328,131 | under P - TAIL (338,747) |
| 1: track 1 struck, cut, 14 behind | **345,464** | **351,541** | **346,225** | past it by 6,717 / 12,794 / 7,478 |
| 2: track 2 struck, cut, 13 behind | **345,703** | **351,780** | **346,462** | past it by 6,956 / 13,033 / 7,715 |
| 3: strike refused, kept | 191,013 | 197,071 | 191,756 | |
| 4: struck, cut | 333,685 | 339,779 (past by 1,032) | 334,848 | |

  Past HARD (297,081): 48,600 on v0.59, 54,700 on `d36fe2b`, 49,400 on `926f103`, where HARD keeps 41,667.
- **What it is made of, as far as I got.** The struck voice is charged about 205,000 to 208,000 on its strike
  block (a random panel; the cost word after the cut) and is ended by the deadline. Then every slot after it in
  the walk takes the guard's left-out path (SKIPS +15 a block). In `d36fe2b` each of those also computed its
  fingerprint first, which is the 6,000 between the columns. I have not split the cut's own lateness from the
  left-out path's cost per slot. `fsingle` (one track, nothing behind the cut) ends 14,500 past HARD at worst, so
  the fifteen slots behind account for most of the rest: about 2,000 a slot by that subtraction, an estimate, not
  a measurement.
- **Harness limits, plainly.** TAIL is poked, not measured; stock's part before ours is the runner's (about 39,000
  to 41,000 cycles at our entry); the scene moves every control of sixteen tracks every block, which no player
  does. Two runs of the v0.59 tree differed by up to 1,324 cycles on a block's end in this scene (328,811 and
  327,487 on block 0) and I did not find why; the other trees repeated to within 30. The differences between
  trees above are larger than that.
- **Why it is still worth a line.** What a player can reach is the part that does not depend on the random
  panels: one voice cut by its deadline with many walk slots after it. `fsingle` asserts "our part ends by
  P - TAIL on every block" with one track. `fstress` has sixteen but I did not read whether it asserts the same
  with a tail. If the left-out path really costs about 2,000 a slot, HARD's P/16 is used up by a cut with about
  thirteen slots behind it.
- **Severity:** function. Not a unit risk on what is measured: single blocks 1 to 2 % of a frame over. By F64's
  figures that moves LIMIT about 11,000 for one block; I did not run the page-slip model on it.
- **Fix, not sized.** Two shapes: the left-out path made shorter for slots reached after a cut this block (they
  need the fade and the count, nothing else); or HARD taken earlier by what the slots still to come will cost.
  Either needs the per-slot figure first, so I give no byte cost yet. `926f103` already took 379 a slot off.
- **Scene that would hold it:** scene C (or `fstress`) with the tail given and the check "every block ends by
  P - TAIL", read on every block (F66).

## The owner's standing asks

1. **Carry proven fixes across:** nothing of RIFT's has both passed the gate and held on a unit since the last
   pass (v0.60 is in its second gate run). No handoff drafted.
2. **Handoffs from DN2 mk2:**
   - Sample output guard (QA's draft of 13:43 today): the build session answered it in the bench at 14:09
     (RIFT already has one). Read here too: `fascia.program.sanitize` zeroes the block and restarts the voice of
     any slot our code wrote, the sample machines included since F10 (v0.57), on a sample that is not finite or
     is 64 or more; DN2 mk2's 190,000 is caught. One difference: DN2 mk2 holds a runaway to 8, RIFT lets
     anything under 64 (+36 dBFS) through to stock's delay, reverb and master. Whether stock's chain keeps
     damage from a block between 8 and 64 is not measured on either firmware as far as I can see.
   - F28/F30 (page slip, 10:32 today): still no reply doc; F64 is RIFT's measurement for it.
   - The 12-05 "L2 tables" row: still open in QA's ledger.
3. **S1 and S2:** neither has landed in RIFT. Nothing to compare.

## Tools and data

- `docs/audit/data/r25_rstress_hooks.diff`: hooks for `step_rstress` (`RS_DEBUG`, `RS_ONLYC`, `RS_NB`, `RS_TAIL`,
  `RS_COSTS`); applies at `3ea878b`, `d36fe2b` and `926f103`.
- `docs/audit/data/r25_fp_lazy_trial.diff`: the trial (source only; superseded by `926f103`, kept for the record).
- `docs/audit/data/r25_*.log`: every run above, trimmed to the lines read.
- The container was fresh: the SHARC bench rebuilt in about ten minutes from the bench's new
  `emulator/bundles/` (no clone of the emulators' own repositories needed) and the owner's stock files, sha256
  checked. Scratch worktrees at `d36fe2b` then `926f103`, and `3ea878b`; nothing of them committed; one runner at
  a time; no helper agents.

## Where this pass stopped, and what comes next

- Findings F1 to F67. Undecided in `TAKEN-stability.md`: report 21's A1, F62 and F63 (render ahead, parked with
  it), F64, F65, F66, F67 (seven).
- Not done, in order: F67's split (the cut's lateness against the left-out path per slot, by the cost words and
  a scene with one cut and N idle walk slots, N = 0, 4, 8, 15; then whether `fstress` asserts P - TAIL); F66's
  other steps read one by one; then the twenty-fourth report's list unchanged (F64 with a late block the DSP
  makes itself and on LOOSE; the two-block strike record; CUTFP's clear; F65 beside a held voice); then report
  23's list when `arch/ahead` moves; then direction 3 and the long task where the fifteenth report left it.

---

# Twenty-sixth report (2026-12-15, the 19:18 ET firing; `stab/v0.60` at `b564313`; `cal/timing` at `d9571bc`, the calibration test build's source)

A scheduled firing, no message. Since the twenty-fifth report: `b564313` on `stab/v0.60` (`TAKEN-stability.md`:
reports 21 to 25's open items decided; no code); the new branch `cal/timing` (`47575cf`, `d1d738b`, `d9571bc`:
TIMING, sample link 13, VERSION 0.60-t1) with `docs/calibration.md`, and its page `calibrate.html` on the DN2 mk2
site (`73cf8ec`); `perf/driven` (`c42c0ce`, `881b858`; not read this pass); the laptop's second full gate of v0.60
(`926f103`) at 61 of 75 steps when I looked. No reply doc, no question put to me.

This pass went to the calibration build, because it is the next thing to reach the owner's unit, F64's decision
waits on its figures, and every limit the guard has will be re-fitted from what it returns. Runner figures below
are GUARD SAFE (`audit_post.py --gmode 0`), K 1, on `d9571bc`, whose DSP source and objects are those of `926f103`
(the diff over `csrc/waverider/sharc`, `src/dnfw/perc`, `fascia`, `sampler` is empty). Nothing built; nothing
committed outside `audit/stability`.

## No corrections this time

Nothing in reports 1 to 25 was contradicted. The backlog is empty: every finding to F67 has a decision.

## The short version

1. **`cal/timing` changes no DSP code and I found no unit risk in it.** TIMING (cmd 40) writes three ColdFire
   arrays and the reply buffer, nothing else; the reply is 104 of `rp`'s 132 bytes; every SAFE figure measured on
   `926f103` holds for this build's DSP. By reading only: the ColdFire emulator is not set up here, and the gate's
   `link16` scene is what checks the reply.
2. **F68, measurement gap: TIMING keeps a running largest for the slots' costs only.** The skip mask, the worst
   headroom and the load are per packet on the DSP (each idle packet clears or restarts them), the ColdFire keeps
   the last packet, and the page asks about every 100 ms: about one packet in 150 is seen. A scene's
   `headroom_min` and `skips` are a 0.7 % sample. Those are the two figures Q-R-13 and F64 need from the unit.
   ColdFire and page only, 0 DSP bytes.
3. **F69, the page's first check picks the wrong slot in the emulator's own cost model.** "Which channel plays
   which track" takes the slot with the largest cost since the poll before the note, not the slot that rose.
   FASCIA's vibraphone rings for 4.9 s after a 220 ms note at 35,622 cycles a block; SILT's strike is 33,700.
   SPALL's starting sound costs about 8,200. So channel 3's note (and by 5 %, channel 2's) reads as slot 0, track
   3 gets no channel, and the page stops at "Tracks 1-4" on a correct setup. SILT's margin is small enough to go
   either way on the unit; SPALL's is a factor of four. Page only.
4. **F70, a cost word that never falls (direction 2), and TIMING cannot tell whose it is.** A slot's walk cost
   word is only rewritten while the slot is a walk machine's. Poke test: 0x00BEEF on a slot that is on a stock
   machine stays for every block run; on an idle FASCIA slot it is rewritten on the next block. A slot is a
   voice, not a track (report 14), so FASCIA's notes move onto slots that later carry stock voices, and those
   slots go on reporting FASCIA's last cost. TIMING does not return the slots' machines. ColdFire only, 0 DSP bytes.
5. **F71, the scenes overlap.** Gaps of 0.9 to 1.8 s between notes; the vibraphone's voice lives 4.2 to 4.9 s
   after its note-off (the model, the page's own notes), SILT's slot 435 to 502 ms (the runner), STRATA's until
   the track is quiet for 1 s. A scene replayed in the runner "from the same starting sounds" starts from
   silence; the unit did not. Page only: wait for the slots to come back to their idle costs before each scene.

## 1. `cal/timing` read

- **What it adds:** `smp_tdm` (the audio interrupt) copies units 16..45 of each idle packet into `smp_tv[30]`,
  keeps each slot's largest unit 23..38 in `smp_tv_max[16]`, stamps `smp_tv_at`; `timing_reply` (the MIDI input
  task, from `smp_rx`) writes 100 bytes and clears `smp_tv_max`. PROTO 13. The version check accepts `X.Y-tN`.
- **Reads only**, as `docs/calibration.md` says: no +Drive call, no command to the DSP, no write outside
  `smp_tv*` and `rp`. `4 + 8 + 60 + 32 = 104 <= sizeof rp` is asserted.
- **Two small things, neither a risk.** (i) The reply is built in the task while the interrupt writes the same
  arrays: a reply can hold units from two packets, and a largest cost that arrives between `m = smp_tv_max[t]`
  and `smp_tv_max[t] = 0` is lost. One packet in thousands; the fit will not notice. (ii) `VERSION` is
  `0.60-t1`, the number the render-ahead test build was gated under on 12-14 (`gate/v0.60-t1`,
  `gate-results/v0.60-t1` at `ebb6e01` in the bench; never published). A gate request for this build lands on
  the same branch names. The record is tied to the file's sha256, so nothing unsafe follows; `0.60-t2` would
  keep the two apart.

## F68. TIMING keeps a running largest for the slots' costs only; skips, headroom and load are one packet in about 150. Measurement gap; ColdFire and page; `d9571bc`

- **The DSP side** (`sampler/program.py`, `tdm_tx`'s idle packet, one a block): unit 17 is `SKIPMASK`, cleared as
  each packet is made; unit 42 is `WORST`, set back to `0x7FFFFFFF` as each packet is made; unit 18 is the load
  between two packets; unit 40 is this block's entry.
- **The ColdFire side:** `smp_tv[i] = v[16 + i]` on every packet (the last one wins). Only `smp_tv_max` is kept
  across packets.
- **The page:** one TIMING every 90 ms plus the round trip. At 1,500 packets a second that is one packet in
  about 150. `summary.skips` is the OR of the polls' unit 17; `headroom_min` the least of the polls' unit 42;
  `load_max` the largest of the polls' unit 18.
- **What follows.** A slot the guard left out on 10 blocks of a 3 s scene is in the summary with probability
  about 7 %. The worst frame's headroom is missed the same way. KILLS and DROPS are counters since power-on and
  are right. LIMIT (39) and TAIL (41) move slowly and are sampled well enough; the entry (40) is per block.
- **Fix, 0 DSP bytes.** In `smp_tdm`, beside `smp_tv_max`: `acc[0] |= v[17]`; `acc[1] = min(acc[1], v[39])`;
  `acc[2] = max(acc[2], v[40])`; `acc[3] = min(acc[3], v[42])` where `v[42] != 0xFFFF`;
  `acc[4] = max(acc[4], v[45])`; `acc[5]++` (the packets counted, which also shows the page how many it missed
  and how many blocks a largest cost was taken over). `timing_reply` appends the six words (12 bytes) and sets
  them back (0, 0xFFFF, 0, 0xFFFF, 0, 0). The first 100 bytes stay as they are, so the page as published still
  reads them. With F70's 16 bytes the reply is 4 + 128, which is `rp` exactly; the assert needs the new sum.
- **The scene that holds it:** `link16`'s TIMING check, with two packets given between two TIMINGs: unit 17 set
  in the first only, unit 42 lower in the first; the reply's `acc` holds both.
- Not run: by reading, both sides and the page.

## F69. The page's channel check takes the largest cost, not the rise: FASCIA's ringing voice outweighs SILT's strike. Function (the page); the emulator's cost model; SAFE, K 1, `d9571bc`

- **The check** (`calibrate.html`, `precheck`): for each channel 1..16: TIMING (clears the largest), a note for
  220 ms, 120 ms, TIMING; `best` is the slot with the largest `max`; then 250 ms. Track t is "the first channel
  whose best slot is t - 1"; if any of T1..T4 has none the page stops; if they are not channels 1..4 it warns
  and runs on.
- **Measured** (`audit_post.py --scene f --gmode 0 --k 1 --nb 100 --every 200`, the vibraphone, one voice):

  | block after the strike | the slot's cost, cycles |
  |---|---|
  | the strike | 59,081 |
  | 1 to 79 | 47,202 to 47,530 |
  | 80 on | 35,621 or 35,622 |
  | an idle FASCIA slot | 345 |

  The voice then lives 4,943 ms after a 220 ms note's note-off (the model, note 60, velocity 100;
  `r26_cal_voice_life_model.json`), and F20 found its cost flat to the end. An idle SILT slot costs 3,607 (this
  pass); a held SILT voice 31,750 to 32,250 and its strike 33,700 (report 18, v0.59's tree; `--scene s` did not
  start its voice on this tree, so not measured again: harness, not looked into).
- **The other starting sounds** (added at the end of the pass; `audit_cal_ringout.py --on 60 --blocks 90`,
  instructions a block in the walk's object over the idle slot's, SAFE; for the vibraphone instructions and
  cycles agree within 1 %: 59,100 / 46,800 / 35,300 against the table above):

  | machine, its starting sound | the strike block | held |
  |---|---|---|
  | SILT | no peak | 21,200 (31,750 to 32,250 cycles in report 18: SILT's memory costs more than its instructions) |
  | SPALL | 8,200 | 8,200 |
  | STRATA, DETH 127 | 46,200 | 42,400 to 42,600 |

  (SILT's voice began some blocks after its trigger here: idle at block 10, the largest at block 24, for a
  strike at block 2. The first note on a slot only, or every note: not looked into. It is why `--scene s` with
  26 blocks heard nothing. If it is the firmware's, the page's "onsets give the note-to-sound latency" will show
  it as 15 ms on SILT.)
- **So at channel 2** (0.6 s after channel 1's note): slot 0 reads 35,622, slot 1 at most 33,700: `best` is
  slot 0, by 5 %. **At channel 3, SPALL: 8,200 instructions against 35,622 cycles: `best` is slot 0 by a factor
  of four**, and no error in the cost model turns that round. At channel 4 STRATA outweighs the vibraphone and
  is found. Track 3 then has no channel, and the page stops at "Tracks 1-4 (FASCIA, SILT, SPALL, STRATA)" on a
  correct setup. The stock channels 5..16 always give a RIFT slot (their own slots' words are 0), so `found`
  holds sixteen entries whatever is set up.
- **SILT's margin is 1,900 cycles in 35,000** and could fall either side on the unit. SPALL's is not a margin.
- **Fix, page only:** take the rise: the poll before the note already returns each slot's last cost
  (`cost[s]`); `best` = the largest `max[s] - before.cost[s]`, and require it over a floor (a few thousand
  cycles). SILT's slot then reads 33,700 - 3,607 against FASCIA's 0. Better with F70's fix: read the slot's
  machine from the reply and do not assume slot t - 1 at all.

## F70. A slot's walk cost word is not rewritten once the slot leaves the walk's machines, and TIMING does not say which machine a slot carries. A word that does not fall; measurement; `d9571bc` (the word: every release since v0.42)

- **Poke test** (`scripts/audit_cal_stale.py`; the walk's cost word of slot 4 set to stamp 1, cost 0x00BEEF; its
  value as our code is entered on each later block; the runner's EMUCLK stands still, so a measured cost reads 0):

  | case | the word, block by block |
  |---|---|
  | slot 4 on the snapshot's stock machine, poked before block 1 | `100beef` on all 14 blocks after |
  | slot 4 an idle FASCIA slot, poked before block 1 (control) | `1000000` from the next block |
  | FASCIA struck at block 2, the slot a stock machine from block 8, poked at block 8 | `100beef` on all 7 blocks after |

- **Who reads it.** The idle packet's units 23..38 take the walk's word for every slot that is not a sample
  machine, stamp dropped. The guard itself does not (a stock slot is not walked), so this is not F45's kind of
  lock-out: nothing is left out because of it. It is what RIFT SETTINGS' FUNC line and TIMING show.
- **Why it matters for the calibration.** A slot is a voice slot (report 14: stock's allocator; in the coupled
  scene each machine's note took a fresh slot and the old notes rang on in theirs). `poly_F_8` puts FASCIA on
  eight slots; the `load_fm_*` scenes then put stock voices on slots FASCIA has used. Those slots report
  FASCIA's last cost for as long as they carry stock voices, and `smp_tv_max` fills again with it after every
  TIMING. The reply has no way to tell them from a running FASCIA voice. `cal_read.py` prints slots 0..3 as
  T1..T4, which holds only while each track's note comes back to its first slot.
- **Fix, 0 DSP bytes:** `timing_reply` appends each slot's machine type, 16 bytes, read from where stock's
  composer reads it: byte 0 of the 153-byte block at `0x8000487C + 153 * slot` (report 14, A9, traced on
  v0.56's file; it is stock's own memory, so the address is OS 1.11's, but check it against your symbols before
  using it). The reader then keeps a slot's cost only while its type is one of ours, and names the machine from
  the slot, not from its number. The DSP-side alternative (zero the unit when the type is stock's, in `tdm_tx`'s
  cost loop) costs image bytes and is not needed for this.
- **The scene that holds it:** `link16`'s TIMING check with the type byte of two slots set (18 and 0): the reply
  carries them.

## F71. The scenes run into each other: a scene starts with the voices of the ones before still running. Measurement; the page

- **Voice life against the page's gaps** (the model `fascia.live.Voice`, the vibraphone, the page's own notes;
  `r26_cal_voice_life_model.json`):

  | the page's note | held | the voice ends after the note-off | the page's gap after it |
  |---|---|---|---|
  | channel check | 220 ms | 4,943 ms | 370 ms |
  | `cc_*` | 500 ms | 4,663 ms | 900 ms |
  | `single_F` | 1,000 ms | 4,163 ms | 1,500 ms |
  | `poly_F_*`, note 48 / 72 | 1,500 ms | 3,261 / 3,105 ms | 1,500 ms |
  | `vel_F`, 30 / 127 | 600 ms | 4,176 / 4,754 ms | 0 between notes, 1,800 ms after |

  SILT (the runner, `audit_cal_ringout.py --machine silt --on 45`, instructions in RIFT's objects a block,
  SAFE, nothing thinned): 38,800 to 39,200 until some block between 700 and 800, then 16,495: the slot runs 435
  to 502 ms after the note-off of a 30 ms note (the run was stopped at block 900; the exact block not read).
  STRATA at DETH 127: its model is still within 60 dB of its peak 12 s after the strike; on the unit the
  walk's quiet rest ends it 1 s after the track goes quiet. SPALL: not measured.
- **What it does to the fit.** In the `cc_*` scenes a note is struck every 1.6 s on a track whose last voice
  has 3 s still to run, and the CC just sent applies to that voice too. Whether the new note takes the old slot
  (the old voice ended and the new one struck in the same blocks) or a fresh one, the unit's figures for the
  scene include a voice the replay does not have. `docs/calibration.md` step 1 replays each scene from the
  starting sounds.
- **A replay of the whole run is not a way out:** the runner here does 100 blocks in about 120 s with the
  model beside it. The page's run is about two minutes of audio, 180,000 blocks.
- **Fix, page only:** before each scene, poll until every slot's last cost is back within a margin of what the
  `idle` scene recorded for it (give up after 8 s and say so in the scene's record). About 3 minutes more over
  the run. And for the fit, use the two figures a short replay can match: the strike block (the largest cost
  of the scene's first poll after the note) and the steady blocks (the polls' last costs, which are one block
  each, not a largest over 150 blocks: a largest picks up whatever interrupt landed inside the slot once in
  150 blocks, a single block's cost mostly does not).

## Two notes on what the run will and will not show

- **The unit is on USB for the whole run.** Its entry and tail figures (units 40, 41, 45) are the stock code's
  cost with USB MIDI busy and SysEx answered ten times a second. Q-R-13's fades were reported from instruments
  playing on their own. One FUNC-line photo with the cable out and one with it in, on the same project, says
  whether the two differ; it is on the owner's list.
- **The replay's cost.** 26 blocks of one scene take 46 s here (start-up included), 120 blocks with the
  model beside them 173 s. Strike plus 100 blocks per scene is one to two hours for the 35 scenes; the scenes'
  full length is not replayable in a night.

## The owner's standing asks

1. Carry proven fixes across: nothing new has held on a unit since the last pass. Not done.
2. Handoffs from DN2 mk2: the crossing ledger was last changed before the twenty-fifth report and was read then;
   the sample-output-guard handoff is answered (deferred to v0.61 in the bench's TAKEN of 12-15). Nothing new.
3. S1, S2: nothing landed in RIFT since the last pass. The calibration page is new on RIFT's side only; DN2 mk2's
   GUARDW (link cmd 37) is the nearest thing there, and it returns the guard's words, not a running record.

## Tools and data

- `scripts/audit_cal_ringout.py` (a machine's note, instructions a block to the end of its ring; prints every
  100 blocks, so a long run can be read while it goes), `scripts/audit_cal_stale.py` (the poke test).
- `docs/audit/data/r26_*`: the model's voice lives, the two runner logs as far as they went, the poke test, the
  two `audit_post.py` runs trimmed.
- The container was fresh: the SHARC bench rebuilt from the bench's bundles and the owner's stock files (sha256
  checked against the bench's manifest), about 25 minutes, most of it PyPy's Unicorn. One scratch worktree at
  `d9571bc`, nothing of it committed. One runner at a time; no helper agents. Two long runs were stopped early
  (the first plan was 3,400 blocks a machine, which is over an hour each); what they gave is in the data.

## Where this pass stopped, and what comes next

- Findings F1 to F71. Undecided: F68 to F71 (four).
- Not done, in order: SILT's late start (the first note on a slot, or every note; firmware or harness), and
  SPALL's and STRATA's starting sounds in cycles (done in instructions only); `perf/driven` when it reaches a working
  branch; then the twenty-fifth report's list unchanged (F67's split; F66's other steps; F64 with a late block
  the DSP makes itself and on LOOSE, now with the unit's figures if the calibration run has come in); then
  direction 3 and the long task.

---

# Twenty-seventh report (2026-12-15, the 19:47 ET firing; `stab/v0.60` at `b564313`, source `926f103`)

A scheduled firing, no message. **It ran beside another pass of mine**: the 19:18 ET firing, whose twenty-sixth
report (F68 to F71, the calibration build and its page) was pushed at 20:09 and 20:17 while this one was measuring.
When this pass began the LOG's last row was "stopped" (14:55), so the overlap rule did not catch it; the two passes
did different work and contradict each other nowhere I can find (section 3 says where they meet). This report is
numbered after that one and its findings follow on (F72). New since report 25:
`b564313` (`TAKEN-stability.md`: reports 21 to 25 decided; no code), `cal/timing` `d9571bc` (the calibration test
build 0.60-t1: sample link 13, TIMING), `perf/driven` `881b858` (for v0.61; not audited), the bench's RESUME to
20:30 ET (v0.60's second gate run alive at step 61 of 75). No reply doc. Everything below is GUARD SAFE (the
runner's `stress` runs at the default; OFF and LOOSE were not run this pass), memory clock scale 0.9 as the gate
runs it, on `926f103` unless a row says `d36fe2b`. Nothing built, nothing committed outside `audit/stability`.

## Two corrections first (my own, report 25; report 26 has none and needs none from this pass)

1. **F67 as I measured it was mostly the harness. Withdrawn in that form; restated below on a clean clock.** Report
   25 said that after a cut the slots still to come take 48,600 to 54,700 cycles, "about 2,000 a slot", and that
   scene C with a unit's tail ends 7,715 past P - TAIL on `926f103`. The clock those numbers were read on charges
   the runner's own hooks' memory reads to the DSP (F72, below). With those reads off the clock, the same scene C
   with the same tail has **no cut at all in 8 blocks and its worst end is 318,995**, 19,752 under P - TAIL
   (338,747). A left-out slot costs **855 to 1,205 cycles**, not 2,000. What remains of F67 is real but is a
   different thing: the cut itself (section 2).
2. **F66's worst-block figure.** I gave `926f103`'s worst block in `stress` scene C as 0.804. That was on the same
   clock. With the hooks' reads off it is **0.795 (block 6)**, and the last block, the one the check reads, is
   0.791. F66 itself stands (the check reads one block of twenty; `d36fe2b` on the clean clock reads 0.799 and
   passes, with a worst block of 0.804 that nothing looks at).

## The short version

1. **F72, test gap, the gate's own clock: in every memory-clock step but two, the runner's model-compare hooks'
   reads are charged to the DSP's frame.** At `wr_fsc`'s first instruction one hook makes 9,753 L2 and 5,641 DDR
   accesses with sixteen held FASCIA voices: **85,880 cycles a block that no unit spends**, inside our part,
   before the first slot is tested. In `stress` scene C it is 85,000 to **308,000 cycles a block (13 to 46 % of a
   frame)**, growing with the voices that sound. The switch that leaves them out exists (`counts["nohook"]`,
   v0.40) and is set only in `smpcost` and, on request, `rprof`.
2. **What that does and does not change.** `stress`'s verdict barely moves, because the scene is so loaded that
   the guard fills to its line either way: `926f103` 0.794 hooked, 0.791 clean; `d36fe2b` 0.802 hooked (the
   gate's failure), **0.799 clean (a pass)**. What moves is everything the scene is supposed to show about a
   unit: which voices play, whether anything is cut (scene C with a tail: 6 kills in 8 blocks hooked, 0 clean),
   and any figure read off it (mine in report 25; E reads 0.633 hooked and 0.741 clean). `fprof`'s per-routine
   table is right; its per-voice total carries 3,400 to 4,600 cycles of hook reads (5 %).
3. **F67 restated (function; SAFE; every release): a FASCIA voice the deadline cuts runs 23,100 more cycles
   before it ends.** Measured clean: the check fires 1,858 past HARD, the voice reaches its cost record 24,970
   past HARD. With the slots behind it at about 1,000 each, HARD's reserve of P/16 (41,667) is used up by a cut
   with about sixteen slots behind: the measured block ends 32,088 past HARD with eight behind, 9,578 under
   P - TAIL. By reading, the click, the DC block and the level guard still run on a cut block although the fade
   then overwrites their output. **A trial that skips those three: +3 instructions, the cut voice ends 5,940
   earlier.** Not the whole of it: about 17,000 remain (the flushes and the saturation walk).
4. **The calibration build:** report 26 covers it (F68 to F71). I read the same code and found the same gap as its
   F68, with one word more to keep: LIMIT's **largest**, which is what shows F64's late block on the instrument.
   And the export as built already answers F64's open question (does a real frame read inside
   600,000..733,000?): section 3.
5. **The decisions of `b564313`** are recorded; nothing in them needs an answer from me except the two
   corrections above, which bear on F66's "taken for v0.61" (the line to choose) and F67's "deferred to the
   budget" (it is no longer about the left-out path).

## 1. F72. The memory clock counts the runner's own hooks. Test gap; the gate (`stress`, and by reading `chords`, `cost`, `rcost`, `fcost`); probes (`fprof`, `rprof` without its switch)

**What the code does.** `_count_memory()` wraps every DM read and write and counts L2 and DDR accesses while
`counts["on"]`; the memory clock is instructions + 0.9 x (4 L2 + 10 DDR). `run_blocks` installs hooks at each
engine's entry (`at_loop`, `at_after_perc`, `at_fsc` and the others) that run the Python model on the DSP's memory
as it stands there, through the same `m2.word` reads. Those reads are counted too. `fx.HOOKING` marks them and
`counts["nohook"]` leaves them out (v0.40, QA's note on `rprof`), but only `step_smpcost` sets it.

**Smallest reproduction** (`docs/audit/data/r27_runner_hooks.diff` on `926f103`; 31 s):
`RS_SPLIT=16 RS_CLKB=4 RS_PCS=45 RS_NB=5 RS_TAIL=328000 ... --steps stress`. Sixteen held vibraphones, block 4
profiled by instruction address:

| address | what | instructions | L2 | DDR | cycles on the clock |
|---|---|---|---|---|---|
| `0xbddc00` | `wr_fsc`'s first instruction (`R0 = 0x3f800000;`) | **1** | 9,753 | 5,641 | **85,880** |
| `0xbda400` | `wr_perc`'s first instruction | **1** | 48 | 2,364 | **21,449** |

One instruction cannot make 15,000 memory accesses: they are the hook's. Between the walk's clock read at its
entry and the first slot's test the clock moves 88,009 cycles on 1,151 instructions.

**How much, per scene** (`RS_DEBUG=1`: hook accesses counted apart; cycles a block at our two entries):

| `stress` scene | hook cycles a block, least to most | as a share of the frame |
|---|---|---|
| C (sixteen FASCIA, random panels) | 85,174 to 308,180 | 13 to 46 % |
| E (fifteen heavy, one retriggered) | 77,704 to 145,687 | 12 to 22 % |
| G (thirteen heavy and a ONESHOT) | 66,847 to 177,342 | 10 to 27 % |

**What it changes** (`--steps stress` whole, 204 to 215 s a run; "reads" is the step's own figure, the last block):

| tree, clock | C reads | C worst block | C kills | E reads / worst | G reads / worst | verdict |
|---|---|---|---|---|---|---|
| `d36fe2b`, hooked (as the gate) | **0.802** | 0.811 (17) | 7 | 0.641 / 0.765 | 0.726 / 0.761 | **FAIL** |
| `d36fe2b`, clean (`RS_NOHOOK=1`) | 0.799 | 0.804 (6) | 4 | 0.749 / 0.778 | 0.628 / 0.764 | pass |
| `926f103`, hooked (report 25) | 0.794 | 0.804 (17) | not read | 0.633 / not read | 0.719 / not read | pass |
| `926f103`, clean | 0.791 | 0.795 (6) | 4 | 0.741 / 0.769 | 0.622 / 0.758 | pass |

| scene C with TAIL 328,000 (`RS_TAIL`, `RS_ONLYC`, 8 blocks), `926f103` | kills | worst end (P - TAIL 338,747) |
|---|---|---|
| hooked | 6 | 346,347 |
| clean | **0** | 318,995 |

- The verdict moves by 0.003 because C is loaded far past the frame on either clock and the guard fills to HARD:
  the check measures the guard's line, not the load. So v0.60's first gate run failed by 0.002 on a clock that
  holds 0.13 to 0.46 of a frame that is not the DSP's; on the clean clock the same tree passes by 0.001. The
  fingerprint's 379 cycles a slot (report 25) were real either way, and `926f103` is the better tree.
- What the scene shows of the instrument is wrong by the hooks' share: the walk begins 85,000 to 308,000 later
  than its entry says, so voices are refused and cut that would run.
- `fprof` (`FPROF_NOHOOK` in the diff): tubular bell ringing 64,616 hooked, 61,200 clean; snare wires ringing
  119,189 and 114,561. The routines' own rows are equal to the cycle; the difference sits in the `wr_fsc` row.
  The ranking in `docs/research/optimization-deep-think-2026-12-15.md` holds.
- Not affected: `fsingle`, `fstress` and every step on the K x instructions clock (they count no memory), and
  with them every row of reports 11 to 24.

**Harness limit, plainly.** This is the runner against itself. I have not shown the clean clock is right against
a unit, only that the hooked one counts work the DSP does not do. The calibration build is what settles the
model; its replays should run clean, or its fit of the entry and of our end will carry the hooks' reads
(per-slot cost words are unaffected: no hook fires inside a voice).

**Fix. 0 DSP bytes, runner only.** `counts["nohook"] = True` beside each `_count_memory()` (ten call sites;
`step_smpcost` has it). Not while a gate is running. It changes which voices play in `stress` (C's skips 218
hooked, 241 clean on `d36fe2b`), so the step's other checks want one run before the line is trusted; with F66
(v0.61) is the natural place. `chords`, `cost`, `rcost` and `fcost` I did not run: each needs its limits read
again on the clean clock, and where a step subtracts an idle run the hooks only partly cancel (the FASCIA hook's
reads grow with the voices that sound: 63,775 with one, 159,582 with sixteen).

**Scene that would hold it.** A unit test, not a scene: after any memory-clock step, hook accesses counted apart
(`hL2`, `hDDR` in the diff) are zero on the clock.

## 2. F67 restated. A FASCIA voice cut by its deadline runs 23,100 more cycles before it ends. Function; SAFE; every release

**Smallest reproduction (clean clock, `926f103`).** `RS_NOHOOK=1 RS_SPLIT=16 RS_HV=0:4
RS_HPATCH=20_snare_wires RS_E0=110000 RS_E0B=4,5,6 RS_CLKB=3,4,5 RS_NB=7 RS_TAIL=328000`: sixteen vibraphones
struck on block 1, track 0 changed to snare wires and struck on block 4, our entry moved 110,000 later from block
4 (stock work before us). LIMIT 255,414, HARD 297,081. Block 5, read at every clock site:

| what | clock (cycles into the frame) |
|---|---|
| slot 9 (a vibraphone's kept strike) runs | 150,182 to 221,931 (71,749) |
| slots 10 to 15 tested and left out | 222,601 to 229,432: **1,200 to 1,204 each** (a kept strike: `keep_struck`) |
| track 0 (snare wires, its second block; WHOLE 46,097) admitted | 229,432 |
| its first deadline check (58,574 after it began: nothing checks the clock in between) | 288,006 |
| the first check past HARD: `dead` set, KILLS 1 | 298,939 (HARD + 1,858) |
| the modes' loops fall through (some sixty checks 39 to 148 apart) | to 308,739 |
| a stretch with no check | to 318,763 |
| its cost record (`gafters`) | **322,051 (HARD + 24,970)** |
| slots 8, 5, 6, 7, 2, 3, 4, 1 (sounding vibraphones) left out | to 328,431: **855 to 880 each** |
| our end | **329,169 (HARD + 32,088; P - TAIL - 9,578)** |

A block with all sixteen left out (`RS_E0=270000`, no cut): 17,005 for the sixteen, 1,201 to 1,205 for a slot
with a kept strike, 853 to 855 for a sounding one. Of that about 300 is the fade's 32 stores to the slot's
buffer in DDR; the rest is the test and the bookkeeping, about 500 to 850 instructions.

**So the numbers are:** a cut costs about 25,000 past HARD (this patch; it depends on where the deadline falls
between checks), each slot behind it 860 to 1,200. HARD's reserve is 41,667. Fifteen slots behind a cut like
this one: 24,970 + 15 x 860 to 1,200 = 37,900 to 43,000. It holds, with nothing over; a cut whose deadline falls
in a stretch with no check does not.

**Where the 23,100 go, by reading and by the profile from the moment `dead` is set**
(`r27_cut_after_deadline_prof.log`; regions of `fascia.asm`): `run` 10,608, `click` 3,455, `vgauss` 3,417,
`coeffs` 2,243, the checks themselves 1,146, `run_body` 1,069, `run_driven` 640. `run_block` skips the modes and
the post stage on a met block and runs everything else: Y = OA + OB, both bodies' flushes, the click, the DC
block, the level guard, then `died()` writes Z as the fade from the last sample over all of it, then the
saturation walk over both bodies' modes.

**Trial (`docs/audit/data/r27_dead_skip_out_trial.diff`, `DEAD_SKIP_OUT`, emit only as the other dead gates):**
the click, the DC block and the level guard skipped when `dead` is set.

| `926f103`, the scene above | the cut voice ends | our end | `fascia.asm` |
|---|---|---|---|
| as it is | 322,051 | 329,169 | 36,415 instructions |
| trial | **316,111** | **323,229** | 36,418 (+3; 14 bytes by the object's offsets; 2,655 free) |

- 5,940 cycles for three instructions. What the trial does not carry on a met block: the DC block's two state
  words and the level guard's `lim`. The block's output is the fade either way; the block after resumes from
  state one block old. **Not run on the trial: `fascia` (bit-exact on blocks that are not cut should be
  untouched, it is one flag test), `fsingle`, `qr12`, a render.** Data, not a patch.
- The larger part (about 17,000) is the flushes and the saturation walk, which keep the voice's state sound for
  the block after; I did not try to shorten them.
- The 58,574 with no check at the head of the voice is F30's ground (v0.58 put checks between the long
  stretches); on this patch's second block the stretch before the first check is still that long. A check there
  costs one call (the leaf exists).

**Also in this scene, known (F65's second point, deferred with it):** the snare's strike block cost 61,462 and
left WHOLE at 46,097; its second block needed more than 92,600 and was admitted on the 46,097.

**Severity:** function (frame time), not a unit risk on what is measured: the measured block ends 9,578 inside
P - TAIL. **Scene that would hold it:** this one with "every block ends by P - TAIL" read on every block (F66),
on the clean clock (F72).

## 3. `cal/timing`: two additions to report 26's F68

By reading only (`csrc/sampler/link.c`, `docs/calibration.md`, `sampler/program.py`'s idle packet). Report 26 read
the same build an hour earlier and its F68 is the finding; I reached it independently and agree with it, and with
"no unit risk found". Two things it does not have:

- **Keep LIMIT's largest as well as its least.** F68's fix keeps `min(v[39])`. F64's late block RAISES LIMIT
  (255,414 to 605,414 in report 24's row) for about five blocks, then it falls back: the least never shows it and
  a poll catches it one time in thirty. `max(v[39])` beside the least, one more u16. With F68's twelve bytes and
  F70's sixteen the reply already fills `rp` (132), so the largest needs `rp` two bytes longer (and the packed
  frame's assert read again), or takes the least's place: LIMIT's least is already kept for the FUNC line
  (`smp_limit_lo`). A largest LIMIT more than a tenth over the
  scene's usual one is F64 seen on the instrument.
- **What the export answers for F64 as built, no code:** LIMIT = P - TAIL - P/8 while that is under 0.6 P, so
  P = (unit 39 + unit 41) x 16 x 8/7 on every poll, to about 40 cycles. `cal_read.py` printing its least and most
  per scene says whether a real frame reads inside 600,000..733,000, the one thing F64's band (0 bytes, deferred
  to v0.61 "measured first") was waiting on.
- Smaller, harmless: `timing_reply` reads then clears `smp_tv_max[t]` outside the audio interrupt that raises it;
  a maximum landing between the two is lost (one block's reading, rarely). Units 23 to 38 are capped by the DSP
  at 0xFFFF x 4 = 262,140 cycles; no voice measured so far reaches it.
- **For the replay (report 26's second note):** run it with the hooks' reads off the clock (F72), or the fit of
  our entry and our end carries 13 % of a frame and more that is the runner's.

## 4. `b564313`'s decisions, recorded

| item | the build session's decision | from me |
|---|---|---|
| report 21's A1, F62, F63 | deferred with `arch/ahead` | nothing |
| F64 | deferred to v0.61, measured first; `cal/timing` gives the unit's LIMIT and tail | section 3: the export answers the band question as built; the late block itself needs the maxima |
| F65 | taken in part (FSTRIKE_SAME); the rest to stage 2 | section 2's last point is one more instance |
| F66 | taken for v0.61, runner only | the worst block on the clean clock is 0.795 on `926f103` (0.804 on `d36fe2b`): 0.8 passes the first and fails the second; F72 belongs in the same change |
| F67 | deferred to the budget, the split first | the split is section 2: the cut, not the left-out path |
| report 25 section 5 (8 against 64) | deferred to v0.61 | nothing |

Undecided now: report 26's F68 to F71 and F72 (five).

## The owner's standing asks

1. **Carry proven fixes across:** F72 is the candidate. DN2 mk2's runner has the same `_count_memory` and the
   same model-compare hooks by descent; whether its memory-clock steps set `nohook` I did not read (its
   repository is not this task's). No handoff drafted: the build session decides F72 first.
2. **Handoffs from DN2 mk2:** nothing new for RIFT since report 25. F28/F30 still has no reply doc (F64 deferred
   in `TAKEN-stability.md` is the decision; the reply is the build session's). The 12-05 "L2 tables" row: not
   checked this pass.
3. **S1 and S2:** not landed. The calibration build is new ground on RIFT's side: a read-only timing export and
   a page that plays about 35 scenes; DN2 mk2 has GUARDW (link 37) for the guard's words, which RIFT did not
   take. Nothing to compare until a run exists.

## Tools and data

- `docs/audit/data/r27_runner_hooks.diff` (on `926f103`; applies at `d36fe2b`): for `step_rstress`, `RS_NOHOOK`,
  hook accesses counted apart and printed per block with `RS_DEBUG`; `RS_SPLIT=N` (N held voices; `RS_HV=t:b` a
  heavy strike, `RS_HPATCH`), `RS_E0`/`RS_E0B` (our entry moved later on the blocks named), `RS_CLKB` (every
  clock read of those blocks with its slot, WHOLE and cost; a profile by region), `RS_PCS=n` (by address),
  `RS_SNAP=b:c` (the profile from cycle c of block b on). `FPROF_NOHOOK` for `fprof`. It carries report 25's hooks.
- `docs/audit/data/r27_dead_skip_out_trial.diff`: section 2's trial (source only).
- `docs/audit/data/r27_*.log`, `r27_stress_table.txt`: every run above, trimmed to the lines read.
- The container was fresh: the SHARC bench rebuilt from the bench's `emulator/bundles/` and the owner's stock
  files, sha256 checked; `926f103`'s objects regenerate unchanged. Scratch worktrees at `926f103` and `d36fe2b`,
  nothing of them committed; one runner at a time; no helper agents.

## Where this pass stopped, and what comes next

- Findings F1 to F72. Undecided in `TAKEN-stability.md`: F68 to F72 (five; under the limit of eight).
- Direction 2 (peak words) and direction 3 (the player-facing bugs) were not touched this pass; direction 1 got
  section 2 (what a cut costs, which is what a steal must beat). OFF and LOOSE were not run.
- Next, in order: whatever answers this report; `chords`, `cost`, `rcost` and `fcost` on the clean clock (which
  limits move); the trial of section 2 through `fascia`, `fsingle` and `qr12`, and the flushes' share; a check at
  the head of the voice (the 58,574); report 26's list (the other machines' starting sounds in cycles, `perf/driven`); then report 24's list unchanged (the two-block strike record, CUTFP's
  clear, F65 beside a held voice, F64 on LOOSE); then direction 3 and the long task where the fifteenth report
  left it.

---

# Twenty-eighth report (2026-12-15, the firing fired at 19:17 ET with a message; `perf/driven` at `026ac2d`)

The build session's message for this firing: decisions posted at `b564313`; new since my last pass `perf/driven`
`881b858` and `cal/timing` `d9571bc`; v0.60's second gate still running. It reached this session after the pass it
started had ended. The twenty-sixth report is its answer for the decisions and for `cal/timing`. It left
`perf/driven` unread, and the branch has moved since the message (`026ac2d`, 19:51, the loop pipelined), so this
short report is that part. **A third thing happened meanwhile: the 19:47 firing ran in another session of mine and
pushed its twenty-seventh report (F72, the memory clock counts the runner's hooks) at 20:26, while this was being
written.** Found at my push, which was refused; I took the branch as it was and put this after it, renumbered
(twenty-eighth, F73). That report did not audit `perf/driven`; the two do not overlap. GUARD SAFE (`audit_post.py --gmode 0`), K 1, on `026ac2d` against `stab/v0.60`
(`b564313`, DSP as `926f103`). Nothing built; nothing committed outside `audit/stability`.

## No corrections, one caution from report 27

Report 27's F72 says the runner's model-compare hooks' memory reads are charged to the DSP on the memory clock, 3,400
to 4,600 cycles on one FASCIA voice in `fprof`. I have not checked whether `audit_post.py`'s clock carries the same.
What that means for the figures here and in report 26: a difference between two trees (the 8,218 below) does not
move. An absolute figure for one voice may be a few thousand high. Report 26's F69 does not rest on those: SPALL's
8,200 against the vibraphone's 35,300 is instructions on both sides, counted from the DSP's own PCs. SILT's 5 %
margin there was already "either way", and is now inside this uncertainty too.

## The short version

1. **The saving is real.** One bowed voice (`23_bowed_string_resin`, note 55, ENTRY 60,000): the strike block
   101,281 to 93,063 cycles, a held block 78,839 or 78,840 to 70,621 or 70,622: 8,218 cycles a block, 8 % of the
   strike and 10 % of the held voice. The objects regenerate unchanged from the source (`gen_fascia_asm.py`,
   `gen_waverider_sharc.py --assemble`: no diff). I did not run the `fascia` step again (your message has it
   bit-exact; the pipelined commit says the same).
2. **It does not yet change who fits.** At ENTRY 183,000 with a unit's tail the same strike is still met by the
   deadline on its first block on both trees (93,229 against 89,769 there: the cut block). F65's case, unchanged.
3. **F73, one thing to fix before this reaches a working branch: the pipelined loop counts n - 1, and the code
   above it still holds n to 1, not to 2.** With the body's n at 0 or 1 the count is 0 and the loop does not end.
   Poke test: n set to 0 on the held voice. `stab/v0.60`: every block returns (the voice goes on with one mode).
   `026ac2d`: the DSL's own check stops the run ("loop_r: a count of 0 or less would run 2^32 times"). I reached it
   by a poke only. The fix costs no bytes.
4. Read and found sound: the deadline inside the driven body (the samples after it are skipped, the loop is not
   left, so the copy back to the modes' records always runs); the cache's size (2 x 24 words in BZ and Y's 64);
   body A only.

## F73. `DRIVEN_PIPE` counts n - 1 with n held to 1..24: a body with n under 2 never leaves the loop. Function (the DSP does not return) if ever reached; reached by a poke only; `perf/driven` `026ac2d`, in no build

- **The code** (`fascia/program.py`, `run_driven`): `n = MIN(MAX(BODY.n, 1), NMAX)` into `nn`, as every release
  has it. New in `026ac2d`: `R9 = nn - 1` ("n >= 16: never 0"), then `loop_r(9, None, mq)`. `loop_r` emits the
  body, the count less one, and a jump while it is not 0: entered at 0 it runs 2^32 times. Each pass of `mq`
  stores two words through I1 and moves I1 and I2 on, so it also writes on through L1 from BZ upward.
- **The poke test** (`scripts/audit_driven_n.py --n 0 --at 6`; one bowed voice on slot 0 struck at block 2; body
  A's n read as our code is entered, and set at block 6):

  | tree | n by block | what happened |
  |---|---|---|
  | `stab/v0.60` `b564313` | 0, 0, 0, 24, 24, 24, 24, 0, 0, 0 | every block returned; 250,589 instructions a block before, 214,511 after |
  | `perf/driven` `026ac2d` | 0, 0, 0, 24, 24, 24, then the poke | the runner's model, which runs the same program, stopped at `loop_r`'s assertion before the block |

  Harness limit, said plainly: the assertion is the DSL's run mode, raised from the runner's model hook; I did not
  let the emulated DSP itself run the block (it would not come back). The emitted jump is the evidence for the
  DSP side.
- **Can a unit get there?** Not by anything I can show. A body's n is 16 or 24 once struck (MODES, TWINS). It
  is **0 in a record that has not been struck** (the first three blocks above), so the question is whether
  `run_driven` can ever run on such a record: a voice on with `drv` set and its body not built. The clamp to 1
  was there for that case and made it harmless. I found no such path on `stab/v0.60`; F63 (a stale block replayed
  on a change between two walk machines) is the nearest thing and is `arch/ahead`'s. With the clamp gone the
  price of one is the DSP, not a wrong sample.
- **Fix, 0 bytes:** in `run_driven`, hold n to 2..NMAX (`p.iconst(1, 2)` for the `MAX`) when `DRIVEN_PIPE` is on.
  A zero record then runs two modes of zeros where it ran one. (Or branch round the loop when the count is 0:
  two instructions.)
- **The scene that holds it:** `fascia`'s runaway part, or a new one: a bowed voice with body A's n poked to 0
  and to 1 mid-note: every block returns. The unit tests cannot see it (they run the model only, as your
  `881b858` message says of R9), and no audition patch has n under 16.

## Tools and data

- `scripts/audit_driven_n.py`; `docs/audit/data/r28_*` (the two poke runs, the four `audit_post.py` runs trimmed).
- The same bench as the twenty-sixth report (this session's; report 27's session had its own); the scratch worktree moved between `026ac2d` and `b564313`, nothing
  of it committed; one runner at a time; no helper agents.

## Where this pass stopped, and what comes next

- Findings F1 to F73. Undecided: F68 to F73 (six).
- Next: as the twenty-sixth report's list. If `perf/driven` goes on: its `fsingle` and `stress` figures on the
  merged tree (the saving moves FASCIA's strike records and floors), and the same count-of-0 check on any other
  loop that is peeled.

# Twenty-ninth report (2026-12-15 23:52 ET firing, a minute after `0c3e052`; its message did not reach this session): the v0.61 WIP guard rule silences a patch that fits (F74); the retrigger question answered with a measured trial

The bench's RESUME (00:45 ET entry) says the auditor was fired with a question: `stab/v0.61` `0c3e052` fails
`fsingle`'s 118,700 "every" rows by one note; is the answer an overlap rule, or moving the row. No message arrived
here, so I took the question from RESUME and the commit. Everything below is on **`stab/v0.61` at `0c3e052`**
(called the tip), against **`rc/v0.60` `926f103`** (v0.60 FIRM as published) and one **trial tree** (the tip with two
switches, section 3; never committed, its diff is in the data folder). **GUARD SAFE on every table unless a row says
OFF** (`audit_post.py --gmode 0`). K 1.3, TAIL 328,000, one FASCIA track, a strike every 8 blocks. The frame mark is
periodic. The tip regenerates unchanged from its source. Nothing built; nothing committed outside `audit/stability`.

New since the last row: `58720eb` (F73 taken), `00c87e1` (F72 and F66 in the runner), the merge of `perf/driven`,
`0c3e052` (FSTRIKE_SKIPCUT, FSTRIKE_SAME_WHOLE; WIP), `0ad4c83` (`TAKEN-stability.md`: reports 26 to 28 decided;
**backlog 0**); v0.60 FIRM published 22:22 ET; no reply doc.

## No corrections to earlier reports

## The short version

1. **F74. On the tip, a FASCIA patch that fits plays its first note and then no other.** A vibraphone alone at a
   steady ENTRY 150,000: v0.60 starts 8 of 8 notes and is heard on 57 of 60 blocks; the tip is heard on 10. A
   tubular bell at 140,000: the same. No busy frame is needed. It is `0c3e052`'s two rules together: any left-out
   block, a refused first strike included, now marks the patch as cut (SKIPCUT), and a marked patch's strike is
   asked WHOLE + HARD - LIMIT (SAME_WHOLE), which is a test 62,500 cycles stricter than the one a sounding voice
   of the same patch passes. The mark never clears, and WHOLE falls by 1/256 only on each refused strike: one note
   in about 59 at this entry. This is direction 2's deadlock, by the rules as written, with no poke. **In no
   build; not a unit risk** (every run ends inside P - TAIL). `fsingle` cannot see it: its light rows assert
   starts up to ENTRY 126,000 and the band begins at 132,400.
2. **The question (overlap rule or move the row): neither.** At ENTRY 114,000 snare wires costs 103,900 cycles a
   block and fits. The block after a retrigger costs 148,423 once; that figure goes into WHOLE, and the next
   block's test (entry + WHOLE against HARD) leaves the voice out by about 1,300 cycles, though that block would
   have cost 103,900. The voice is not too dear; its record is wrong for one block.
3. **A trial, +19 instructions (82 bytes of `fascia.asm`), two switches:** the marked patch's strike is tested as
   a sounding voice is (entry + WHOLE against HARD), and a FASCIA block's measured cost goes into the slot's words
   at most a quarter above its last WHOLE. On it the runner's own `fsingle` passes every row but one: all eight
   light rows, all four bell-after-snare rows, and the four 118,700 "every" rows with **7 of 7 notes started and
   0 cut pieces** (v0.60: silent after the first note; the tip: fails). The row that fails is the held vibraphone
   beside the snare: with the snare now playing, the pair does not fit, and the vibraphone is the one that gives.
   That is the budget's stage 2 decision (who yields), not a guard bug; section 3 has what I measured of it.
4. (a) `58720eb` (F73) checked with the poke test; `00c87e1` (F72, F66) read. Section 4.

## F74. `0c3e052`: a marked patch's strike is asked 62,500 cycles more than its sounding voice, and every left-out block marks it. Sound (notes missing, for good); `stab/v0.61` WIP, in no build

- **The numbers the rule works with** (read from the runs): LIMIT 255,414, HARD 297,081 (LIMIT + P/16). The walk
  reaches the slot about 35,800 cycles after ENTRY. A strike is tested against LIMIT + (HARD - LIMIT) / 2 =
  276,247 (`budget_strike`); a sounding voice against HARD.
- **The code.** `same()` in `_around_shared`: R12 = WHOLE + HARD - LIMIT, R9 = MAX(R9, R12); `budget_strike`
  then takes (HARD - LIMIT) / 2 off. Net: refused when entry + WHOLE > LIMIT - (HARD - LIMIT) / 2 = 234,581. The
  sounding test is entry + WHOLE > HARD = 297,081. The comment says "a strike fits only where the voice's dearest
  block will"; the arithmetic puts the strike's line 62,500 under that one. (The comment also has the two limits
  the other way round: `budget_sounding` holds a sounding voice to HARD, `budget_strike` a strike to the halfway
  line.) The WHOLE read there is not checked for FASCIA's stamp (by reading; not exercised).
- **The vibraphone** (WHOLE 61,369, strike record 61,503): its own record is refused above ENTRY 178,900; the
  marked rule refuses it above 137,400; the sounding voice fits to 199,900. Between 137,400 and 178,900 a marked
  vibraphone is silent where v0.60 plays every note.
- **How the mark is set without any overload.** `skipped()` now sets CUTFP[t] = SFP[t] for FASCIA, and
  `skipped()` is also where a refused strike goes. A slot's first strike has no record and is asked the floor
  (108,000): refused above ENTRY 132,400, kept, started a block later at half (FKEPT_HALF). So at any steady entry
  from 132,400 up, the first note marks its own patch, and every later strike is refused.
- **Smallest reproductions** (60 blocks; "heard" of 60):

  | scene, SAFE | v0.60 `926f103` | tip `0c3e052` | trial (section 3) |
  |---|---|---|---|
  | vibraphone, steady ENTRY 150,000 | 8 of 8 start, heard 57 | **heard 10** (blocks 3 to 10, and 49, 50) | 8 of 8, heard 57 |
  | tubular bell, steady ENTRY 140,000 | 8 of 8, heard 57 | **heard 10** | not run |
  | vibraphone: first strike at 100,000, ENTRY 160,000 from block 9, one busy frame (block 13 at 262,000) | 8 of 8, heard 58 | **heard 19**: every strike after the busy frame refused (18, 26, 34, 42, 50) | 8 of 8, heard 58 |
  | the same without the busy frame (control) | not run | 8 of 8, heard 58 | not run |
  | the same with it, **GUARD OFF** | not run | 8 of 8, heard 58 | not run |
  | vibraphone, steady 190,000 (control: the floor never fits) | 0 of 8 | 0 of 8 | not run |

  `audit_post.py --scene f --patch 03_vibraphone --k 1.3 --gmode 0 --nb 60 --entries 150000`; the third row adds
  `--entries 160000 --e0 100000 --rise 9 --spike 13:262000`. Worst end in every row is inside P - TAIL (338,667):
  300,260 at most, on the busy frame.
- **It does not come back** (direction 2). After the mark, WHOLE moves only on a strike block: 61,369, 61,130,
  60,892, 60,655, 60,419 at strikes 26 to 50 (1/256 each). At ENTRY 150,000 the strike fits once WHOLE is under
  48,780: about 59 refused notes. Then one note runs, WHOLE is the measured 61,369 again, and the next 59 are
  refused. At 160,000: about 117. CUTFP[t] is cleared by nothing (report 24); a different patch, or a power cycle,
  ends it. I did not look into the two heard blocks at 49 and 50 in the first two rows.
- **Fix, smallest first.** (1) The sign: the marked strike asked WHOLE - (HARD - LIMIT) / 2, so that after
  `budget_strike` its test is the sounding one. 0 bytes net (six instructions for five: +1). Tried, section 3. It
  ends F74 as measured, because a patch whose sounding voice fits is no longer refused by the mark. (2) The mark
  still never clears. With (1) that only matters for a patch near its limit; a clear on a block the voice runs
  whole is about 5 instructions. Not tried.
- **Scenes that would hold it:** `fsingle`'s light rows asserted ("every note starts") at 140,000 and 150,000 as
  well, where v0.60 starts all of them; and one row with a single busy frame after the first note
  (`--spike`-like: one block at ENTRY 262,000), every later note starting.

## 2. The question: the 118,700 "every" rows, and what a retrigger costs

The tip, `FS_HEAVY=114000 FS_KIND=every FS_DEBUG=1 FS_DEBUG2=1` on `fsingle` (the row `0c3e052`'s message names),
the slot's cost word as each block found it:

| block | what ran | cost stored | note |
|---|---|---|---|
| 2 | the first strike | 111,295 | |
| 3 to 9 | the voice | 103,892 to 103,943 | it fits: the walk is reached near 150,000, the block ends near 254,000 |
| 10 | the second strike (the voice still sounding, VOICES 1) | 78,045 | the strike's 104,060 eased by a quarter |
| 11 | the block after it | **148,423** | your message's "old voice's fade plus the new strike"; I did not take it apart. It ran, and ended at 300,975: 3,900 past HARD, 37,700 inside P - TAIL |
| 12 | left out | WHOLE 148,423 | 150,000 + 148,423 is over HARD by about 1,300; SKIPCUT marks the patch |
| 13 on | left out; every later strike refused | WHOLE falls 1/256 a block to 144,981, then stands | `fsingle`: started 0 of 7, 1 cut piece |

So at this entry the patch is not one "that could not keep its notes". It keeps them at 103,900 a block. One
block in eight costs 44,500 more, it is already run and paid for when the guard reads its cost, and the guard then
charges every following block for it. Moving the row to an entry where 148,423 fits under HARD would hide this: a
player's project sits wherever it sits. An overlap rule at admission (the two-block record) is the full answer for
entries where the overlap block truly does not fit in the frame, and it is stage 2's; but it is not needed to stop
the silence here, and it costs a slot word and a memory-map review.

What I would look at first for stage 2, from the same table: **the overlap block is the dearest thing a FASCIA
track does, and it buys one block of the old note's fade.** The guard already owns a fade that costs almost
nothing (CLICKLESS, from LASTS, used for every left-out voice). If a retrigger at VOICES 1 ended the old voice with
that fade, block 11 would cost what block 3 does and the 44,500 would be saved on every retrigger of every FASCIA
track (15,300 on the vibraphone: 76,800 against 61,400). I have not read how the retrigger is built, so this is a
question, not a proposal with a byte count: TO-BUILD Q1.

## 3. The trial: the sounding test for a marked strike, and a slew on the measured cost

Two switches in `guard.py` on the tip (`docs/audit/data/report29_trial_same_hard_whole_slew.diff`):

- `AUD_SAME_HARD`: in `same()`, R12 = WHOLE - (MAX(HARD, LIMIT) - LIMIT) / 2 (F74's fix 1).
- `AUD_WHOLE_SLEW`: in `after()`, FASCIA only, before anything reads R8: if the slot's WHOLE carries FASCIA's
  stamp and is at least 16,384 (an idle slot's is a few hundred), the measured cost is held to WHOLE x 1.25. So the
  overlap block goes into the words as 97,176 (78,045 x 1.25), the next block as its measured 103,923.

Size: `fascia.asm` 36,509 to 36,528 instructions, its last offset 161,436 to 161,518 (+82 bytes); it generates and
assembles. I did not run the image-size preflight.

| the runner's own `fsingle`, SAFE | v0.60 (your figures) | tip `0c3e052` | trial |
|---|---|---|---|
| bell, ENTRY 60,000 to 126,000 (4 rows) | all start | not run here | 8 of 8 each |
| bell, 160,000 (end only) | | not run here | 8 of 8; worst end 297,621 |
| bell after a heavy strike, 100,000 to 125,000 (4 rows) | all start | not run here | 7 of 7 each; worst end 307,223 |
| snare wires every strike, 114,000 | 1 cut piece | started 0 of 7, 1 cut piece (run here) | **7 of 7, 0 cut pieces**; worst end 300,997 |
| snare wires every strike, 118,700 | silent after the first, 0 cut pieces | fails by one note (your message) | **7 of 7, 0 cut pieces**; worst end 305,697 |
| the same, HARD and TUNE moving | pass | fails | 7 of 7, 0; 305,776 |
| the same, HARD locked by turns | pass | fails | 7 of 7, 0; 305,866 |
| the same beside a held vibraphone | pass (the snare silent, the vibraphone clean) | fails | snare 7 of 7, 0 cut pieces; **the vibraphone's blocks are not as alone**: silent from block 3 on (the debug line shows blocks 0 to 15: alone 0.17 to 0.26, beside the snare 0), while the snare's every block is heard |

Every row ends inside P - TAIL (338,667); the worst is 306,780. KILLS stays 0 in the "every" rows.

What the trial does not settle, plainly:

- **The overlap block runs past HARD on every retrigger** (305,697 at 118,700: 8,600 past HARD, 33,000 inside
  P - TAIL) and FASCIA's own deadline did not meet it. On the tip the same block runs to the same place (300,975
  at 114,000), so this is not new with the trial; but the trial makes it happen on every note where the tip and
  v0.60 fall silent after the first. Whether 8,600 past HARD once in eight blocks is acceptable is the budget's
  call; why the deadline let it through I did not look into.
- **The slew under-asks for up to three blocks when a slot's cost truly rises** (a heavier patch on a slot whose
  last WHOLE was a lighter one's: the ask climbs a quarter a block). FASCIA's in-voice checks are the backstop, as
  for any under-guess. The 16,384 line is a guess of mine.
- **A patch that cannot keep its notes** (snare wires on every strike at ENTRY 160,000, 136 blocks, 16 judged
  notes): the trial and the tip are the same: 0 of 16 started, 0 cut pieces, silent; worst end 321,764 and 321,743.
  An entry only just over the fit, where WHOLE's 1/256 fall could let a note in every so often, I did not try.
- **The pair row** is the real cost. With the snare silent (v0.60) the vibraphone is clean; with the snare playing
  the two do not fit together at 118,700 and the held voice loses blocks. The owner's rule (the oldest voice
  yields to a new note, with a fade) and his open D1 (a held voice is never stolen) decide which of the two
  outcomes is right; the guard cannot.
- `fwhole` on the trial: passes (back at block 228 of 600; the tip's own figure not run here to compare). `fsteal`: passes, all four rows. Not run: `grest`, `jorgan`, `qr12`, `fascia`, `stress`,
  LOOSE, and OFF beyond the one row in F74's table.
- My first version of the slew capped from an idle slot's WHOLE (448) and blinded the guard for some 25 blocks;
  its rows passed for the wrong reason and are not in the data folder. The 16,384 line is what replaced it.

## 4. The new commits that port findings

- **`58720eb` (F73).** The loop is skipped when its count is 0. Poke test on the tip (`audit_driven_n.py`, one
  bowed voice, body A's n set at block 8): n 0 and n 1, every block returned in
  both, 214,605 instructions a block after the poke against 242,266 before. **It holds.**
  The scene is not in `fascia`'s runaway part yet (TAKEN says with v0.61).
- **`00c87e1` (F72, F66), by reading, not run:** the hooks' accesses are counted apart and left off the clock by
  default (`MEMCLK_HOOKED=1` for the old clock); `stress` keeps each block's end, read at the next entry, and
  checks the worst. Two things TAKEN promised with it are not there yet: the unit test that hook accesses on the
  clock are zero, and `chords`, `cost`, `rcost`, `fcost` read again on the clean clock (RESUME lists them as next).
  The line is still 0.8.

## Fetched before stopping: `stab/v0.61` had moved to `014842a` (00:40 ET), and F74 is still there, smaller

While this pass measured, `014842a` landed: each strike of a marked patch now lowers its slot's WHOLE by 1/64
(DN2 mk2's v1.06 lesson), and STRUCK is forgiven every 64 blocks. Everything above is on `0c3e052`. One run on
`014842a` (regenerated; SAFE, K 1.3): **the vibraphone at a steady ENTRY 150,000 starts 3 of 8 notes (strikes 2,
26, 50; heard 26 of 60 blocks); v0.60 starts 8 of 8.** The way down works as written: a note comes back every
third strike. But the line it must get under is still the one 62,500 below the sounding test, and the run that
gets in measures WHOLE afresh, so the cycle repeats: two notes in three are missing from a patch that fits with
a third of the frame to spare. F74's fix 1 (the sign) is what ends it; the 1/64 fall is then a sound way down for
the patch that really is too dear. The other rows, and STRUCK_FORGIVE, I did not measure on `014842a`.

## The owner's standing asks

1. Nothing new has both passed the gate and held on a unit; no handoff drafted. F74 is a v0.61 WIP matter only.
2. The crossing ledger was not read again this pass (the time went to the tip); its open RIFT rows stand as report
   25 left them.
3. S1 and S2 have not landed in RIFT.

## Tools and data

- `scripts/audit_post.py`: every row's words now include CUTFP and SFP (raw), and `--poke` takes them.
- `docs/audit/data/r29_*`: the `audit_post.py` runs (logs trimmed to the tables), the `fsingle` logs, the trial's
  diff.
- The container was fresh: the SHARC bench rebuilt from the bench's `emulator/bundles/` (about 15 minutes; the
  bundle's branches arrive as `origin/pin/*`, so the SHARC worktree is added by its commit). Scratch worktrees
  `rift` (`0c3e052`, untouched), `rift60` (`926f103`), `rift2` (the trial); nothing of them committed but the diff;
  nothing built; one runner at a time; no helper agents.

## Where this pass stopped, and what comes next

- Findings F1 to F74. Undecided: F74, and Q1 below.
- Next: whatever answers this report; the trial (or what the build session makes of it) through `grest`, `jorgan`,
  `qr12`, `fstress` and on LOOSE and OFF; the pair row counted block by block against the owner's D1; how the
  retrigger's old voice is ended (Q1), read in `fascia/program.py`; why the deadline lets the overlap block past
  HARD; then direction 3 and the long task where the fifteenth report left them.

# Thirtieth report, 2026-12-16 13:50 to 17:00 ET (the scheduled 13:47 firing, no message): the owner's first hardware calibration read against the emulator; the machine-change charge answered; F74's fix checked

Measured on `stab/v0.61` `c802c79f` (the tip; its objects regenerate unchanged) and on `d4c45f6c` (the source of
0.60-t2 CAL, the build the owner ran). **GUARD SAFE unless a row says OFF** (`--gmode 0`; OFF is `--gmode 2`).
The frame mark is periodic. Nothing built; nothing committed outside `audit/stability`.

New since the last row: `704dea17` to `c802c79f` on `stab/v0.61` (JSEED_DOWN, F74's fix 1, WHOLE_SLEW, the pair
row, VERSION 0.61, the release review's items); `3c3081c7` (`TAKEN-stability.md`: report 29 decided, **backlog 0**,
and one question put to me: the type-change charge); `rc/v0.61` at `bb87b64a`; the bench's
`calibration/2026-12-16/` (the owner's first run of 0.60-t2 CAL on his unit, 13:38 ET) and its `FIRST-READ.md`;
the DN2 mk2 handoff of 12-16 and its reply. No reply doc addressed to me.

## A correction to my own tables first

Reports 11 to 29 used K 1.3 and TAIL 328,000 as "a unit". The owner's run says, for his unit and project: **K 1.28
for a sounding FASCIA voice** (section 1; my K was right to 2 %), and **TAIL 342,000 to 356,000** (mine was 14,000
to 28,000 too kind). Every "fits by N cycles" in those reports is that much tighter on his unit. The rows below use
K 1.28 and TAIL 348,000 where they say "unit figures".

## The short version

1. **The emulator's steady cost matches the unit to 0.1 %.** A vibraphone voice (T1's starting sound, note 60):
   unit 60,440 to 60,540 cycles a block (the median of every FASCIA scene); the runner at K 1.28: 60,425. A first
   strike: unit 78,900 to 80,100; the runner 75,620 (4.4 % under).
2. **F75. 36 of the run's 51 scenes measured nothing.** From `load_fm_4` on, every FASCIA note was refused (DROPS
   +1 a scene, skip bit 0, slot 0 never over 3,400): the 33 `cc_*` scenes and the three load scenes hold no voice
   cost. Cause: the load scenes left 14 of the 16 voice slots on stock machines, and ENTRY stayed at 197,400.
3. **F76. "Velocity 127: 133,000" and retrig's 134,648 are not costs.** They are the word a kill leaves: 1.5 x what
   the voice ran before its deadline cut it (`WHOLE_BUMP`). Every window that shows 132,500 to 134,650 is a window
   where KILLS rose by one; the voice ran about 88,700.
4. **F77. On the unit a retriggered vibraphone is cut by its deadline on 8 of 13 retriggers, with nothing else
   playing** (`retrig_F` 7 of 11, `vel_F` 1 of 2); a strike from rest never (0 of 9). The runner at the unit's
   figures cuts none: it reads a retrigger at the same 75,660 as a strike from rest, and the unit's uncut
   retriggers read 94,700 to 95,500. **A harness limit, about 19,000 cycles, on the block that decides it.** Not
   reproduced here.
5. **F78. One vibraphone alone is silent on SAFE from ENTRY 172,000 (the runner, unit figures; 5 of 5 notes at
   166,000, 0 of 5 at 172,000, both trees). GUARD OFF plays all five and ends 33,000 cycles inside P - TAIL.**
   The unit's ENTRY fits a line: **20,700 + 12,620 x (slots on a stock machine)**, sounding or not; 12 stock slots
   is 172,200, and all 16 is 222,600 (the owner's FUNC photo of 12-11: 222K). So on his unit a FASCIA track is
   silent whenever 12 or more of the 16 voices were last used by stock tracks. The unit showed it at 14 (item 2).
   This is a named cause for the "FASCIA silent or fading until GUARD OFF" reports, in the unit's own numbers.
6. **(b) The type-change charge: none on RIFT.** A slot changing machine with no note costs the ringing voices no
   block (three vibraphones ending 25 to 9,000 cycles under HARD; STRATA, SILT, FASCIA, back to stock). Section 3.
7. **(a) F74's fix holds on the tip**: the vibraphone at 140,000 and 150,000 starts 8 of 8 and is heard on 57 of 60
   blocks (K 1.3, TAIL 328,000, SAFE), as v0.60. `FIRST-READ.md`'s item 5 ("after all_rift nothing settles; slots
   6 and 7 cost 4,800 and 3,700 from then on") is F70's stale word plus what an idle SILT slot costs. Section 4.

No unit risk found: every run here ends inside P - TAIL, and the unit's own kills are the deadline doing its job.

## 1. The unit against the runner (K, TAIL, P)

`calibration/2026-12-16/rift-cal-*.json` (private bench), read per scene into `docs/audit/data/r30_cal_read_by_scene.txt`
(numbers only). The runner: `audit_post.py --patch 03_vibraphone --k 1.28 --tail 348000 --entries 160000 --every 16`,
SAFE, on `d4c45f6c` and on `c802c79f` (the two agree to 30 cycles).

| vibraphone, note 60, cycles | the unit (0.60-t2) | the runner, K 1.28 | ratio |
|---|---|---|---|
| a sounding block (slot 0's cost, median of a scene) | 60,440 to 60,540 | 60,425 | 1.000 to 1.002 |
| the dearest block of a strike from rest (slot max, 9 scenes) | 78,872 to 80,136 | 75,623 | 1.04 to 1.06 |
| the dearest block of a retrigger, not cut (5 windows) | 94,680 to 95,476; twice 78,300 to 78,400 | 75,657 to 75,679 | 1.25 |
| a window with a kill (8 windows) | 132,532 to 134,648 (the bumped word, F76) | no kill | |
| our fixed part (LIMIT - ENTRY - headroom, idle) | about 41,300 | 37,780 | 1.09 |
| TAIL (the held word) | 341,808 to 356,048 | 348,000 (poked) | |
| LIMIT + TAIL | 582,320 to 584,416 | P - P/8 = 583,334 | |

- K 1.28 is the unit's figure for FASCIA's steady voice only. SILT's strike (65,744 rise on the unit), SPALL's
  (11,340) and STRATA's (69,784) were not run here at K 1.28; that is next.
- The tail: within one 91 ms window the raw tail's largest was over the held TAIL (read at the poll) by more than
  4,000 cycles in 406 of 1,214 windows and by more than 8,000 in 7; the most was 8,944
  (`r30_cal_tail_stats.txt`). One unit, one project, 7.5 minutes.
- **ENTRY by slots on stock machines** (`slot_byte` 0), every poll of the run:

  | slots on a stock machine | polls | ENTRY, median | min to max |
  |---|---|---|---|
  | 8 (`all_rift`) | 52 | 121,688 | 121,360 to 123,040 |
  | 10 (idle to `single_T`) | 167 | 146,832 | 146,416 to 148,592 |
  | 11 (`single_M` to `retrig_F`) | 315 | 159,424 | 159,072 to 160,896 |
  | 14 (`load_fm_4` to the end) | 680 | 197,424 | 196,928 to 199,216 |

  12,570 to 12,670 a slot; the intercept 20,700. It does not move with notes: 14 slots read 197,400 with sixteen FM
  notes held and for the six minutes of `cc_*` scenes after them with none. Sixteen slots: 222,600. **What I cannot
  tell from this run:** whether a stock slot that has never played costs the same (the ten at idle had a history I
  do not know), and whether the FM voices were still in a long release during the `cc_*` scenes.
- On this unit a slot handed to a RIFT machine gives back 12,620 cycles of stock time and costs, idle: FASCIA about
  1,900, STRATA 1,000, SPALL 900 to 1,200, SILT 3,700 to 4,900 (the cost words at idle). A sounding vibraphone
  costs 60,440. That exchange rate is the budget's.

## F75. From `load_fm_4` on, every FASCIA note of the calibration run was refused: 36 of 51 scenes hold no voice cost. Measurement (the page); and the unit showing F78. 0.60-t2 CAL, page cal-6

- **Seen:** `r30_cal_read_by_scene.txt`. Every scene from `load_fm_4` to `cc_XMOD_3`: KILLS +0, DROPS +1, skip mask
  0x0001, slot 0's largest cost 2,324 to 3,388 (its idle figure is 1,900), ENTRY 196,900 to 199,200, headroom
  +200 to +4,700 with nothing running. The scenes before it show the voice (60,400 a block).
- **Why:** the three load scenes play FM chords on twelve tracks; the allocator hands them 12 of the 14 slots that
  T1 and T4 were not holding, and no later scene takes them back. ENTRY is 197,400 from then on (section 1), LIMIT
  232,000, our fixed part 41,300: there are no 79,000 cycles for a strike, and the guard drops every note.
- **What it costs the fit:** TYPA, BODA, BODB, CTYP and XMOD have no measured point. The per-option costs the run
  was built for are not in it.
- **Fixes (the page; 0 DSP bytes):** run the `cc_*` scenes before the load scenes; or end each load scene by
  playing T1 to T4 so the slots come back; and mark a scene void when DROPS rose and slot 0 never left its idle
  figure (`cal_read.py` can print it today from the json).
- **The scene that would hold it:** the page's own check, as above. For the DSP: F78's.

## F76. TIMING's largest cost for a slot is 1.5 x what the voice ran on a block its deadline cut. Measurement; `cal_read.py` and `FIRST-READ.md` item 3

- **Seen:** `vel_F`'s polls: the first note (velocity 30, from rest) 80,136, no kill; the second (70) 94,680, no
  kill; the third (127) 133,044 with KILLS +1 in the same window. `retrig_F`: seven windows at 132,532 to 134,648,
  each with KILLS +1; the windows with no kill read 78,308 to 95,476.
- **Why:** `guard._around_shared`'s `killed()`: with `WHOLE_FALLS and WHOLE_BUMP` a cut FASCIA block stores
  max(WHOLE, ran + ran / 2) as the slot's cost (F45's "kept half again"). 133,044 / 1.5 = 88,696 cycles run before
  the cut; the block's headroom agrees (LIMIT + 56,960 = 289,760 is where our part ended, with the voice begun
  near 200,700).
- **So:** a strike at velocity 127 does not cost 133,000. Velocity moved nothing I can see: 30 and 100 from rest
  both read 79,000 to 80,100. What `vel_F` measured on its second and third notes is a retrigger (F77).
- **Fix:** `cal_read.py`: a window where KILLS rose reports max / 1.5 as "ran, cut" and is left out of the costs.
  0 DSP bytes. (TIMING could send the unbumped run instead; that is a DSP word and bytes, not worth it.)

## F77. On the unit a retriggered vibraphone note is cut by its deadline about two times in three, the project otherwise silent; the runner cuts none and reads the retrigger 19,000 cycles low. Sound (a note's first blocks, then a fade: the player hears a short or missing note); 0.60-t2 (v0.60's guard); **the runner does not reproduce it: a harness limit**

- **Seen (the unit):** `retrig_F`, sixteenths at 140 BPM on T1, ENTRY 159,400, LIMIT 232,000: KILLS +7 over twelve
  notes (eleven retriggers). `vel_F`: +1 over two retriggers. Strikes from rest (`single_F`, `poly_F_1` to `_8`,
  the first notes of `vel_F` and `retrig_F`): 0 kills in 9.
- **The runner at the unit's figures** (K 1.28, TAIL 348,000, ENTRY 160,000, SAFE, a strike every 16 blocks,
  `r30_unit128_retrig_*.log`): 0 kills on `d4c45f6c` and on the tip; the retrigger's dearest block 75,657 to
  75,679, the same as the strike from rest (75,623); our part ends 273,000 to 273,700 against HARD 277,085.
  Rising notes as the page plays them (`--notes 60,67,74`), a lower velocity (`--vel 0.71`), and a note-off before
  the retrigger (`--scene ff --off0 12`): the same to 30 cycles.
- **The gap:** the unit's uncut retriggers read 94,680 to 95,476 in five windows (and 78,300 to 78,400 in two),
  against 78,900 to 80,100 from rest. About 16,000 cycles the runner does not have, on the one block that sits
  3,400 cycles under HARD. I did not find what they are. What I ruled out: pitch, velocity, the note-off. What I
  did not test: how the ColdFire sends a retrigger on a VOICES 1 track (the runner's frame sets one trigger bit;
  the unit may send the note-off and the note-on in one frame, or the strike a block later), and memory time (the
  runner's clock here counts instructions x K; a strike that reads link tables from DDR is dearer on the unit, and
  the strike from rest is already 4.4 % over).
- **What it means for the gate:** `fsingle`'s "every" rows, `fsteal`, the pair row and my own reports 25 to 29 all
  judge retriggers on this cost model. A row that passes a retrigger with less than about 20,000 cycles in hand
  says nothing about the unit yet.
- **What would settle it (0 DSP bytes):** two page scenes on T1 with nothing else: the same note retriggered
  without a note-off, and with one 50 ms before; TIMING polled as now. With F76's reading the windows give the
  uncut retrigger's cost directly. And in the runner: `fprof` on a retrigger block under the memory clock.
- **The fix it points at** is report 29's Q1 (deferred to stage 2 on the ground that "the overlap block is paid
  once a note; with the slew it no longer silences anything"): on the unit that block is what the deadline cuts.
  WHOLE_SLEW keeps the bumped figure out of WHOLE, so v0.61 should keep the following notes; it does not stop the
  cut itself. I have not measured v0.61 against a retrigger of 95,000 (the runner cannot make one).

## F78. One vibraphone alone: all notes at ENTRY 166,000, none at 172,000, and GUARD OFF plays them with 33,000 cycles to spare. Sound (a silent track); SAFE; `d4c45f6c` and `c802c79f`; the unit shows it at 14 stock slots

`audit_post.py --patch 03_vibraphone --k 1.28 --tail 348000 --nb 72 --every 16 --notes 60,67,74`
(`r30_unit128_tight_*.log`):

| ENTRY | GUARD | tree | notes started | heard blocks of 72 | kills | our part's worst end | against P - TAIL (318,667) |
|---|---|---|---|---|---|---|---|
| 166,000 | SAFE | `d4c45f6c` | 5 of 5 | 69 | 0 | 279,717 | -38,950 |
| 166,000 | SAFE | `c802c79f` | 5 of 5 | 69 | 0 | 279,742 | -38,925 |
| 172,000 | SAFE | `d4c45f6c` | **0 of 5** | **0** | 0 | 210,406 | -108,261 |
| 172,000 | SAFE | `c802c79f` | **0 of 5** | **0** | 0 | 210,420 | -108,247 |
| 166,000 | OFF | `c802c79f` | 5 of 5 | 70 | 0 | 279,670 | -38,997 |
| 172,000 | OFF | `c802c79f` | 5 of 5 | 70 | 0 | 285,670 | **-32,997** |

- **Why 0 of 5:** the voice would begin at 210,000 and its strike costs 75,650: it would end at 285,700, 8,600 past
  HARD (277,085 = P - TAIL - P/16). Every strike is refused, so none is ever measured: STRIKE stays 0 and WHOLE
  441 for the whole run. Not a deadlock of a word (direction 2): the line itself. HARD keeps P/16 = 41,667 cycles
  in front of the stock tail; the note needs 8,600 of them.
- **Where the unit is:** ENTRY = 20,700 + 12,620 x stock slots (section 1). 11 slots: 159,400 (plays, as the run
  shows). 12: 172,200 (the runner: silent). 14: 197,400 (the unit: silent, 36 scenes). The owner's own project of
  12-11 (ENTRY 222K): no FASCIA voice at all. The unit's strike is 4.4 % dearer than the runner's, so its cliff is
  a little under the runner's.
- **What the margin is for, and what the unit measured:** the stock tail arriving late. On this run the raw tail
  passed the held TAIL by at most 8,944 cycles (section 1).
- **Fixes (the build session's to weigh; none tried on a tree):**
  1. HARD at P - TAIL - P/32: **0 bytes** (a shift count where HARD is made). 20,833 cycles back: the cliff moves
     up by that much ENTRY, which is 1.65 more stock slots on this unit. It leaves 20,833 against a
     tail jitter measured at 8,944 on one unit.
  2. The measured deadline of reports 11 to 13 (P - TAIL - POST - P/64; `audit_post.py --rule post`).
  3. Stage 2 proper: at a note that does not fit, the oldest voice is stolen. Here there is no other voice to
     steal: the note is alone. So stage 2 does not fix this case; only the line does.
- **The scene that would hold it:** `fsingle` light rows at the unit's figures (K 1.28, TAIL 348,000) at ENTRY
  160,000, 172,000 and 185,000, asserting starts, with `stress`'s assertion that our part ends inside P - TAIL.
  Today's light rows stop at 126,000 with TAIL 328,000.
- **Not measured:** LOOSE; other patches; K for testers' units (one unit so far).

## 3. (b) The question in `TAKEN-stability.md`: is a machine change charged at the TYPE change? No

DN2 mk2's F32 was a guard keyed on the frame's TYPE that charged a reset at once. RIFT's guard has no such key:
by reading, no test reads the slot's type, only the stamp in the slot's own words, and a sounding voice is tested
against the clock (entry + its own WHOLE), never against another slot's word. Measured, because reading is not
enough: `scripts/audit_mchange.py` (new). Three tracks hold a vibraphone (struck at blocks 2, 6, 10); slot 8
carries no note and goes stock, STRATA, stock, SILT, stock, FASCIA, stock, eight blocks each from block 20; a
control run never changes it. K 1.3, TAIL 328,000, SAFE, `c802c79f`.

| ENTRY | ringing blocks lost, with the changes | control | kills | our part's worst end (HARD 297,081) |
|---|---|---|---|---|
| 62,000 | 0 | 0 | 0 | 287,830 |
| 68,000 | 0 | 0 | 0 | 293,830 |
| 72,000 | 0 | 0 | 0 | 297,830 |
| 73,000 | 0 | 0 | 0 | 298,830 |
| 74,000 to 76,000 | the third voice never starts, in both runs alike (its strike does not fit) | the same | 0 | |

(The worst end is a strike's block, which the guard lets up to 1,750 past HARD here with no kill; report 29's Q3.)

- At 72,000 the three voices end 295,237: 1,844 under HARD. On the blocks slot 8 is a walk machine's the end moves
  +815 to +1,004 (the slot is tested and left out: SKIPS +1 a block), to 25 cycles under HARD at the closest, and
  no ringing block is lost. On the change's own block: +851 to +1,004, the same as the blocks after it. Going back
  to stock: +36 once.
- With room (ENTRY 62,000, `r30_mc_idle_long.log`) the changed slot runs: FASCIA 450 to 478 a block (K 1.3) from
  its first block; **SILT 4,690 a block for about 50 blocks, then 2,695 for as long as I ran (60 blocks)**, never
  struck. An idle SILT slot costs nearly six idle FASCIA slots. The unit agrees in kind: its two idle SILT slots
  read 3,700 and 4,700 to 4,900, FASCIA 1,900, STRATA 1,000, SPALL 900 to 1,200.
- So: nothing to port from mk2's F32. A note for the budget instead (Q2 below): what an idle SILT slot runs.
- F11 (the click: the old voice cut on the change's block) is as the earlier reports left it; this scene's
  changed slot never sounded.

## 4. (a) The commits that answer report 29, and `FIRST-READ.md` item 5

- **`b26aef8a` (F74, fix 1) with `75866b8e`, `14f0df36`, `c802c79f` (WHOLE_SLEW and its two corrections): F74 is
  gone on the tip.** `audit_post.py --patch 03_vibraphone --k 1.3 --gmode 0 --tail 328000 --nb 60`, `c802c79f`:
  ENTRY 140,000 and 150,000 both start 8 of 8, heard 57 of 60, 0 kills (report 29 on `0c3e052`: heard 10; on
  `014842a`: 3 of 8). **Not run this pass:** the 114,000 and 118,700 "every" rows, OFF and LOOSE, a poke of WHOLE
  under the slew (force it low under a heavy voice and count the blocks to the true cost: by the code, x 1.25 a
  block from 16,384 is nine blocks, with FASCIA's own checks as the only brake), `grest`, `jorgan`, `qr12`. The
  time went to the unit's data. They are first on the next pass's list.
- **`704dea17`, `9319835a` (JSEED_DOWN, JSEED_STRUCK):** read only. The seed is a word that is written on a refused
  strike and replaced by the first measured one; its way down is two steps (3/4, 1/2). No poke run.
- **`FIRST-READ.md` item 5, explained.** In `all_rift` the allocator gave slots 6 to 9 to T2 (SILT, type 20) and T3
  (SPALL, 26). After it slots 6 and 7 read 4,800 to 4,990 and 3,700 to 3,760: what the idle SILT slots 5 and 15
  read before the scene (4,720 and 3,690). From `load_fm_4` on those slots are stock's (`slot_byte` 0) and the
  words do not move again: F70 (a walk cost word is not rewritten once the slot leaves the walk). Nothing stayed
  running. "Settled False" and "drops +1 a scene" are F75.

## The owner's standing asks

1. Nothing new has both passed the gate and held on a unit. One thing for DN2 mk2's side, not drafted as a handoff
   (the build session decides): the entry-by-stock-slots line is stock's behaviour, so it should hold for the mod
   too, and F76's reading applies to any guard that bumps a cut voice's word.
2. The crossing ledger (`feedback/CROSSING-LEDGER.md`, read at `99bfbbd`): two RIFT rows still say "no answer
   found": F28 page slip and F30 (2026-12-15), and the L2 tables (2026-12-05). A third row (the mod's
   `audit_reserve.py --poke`, "RIFT has no such test on record") is out of date: `fwhole` and `audit_post.py
   --poke` are that test. Flagged in `TO-BUILD.md`.
3. S1 and S2 have not landed in RIFT.

## Tools and data

- `scripts/audit_mchange.py` (new, read-only): the machine-change scene of section 3; `--poke` for the changed
  slot's words (not used this pass).
- `scripts/audit_post.py`: `--notes 60,67,74` (each strike takes the next note) and `--vel`.
- `docs/audit/data/r30_*`: the runs above; `r30_cal_read_by_scene.txt` and `r30_cal_tail_stats.txt` are my reading
  of the owner's json (numbers only; the json stays in the private bench). `r30_unit_retrig_*.log` are two runs at
  K 1.7, my first and wrong guess at the unit's K (nothing starts); kept so the guess is on record.
- The container was fresh: the SHARC bench rebuilt from the bench's `emulator/bundles/` and the owner's stock
  files, sha256 checked (about 25 minutes, most of it PyPy's Unicorn wheel; the runner now wants
  `m2_init_9a6cd04f3db7.snap` from the bench's `snapshots/sharc/`). Scratch worktrees `rift` (`c802c79f`) and
  `rift60t2` (`d4c45f6c`), nothing of them committed; nothing built; one runner at a time; no helper agents.

## Where this pass stopped, and what comes next

- Findings F1 to F78. Undecided: F75 to F78, Q1 to Q3 of `TO-BUILD.md`'s entry for this report.
- Next: whatever answers this report; the list section 4 says was not run; SILT's, SPALL's and STRATA's strikes at
  K 1.28 against the unit's rises; F77's 16,000 cycles (`fprof` on a retrigger under the memory clock; how
  `rec.c` and the frame send a VOICES 1 retrigger); F78's rows on LOOSE; then direction 3 and the long task where
  the fifteenth report left them.

# Thirty-first report, 2026-12-16 from about 19:00 ET (a scheduled firing, no message): `perf/fascia-lean` read and measured before it merges; the retriggered strike is tested a block early (F79); two things LEAN changes in a held note (F80, F81)

Measured on `perf/fascia-lean` `9c46b1eb` (stages 1 to 3; its objects regenerate unchanged) against `stab/v0.61`
`c802c79f`. **GUARD SAFE on every row** (`--gmode 0`); I ran nothing on OFF this pass. Unit figures: K 1.28, TAIL
348,000, so HARD is 277,085 and P - TAIL 318,667. The frame mark is periodic. Nothing built; nothing committed
outside `audit/stability`.

New since the last row: the branch `perf/fascia-lean` (`1b697af4` to `9c46b1eb`, 18:13 to 18:55 ET, and `05091cd8`
at 19:18 while I measured: stage 3b, **not measured here**, its diff does not touch the lean pass or the guard);
the bench's `TAKEN-2026-12-16`. Nothing on `stab/*` or `rc/*`; no decision yet on report 30 (F75 to F78 open,
backlog 4); no reply doc; no question put to me. So this pass is (a) on the branch the build session is working,
because it changes what a FASCIA voice costs and that is what directions 1 and 2 rest on.

No correction to report 30 this pass.

## The short version

1. **LEAN does what its note says for a ringing voice, and does not move F78's line.** At the unit's figures the
   vibraphone's ring falls from 60,420 to 47,264 cycles a block (22 % less), and to 31,872 once the exciter ends.
   The strike block falls from 75,625 to 73,834. A lone vibraphone is still silent at ENTRY 172,000 (0 of 5), as
   on v0.61, because the strike is what is refused. One stock slot costs 12,620 of ENTRY on the owner's unit; the
   strike got 1,791 cheaper. Section 1 has where the strike block's cycles go.
2. **F79, both trees: on a retrigger the guard tests and records "the strike" one block before the strike's
   cost.** The block after the trigger runs the old voice (ring cost); the block after that costs the strike and
   is asked 0.75 of the ring. On v0.61 the record is 60,554 for a strike of 75,677; on the lean branch 47,396 for
   73,870. When ENTRY steps up to 174,000 between notes, the strike block is cut by its deadline on both trees;
   v0.61 then stays silent for the rest of the run, the lean branch loses the strike block of every note. This is
   a runner reproduction of a cut retrigger, which F77 did not have.
3. **F80, lean branch only: a TUNE or GEOM step in a held note costs one block 12,855 cycles more** (v0.61:
   1,471). At ENTRY 186,000 that one block ends 6,374 past HARD with no deadline cut, and the voice is then left
   out for 116 blocks (77 ms) although it costs 47,000 and fits. A patch with an LFO on TUNE gets no saving from
   LEAN at all (every block is a full block).
4. **F81, lean branch only (model): POS moved in a held note is no longer heard.** Today the move changes the
   sound by a signal 12 dB under the note; under LEAN the output is identical to the unmoved note until the next
   strike or TUNE/GEOM move. MATL, DAMP, COUP, LPG, TUNE and GEOM still act.
5. **Checked and fine:** the objects regenerate unchanged at `9c46b1eb`; the L2 move passes the layout's own
   checks; the `lean` flag cannot go stale across a body change. One to-do the gate will raise by itself: the
   memory map's footprint baseline still holds the old addresses.

No unit risk found. The worst block of the pass ends 35,208 cycles before P - TAIL.

## 1. What LEAN saves at the unit's figures, and why F78's line stays

`audit_post.py --patch 03_vibraphone --k 1.28 --tail 348000 --nb 72 --every 16 --notes 60,67,74 --gmode 0`
(`r31_f78_lean_safe.log`; v0.61's column is report 30's `r30_unit128_tight_rift.log`, the same command):

| a vibraphone voice, cycles a block, SAFE, K 1.28 | `c802c79f` (v0.61) | `9c46b1eb` (lean) | |
|---|---|---|---|
| the strike block, from rest | 75,625 | 73,834 | -1,791 |
| ringing, exciter still on | 60,420 | 47,264 | -13,156 (22 %) |
| the long ring (exciter ended; block 41 on) | not measured this pass | 31,872 | |
| the block a TUNE step lands on (section 3) | 61,896 | 60,119 | |

| ENTRY (constant) | tree | notes started | heard blocks of 72 | kills | our part's worst end | against HARD (277,085) |
|---|---|---|---|---|---|---|
| 166,000 | `c802c79f` | 5 of 5 | 69 | 0 | 279,742 | +2,657 |
| 166,000 | `9c46b1eb` | 5 of 5 | 69 | 0 | 277,951 | +866 |
| 172,000 | `c802c79f` | **0 of 5** | 0 | 0 | 210,420 | |
| 172,000 | `9c46b1eb` | **0 of 5** | 0 | 0 | 210,420 | |
| 178,000 | `9c46b1eb` | **0 of 5** | 0 | 0 | 216,420 | |

- F78 as report 30 wrote it stands on the lean branch: from rest the strike must fit, and the strike is 2.4 %
  cheaper. The owner's line (ENTRY = 20,700 + 12,620 x stock slots) puts the cliff at the same slot count.
- **Where the strike block goes** (`fprof`, `FPROF_PATCH=03_vibraphone`, before K, `r31_fprof_lean_vib.log`):
  71,722 against 43,781 for the next block. The 27,941 between them:

  | routine | strike block | next block | the strike's extra |
  |---|---|---|---|
  | `body_init` | 8,378 | 0 | 8,378 |
  | `coeffs` (the full pass for both bodies) | 9,946 | 4,330 | 5,616 |
  | `exp2` | 4,312 | 348 | 3,964 |
  | `tab` | 4,128 | 1,118 | 3,010 |
  | `vgauss` + `vbi` (the draws) | 3,436 | under 350 (below the list) | about 3,100 |
  | `wr_fsc`, `gen` and the rest | | | about 4,000 |

  `body_init` is the largest single piece: 5,152 instructions and 674 L2 accesses to set up two bodies, part of it
  zeroing all 24 mode records of each a word at a time. I did not try a smaller one. A strike that costs what a
  full ringing block costs (about 60,000 at K 1.28) would move F78's cliff by one stock slot; nothing in stages 1
  to 3 aims at the strike.

## F79. On a retrigger the guard's strike test and strike record fall on the old voice's last block, one block before the strike's cost. Sound (a cut attack; on v0.61 a silent track after it); SAFE; `c802c79f` and `9c46b1eb`; not new with LEAN, LEAN widens it

- **Seen (constant ENTRY 166,000, VOICES 1, a strike every 16 blocks; S is the trigger's block):**

  | block | `c802c79f`: the voice ran | the words after it | `9c46b1eb`: the voice ran | the words after it |
  |---|---|---|---|---|
  | S (18) | nothing | WHOLE 60,420 | nothing | WHOLE 47,264 |
  | S+1 (19) | 60,554 | **STRIKE := 60,554**; COST 45,416 | 47,396 | **STRIKE := 47,396**; COST 35,547 |
  | S+2 (20) | **75,677** | WHOLE 56,548 | **73,870** | WHOLE 44,261 |
  | S+3 (21) | 61,787 | | 48,613 | |

  From rest the strike's cost is on S+1 (75,625 at block 3) and STRIKE takes it. On a retrigger S+1 is the old
  voice's last ringing block; the guard treats it as the strike block (it records it, and FSTRIKE_EASE eases it
  by a quarter for the next block), and the real strike on S+2 is asked 45,416 (v0.61) or 35,547 (lean): 0.60 and
  0.48 of what it costs. Only the deadline stands between that block and HARD.
- **The smallest reproduction** (ENTRY 166,000 until block 30, then the row's ENTRY; strikes at 2, 18, 34, 50, 66;
  `--e0 166000 --rise 30`; `r31_ramp_*.log`):

  | ENTRY from block 30 | tree | notes started | heard of 72 | kills | what happened | worst end against HARD |
  |---|---|---|---|---|---|---|
  | 174,000 | `c802c79f` | 3 of 5 | 34 | 1 | block 36 (S+2) cut at 71,465; WHOLE := 84,849; silent from 37 to the run's end | +5,816 |
  | 174,000 | `9c46b1eb` | 5 of 5 | 69 | **3** | blocks 36, 52, 68 (each S+2) cut at 69,650; the voice plays on from the block after | +4,007 |
  | 178,000 | `c802c79f` | 3 of 5 | 32 | 0 | the retrigger at 34 refused; the old voice silent from 35 | |
  | 178,000 | `9c46b1eb` | 3 of 5 | 32 | 0 | the same | |
  | 184,000 | both | 2 or 3 of 5 | 28, 32 | 0 | the same | |

  At a constant 172,000 nothing starts (section 1), so this window (rest strike refused, retrigger let in and
  cut) is only reached by a note that started when the frame had room: stock tracks coming in under a FASCIA
  line. I bracketed its top between 174,000 and 178,000 on both trees and did not find which test sets it (it is
  the same on both, so it is not the record).
- **Why LEAN widens it:** the record on S+1 is the ring's cost. On v0.61 that is 80 % of the strike; on the lean
  branch 64 %, and 43 % once a note is retriggered after its exciter has ended (31,872 against 73,870; not run).
- **Against F77** (the unit cut 8 of 13 retriggers with nothing else playing; the runner cut none at 160,000):
  this is the same symptom with a cause the runner shows. It does not explain the unit's 95,000-cycle retrigger
  block; that gap is still open. A harness limit may remain in how the runner sends a VOICES 1 retrigger.
- **Fix, for the build session to weigh (not built, bytes estimated):** when a FASCIA slot is struck while its
  voice sounds, the guard's strike block is S+2, not S+1: no record and no FSTRIKE_EASE on S+1, and S+2 tested at
  the slot's STRIKE as a strike from rest is. One flag bit a slot and about 8 instructions in the walk's `before`
  and `after` (about 50 bytes of `fascia.asm`; it has 734 free after stage 3). The other way is report 29's Q1
  (end the old voice with a fade on S so the new strike is S+1), which you deferred to stage 2; this finding is a
  second reason for it.
- **The scene that would hold it:** an `fsingle` row: the vibraphone every 16 blocks at ENTRY 166,000, ENTRY
  174,000 from block 30; assert no kill on any S+2 and STRIKE within 10 % of the strike from rest.

## F80. LEAN: a TUNE or GEOM step in a held note is a full block, 12,855 cycles over the ring, with no strike to announce it; one step leaves a fitting voice out for 77 ms. Sound; SAFE; `9c46b1eb` only

- **Measured** (`--every 400`, one note; `--panel2 TUNE=66 --swap 21`: TUNE 64 to 66 at block 21;
  `r31_tune_*.log`):

  | tree | ENTRY | block 20 | block 21 (the step) | block 22 | heard |
  |---|---|---|---|---|---|
  | `c802c79f` | 166,000 | 60,425 | 61,896 (+1,471) | 60,420 | every block |
  | `9c46b1eb` | 166,000 | 47,267 | **60,119 (+12,855)** | 47,264 | every block |
  | `9c46b1eb` | 166,000 to block 10, then 183,000 | 47,267 | 60,119; our part ends 280,459 (**HARD + 3,374, not cut**) | 47,264 | every block |
  | `9c46b1eb` | 166,000 to block 10, then 186,000 | 47,267 | 60,119; our part ends 283,459 (**HARD + 6,374, not cut**) | left out | **silent from block 22 to 137 (116 blocks, 77 ms)**, back at 138 |
  | `9c46b1eb`, no step (control) | the same two | | | | every block |

- **Why not cut:** the voice's last deadline check is at 275,296, under the line; the 8,163 cycles of its post
  stage run after it. That is the known shape of the deadline (reports 11 to 13), 35,208 inside P - TAIL here.
- **Why 116 blocks:** WHOLE takes the step block (58,853); the voice no longer fits by 2,900 and is left out; it
  rests, and a voice back from a rest is asked WHOLE x 1.5 (RETURN_MARGIN). WHOLE falls 1/256 a block and has to
  reach 37,424 before 1.5 x WHOLE fits; the voice's true cost is 47,371 the block it returns. WHOLE does fall on
  left-out blocks (direction 2 holds here); the wait is the return margin applied to a one-block figure.
- **What reaches it on a unit:** a ringing FASCIA note in a frame with less than about 13,000 cycles to spare,
  and one click of TUNE or GEOM, a parameter lock, or an LFO's first step on either. On v0.61 the same voice
  would not be sounding in that frame at all (60,420 does not fit at 186,000), so LEAN is still the better tree
  there; the finding is the hole after the step.
- **And the saving it gives up:** a patch with an LFO or slide on TUNE moves the pitch every block, so every
  block is a full block: such a patch rings at about 60,000, not 47,000.
- **Fix to try (a model change inside LEAN, not built):** a TUNE move needs no full block. The lean pass already
  takes f0 new every block; what it keeps (rg, the shape and its gain) depends on GEOM, POS and TILT, not on
  f0. So: `full` on a GEOM move only; on a TUNE move the lean pass, then `retune()`. One thing to mind:
  `_coeffs_lean` sets `prev` to this block's `(s2, sw)`, and `retune()` needs the block before's. About 4
  instructions (the pitch compare split in two). It would also make TUNE vibrato lean. It needs its own likeness
  run and `test_lean_both_ways_bit_exact` with a TUNE move in it.
- **Without that:** the smallest guard-side change is not to let a block whose `lfull` was set by a retune into
  WHOLE (the slew already keeps a strike's overlap out; this is the same case), about 3 instructions.
- **The scene that would hold it:** `fsingle`: one vibraphone, ENTRY 166,000 then 186,000, TUNE stepped at block
  21; assert the voice is heard on at least 55 of the next 60 blocks.
- **Not measured:** eight voices on one track stepped together (each is checked by its own deadline, so I expect
  cuts on the later voices, not a late frame); GEOM; OFF.

## F81. LEAN: POS moved in a held note is not heard until the next strike or TUNE/GEOM move. Sound (a knob, lock or LFO that does nothing while a note rings); the model, so every build with LEAN on; `9c46b1eb`

- **Measured in the model** (`scripts/audit_lean_knob.py`, new: note 60, the knob stepped at block 100, blocks
  110 to 400; the level of "moved minus unmoved"; `r31_lean_knob_vibraphone.txt`):

  | knob stepped | today (`LEAN = False`) | LEAN |
  |---|---|---|
  | POS 28 to 100 | -20.6 dB (the note: -8.2 dB) | **nothing (identical samples)** |
  | MATL 96 to 30 | -14.3 dB | -14.3 dB |
  | DAMP 34 to 90 | -8.8 dB | -8.8 dB |
  | COUP 70 to 0 | -8.9 dB | -8.6 dB |
  | LPG 20 to 100 | -24.8 dB | -24.8 dB |
  | GEOM 64 to 70 | -24.6 dB | -23.9 dB |
  | TUNE 64 to 66 | -5.4 dB | -5.4 dB |

- **Why:** `amp` (the mode's shape from POS and TILT, times its gain) is kept from the last full block, and `b =
  amp x sw` is what body B's input from body A goes through for as long as the note rings (the vibraphone has
  COUP 70). The fascia-lean note says amp is "the strike's shape x gain"; it does not say the knob stops acting.
  TILT I did not test (it is not a panel knob by that name).
- **The DSP equals the model**, so no test fails; the likeness table compares notes with no knob moving.
- **Fix:** either accept it and write it in the note and the manual (the owner's rule: close enough in sound, his
  ears), or a full block when POS or TILT moved (two compares, about 6 instructions), which then carries F80's
  step for an LFO on POS. Recomputing amp for the due quarter of the modes costs the `sin` and `exp2` the stage
  saved. I would ask the owner with a render pair: a held vibraphone with an LFO on POS, today and LEAN.

## 2. (a) What I checked on `9c46b1eb` and found in order

- **The objects regenerate unchanged** (the six generators and `gen_waverider_sharc.py --assemble` in a clean
  worktree: no diff).
- **The L2 move** (fascia.asm 0x200BB800 to 0x200BB400, mverb's lane 0 0x200B7800 to 0x200B7400, its save area
  0x200B7700 to 0x200B7300): the layout's own checks cover each neighbour (lane 0's 16 KB ends at fascia.asm;
  perc.asm's end + 128 B is 0x200B722A, 214 bytes under the save area; mverb.asm and route.asm keep their 256).
  No address in `src`, `scripts`, `csrc` or `test` names the old places.
- **`docs/memmap-footprint.json` still lists 0x200b7700..0x200b7774 and 0x200b7800..0x200bb800** for mverb. The
  gate's `memmap` step should refuse the new spans until they are reviewed and the baseline rewritten; I did not
  run it. Worth doing before the branch merges, with fascia.asm's first KB now where lane 0's last KB was.
- **The `lean` flag** is cleared by the body's init, which is the only place `kind` and `split` are written, so a
  kept rg, q or amp cannot be read by a split body. Not poked. The kept q is rewritten every fourth block; a
  kept rg or amp lasts until the next full block, as a mode's y and d do.
- **QUIET_STRIKE and FAST_GLUE:** read only. The flush and the peak scan compare magnitudes as bits, which orders
  a NaN above every number, so a non-finite mode still reads as the largest; I did not run the sanitizer scene.
- **Not run:** `fascia`, `fsingle`, `stress`, `soak`, `memmap` on the branch; anything on `05091cd8`.

## The owner's standing asks

1. Nothing new has both passed the gate and held on a unit; no handoff drafted. F79 would be DN2 mk2's too only
   if its FASCIA-like walk records a strike the same way; not read.
2. The crossing ledger is unchanged since report 30 read it (09:17 ET); the same two rows are open.
3. S1 and S2 have not landed in RIFT.

## Tools and data

- `scripts/audit_lean_knob.py` (new, read-only, the model alone under CPython).
- `docs/audit/data/r31_*`: the runs above. `audit_post.py` is unchanged.
- The container was fresh: the SHARC bench rebuilt from the bench's `emulator/bundles/` and the owner's stock
  files, sha256 checked. Scratch worktrees `rift` and `riftgen` (`9c46b1eb`) and `rift61` (`c802c79f`), nothing
  of them committed; nothing built; one runner at a time; no helper agents.

## Where this pass stopped, and what comes next

- Findings F1 to F81. Undecided: F75 to F81 (7; the limit is 8, so the next pass opens no new area unless some
  are decided).
- Next: whatever answers this report and report 30; `05091cd8` and whatever follows it on the branch (the
  `read_frame` rewrite first: it is the knobs' scaling); F79's top edge (which test refuses at 178,000); F79 with
  a retrigger after the exciter has ended; F80 on OFF and with eight voices; then report 30's list.

# Thirty-second report, 2026-12-16 19:50 to about 21:20 ET (the scheduled 19:47 firing, no message): `perf/fascia-lean` stages 3b to 5c measured; the strike is 23 % cheaper and the first note starts no sooner (F82); two of my own statements corrected; Q3 of report 31 answered

GUARD SAFE on every row unless the row says OFF. K 1.28, TAIL 348,000 (the owner's unit, report 30). Commits:
`470f3441` (stage 5) for most rows, `f0282450` (stage 5c, the branch's tip at 20:29 ET) where named, against report
31's `c802c79f` (v0.61) figures. HARD is 277,085 and P - TAIL 318,667 in every run. A FASCIA voice begins at
ENTRY + 35,886 on a strike block here.

## 0. Corrections to my own reports

1. **Report 30, F78, "why 0 of 5" and fix 1.** I wrote that the first note is refused because its strike would end
   8,600 past HARD, and that HARD at P - TAIL - P/32 would move the cliff by 20,833 cycles. The arithmetic of the
   fit was right; the test that refuses is another one (F82 below): a first strike is refused on its trigger block,
   kept, and asked `FASCIA_FLOOR / 2` = 54,000 against the halfway line LIMIT + (HARD - LIMIT) / 2 on the next. On
   v0.61 that line (ENTRY 166,366) and the fit line (165,574) are 800 cycles apart, which is why I took one for the
   other. **Fix 1 would move the cliff by 10,417, not 20,833** (the halfway line moves by half of what HARD does).
2. **Report 31, section 1, "F78's line does not move because the strike is what is refused, and the strike is
   2.4 % cheaper", and "a strike that costs what a ringing block costs would move the cliff by one stock slot".**
   Wrong reason and wrong prediction. The line does not read the strike's cost at all: stages 5 to 5c took 17,500
   cycles off the strike and the line is where it was (section 1).

## 1. (a) Stages 3b to 5c: what I checked

- **The objects regenerate unchanged** at `470f3441` and at `f0282450` (the six generators and
  `gen_waverider_sharc.py --assemble` in a clean worktree: no diff).
- **L2_TABLES (stage 4), read:** the copy is 0x200A6000 to 0x200A69B4 with its flag at 0x200A69B4. No word laid
  out in the scratch is in it (the DT2 reader's copy ends at 0x200A5818; the lowest bookkeeping word is
  `MNM_KEYS_OFF` at 0x200A7000; `guard`'s CUTFP, FPW, SFP are at 0x200A7400 on). All 30 references to the span in
  `fascia.asm` are in FASCIA's own routines, `ftl2` and the not-ready path; the `tab` leaf's 19 call sites all lie
  inside FASCIA's voice (by position in the file, not by a call graph). ORGAN and the machines built on it use the
  polynomial sine, so a project with no FASCIA track never reads the copy. `ftl2` is called from FASCIA's dispatch
  before any reader; the not-ready path clears the flag. **Measured:** the copy costs 2,412 cycles once, on the
  walk's first block (block 0 ends 206,084 against 203,672).
- **Two small things on L2_TABLES for before a merge:** `test_v049_nothing_else_in_the_l2_table_span` still only
  checks the scratch words against the DT2 reader's end; it does not know `FSC_TABLES_L2`, so a later `_OFF` at
  +0x2000 to +0x29B8 would pass it (test gap; two lines). And `docs/memmap.json` / `memmap-footprint.json` need
  the span (as report 31 said of the L2 move). I did not run `memmap`: a write into the span by some other object
  at run time is not excluded by reading.
- **INC_ONE (stage 5), read:** it changes the code of every walk machine in `fascia.asm`, not only FASCIA's. It is
  right if `known` is dropped at every label, which the constant-0 form already relies on. The `fascia` step says
  nothing about ORGAN, SILT, LIGATURE, JUNCTION, CONTOUR, SPALL, STRATA, CONTACT and CHORUS: their own bit-exact
  steps are the check (the commit says they run next). I started `fascia` on `470f3441`, saw the bell and the snare
  wires at 0 difference, and stopped it when your own PASS on stage 5b arrived.
- **What a vibraphone voice costs** (`r32_f78_tip_safe.log`, `r32_f78_f0282450_safe.log`):

  | cycles a block, SAFE, K 1.28 | `c802c79f` | `9c46b1eb` | `470f3441` | `f0282450` |
  |---|---|---|---|---|
  | the strike block, from rest | 75,625 | 73,834 | 63,580 | **58,105** (-23 %) |
  | ringing, exciter still on | 60,420 | 47,264 | 37,430 | **36,187** (-40 %) |
  | the block a TUNE step lands on | 61,896 | 60,119 | not run | 49,037 |

- **Every audition patch's strike from rest, `470f3441`** (ENTRY 60,000 so all fit; `r32_strikes_tip_safe.log`;
  the STRIKE word after the strike block, then the ring):

  | strike | ring | patches |
  |---|---|---|
  | 61,478 to 63,582 | 37,430 | kalimba, marimba, vibraphone |
  | 79,411 to 89,363 | 51,361 to 72,983 | tubular bell, wind chimes, plonk membrane, glass bowl, bell tower, tabla, gong morph, tuned kick, wood to glass, snap click, tick on glass, sitar, blown tube, trade bar bell, swell attack |
  | 105,717 to 117,721 | 64,201 to 89,311 | plasticine, glass harmonica, steel pan, tzfm clank, thump tom, col legno, bowed string, bow scrape, bend coupled drums, water droplet |
  | 134,552 and 139,747 | 98,212 and 96,536 | water glass, snare wires |

## F82. The first note of a FASCIA slot is asked a constant, and the lean branch's cheaper strike does not reach the player: at `f0282450` one vibraphone is refused from ENTRY 166,400 and fits until 183,100. Sound (a silent track until the load falls or GUARD is OFF); SAFE and OFF; every tree, visible since stage 5

- **Seen** (`--patch 03_vibraphone --every 16 --notes 60,67,74`, constant ENTRY):

  | ENTRY | GUARD | tree | notes started | heard | kills | our part's worst end against HARD |
  |---|---|---|---|---|---|---|
  | 166,000 | SAFE | `470f3441` | 5 of 5 | 69 of 72 | 0 | -9,379 |
  | 168,000 to 190,000 (nine entries) | SAFE | `470f3441` | **0** | 0 | 0 | |
  | 166,000 | SAFE | `f0282450` | 3 of 3 | 37 of 40 | 0 | -14,854 |
  | 168,000, 172,000 | SAFE | `f0282450` | **0** | 0 | 0 | |
  | 172,000 | OFF | `470f3441` | 3 of 3 | 38 of 40 | 0 | -3,469 |
  | 178,000, 184,000, 196,000 | OFF | `470f3441` | **0** | 0 | 0 | |

- **The test, by the code and confirmed by a trial.** A slot with no strike record is asked `FASCIA_FLOOR`
  (108,000) on its trigger block against the halfway line (256,252 here). Above ENTRY 112,400 that fails, the
  strike is kept, and the block after it is asked half (FKEPT_HALF: 54,000): it starts when
  ENTRY + 35,886 + 54,000 <= 256,252, that is ENTRY <= 166,366. Nothing in that reads what a strike costs. It
  stands for a strike of 74,876 against HARD, which was the vibraphone's on v0.61 to 1 %.
  OFF asks floor - P/8 = 24,667 against LIMIT (235,418): ENTRY <= 174,865.

  | tree | the strike | the note fits under HARD until ENTRY | SAFE starts it until | refused though it fits |
  |---|---|---|---|---|
  | `c802c79f` | 75,625 | 165,574 | 166,366 | none |
  | `470f3441` | 63,580 | 177,619 | 166,366 | 11,253 cycles of ENTRY |
  | `f0282450` | 58,105 | 183,094 | 166,366 | **16,728: 1.33 stock slots on the owner's unit** |

  On the owner's line (ENTRY = 20,700 + 12,620 a stock slot) 12 stock slots are ENTRY 172,140: silent today on
  every tree, and on `f0282450` the note would end 10,950 under HARD.
- **Trial (scratch tree only, `470f3441`, `FASCIA_FLOOR = 86_000`, regenerated; `r32_floor86_*.log`):**

  | scene | ENTRY | today | floor 86,000 |
  |---|---|---|---|
  | vibraphone, constant | 172,000 | 0 of 3 | 3 of 3, 37 of 40 heard, 0 kills, worst end HARD - 3,379 |
  | vibraphone, constant | 176,000 | 0 of 3 | 3 of 3, 37 of 40, 0 kills, HARD + 621 |
  | vibraphone, constant | 178,000 | 0 of 3 | 0 of 3 (predicted edge 177,366) |
  | tubular bell (strike 85,050), constant | 166,000 | 0 of 3, 1 kill | the same |
  | tubular bell, constant | 172,000 | by the arithmetic: refused, no kill (not run) | 0 of 3, **1 kill**, worst end HARD + 8,095 (33,487 inside P - TAIL) |
  | vibraphone, 166,000 then the row's ENTRY from block 30 | 180,000 | by the edge below: 3 of 5, silent after the refused retrigger (run at 178,000: 32 of 72) | 5 of 5, 69 of 72, 0 kills, HARD + 4,530 |
  | the same | 186,000 | the same | 5 of 5, 67 of 72, **3 kills** (F79's cut strike) |

- **What the table says about a lower constant.** It gives the light patches their notes. A heavy patch's first
  note in the newly opened band is struck and cut once, then silent as today (one tick more than today). The
  retrigger's edge moves with it (section 2), past the fit line, so F79's cut strike appears above 177,600 unless
  F79 is fixed first. And OFF's raise is `max(floor - P/8, 0)`: at a floor of 83,333 or less it is nothing, and
  OFF then admits every strike with only FASCIA's own deadline checks behind it.
- **Why a constant cannot be right:** the strikes run from 61,478 to 139,747 (section 1). Today's constant is
  over three patches (refused though they fit) and under twenty-seven (admitted, then the deadline decides: the
  bell plays at 160,000 ending HARD + 6,089 with no kill, and at 166,000 is cut once and silent for the run).
  For those twenty-seven the deadline is already the only real test of a first note.
- **Fixes for you to weigh:**
  1. **0 bytes:** `FASCIA_FLOOR` at 2 x (the lightest audition strike - P/32) once the lean strike is final:
     about 75,000 at `f0282450`. Mind OFF's raise (keep it as its own constant, 0 bytes) and take F79's fix with
     it. The constant is in the unit's cycles, so a unit with another K is off by that ratio.
  2. **Stage 2's shape (not built, not sized):** a slot's first note asked the lightest strike against HARD and
     left to its deadline, as every later note already is through its record; or the expected strike sent with
     the patch over the link (the ColdFire knows the panel; the strike follows the ring's class in the table
     above). Either removes `FASCIA_FLOOR` and FKEPT_HALF's half for FASCIA rather than retuning them.
- **The scene that would hold it:** `fsingle` light rows at K 1.28, TAIL 348,000: the vibraphone alone at ENTRY
  172,000 starts every note with no kill and ends inside HARD + 2,000; the bell at 172,000 has at most one kill.
- **Not measured:** LOOSE; the trial on `f0282450`; other K.

## 2. Report 31's Q3 answered: what refuses a retrigger at 178,000

On `c802c79f`, `9c46b1eb` and `470f3441` the retrigger is admitted at 174,000 and refused at 178,000, with
records of 60,554, 47,396 and 37,572: so the test reads no record. The edge puts what it asks between 63,805 and
67,805 against HARD; `FASCIA_FLOOR / 2 x 1.25` = 67,500 fits (ENTRY <= 174,300), and with the floor at 86,000 the
retrigger was admitted at 180,000 and 186,000 as 53,750 predicts (edge 188,050). I did not trace the compare; the
two edges are the evidence. After the refusal the old voice has ended and every later note is a first note again
(the record's tag is gone), so the track stays silent: 32 of 72 heard at 178,000 (`r32_ramp_tip_safe.log`).

## 3. F79 and F80 on the newer commits

- **F79 stands, and the record is further from the strike.** `470f3441`: STRIKE := 37,572 on the old voice's last
  block, the strike block after it costs 63,608 and is asked 28,179 (0.44 of itself). `f0282450`: 36,313 for
  58,142. Report 31's reproduction (166,000 then 174,000) no longer cuts on `470f3441`: 5 of 5, 69 of 72, 0 kills,
  because the strike now fits there. The cut window is closed only because the retrigger's constant edge (174,300)
  lies under the fit line (177,600); any change to `FASCIA_FLOOR` reopens it (the 186,000 row above).
- **F80 is worse in a tight frame on `f0282450`.** The TUNE step's block is 49,037 against a ring of 36,185
  (+12,852, as before). One note, ENTRY 166,000 then 198,000 from block 10 (the ring fits with 7,775 under HARD),
  TUNE 64 to 66 at block 21 (`r32_tune_f0282450_tight.log`): **the step's block is cut by its deadline, CUTFP is
  set, the cost word reads 67,582, and the note is silent from block 22 to the run's end (128 blocks)**. Report
  31 saw the block run late uncut and the voice return after 116 blocks; here one click of TUNE ends a held note.
  The control (no step) was not rerun on this commit; report 31's control played every block.

## The owner's standing asks

1. Nothing new has both passed the gate and held on a unit; no handoff drafted.
2. The crossing ledger: not reread this pass (unchanged at 09:17 ET when report 30 read it; the same two rows).
3. S1 and S2 have not landed in RIFT.

## Tools and data

- No new script. `docs/audit/data/r32_*`: every run above.
- The container was fresh: the SHARC bench rebuilt by the bench's pins (digikit, selache, PyPy) and the owner's
  stock files, sha256 checked against `manifest.sha256`. Scratch worktrees `rift`, `riftgen` (the lean branch) and
  `rift61`; the floor trial was made and restored in `rift` only; nothing built; one runner at a time; no helper
  agents.
- `35898c9c` on `stab/v0.61` (jlumbre in the default step list) arrived during the pass: read, nothing to check.

## Where this pass stopped, and what comes next

- Findings F1 to F82. Undecided: F75 to F82 (8, the limit: the next pass opens no new area until some are
  decided).
- Next: whatever answers reports 30 to 32; the lean branch's later commits (the same four rows: strike, ring,
  first-note line, the TUNE step); F80's control and OFF on the tip; `memmap` on the lean tip with the new spans;
  then report 30's list.

---

# Thirty-third report, 2026-12-16 23:15 to about 00:45 ET (a firing at about 23:12 ET, no message): `perf/fascia-lean` stage 6 and after (`86f69db5` to `3699fcb2`) checked; the pair row measured at the runner's figures and at the unit's; no new finding

GUARD is named on every row. K 1.28 and TAIL 348,000 (the owner's unit, report 30; HARD 277,085, LIMIT 235,418,
P - TAIL 318,667) unless a row says "runner's figures": K 1.3, TAIL 328,000 (HARD 297,081), which is what
`fsingle` runs. Commits: `3699fcb2` (the lean branch's tip at 23:02 ET, "tip" below), `f0282450` (the tip report
32 measured), `c802c79f` (v0.61). Backlog is 8 of 8 (F75 to F82), so this pass is checks only: what it found is
folded into F50, F79, F80 and F82, and nothing is numbered.

## The short version

- **Stage 6 is in order.** The objects regenerate unchanged at `3699fcb2`. LATE_FAST and DEAD_SKIP do what their
  comments say; each changes one thing beyond time, both small and both measured below. FSC_FIRST and the L2 copy
  at the walk's entry read correctly. Nothing here is a unit risk.
- **F79, F80 and F82 stand on the tip** with the same figures as on `f0282450`.
- **Your note "for the owner / auditor" on the pair row:** at the runner's figures the tip is far better than
  v0.61, not only different. With a snare strike every 64 blocks (43 ms) the held vibraphone is out for one block
  and fades in over the next on each strike; on `c802c79f` the same scene plays the snare as a two-block tick and
  silences the vibraphone for 32 blocks after each one.
- **The same row at the unit's figures fails on the tip as v0.61 does at the runner's.** At TAIL 348,000 the
  snare-wires strike alone does not fit at ENTRY 118,700; it is admitted, cut, and the cut costs the held
  vibraphone 32 blocks. At ENTRY 100,000 the pair plays with one-block pauses. The row's edge is the tail's
  20,000 cycles, about 1.6 stock slots on the owner's line. Test gap: `fsingle` runs the tester's tail, and the
  owner's calibration reads 14,000 to 28,000 more.
- **F50 with a player-facing case (GUARD OFF):** in that scene on OFF the snare plays every note and the held
  vibraphone is silent for the whole run (138 of 140 blocks): it reaches its test at 243,000 to 250,000, past
  LIMIT and under HARD, and OFF tests a sounding voice against LIMIT.
- **A correction of mine:** report 32 said every reader of the L2 copy lies behind `ftl2`. The runner's `silt`
  S-B1 found one that did not; `fbee4ec4` fixes it. I read it as in order and it was not.

## 0. Corrections to my own reports

1. **Report 32, section 1, "`ftl2` is called from FASCIA's dispatch before any reader".** Wrong: a FASCIA voice's
   first block on a slot that had been SILT read the copy before it was made (your `fbee4ec4`; the runner's
   `silt` S-B1 had failed since stage 4). I checked the readers by their position in the file, not by the order
   the walk reaches them. With the copy at `wr_fsc`'s entry no order matters.
2. **Report 32, F80, "silent to the run's end (128 blocks)".** True of that run; the voice is not ended. WHOLE
   falls 1/256 a block from the cut block's bumped word (67,662 on the tip), so by the arithmetic it is back
   after about 140 blocks (93 ms) at that load. Report 31's "116 blocks" was the same mechanism at 186,000.

## 1. (a) `86f69db5` to `3699fcb2`: what I checked

- **Regenerates unchanged** at `3699fcb2` (the six generators and `gen_waverider_sharc.py --assemble`, clean
  worktree: no diff). `fascia` is 162,536 bytes; with LATE_FAST off it is 162,508, so LATE_FAST costs 28.
- **The vibraphone's figures, SAFE, tip** (`r33_f82_tip_safe.log`): strike from rest 58,149, ring 36,230
  (`f0282450`: 58,105 and 36,187). Stage 6 adds about 43 cycles to a voice's block and saves on late ones.
- **F82, SAFE, tip:** ENTRY 166,000 starts 3 of 3 (37 of 40 heard, 0 kills); 168,000, 172,000 and 180,000 start
  none. Unchanged.
- **F79, SAFE, tip:** on the retrigger STRIKE is set to 36,357 on the old voice's last block; the strike block
  after it costs 58,185. Unchanged.
- **F80, SAFE, tip** (`r33_f80_tip_tight.log`, `r33_f80_tip_ctl.log`; ENTRY 166,000 then 198,000 from block 10,
  TUNE 64 to 66 at block 21): the step's block runs 46,575, the deadline fires at 277,969, the word reads 67,662
  (1.45 x what ran: F76), and the note is silent from block 22 to the run's end at block 69. The control (no
  step) plays 67 of 70. Stage 6 saves nothing here: the deadline fires after everything DEAD_SKIP skips.

### LATE_FAST (`guard.before`, `fade_lasts`)

Read: when "now" is already past max(HARD, LIMIT) the leaf sets R8 far out and R9 to 0 and skips the rest: the
expectation, the rest rule's reads, and the two places WHOLE is lowered (WHOLE_FALLS on a tested block,
FSTRIKE_SAME_FALL on a strike of a marked patch). R10 and R13 are kept, so a strike on a late block is kept as
before. The one change beyond time is that **WHOLE does not fall on a late block**.

Poke test (direction 2), SAFE, tip against a scratch tree with `LATE_FAST = False` regenerated
(`r33_lf_on_safe.log`, `r33_lf_off_safe.log`): a held vibraphone at ENTRY 150,000, WHOLE poked to 110,000 before
block 13, blocks 14 to 40 at ENTRY 245,000 (the slot reaches its test at about 281,000, past HARD).

| | LATE_FAST on (tip) | LATE_FAST off |
|---|---|---|
| WHOLE on blocks 14 to 40 (late) | 109,571, held | 109,571 falling to 104,141 |
| WHOLE from block 41 (room again) | falls 1/256 a block: 109,143, 108,717 ... | goes on falling: 103,735 ... |
| the voice | back at the strike of block 50; 33 of 72 heard; 0 kills | the same blocks |
| our part's end on a late block | 282,511 | 282,729 |
| a ringing block's cost | 36,226 | 36,220 |

No lock-out: the word falls again on the first block that is not late, and a slot that is late could not have
run whatever its word said. The price is that a word that is too high recovers later by the number of late
blocks. In this run that changed nothing heard.

Seen in both trees and not chased (backlog): the strikes of blocks 18 and 34 fall on late blocks, are kept, and
are not played when the frame has room again at block 41: 3 of 5 notes start. The poked WHOLE is in play too, so
I do not name the cause.

### DEAD_SKIP (`alive()`, the BUZZ and body B gates)

Read: DEAD_RESUME is on, so a voice the deadline met plays on next block. What a met block now skips leaves that
state one block old: the DC block's `dc_x` and `dc_y`, the level guard's `lim`, the click's counter, BUZZ's
noise draw. The output of the met block itself is `died()`'s fade either way.

Measured, GUARD OFF (the mode in which a met voice plays on at once), tip against `f0282450`:

| scene | what differs between the trees |
|---|---|
| vibraphone, TUNE step in a tight frame (`r33_dc_*_off_step.log`), the same on a busy frame (`..._stepspike`), one busy frame alone (`..._spike`) | nothing: every sample of blocks 18 to 39 equal. The deadline fires late in the block, after the stages DEAD_SKIP skips |
| steel pan, ENTRY 150,000, its strike block met in both trees, then eight frames at ENTRY 199,000 (`r33_ds_*_off_pan.log`) | after the met strike the two outputs differ by a decaying offset: 0.0022 at block 18 (0.7 % of the note's peak of 0.31), 0.0008 at block 39, about 0.92 a block. A met block ends 285,927 on the tip and 287,321 before (1,394 cycles saved; the deadline fired at 279,017 in both) |

So DEAD_SKIP is heard, if at all, as a DC-block transient well under the cut it follows. In order.

On both trees, not from stage 6, and said in case it is not on your list: on OFF a block the deadline met ends
at 0 and the next block starts at the voice's full level with no fade-in. In `r33_dc_tip_off_step.log` block 21
fades from 0.28 to 0 and block 22 begins at 0.1655, 40 % of the note's peak (0.414). CLICKLESS covers the
guard's left-out blocks; `died()`'s return has nothing. Sound; OFF, and SAFE inside a REST_KEEP window by the
code (not run). A fade-in flag set by `died()` would reuse CLICKLESS's ramp; I did not size it.

### FSC_FIRST, `fbee4ec4`, `f8d5dd6a`

- FSC_FIRST: one compare ahead of the nine others, landing on the label the old compare fell into. Read only.
- `fbee4ec4`: the copy is behind LINK_READY and its own flag, at the walk's entry on every block: a load and a
  compare a block for every project once copied. The not-ready path still clears the flag. Read only.
  **Report 32's two small things are still open on the tip:** `test_v049_nothing_else_in_the_l2_table_span`
  does not know `FSC_TABLES_L2`, and `docs/memmap.json` / `memmap-footprint.json` have no entry for the span.
  I did not run `memmap`: without the span declared it can only report the span.
- `f8d5dd6a` (`fkeep` at K 1.25 to 1.75): read, not run.

## 2. The pair row (`3699fcb2`'s PAIR_PAUSES; your note for the owner and me)

New scene in `audit_post.py`: `--scene pv` (the patch of `--patch` struck on track 0 on the strike blocks, a
vibraphone struck once on track 1 at block 1 and held), with `--dump` for both tracks' samples. Snare wires on
track 0, ENTRY as named, 140 blocks, strikes every 64 blocks (43 ms) unless the row says 9.

| figures | GUARD | ENTRY | tree | the snare | the held vibraphone | kills | worst end |
|---|---|---|---|---|---|---|---|
| runner's | SAFE | 118,700 | tip, every 9 | 7 of 7 start | out one block on each strike (blocks 2, 12, 21 ... 57), never silent | 0 | 295,259 |
| runner's | SAFE | 118,700 | tip | 3 of 3, 138 of 140 heard | out one block on each strike (2, 67, 131): a fade from its last sample, then a fade-in block | 0 | 295,262 |
| runner's | SAFE | 118,700 | `c802c79f` | heard on 4 blocks of 140: two blocks a strike, the first strike not at all | silent 32 blocks after each strike (67 to 98, 131 on) | 3 | 305,363 |
| unit's | SAFE | 100,000 | tip | 3 of 3, 138 of 140 | out one block on each strike | 0 | 273,845 |
| unit's | SAFE | 118,700 | tip | heard on 4 blocks of 140 (0.35 then 0.04 at the second strike) | silent 32 blocks after each strike (68 to 99) | 3 | 290,038 |
| unit's | OFF | 118,700 | tip | 3 of 3, 137 of 140 | heard 2 blocks, then silent to the run's end | 3 | 289,989 |

- **Your question.** The dip is two blocks (1.3 ms) in a note at 0.52, on the block the snare's strike (0.52)
  sounds. It is the owner's rule working as he put it. Against `c802c79f` at the same figures it replaces a tick
  and a 21 ms hole. `fsingle`'s nine-block spacing makes the tip look like a new cost; at a spacing a player
  uses, v0.61 was the one with the fault.
- **Why the unit's row fails.** The snare's strike from rest costs about 134,900 here and begins at
  ENTRY + 35,750: alone it fits under HARD only to about ENTRY 106,400, about 6.8 stock slots on the owner's line. At
  118,700 the first strike is admitted and cut (125,163 ran, the deadline fired at 277,096). The second is
  recorded on the block before it (STRIKE = 95,401: F79), costs 132,515, and is cut at 284,868, 7,783 past the
  line. That block leaves the vibraphone out a second time inside REST_ARM, so it rests REST_HOLD. So F79 costs
  the neighbour here as well as the note: refused, the strike would be silent and the vibraphone whole.
- **OFF (F50).** The snare rings at 88,000 to 96,000 a block, so the vibraphone reaches its test at 243,000 to
  250,000 on every block: past LIMIT, and from block 60 on with room under HARD (242,800 + 29,800 = 272,600).
  SAFE would run it there; OFF leaves it out for as long as the snare rings. You deferred F50 for the release
  notes; this is the case a tester on OFF would meet with the lean build.
- **For you to weigh (input):**
  1. `fsingle`'s pair, and its light rows, once more at K 1.28 and TAIL 348,000 (test gap, no DSP bytes). The
     pair at ENTRY 100,000 passes today and would hold the one-block pause; 118,700 documents the edge.
  2. F79's fix (the record taken on the strike's own block) before the lean build ships: it decides between a
     refused strike and a cut one that rests the neighbour.
  3. For stage 2's design: a strike that cannot fit with every held voice paused should be refused before it
     runs. Here it takes the room, is cut, and nobody plays.

## The owner's standing asks

1. Nothing new has both passed the gate and held on a unit; no handoff drafted.
2. The crossing ledger: read again (last updated 2026-12-16 09:17 ET, unchanged). The same two RIFT rows say "no
   answer found" (F28 page slip and F30, 12-15; the L2 tables, 12-05); the lean branch's L2 work is the answer to
   the second, if you want to say so in one line.
3. S1 and S2 have not landed in RIFT.

## Tools and data

- `scripts/audit_post.py`: `--scene pv`, `--dump FILE.json` (both tracks' samples by block). No new script.
- `docs/audit/data/r33_*.log`: every run above (the sample dumps are not committed).
- The container was fresh: the SHARC bench rebuilt from the bench's bundles and pins, the owner's stock files
  sha256 checked against `manifest.sha256`, `m2_init_9a6cd04f3db7.snap` from the bench. Scratch worktrees `rift`
  (`3699fcb2`), `riftprev` (`f0282450`), `rift61` (`c802c79f`) and `riftlf` (the tip with `LATE_FAST = False`,
  regenerated); nothing of them committed; nothing built; one runner at a time; no helper agents.

## Where this pass stopped, and what comes next

- Findings F1 to F82. Undecided: F75 to F82 (8, the limit). Nothing new numbered.
- Not run: LOOSE on any row; the pair's edge between ENTRY 100,000 and 118,700 at the unit's figures (106,400
  is arithmetic); `memmap` on the tip; the kept strike that is not played after the late blocks.
- Next: whatever answers reports 30 to 33; the lean branch's later commits; `memmap` once the span is declared;
  then report 30's list.

# Thirty-fourth report, 2026-12-17 from about 00:25 ET (a firing at about 00:14 ET, no message, a minute after `6072f22d`): F79's fix built three ways as a trial; what refuses a retrigger that fits is OFF's raise, on SAFE too (F83)

GUARD named on every row; SAFE first. `perf/fascia-lean` at `6072f22d` (its DSP source is `3699fcb2`'s; `58e0b5b8`
arrived during the pass and changes `cal_read.py` only). The unit's figures: K 1.28, TAIL 348,000, HARD 277,085.
One FASCIA track, VOICES 1, the vibraphone (`03_vibraphone`) struck every 16 blocks, ENTRY 166,000 until block 30
and the row's ENTRY after it (`--e0 166000 --rise 30`), unless a row says the pair. Nothing built, nothing flashed.
The trial is three switches in a scratch tree, all off in the saved diff (`data/report34_trial_switches.diff`); with
them off the tree regenerates the tip's objects unchanged.

**In this report "S" is the block whose frame carries the trigger.** On a sounding VOICES 1 voice the walk fades
the old voice on S and strikes on S+1 (`note_on`: `pending` and `fading` set; `fade()` on S; `strike()` on S+1).

## Corrections of my own first

1. **Report 32, section 2: "a retrigger is asked a constant, about 67,500 = floor / 2 x 1.25 against HARD".** The
   size was right and the formula a coincidence. The test is `_mask_only`'s raise: on a trigger block the
   expectation is at least `floor - OFF_MARGIN` = 108,000 - 83,333 = 24,667, compared against LIMIT. That is about
   66,000 to 67,600 against HARD (LIMIT read as P/16 under HARD; I did not dump LIMIT). F83 below.
2. **Report 31, F79's table and its Q1.** Block "S (18): nothing" was not the walk's way of taking a retrigger. It
   was the guard refusing that retrigger once: the record then was the strike from rest (58,152), and 58,152 does
   not pass the halfway line at ENTRY 166,000. The note was kept and taken a block later. Every later retrigger
   in that run passed at once, because by then the record was the ring's (36,357). So Q1 is answered: the walk
   fades on the trigger's block; the empty block was a refusal.
3. **Report 31, F79's fix: "about 8 instructions, about 50 bytes; S+2 tested at the slot's STRIKE".** Built: the
   record alone is 38 bytes, and alone it makes every retrigger worse (section 2). It needs a second change.

## 1. Checked (a)

- `98c49bd9` (the test knows `FSC_TABLES_L2`): `test_v049_nothing_else_in_the_l2_table_span` passes here (1 passed).
- `e28ad1b8` (`jlumbre` in the default list): read; the same line as `35898c9c` on `stab/v0.61`.
- `6072f22d` (`TAKEN-stability.md`): reports 30 to 33 decided, F75 to F82. Backlog 0.
- `58e0b5b8` (`cal_read.py` marks a kill's word and dropped FASCIA notes): read; it is F75's and F76's reading.
- The tip regenerates unchanged (all six generators and `gen_waverider_sharc.py --assemble`): `fascia.asm`
  162,536 bytes, 24 under the span's limit of 162,560; the image 1,047,454 (1,121 free).

## 2. F79's fix, built three ways (direction 1: before stage 2 is built)

The build session's decision on F79: "the fix wants a per-slot 'struck this block' from the walk". Trial 1 is
that. It is not enough by itself.

| tree | `fascia.asm` | what it changes |
|---|---|---|
| tip `6072f22d` | 162,536 | |
| trial 1, `AUD_FSTRUCK` | +38 | `FP.strike()` sets one word (`FPW + 4`, inside the span 0x200a7400..c0 the memmap already holds); `gafter`'s `struck()` reads and clears it for FASCIA's stamp in place of the trigger bit. The record and FSTRIKE_EASE fall on the block that struck |
| trial 2, + `AUD_FSTRUCK_HARD` | +60 more (7 instructions; about 42 without the MAX) | `fascia_floor`: a measured record is lowered by (HARD - LIMIT) / 2, which `budget_strike` adds back: a measured strike is asked against HARD, the floor (a guess) still against the halfway line |
| trial 3, + `AUD_RAISE_OFF_ONLY` | +28 more | `_mask_only`'s raise only when GMASK is 0 |

A single word is enough because `gafter` follows the voice in the same slot; no other machine calls `strike()`.

**SAFE, the vibraphone line (`data/r34_*ramp*`):**

| ENTRY from block 30 | tip | trial 1 | trial 2 | trial 3 |
|---|---|---|---|---|
| 166,000 (blocks 18, 19) | **the first retrigger refused once on S** (the old voice out one block, the note a block late); record then 36,357 | **every** retrigger refused once on S | clean: fade on S, strike on S+1 | as trial 2 (not rerun) |
| 174,000 | 5 of 5, 0 kills; S and S+1 run; STRIKE 36,357 to 36,372 for strikes of 58,177 to 58,185 | 5 of 5, 0 kills, **each retrigger: S empty, fade on S+1, strike on S+2**; STRIKE 58,180 to 58,187 | 5 of 5, 0 kills, clean; STRIKE 58,180 to 58,188; worst end HARD - 6,829 | not rerun |
| 180,000 | 3 of 5, 32 of 72 heard: the retrigger at 34 refused, **silent from 35 to the run's end** | not run | the same as the tip | **5 of 5, 69 of 72, 0 kills, worst end 276,257 (HARD - 828)** |
| 186,000 | the same | not run | the same | 5 of 5, 69 of 72, 0 kills; each retrigger refused once on S, kept, struck on S+2, ending 281,645 to 281,653 (HARD + 4,568, uncut; P - TAIL - 37,014) |

Reading:

- **Why trial 1 alone is worse.** On S the guard asks the strike's record against the halfway line. Today the
  record is the ring's (36,357), 21,800 under the strike; the halfway line is about 21,000 under HARD. The two
  errors cancel, so today's retriggers pass where the strike really fits. With the record right (58,187) the same
  test refused every retrigger at 166,000 and at 174,000 (I ran nothing lower): a one-block hole in the old note
  and the new note 0.67 ms late, on every note of the line, where the tip has it once.
- **Trial 2** puts the measured strike against HARD and is clean to the next test, which is F83.
- **Trial 3** plays the line at 180,000 and 186,000, where the tip is silent. At 186,000 the strike does not fit
  under HARD (it ends 4,568 past it, inside the P/16), so each retrigger is refused once, kept and struck at half.
  Above that I did not run it: the strike should meet its deadline and FSTRIKE_SAME's mark take over, as v0.60
  meant. That row is the first thing to run before any of this is taken.

**SAFE, the pair at the unit's figures** (snare wires on track 0 every 64 blocks, a held vibraphone on track 1,
ENTRY 118,700, 140 blocks; the tip's row is report 33's `r33_pv_tip_e64_unit.log`):

| tree | the snare | the held vibraphone | kills | the words |
|---|---|---|---|---|
| tip | 2 of 3 started, heard 4 blocks of 140 | silent 32 blocks after each of two strikes (68 to 99, 132 on) | 3 | STRIKE := 95,401 on S for a strike of 132,515; WHOLE 71,551 (eased) before the cut |
| trial 2, trial 3 | 1 of 3, heard 2 blocks | silent 32 blocks once (68 to 99); **plays through the third strike, which is refused outright** | 2 | STRIKE stays 0 (no uncut strike to record); WHOLE 95,401 before the cut, 149,082 after |

So with the record on the right block a snare that cannot fit is cut once and then refused, not struck, cut and
taking the held note out for 21 ms at every hit.

**OFF, ENTRY 180,000, the line:** tip, trial 2 and trial 3 all refuse the retrigger at 34 and are silent to the
run's end (3 of 5, 33 of 72). OFF asks the floor (108,000) against P - TAIL whatever the record says (F82's OFF
edge). None of the three switches touches it. A fix to weigh, not built: OFF's raise from `min(record, floor)`.

## F83. On SAFE the strike of every light FASCIA patch is asked OFF's raise, not its record; a line that fits goes silent for good at a retrigger. Sound (a silent track); SAFE and OFF; `6072f22d` (in the source since v0.60's FSTRIKE_OWN)

- **Cause, by reading and by trial 3.** `_mask_only` raises a trigger block's expectation to `floor - OFF_MARGIN`
  (24,667 for FASCIA) in every mode. Its comment: "which only OFF can reach below (SAFE and LOOSE already hold
  the floor)". That was true until v0.58 and v0.60: `budget_strike` now takes half of HARD - LIMIT off, and
  `own()` puts the slot's record in place of the floor. So on SAFE a record under about 66,000 to 67,600 is
  replaced by the raise. The vibraphone's strike is 58,185.
- **Evidence.** (1) Trial 3 (the raise on OFF only) plays 180,000 and 186,000. (2) In report 32's floor trial (86,000: a raise of 2,667) the edge left
  174,300 for about 188,000, where the next test binds. (3) OFF refuses at the same block.
- **The smallest reproduction.** The table's 180,000 row on the tip: the retrigger at block 34 would end 828
  under HARD and is refused; the kept note is refused again; the old voice does not come back; the notes at 50
  and 66 are first notes, asked the floor, and do not start. 38 blocks of silence where the line fits.
- **Who meets it.** A FASCIA line at VOICES 1 while stock tracks come in: for the vibraphone, ENTRY between about
  174,300 and 180,800 (where our part ends at HARD; trial 3 played on to 186,000 inside the P/16): about half a
  stock FM slot on the owner's unit (12,600 a slot, report 32). Only a patch whose strike is under about 67,000
  has the band: the vibraphone and the lightest of the 30 audition strikes (report 32's table starts at 61,478
  on `470f3441`). A heavier patch's record is above the raise and is used.
- **Fix, with its cost.** The raise only when GMASK is 0: +28 bytes as built. With trial 2's line it gives the
  rows above. Without trials 1 and 2 the test falls back to today's record, the ring's, 21,800 under the strike:
  so not alone.
- **The scene that would hold it:** an `fsingle` row at K 1.28, TAIL 348,000: the vibraphone every 16 blocks,
  ENTRY 166,000 then 180,000 from block 30; assert 5 of 5 started, no kill, STRIKE within 1 % of the strike from
  rest, and no empty block on a trigger.

## 3. What the room is, and what could pay (direction 1)

The three switches are 126 bytes; the span has 24. Bytes of `fascia.asm` each rule holds on `6072f22d`
(`audit_guard_sizes.py`, one switch off at a time, regenerated and assembled; `data/r34_guard_sizes_6072f22d.log`):

| switch off | bytes | | switch off | bytes |
|---|---|---|---|---|
| FSTRIKE_OWN | 1,004 | | PROBE_SILENT | 110 |
| FSTRIKE_SAME (with the panel fingerprint) | 976 | | FASCIA_WHOLE | 90 |
| STRIKE_EXPECT | 718 | | WHOLE_SLEW | 86 |
| REST_HOLD = 0 | 636 (with RETURN_MARGIN: 686) | | FSTRIKE_SAME_WHOLE | 70 |
| DEAD_COST | 276 | | SKEPT_HALF | 64 |
| WHOLE_FALLS | 218 | | STEAL_RELEASED = 0 | 60 |
| JSEED_DOWN | 172 | | DEAD_RAN | 54 |
| STRIKE_EASE | 164 | | FKEPT_HALF, BUDGET_STRIKE | 34 each |
| KEEP_TESTED | 122 | | KEPT_CLEARS, WHOLE_BUMP | 30 each |
| FSTRIKE | 122 | | LATE_FAST, SILT_TRIG_ROOM = 0 | 28 each |
| RETURN_MARGIN = 0 | 112 | | DEAD_RAN_ALL | 22 |

FSTRIKE_SAME, FSTRIKE_SAME_WHOLE, REST_HOLD, RETURN_MARGIN, JSEED_DOWN, FKEPT_HALF, SKEPT_HALF, PROBE_SILENT,
SILT_TRIG_ROOM and KEPT_CLEARS off together: 2,070. TRIG_KEPT off costs 36 more (it does not fit); CLICKLESS off
does not generate (the rest reads AT); FSTRIKE_EASE off is +12. I name no switch as free: each is a rule with a
runner step behind it. The table is so stage 2's admission can be priced against what it retires. For the
measurements only, the trial trees had KEPT_CLEARS, SKEPT_HALF (SILT's) and JSEED_DOWN (JUNCTION's) off to make
the room; no row above plays SILT or JUNCTION.

## 4. Limits of this pass

- **Harness:** ENTRY is constant within each part of a run; the unit's tail moves by 8,944 (the calibration run),
  which moves every edge here by that much. F77 (the unit's retrigger costs about 19,000 more than the runner's)
  is still open and would lower every ENTRY in section 2 by about that.
- **Not run:** LOOSE; any patch but the vibraphone and the snare wires; trial 3 above 186,000; trial 1 at 180,000
  and 186,000; the runner's own steps on the trial (`fsingle`, `fstress`, `fkeep`, `jorgan`, `grest`): a trial is
  not a port. Standing ask 2 (the crossing ledger) not reread this pass.
- Findings F1 to F83. Undecided: F83.
- Next: whatever answers this report; trial 3's row above the fit line; OFF's raise from the record; the lean
  branch's later commits; `memmap` on the lean tip once its footprint lands; then report 30's list.

# Thirty-fifth report, 2026-12-17 from 13:50 ET (the scheduled 13:47 ET firing, no message): the F79 + F83 port checked on `perf/fascia-lean-f79`; GUARD OFF is now stricter than SAFE on a FASCIA strike (F84); F82 is due and its fix is 0 bytes

GUARD named on every row; SAFE first. `perf/fascia-lean-f79` at `1745031c` (VERSION 0.62-t1, queued for the
laptop's gate behind v0.61's). The unit's figures: K 1.28, TAIL 348,000, HARD 277,085, P - TAIL 318,667. One
FASCIA track, VOICES 1, the vibraphone (`03_vibraphone`) struck every 16 blocks, ENTRY 166,000 until block 30 and
the row's ENTRY after it, unless a row says otherwise. "S" is the block whose frame carries the trigger. Nothing
built, nothing flashed. Two trials in scratch trees, saved with their switches off
(`data/report35_trial_switches.diff`); runs in `data/r35_*`.

No correction of my own this pass.

## 1. Checked (a): the port of report 34

| commit | what I did | result |
|---|---|---|
| `3a688176` (F79_STRUCK, the measured record against HARD, F83_NO_RAISE) | regenerated the tip (six generators, `--assemble`); ran the line and the pair | the tree regenerates unchanged; `fascia.asm` 162,560 bytes, the span's limit exactly (0 free). STRIKE is written on the strike's block (58,176 on S+1). The 16 guard unit tests pass |
| `4b520656` (the raise kept on OFF) | ran OFF at 174,000 to 192,000 | F84 below |
| `39415a41` (`fretrig`) | read; ran it on both trial trees | passes. It runs SAFE only, so it does not hold OFF |
| `9172691c` (gchord's control) | read only | not run |
| `2906089d` (`TAKEN-stability.md`, report 34) | read | the F83 row says "no raise for FASCIA in any mode, OFF included". `4b520656`, three hours later, put the raise back on OFF. The row is out of date |
| `79f73996`, `1745031c`, `3c961a1b` (VERSION, the footprint) | read | FSTRUCKW 0x200a7444 is inside the footprint's span 0x200a7080..74c0 |

**SAFE, the line, tip `1745031c`** (LOOSE at 180,000 is the same as SAFE):

| ENTRY from block 30 | started | heard | kills | worst end | what happens |
|---|---|---|---|---|---|
| 174,000 | 5 of 5 | 69 of 72 | 0 | 270,203 | clean: fade on S, strike on S+1 |
| 180,000 | 5 of 5 | 69 of 72 | 0 | 276,203 (HARD - 882) | clean. Report 34's tip was silent from block 35 |
| 186,000 | 5 of 5 | 69 of 72 | 0 | 281,599 (HARD + 4,514) | each retrigger refused once on S, kept, struck on S+2, uncut |
| 192,000 | 3 of 5 | 34 of 72 | 1 | 283,057 | the row report 34 did not run. The retrigger at 34 is refused on S, the old note fades on 35, the strike is cut on 36 (its check at 277,587), the patch is marked, and the track is silent to the run's end. As v0.60 meant |
| 200,000 | 3 of 5 | 34 of 72 | 1 | 284,465 | the same |
| 212,000 | 2 of 5 | 28 of 72 | 0 | 262,268 | the sounding note itself no longer fits under HARD (it would end at 283,000) and is left out from block 31 |

**The load falls back** (ENTRY 192,000 on blocks 30 to 55, 166,000 before and after; 88 blocks): SAFE: the note
at 34 is cut as above; the note at 50 is refused and kept; on block 56 the kept note starts (6 blocks late, which
is KEEP_MAX) and the note at 66 is clean: 5 of 6 started, 66 of 88 heard. OFF: 5 of 6, 65 of 88, no kill. So the
mark does not outlast the load.

**SAFE, the pair at the unit's figures** (snare wires on track 0 every 64 blocks, a held vibraphone on track 1,
ENTRY 118,700, 140 blocks):

| tree | the snare | the held vibraphone | kills |
|---|---|---|---|
| report 34's tip `6072f22d` | 2 of 3 started, heard 4 blocks | silent 32 blocks after each of two strikes | 3 |
| report 34's trial 2 and 3 | 1 of 3, heard 2 blocks | silent 32 blocks once | 2 |
| tip `1745031c` | 0 of 3, heard 0 blocks: cut once on its first strike (block 3), refused after | **never interrupted** (heard on every block from 2) | 1 |

The port is better than my trial here: the held note is not taken out at all. The snare is silent, as the rule
"a note starts or is silent" asks: its strike is 132,000 and would end 11,000 past HARD.

**`fstress`** (the gate's scene, K 3; it reads the last block's end only, F66):

| tree | A, snare wires | B, water droplet |
|---|---|---|
| stage 6, `3c961a1b` | 0.784, 297 skips | 0.793, 176 skips |
| tip `1745031c` | 0.518, 300 skips | **0.795**, 176 skips |

B is 0.005 P (3,333 cycles, about 1,100 instructions at K 3) under the gate's 0.8. The 0.002 since stage 6 is the
flushes and the click running again on a block the deadline has met (they left `alive()` to pay for F79 and the
OFF raise). v0.60's gate failed this scene's sister at 0.802. Any instruction added to a met block's path is
likely to fail it. I did not look into why A's last block ends so much earlier.

## 2. Poke tests of the new words (direction 2)

| word forced | when | SAFE, ENTRY from block 30 | result |
|---|---|---|---|
| FSTRUCKW := 1 | block 24 (a ring block) | 180,000 | `gafter` takes block 24 for a strike: STRIKE := 36,224 (the ring's cost), COST and WHOLE eased to 27,168 for one block. The word is cleared in that same block. The strike at 35 writes 58,176. 5 of 5, 69 of 72, no kill. **It recovers in one block; the wrong record lasts until the next strike** |
| STRIKE[t] := 200,000 | block 24 | 176,000 | 5 of 5, 69 of 72: the retrigger is refused on S, kept, and the kept strike (asked at half) runs and writes 58,176. **Recovers** |
| STRIKE[t] := 200,000 | block 24 | 180,000 | **3 of 5, 32 of 72, silent from block 34 to the run's end.** The record is capped at the floor (108,000) and asked against HARD: 215,100 + 108,000. The kept strike is asked 64,400 against HARD and misses by 2,400. Nothing lowers STRIKE[t]: only an uncut strike writes it |

FSTRUCKW cannot stay set: every FASCIA `gafter` clears it. By reading I found no path where `strike()` runs and
`gafter` does not; I did not trace one.

The third row is the same edge as a slot's first note (F82), reached another way: a record at or over the floor
is asked what a first note is asked. A heavier patch struck on the slot before (a sound lock, a preset change,
an edit) leaves such a record. Between about 177,600 and 188,000 a light patch after a heavy one stays silent
while the load stays, where its own record plays (the 180,000 and 186,000 rows above). Under 177,600 it costs
one note a block of delay.

## 3. F82 is due: a slot's first FASCIA note on the tip, and a fix of 0 bytes (direction 1)

F82 was deferred "with F79". F79 is in. The first note of a slot (STRIKE[t] empty: after power-on or a project
load), ENTRY constant, 24 blocks, notes at blocks 2 and 18:

| ENTRY | SAFE tip `1745031c` | SAFE trial B | OFF tip |
|---|---|---|---|
| 110,000 | starts on S+0 (22 of 24) | the same | |
| 116,000 | a block late (21 of 24) | on S+0 (22 of 24) | |
| 160,000, 166,000 | a block late | a block late | 166,000: on S+0 |
| 170,000 | **0 of 2, silent** | a block late (21 of 24) | 172,000: on S+0 |
| 176,000 | **0 of 2, silent** | a block late (21 of 24) | **0 of 2, silent** |
| 182,000 | 0 of 2, silent | 0 of 2, silent | 0 of 2, silent |

In the silent rows our part ends at 208,000 to 220,000: 98,000 to 110,000 cycles of the frame are unused before
P - TAIL. The same line with a record plays at 180,000 and 186,000 (section 1). So a FASCIA track whose first
note arrives while the stock tracks hold ENTRY between about 166,400 and 184,000 never starts on SAFE until the
load falls. That is F78's region: about twelve stock slots sounding when the FASCIA track comes in.

- **Trial B** (`AUD_FLOOR_HARD`): `fascia_floor` takes (HARD - LIMIT) / 2 off the floor's guess too, not only
  off a measured record. The five instructions move out of `measured()`; `fascia.asm` stays 162,560 bytes
  (**+0**). The first note is then asked 108,000 against HARD, and a kept one 64,400 against HARD: it starts to
  about 177,600 (measured: 176,000 yes, 182,000 no), and on its own block to about 134,000 (from 113,000).
- **The runner on trial B:** `gfloor` 8 of 8, `fretrig`, `fstress` (0.518 / 0.795, as the tip) and `fsingle`
  (every row, 1,227 s) pass. One row at the old scene's figures (the bell, K 3, TAIL 0.29 P, SAFE): starts at
  ENTRY 120,000 and 160,000 with no kill; at 200,000 it is cut once and silent, our part ending 24,313 before
  P - TAIL. I ran no tip control for that row.
- **What it risks:** the halfway line was put in at v0.58 because a floor strike against HARD ran our part
  9,000 past P - TAIL at K 3, before the in-voice deadline gates. `fsingle` holds that today. A heavy patch's
  first note is started more often and cut once (then marked) where the tip refuses it.
- **It does not move** the STRIKE-poke row at 180,000 (a capped record is on the measured path already).
- **The scene that would hold it:** `fsingle` at K 1.28, TAIL 348,000, the vibraphone, ENTRY 172,000 from block
  0: the first note starts within two blocks.

## F84. GUARD OFF refuses a FASCIA retrigger that SAFE plays; the track is silent for good. Sound; OFF only; `1745031c` (OFF has had it since v0.60; `3a688176` took it out, `4b520656` put it back for `gfloor` (b); on v0.61 SAFE had it too, F83)

- **Measured, OFF, the line:**

| ENTRY from block 30 | OFF tip `1745031c` | SAFE tip | OFF trial A |
|---|---|---|---|
| 174,000 | 5 of 5, 70 of 72 | 5 of 5 | not run |
| 180,000 | **3 of 5, 33 of 72: silent from block 35** | 5 of 5 | 5 of 5, 70 of 72, 0 kills, worst end 276,206 |
| 186,000 | **3 of 5, 33 of 72** | 5 of 5 | 5 of 5, 70 of 72, 0 kills, worst end 282,206 (P - TAIL - 36,461) |
| 192,000 | 3 of 5, 33 of 72 | 3 of 5 (cut once, marked, silent) | 5 of 5, 70 of 72, 3 kills: each strike is cut at its last check (53,600 of 58,177 run) and the note goes on; worst end 283,664 |

- **Cause.** On OFF the mask leaves R9 = 0 and `F83_OFF_RAISE` puts back floor - P/8 = 24,667 against LIMIT on
  every trigger block: the strike is asked 108,000 against P - TAIL whatever its record says. From ENTRY 175,500
  that refuses the vibraphone, whose strike is 58,176. The kept note is asked the same and dropped. Testers
  switch to OFF when SAFE drops notes; here OFF drops the ones SAFE plays.
- **The smallest reproduction.** The 180,000 row: `audit_post.py --scene f --k 1.28 --tail 348000 --every 16
  --nb 72 --e0 166000 --rise 30 --entries 180000 --gmode 2`.
- **Fix, trial A** (`AUD_OFF_MIN`): on a trigger block OFF asks min(what SAFE would ask, floor - P/8). The mask
  goes into R11, R9 keeps the unmasked expectation, one MIN and one PASS: **+2 instructions, +8 bytes**
  (162,568; the span has 0). A first note and a capped heavy record still get 24,667, so OFF is never stricter
  than today and never stricter than SAFE. I name nothing as free to pay the 8 bytes; the trial tree had
  KEPT_CLEARS off (30 bytes) for the measurement only.
- **It needs one scene change.** `gfloor` (b)'s strike run pokes LIMIT alone, which puts the halfway line far
  above the poked room; with trial A that strike plays and (b) fails. With HARD poked beside LIMIT, as (a) and
  (b)'s control already do, `gfloor` is 8 of 8. `gmode` and `fretrig` pass. SAFE at 180,000 on the trial tree:
  the same blocks as the tip (ends differ by 2 to 3 cycles, the two instructions).
- **QA B1's rule** (OFF never lets a strike run past the frame's end) holds in every trial row: the latest end
  is 35,003 before P - TAIL, cut by the in-voice checks.
- **The scene that would hold it:** `fretrig` a second time with `FS_MODE=2`: every note starts at 180,000 on OFF.

## 4. Limits of this pass

- **Harness:** ENTRY is constant within each part of a run; the unit's tail moves by 8,944, which moves every
  edge here by that much. F77 (the unit's retrigger costs about 19,000 more) would lower every ENTRY by about
  that. `fstress` and `fsingle` are the runner's own; nothing here ran on a unit.
- **Not run:** trial A and trial B together; trial A at 174,000; `fkeep`, `jorgan`, `grest`, `gchord` on either
  trial; any patch but the vibraphone, the snare wires and one bell row; `memmap` on the tip (the build
  session's own run made the footprint). A trial is not a port.
- **Standing asks.** 1: nothing new has held on a unit. 2: the crossing ledger (updated 09:17 ET) still shows
  "F28 page slip and F30" and "L2 tables" as "no answer found"; RIFT's record is F64, deferred to v0.61 and
  measured on `cal/timing`, with no reply doc. 3: not landed.
- Findings F1 to F84. Undecided: F84. Due again: F82.
- Next: whatever answers this report; the two trials together through `fkeep`, `jorgan`, `grest` if asked; why
  `fstress` A's last block moved; then direction 3 (JUNCTION's hats, Q-R-10), which had no time in the last
  three passes.

# Thirty-sixth report, 2026-12-17 from 19:50 ET (the scheduled 19:47 ET firing, no message): the F82 + F84 port checked on `perf/fascia-lean-t2`; on GUARD OFF a FASCIA strike is asked nothing, not min(SAFE's, floor - P/8) (F85); a 14-byte trial

GUARD named on every row; SAFE first. `perf/fascia-lean-t2` at `db309a25` (code `315d4530`; the laptop's gate is
running v0.62-t1 at `1745031c`, which does not hold this commit). The unit's figures: K 1.28, TAIL 348,000; the
guard's words as read in the runs: LIMIT 235,418, HARD 277,085 (HARD - LIMIT is P/16, 41,667), P - TAIL 318,667.
One FASCIA track, VOICES 1, the vibraphone (`03_vibraphone`) unless a row names another patch. "S" is the block
whose frame carries the trigger. Nothing built, nothing flashed. One trial in a scratch tree, saved as
`data/report36_trial_c.diff`; runs in `data/r36_*`.

## The short version

- **The port does what report 35 measured for the vibraphone.** SAFE: the first note starts to 176,000 (silent
  from 170,000 before); the line is unchanged. OFF: the line plays at 180,000 and 186,000. The tree regenerates
  unchanged; `gfloor`, `fretrig` (SAFE and OFF), `fstress`, `gmode`, `grest` and `fsingle` pass on it.
- **But OFF is not asking what the commit and `TAKEN-stability.md` say (F85).** On OFF the mode has already
  zeroed the strike's expectation inside `gbefore`, so `_mask_only` never sees "what SAFE would ask". Every
  FASCIA strike on OFF is asked -20,834 against LIMIT, whatever its patch or record, and the floor - P/8 raise
  is never reached. My trial A had the same hole and my report said otherwise: corrected below.
- **What that means for a player on OFF:** light notes play further than before (good; a first vibraphone note
  starts at 182,000 where SAFE is silent). A heavy patch that cannot fit is now struck, cut by the deadline on
  every block of the note and never heard, where the tip before refused it at no cost. The frame holds in every
  row (the latest end is 31,953 before P - TAIL).
- **`fstress` B is at 0.797 against the gate's 0.8** (0.795 before; FSC_FIRST went off to pay for F84).
- **Trial C:** the raise that OFF cannot reach taken out and FSC_FIRST back on: 14 bytes free, the same blocks on every row I ran, `gfloor` 8 of 8 without the raise, `fstress` B back to 0.795. Not a port.

## Corrections of my own first

- **Report 35, F84's fix, "A first note and a capped heavy record still get 24,667, so OFF is never stricter
  than today".** Not measured, and wrong. Trial A kept "the unmasked expectation" in R9, but on OFF that
  expectation is already 0: `_floor_after_mode` masks the strike's floor (R11) with GMASK inside `gbefore`, and
  `own()` then copies the masked R11 into R9. So trial A, like the port, asked every OFF strike nothing. Its
  rows (the vibraphone line) were right; the sentence about a first note and a heavy record was not. I ran no
  first note and no heavy patch on trial A.
- **Report 35, F84's cause, "the strike is asked 108,000 against P - TAIL".** Loose wording: it was asked 24,667
  against LIMIT (235,418), which is the same line (LIMIT is P - TAIL less P/8).

## 1. Checked (a): `315d4530` (F82_FLOOR_HARD, F84_OFF_MIN, FSC_FIRST off) and `db309a25`

| what I did | result |
|---|---|
| regenerated the tip (six generators, `--assemble`) | unchanged; `fascia.asm` 36,854 instructions, the object 162,560 bytes (the span's limit, 0 free). The 16 guard unit tests pass |
| `db309a25` (`TAKEN-stability.md`, report 35) | read. The F84 row says "OFF never asks more than SAFE; QA B1's rule is held by the in-voice deadline". The first half is true and understated (F85); the second is what the rows below show |

**SAFE, the line** (ENTRY 166,000 to block 30, the row's ENTRY after; 72 blocks; tip `db309a25`):

| ENTRY from block 30 | started | heard | kills | worst end | against `1745031c` |
|---|---|---|---|---|---|
| 174,000 | 5 of 5 | 69 of 72 | 0 | 270,220 | the same (+17 cycles) |
| 180,000 | 5 of 5 | 69 of 72 | 0 | 276,220 | the same |
| 186,000 | 5 of 5 | 69 of 72 | 0 | 281,616 | the same |
| 192,000 | 3 of 5 | 34 of 72 | 1 | 283,074 | the same (cut once, marked, silent) |

**SAFE, a slot's first note** (ENTRY constant, 24 blocks, notes at blocks 2 and 18; F82):

| ENTRY | tip `db309a25` | `1745031c` (report 35) |
|---|---|---|
| 116,000 | on S+0 (22 of 24) | a block late |
| 166,000, 170,000, 176,000 | a block late (21 of 24), no kill, worst end 272,293 | 166,000 late; **170,000 and 176,000 silent** |
| 182,000 | 0 of 2, silent, no kill | silent |

As trial B. The first strike is asked 66,333 against LIMIT (108,000 against HARD); the kept one starts.

**OFF, the line** (the same scene):

| ENTRY from block 30 | started | heard | kills | worst end | against `1745031c` |
|---|---|---|---|---|---|
| 174,000 | 5 of 5 | 70 of 72 | 0 | 270,221 | the same |
| 180,000 | 5 of 5 | 70 of 72 | 0 | 276,221 | **silent from block 35 before** |
| 186,000 | 5 of 5 | 70 of 72 | 0 | 282,221 (P - TAIL - 36,446) | silent before |
| 192,000 | 5 of 5 | 70 of 72 | 3 | 283,680 | silent before. Each strike is cut at its last check and the note goes on |

**The runner's own steps on `db309a25`** (the commit says "not yet run"):

| step | result |
|---|---|
| `gfloor` | 8 of 8 (69 s). (b)'s strike run is now refused by TRIG_ROOM, not by the raise: see F85 |
| `fretrig` | passes on SAFE and OFF: 5 of 5 each, worst end 276,220 and 276,221 |
| `fstress` | A 0.520, 300 skips; **B 0.797**, 176 skips (0.795 on `1745031c`; the gate asks under 0.8: 2,000 cycles left, about 670 instructions at K 3) |
| `gmode` | passes (278 s) |
| `grest` | passes at K 1.5, 2.0, 2.5 (1,312 s) |
| `fsingle` | passes, every row (976 s) |
| `fkeep`, `gchord`, `jorgan` | **not run** (the time went to F85) |

## F85. On GUARD OFF a FASCIA strike is asked nothing at all: `F84_OFF_MIN` never sees SAFE's figure, and the floor - P/8 raise cannot be reached. Function (the code is not what its comment and the decision say) and sound (a heavy patch on OFF); OFF only; `db309a25`

- **Measured** (`audit_post.py --ask 1`, new this pass: R8 and R9 read at the walk's test, after `_mask_only`):

| GUARD | block | R9 asked, against LIMIT 235,418 | what it is |
|---|---|---|---|
| SAFE | the first strike (no record) | 66,333 | floor 108,000 less 41,667 |
| SAFE | a retrigger with a record of 58,146 | 16,479 | the record less 41,667 |
| OFF | the first strike | **-20,834** | 0 less (HARD - LIMIT) / 2 |
| OFF | a retrigger with a record of 58,149 | **-20,834** | the same: the record is not read |
| OFF | a retrigger of a patch marked by a cut (CUTFP) | -5,445 | WHOLE 36,222 less 41,667 (`same()`) |
| OFF | a sounding block, WHOLE 37,424 | -4,243 | WHOLE less 41,667 (it was 0 before the port) |
| OFF | a sounding block, WHOLE 43,612 or more | 0 | min(1,945, 0) |

- **Cause.** `gbefore` runs `_floor_after_mode` before `own()`: it ANDs the strike's floor (R11, from
  `fascia_floor`) with GMASK, which is 0 on OFF, and `own()` sets R9 = R11. `budget_strike` then takes
  (HARD - LIMIT) / 2 off. `_mask_only` gets R9 = -20,834 on OFF, not SAFE's figure. In `F84_OFF_MIN`: R11 =
  R9 AND 0 = 0; on a trigger block R11 = 24,667; R9 = MIN(R9, R11) = R9, since R9 is never above 0 there. The
  comment "Expectations are never negative" is not so. FASCIA passes no `expect()`, so nothing raises R9 between.
- **So on OFF, on the tip:** a FASCIA strike starts whenever the walk reaches it by HARD - TRIG_ROOM (237,085),
  whatever it costs. Only its own deadline checks bound it. A sounding FASCIA voice lighter than 41,667 a block
  is now tested as on SAFE (its WHOLE against HARD) and one heavier as before (now against LIMIT). I found no
  row where that is worse than before the port.
- **The frame holds.** Every OFF row of this pass ends inside the frame; the latest is the bell's cut strike at
  ENTRY 200,000, 31,953 before P - TAIL. QA B1's rule rests on FASCIA's in-voice deadline alone now; the raise
  that v0.41 put in for it does nothing for FASCIA. `gfloor` (b) still passes because, with HARD poked beside
  LIMIT, 18,000 of room is inside TRIG_ROOM (40,000) and `gbefore` marks the strike late.
- **What a player gets, OFF against SAFE, a slot's first note:**

| patch | ENTRY | SAFE | OFF tip `db309a25` | OFF before the port |
|---|---|---|---|---|
| vibraphone | 176,000 | a block late, whole | on S+0, whole | silent |
| vibraphone | 182,000 | silent | **on S+0, whole**, end 277,674 | silent |
| vibraphone | 196,000 | not run | the first strike cut and lost; the second note heard (21 of 24), 2 kills | not run |
| vibraphone | 206,000, 216,000 | not run | silent, no kill (past TRIG_ROOM) | not run |
| tubular bell | 150,000 | a block late, whole | on S+0, whole | not run |
| tubular bell | 182,000 | silent, no kill | heard 21 of 24; **each strike cut once** (2 kills) | not run |
| tubular bell | 200,000 | silent, no kill | **never heard; cut on 15 of 24 blocks** (about 46,000 cycles a block to the deadline) | not run |
| bowed string, BEND 100 | 150,000 | cut once, marked, silent | heard 21 of 24, each strike cut once | not run |
| bowed string, BEND 100 | 182,000 | silent, no kill | **never heard; cut on 16 of 24 blocks** (about 64,000 cycles a block) | not run |

  The last rows are F50's state (on OFF a voice that does not fit is run to the deadline every block and never
  heard), which a strike could not enter before: the raise refused it. In the bowed string's row the first note
  is cut on all 16 blocks until the next trigger, and the second strike (the patch now marked) is refused. I ran
  one voice only. With other RIFT voices behind it in the walk, those blocks are theirs lost: not measured.
- **The smallest reproduction.** `audit_post.py --scene f --k 1.28 --tail 348000 --every 16 --nb 24 --ask 1
  --patch 23_bowed_string_resin --panel BEND=100 --entries 182000 --gmode 2`.
- **Two ways to settle it; the build session's choice.**
  1. **Say what it is and take the dead code out (trial C, measured below).** OFF asks a FASCIA strike nothing;
     the deadline holds the frame. `_mask_only`'s FASCIA branch becomes three instructions (R11 = GMASK; R11 =
     R9 AND R11; R9 = MIN(R9, R11)): -5 instructions, **-20 bytes**, the same code path on every row I ran.
     The heavy-patch rows above stay as they are, under F50.
  2. **Make it min(SAFE's, floor - P/8) as decided.** `own()` needs the strike's floor before GMASK took it: one
     register kept across `_floor_after_mode` (it clobbers R11 to R13) or the mask moved after `own()` for
     FASCIA's stamp. I did not build it; my guess is 3 to 5 instructions (12 to 20 bytes) in `gbefore`, which the
     span does not have. It would refuse the heavy rows at no cost (as before the port) and would also put
     back a silent first vibraphone note on OFF from about 175,500, where the tip plays it whole.
  A third, for stage 2 rather than now: F50's own fix (a voice the deadline cut on N blocks in a row is stolen on
  OFF too) closes the heavy rows whichever way this goes.
- **The scene that would hold it:** `fretrig`'s OFF half with a third run: a patch whose strike cannot fit (the
  bowed string at BEND 100, ENTRY 182,000): our part ends by P - TAIL on every block (it does today), and either
  "no block is cut" (way 2) or "cut on at most N blocks a note" (way 1 with F50's fix).

## 2. Trial C: the unreachable raise out, FSC_FIRST back on (`AUD_NO_RAISE`)

`_mask_only`'s FASCIA branch without the `ifz(R10) / ifz(R11) / R11 = off` raise, and `fascia.program.FSC_FIRST`
back to True. `fascia.asm` 36,850 instructions, the object **162,546 bytes: 14 free** (the raise is 20 bytes;
FSC_FIRST costs 6). Regenerated in a scratch tree; nothing of it committed but the diff, with the switch
`AUD_NO_RAISE`.

| run | tip `db309a25` | trial C |
|---|---|---|
| OFF, first note, 182,000 | on S+0, 22 of 24, end 278,221, asked -20,834 | the same blocks, end 278,203, asked -20,834 |
| OFF, first note, 196,000 | 21 of 24, 2 kills, asked -20,834 then -5,445 | the same blocks, -20,834 then -5,448 |
| OFF, the line, 180,000 | 5 of 5, 70 of 72, 276,221 | 5 of 5, 70 of 72, 276,203 |
| OFF, the line, 192,000 | 5 of 5, 70 of 72, 3 kills | the same |
| SAFE, the line, 180,000 | 5 of 5, 69 of 72, 276,220 | 5 of 5, 69 of 72, 276,202 |
| SAFE, the line, 192,000 | 3 of 5, 34 of 72, 1 kill | the same |
| `gfloor` | 8 of 8 | **8 of 8**: (b) does not need the raise |
| `fretrig` | passes, SAFE and OFF | passes, SAFE and OFF |
| `fstress` | A 0.520, B 0.797 | A 0.517, **B 0.795** (466 instructions a block fewer) |

The ends differ by 18 cycles (FSC_FIRST's shorter walk test). So the raise changes nothing that these rows can
see, and the 14 bytes and the 0.002 of `fstress` are there to take. Not run on the trial: `fsingle`, `gmode`,
`grest`, the heavy patches, LOOSE. A trial is not a port.

## 3. Limits of this pass

- **Harness:** ENTRY is constant within each part of a run; one FASCIA voice; nothing here ran on a unit. F77
  (the unit's retrigger costs about 19,000 more) lowers every ENTRY here by about that.
- **Not run:** LOOSE; `fkeep`, `gchord`, `jorgan` on the tip; the heavy rows before the port (the "silent, no
  cost" there is from the raise's arithmetic and report 35's OFF rows, not a run of those patches); a heavy
  patch beside other voices on OFF; `memmap` on the tip. Direction 3 (JUNCTION's hats, Q-R-10) again had no
  time: a queue of HAT and CYMBAL rows on the tip at the unit's figures was written and not run.
- **Standing asks.** 1: nothing new has held on a unit. 2: the crossing ledger (still 09:17 ET) shows the same
  two RIFT rows as "no answer found" ("F28 page slip and F30", "L2 tables"). 3: not landed.
- Findings F1 to F85. Undecided: F85.
- Next: whatever answers this report; `fkeep`, `gchord`, `jorgan` on the tip that follows; then direction 3
  first, before anything else: HAT and CYMBAL on the tip at K 1.28, TAIL 348,000, SAFE then OFF
  (`--scene j:HAT --every 16 --nb 56 --entries 150000,170000,185000,200000,212000`; CYMBAL 130,000 to 195,000).

# Thirty-seventh report, 2026-12-17 22:50 ET to about 02:10 ET (a firing at about 22:45 ET, no message): `0adc667f` (F85, trial C) checked; F86: on SAFE a JUNCTION HAT or CYMBAL plays its first hit and then none, with a third of the frame free (the measured strike record never falls when the strike is refused); trials D and E

`perf/fascia-lean-t2` at `0adc667f`. K 1.28, TAIL 348,000 (the owner's calibration run) on every row; P - TAIL
318,667, HARD 277,085, LIMIT 235,418. Every table names its GUARD setting; SAFE first. One runner at a time; the
bench rebuilt from the bench repo's bundles and the project's stock files (sha256 as the manifest). Runs:
`docs/audit/data/r37_*`.

## Corrections of my own first

None found this pass. One thing I had not seen until now and that reports 17 and 20 did not say: with v0.61's
`JSEED_DOWN` the refusal F46 described is no longer "no hit starts", it is "the first hit starts and the rest do
not" (F86 below). Report 17's arithmetic stands; its picture of what a player hears is out of date.

## 1. Checked (a): `0adc667f` (F85 taken as trial C; `TAKEN-stability.md` report 36)

| what I did | result |
|---|---|
| regenerated the tip (six generators, `--assemble`) | unchanged; `fascia.asm`'s object **162,546 bytes (14 free)**. The 16 guard unit tests pass |
| the source diff against `report36_trial_c.diff` | the same two changes (the raise's line removed outright, not behind my switch; FSC_FIRST True); the unused `off` gone with it |
| OFF, the line, 180,000 / 192,000 | 5 of 5, 70 of 72, end 276,203 / 5 of 5, 70 of 72, 3 kills, 283,662: trial C's rows to the cycle |
| SAFE, the line, 180,000 / 192,000 | 5 of 5, 69 of 72, 276,202 / 3 of 5, 34 of 72, 1 kill: trial C's rows |
| OFF, a first note, 182,000 / 196,000 (`--ask 1`) | 2 of 2, 22 of 24, 278,203 / 2 of 2, 21 of 24, 2 kills; asked -20,834, then -5,446 to -5,451 |
| `gfloor` | 8 of 8 (69 s) |
| `fretrig` | passes, SAFE and OFF, 5 of 5 each, worst end 276,202 and 276,203 |
| `fstress` | A 0.517 (300 skips), **B 0.795** (176 skips) |
| `TAKEN-stability.md`, report 36 | read: F85 taken, way 1. Backlog 0 |

The port is trial C. Nothing to add to it.

## F86. On SAFE a JUNCTION HAT or CYMBAL plays its first hit and then no other, while the frame ends 130,000 cycles inside P - TAIL: the strike's measured record is asked x 1.25 and never falls when it is refused. Sound and function; SAFE (LOOSE by reading); the hats' and cymbals' glitch, direction 3, with direction 2's word

**The smallest reproduction** (one JUNCTION track at the bench's default panel, a hit every 16 blocks, 56 blocks,
ENTRY constant; `0adc667f`):

    scripts/audit_post.py --scene j:HAT --k 1.28 --tail 348000 --gmode 0 --every 16 --nb 56 --entries 150000

**SAFE, tip `0adc667f`:**

| type | ENTRY | hits started | heard | by block | worst end against P - TAIL |
|---|---|---|---|---|---|
| HAT | 150,000 | **the first only** (2 blocks late); "2 of 4" in the log counts the old ring on block 18 | 15 of 56 | `....hhhhhhhhhhhhhhh....` then silent to the end | -82,122 on the one strike; **-131,000 on every silent block** |
| HAT | 170,000 / 185,000 / 200,000 / 212,000 | **0 of 4** | 0 | silent | -109,352 / -94,352 / -80,577 / -68,576 |
| CYMBAL | 130,000 | **the first only** (2 blocks late) | 15 of 56 | the same shape | -83,824 on the strike |
| CYMBAL | 150,000 / 170,000 / 185,000 / 195,000 | **0 of 4** | 0 | silent | -129,352 to -85,540 |

**OFF, the same tip:**

| type | ENTRY | hits started | heard | kills | worst end against P - TAIL |
|---|---|---|---|---|---|
| HAT | 150,000 / 170,000 / 185,000 | 4 of 4, on time | 54 of 56 | 0 | -82,154 / -62,154 / **-47,154** |
| HAT | 200,000 | 4 of 4; the first cut once, a 14-block hole, then whole | 40 of 56 | 1 | -35,255 |
| HAT | 212,000 | 0 of 4 (TRIG_ROOM: now is within 40,000 of HARD) | 0 | 0 | -68,575 |
| CYMBAL | 150,000 | 4 of 4, on time | 54 of 56 | 0 | -63,856 |
| CYMBAL | 185,000 | 4 of 4; the first cut once | 47 of 56 | 1 | -33,885 |

So OFF plays every hat hit whole at 185,000 and ends 47,000 cycles inside P - TAIL, where SAFE has been silent
since 165,000 and one-hit-only since 138,000.

**What the walk asked, block by block** (`--ask 2`, new: R8, R9 and LIMIT at every walk test; HAT, SAFE, 150,000):

| block | STRIKE[t] as found | asked | now + asked against LIMIT 235,418 | |
|---|---|---|---|---|
| 2 (the hit) | 0 | 70,000 (the table) | 254,741 | refused; seed 1 |
| 3 (kept) | 1 | 52,500 (3/4) | 237,819 | refused; seed 2 |
| 4 (kept) | 2 | 35,000 (1/2) | 219,752 | **runs: 49,532 cycles**, recorded |
| 5 to 17 | 49,532 | 4,769, then about -3,900 | | rings at 30,150 to 30,440 a block |
| 18 (the hit) | 49,532 | **61,915** (1.25 x the record) | 246,659 | refused |
| 19 to 23 (kept) | 49,532 | 61,915 | 247,234 | refused each block; dropped after KEEP_MAX |
| 34, 50 | 49,532 | 61,915 | | the same |

At 170,000 the seed reaches 2 and is refused there (204,752 + 35,000 = 239,752): never a hit.

**Why.** Three things together:

1. JUNCTION's strike is still compared against LIMIT (F46's deferred half: `guard_expect`'s `R9 = max(R9, R10)`
   comes after `budget_strike`'s halfway credit and puts the figure back whole). FASCIA's strike has been asked
   against the halfway line since v0.58 and its floor against HARD since `315d4530`.
2. `JSEED_DOWN` lets an unmeasured strike in at half its table: 35,000 for a HAT, 56,500 for a CYMBAL. The strike
   then measures 49,532 (HAT) or 67,829 (CYMBAL), and the next hit is asked 1.25 x that: 61,915 or 84,786. **The
   measure asks more than the seed that let it in.** The hit that just played and ended 82,000 inside P - TAIL is
   refused the next time. And that first strike is the dear one: with HIT_CACHE a repeat of the same hit costs
   35,671 to 35,690 (HAT) or 51,454 to 51,481 (CYMBAL) in every run here, on OFF and on the trials. The record
   that refuses the second hit is the cold first strike's, and it stays because the second hit never runs.
3. `jseed`'s `step()` lowers a seed (1 to 2) and leaves a measure as it is. A refused strike is not run, so
   nothing measures it again: **STRIKE[t] holds a measured figure that only a run can change, and the run is what
   it refuses.** It is the DN2 mk2 lesson's word in the other spelling (a figure refusal cannot lower). It is not
   a lock until reboot: when ENTRY falls under the line the hit plays. While the load stays, the track is silent.

**The lines** (voice start = ENTRY + 35,070 in these runs; the compare is against LIMIT):

| | on time, every hit | first hit only, then silent | never |
|---|---|---|---|
| HAT (table 70,000; first strike 49,532, a repeat 35,680) | to ENTRY 130,300 (the table), or 138,400 once measured | **138,400 to 165,300** | above 165,300 |
| CYMBAL (table 113,000; first strike 67,829, a repeat 51,470) | to 87,300 (the table), or 115,600 once measured | **115,600 to 143,800** | above 143,800 |
| what would fit under HARD, by the first strike's measure (a repeat is cheaper) | HAT to 192,500, CYMBAL to 174,200 | | |
| had the repeat been the record (1.25 x 35,680 or 51,470 against LIMIT) | HAT on time to 155,700, CYMBAL to 136,000 | | |

Measured points: HAT 150,000 (first only), 170,000 (never); CYMBAL 130,000 (first only), 150,000 (never). I did not
bracket each line closer than that; the arithmetic matches every `--ask` row to the cycle.

**Where that sits on the owner's unit.** His calibration run (report 30): ENTRY = 20,700 + about 12,600 for each of
the 16 slots a stock machine last used; a project with every track on a RIFT machine read 121,700 (8 slots).

| slots on a stock machine | ENTRY | HAT on SAFE | CYMBAL on SAFE |
|---|---|---|---|
| 8 (every track RIFT) | 121,700 | plays | **first hit only** |
| 9 | 134,300 | plays | first hit only |
| 10 | 146,800 | **first hit only** | **never** |
| 11 | 159,400 | first hit only | never |
| 12 and more | 172,000 and more | **never** | never |

That is one hat track alone. Other RIFT voices that the walk runs before it make "now" later and move every row
up the table. **Harness limits, plainly:** K 1.28 is the unit's figure for FASCIA's ringing voice; JUNCTION's K
on a unit is not measured, and the 35,070 before the voice is the runner's stretch at that K. ENTRY is constant
within a run; a unit's moves. A hit every 16 blocks is faster than any pattern, but the ask on a hit's block does
not depend on the spacing (the record is the last strike's, whenever it was). Nothing here ran on a unit.

**Why the gate's `jlumbre` does not see it.** K 1 and TAIL 310,000 (LIMIT 273,300), a SNARE (measured x 1.25
about 50,000, under the room there), and its rule forgives a note's first two hits. `jkept` is out of the gate.
At the owner's K and TAIL the dearest two types fail the same rule `jlumbre` checks.

**Before and after** (SAFE; the two trials below; scratch trees, nothing committed but the diff with both
switches off, `data/report37_trial_switches.diff`, which applies to `0adc667f`):

| row | tip `0adc667f` | trial E (`AUD_JFALL`) | trials D + E (`AUD_JHARD` too) |
|---|---|---|---|
| HAT 150,000 | first hit only; 15 of 56 | **4 of 4**; the first 2 blocks late (as the tip), the second 2 blocks late, **the third and fourth on time** (the record is then the repeat's 35,676); 51 of 56 | **4 of 4, on time**; 54 of 56 (OFF's row) |
| HAT 160,000 | (first hit only, by the line) | 4 of 4; the second **4 blocks late**, the third and fourth **1 block late each**; 49 of 56 | not run |
| HAT 170,000 / 185,000 / 200,000 | 0 of 4 | not run (the seed's 35,000 does not fit: 0 by the arithmetic) | **0 of 4**: see below |
| CYMBAL 130,000 | first hit only | 4 of 4; the first and second 2 blocks late, the third and fourth on time | not run |
| CYMBAL 150,000 | 0 of 4 | not run | **4 of 4**; the first and second 2 blocks late, the third and fourth on time; 51 of 56 |
| CYMBAL 170,000 / 185,000 | 0 of 4 | not run | 0 of 4 |
| worst end, any row | -82,122 | -72,122 | -63,816 |
| `jorgan` (the owner's pattern; F46's acceptance scene) | passes: K 2 no duck | **passes**: K 2 no duck | **passes**: K 2 ducks 0, 0, 0, 0, KILLS 0; K 3 ducks 1, 1, 0, 0 |
| `jlumbre` | passes (the gate) | not run | its five checks pass; **its control fails as a control** (with every seed cleared the SNARE now starts 3 of 3, because D asks the table against the halfway line: the fault the control stands for is gone by another road; the control would need D off) |

**Trial E: a refused strike's measured record falls** (`guard.AUD_JFALL`; `skipped()`'s `jseed` `step()`: where
the record is a measure, `record -= record >> 3` on each block the strike is refused). The kept strike is retried
up to six blocks, so within one note the ask falls to 0.45 of the measure and stops at `guard_expect`'s floor
(half the table). **+18 bytes** (`fascia.asm` 162,564: 4 more than the 14 free). What it gives: the second hit
runs (2 to 4 blocks late, once), is measured as the repeat it is, and up to the repeat's own line (HAT 155,700,
CYMBAL 136,000) every later hit is on time: at 150,000 the third and fourth hats start on their trigger block.
What it does not do: between that line and the seed's (HAT to 165,300) each hit is refused once, falls one step
and plays **one block late, every time** (measured at 160,000): 0.7 ms, steady. And the first hit after power-on
or after a change of a tag knob is cold again and pays the two blocks again.

**Trial D: the halfway credit after the table or record** (`junction.program.AUD_JHARD`; six instructions before
`guard_expect`'s last `MAX`: `R10 -= (max(HARD, LIMIT) - LIMIT) >> 1`). F46's deferred second step as FASCIA has
it. **+26 bytes** (162,572). With it a HAT is on time to ENTRY 159,200 on the first strike's record and to
168,200 on a repeat's; a CYMBAL to 136,400 and 156,800.
**What I expected and did not get:** hits above 170,000. `--ask 2` on the trial shows why: on a kept block the
walk asks 32,166, not the seed's 14,166. That is `gbefore`'s own figure, JUNCTION_FLOOR (53,000, KICK's table)
less the credit, and `max()` keeps it. So with D the least any JUNCTION strike is asked is 32,166 against LIMIT:
no HAT above ENTRY 168,200 on SAFE, where OFF plays it whole to 185,000. Going further is a third change
(JUNCTION's floor in `gbefore` at the slot's own record when it has one, as `fascia_floor` does for FASCIA); I
did not build it.

**Together: +44 bytes; 30 more than the span has.** For the trial trees I turned `KEPT_CLEARS` off (SILT's,
30 bytes; no row here plays SILT). That is not a proposal to drop it. What could pay, from report 34's sizes:
nothing I can name without a cost to another machine; the cheapest honest order is E first (4 bytes short), D
with stage 2.

**The fix I would rank first, and its price.** E alone turns "silent" into "a few ms late" for 18 bytes and
answers direction 2 for this word. D alone (26 bytes) leaves the one-hit-only band in place, narrower and
higher (159,200 to 168,200 for a HAT, by arithmetic; not run alone), because the cold strike's measure still
asks more than the floor that let it in. If only one fits, E. A third way that costs nothing: ask a JUNCTION
strike its measure without the quarter (a repeat of one tag is steady to 0.05 % in these runs) and let its own
deadline cut what does not fit; `measured()` loses two instructions. By arithmetic that puts a repeat HAT on
time to 164,700 against LIMIT, but the cold first strike still measures 49,532 and would still refuse the
second hit from 150,800 without E. I did not run that variant: `dcrush` at K 2 is what the quarter and the
table's cap were put in for, and it must be its acceptance scene.

**The runner scene that would hold it** (`jhatk`, say; SAFE, K 1.28, TAIL 348,000, one HAT track, a hit every 16
blocks, 56 blocks): at ENTRY 150,000 every hit starts (4 of 4), the third and fourth on their trigger block, and
the part ends by P - TAIL; the same for CYMBAL at 130,000. Control: the fix's switch off, 1 of 4. The count must
read the strike's own cost on its block, not "heard": the old ring hides a refused hit for a block (my "2 of 4"
above is that).

## 3. The runner's steps on the tip and on the trials

| step | tip `0adc667f`, SAFE as the step sets it | trial E | trials D + E |
|---|---|---|---|
| `jorgan` | passes: K 2 ducks 0, 0, 0, 0, KILLS 0; K 3 ducks 0, 1, 1, 1; K 3 tail 0.29 P ducks 1, 1, 1, 0, KILLS 2 (229 s) | passes: the tip's K 2 and K 3 rows; K 3 tail 0.29 P ducks 1, 1, 0, 0, KILLS 2 | passes: K 2 ducks 0, 0, 0, 0, KILLS 0; K 3 ducks 1, 1, 0, 0; K 3 tail 0.29 P ducks 1, 0, 0, 0, KILLS 2 |
| `jlumbre` | not run here (the gate's) | not run | five checks pass; the control fails as a control (section F86) (362 s) |
| `dcrush` | not run here | not run | **passes, every check** (K 2 SAFE flicker 0 but one on track 6, KILLS 0; shortest heard hit 24 blocks, CYMBAL 19) (736 s) |
| `gfloor`, `fretrig`, `fstress` | pass (section 1) | not run | not run |
| `jkept`, `gchord`, `fkeep` | **not run** (queued behind the trials; the time went to F86) | not run | not run |

K 3 is `jorgan`'s reported overload, not asserted: the trials move which chord notes duck there (the tip 3 of 4,
D + E 2 of 4), no more of them. `dcrush`'s flicker count on the tip was not run beside it, so "one on track 6" has
no before.

## 4. Limits of this pass

- **Harness:** as F86's paragraph says. One JUNCTION voice a run; no other RIFT voice before it in the walk; no
  run on a unit; LOOSE not run (by reading it takes the same path with its easing).
- **Not run:** KICK, SNARE, CLAP and TOM at these figures (their tables are lower; SNARE's measured x 1.25 is
  about 50,000 against a half table of 38,000, so the same shape is there in a narrower band, by arithmetic
  only); the one-hit-only band bracketed to the thousand; the "measure without the quarter" variant; `memmap`
  on the tip; anything else of direction 3.
- **Standing asks.** 1: nothing new has held on a unit. 2: the crossing ledger is unchanged since 09:17 ET (the
  same two RIFT rows "no answer found"). 3: not landed.
- Findings F1 to F86. Undecided: F86.
- Next: whatever answers this report; the variant without the quarter through `dcrush`, `jorgan`, `jlumbre` if
  asked; the same rows for SNARE and CLAP; JUNCTION's floor at its own record (the third change); then the click
  when switching (F11) on the tip.

# Thirty-eighth report, 2026-12-18 01:52 to about 04:30 ET by the container's clock (a firing at 01:51 ET, four minutes after `4159270b`; no message reached the session): `4159270b` (F86, trial E in two instructions) checked; F87: `jhatk` reads a start from a changed record and misses a repeat that measures the same; F88: on SAFE no JUNCTION type starts above ENTRY 168,200 (the walk's floor), OFF plays to 185,000; F89: a lock on a tag knob on alternate steps makes every hit cold and two blocks late; trials F, G and H (H: SAFE plays HAT and KICK to 185,000 with `fascia.asm` 36 bytes smaller)

`perf/engines` at `4159270b` (the working branch since the handoff of 2026-12-18). K 1.28, TAIL 348,000 (the
owner's calibration run) on every `audit_post.py` row: P - TAIL 318,667, HARD 277,085, LIMIT 235,418. Every table
names its GUARD setting; SAFE first. One runner at a time. The container was fresh: the SHARC bench rebuilt under
`/home/claude/dn2` (the bench repo's bundles, the project's stock files with sha256 as the manifest). Runs:
`docs/audit/data/r38_*`; the four trial switches, all off, in `data/report38_trial_switches.diff` (applies to
`4159270b`; with every switch off the six generators and `--assemble` give the tip's objects unchanged).

## Corrections of my own first

- **Report 37, F86, "Trial D ... stops at 168,200 on JUNCTION_FLOOR" and its Q2 ("JUNCTION's floor at the slot's own
  record").** The arithmetic was right and the remedy I named was dearer than it needs to be. `guard_expect`
  already asks every type at least half its table (KICK 26,500) on every trigger and kept block, so the walk's
  `JUNCTION_FLOOR` (53,000) adds nothing but a second, higher floor. Lowering the constant is 0 bytes (trial H
  below); no per-slot floor code is needed.
- **Report 37 did not say that the walk's floor stops every type, with or without trial D.** I measured HAT and
  CYMBAL only and wrote the 168,200 line as trial D's limit. It is the tip's limit for KICK, SNARE, CLAP and TOM
  too (F88).

## 1. Checked (a): `4159270b` (F86 taken as trial E in two instructions; `TAKEN-stability.md` report 37)

| what I did | result |
|---|---|
| regenerated the tip (six generators, `--assemble`) | unchanged; `fascia.asm`'s object **162,554 bytes (6 free)** |
| read `skipped()`'s `step()` | the fall is `cost >> 3` off the whole word, then the seed's `+ 1` if cost < 2, one store. A seed (1, 2) is untouched; a measure stops falling at 7 (7 >> 3 = 0), never reaches 1 or 2, so a fallen measure is never read as a seed; `guard_expect` asks it `max(1.25 x 7, half the table)` = half the table, the seed's last step. Only JUNCTION's stamp reaches it (`jstamp`), only on a block that strikes or re-strikes the slot |
| SAFE, HAT 150,000 / 160,000 / 170,000 | 4 of 4 late 2, 2, 0, 0 / 4 of 4 late 2, 4, 1, 1 / 0 of 4: **trial E's rows to the cycle** (records 49,532 then 35,676) |
| SAFE, CYMBAL 130,000 / 140,000 / 150,000 | 4 of 4 late 2, 2, 0, 0 / 4 of 4 late 2, 3, 1, 1 / 0 of 4 |
| OFF, HAT 150,000 / 185,000 | 4 of 4 on time, 54 of 56 heard, end -82,154 / -47,154: unchanged from report 37 |
| `jhatk` (the new gate step) | passes: HAT late 2, 2, 0, 0; CYMBAL 2, 2, 0, 0; the control 1 of 4 (168 s) |
| **the poke test (direction 2)**, SAFE, HAT, the record's cost forced to 262,143 before block 18 (`--poke STRIKEC:17:262143`, new: the tag kept) | ENTRY 130,000: the next hit plays on time (the ask is capped at the table, which fits) and re-measures 35,677. **ENTRY 150,000: the hits at 18 and 34 are lost** (the record falls 262,143 -> 102,943 -> 40,427 over their fourteen refused blocks), **the hit at 50 plays on time, and every hit after it.** Before `JFALL` it never came back |
| a busy moment, SAFE, HAT 150,000, blocks 18 to 24 at ENTRY 215,000 (`--spike`) | the hit at 18 is lost (no room on any of its kept blocks); the record falls to 19,453; the hits at 34, 50 and 66 play on time |
| `TAKEN-stability.md`, report 37 | read: F86 taken (E); D and the two variants deferred. Backlog 0 before this report |

The port is trial E and it does what the trial did. STRIKE[t] for JUNCTION now falls on every refused block.

## F87. `jhatk` counts a start only when the record changes, and a repeat hit often measures exactly what the record holds: the step fails on a tree where every hit plays. Test gap; no GUARD setting

**What.** `step_jhatk`'s `ran(b)` is `c1 >= 8 and c1 != c0 and c1 != c0 - (c0 >> 3)`: a strike "ran" if the record
after the block is a new figure. A repeat of the same hit is deterministic in the runner and costs one of about
twenty values (HAT 35,646 to 35,690; KICK 30,083 or 30,084; TOM 33,579). When the new measure equals the old, the
hit is read as not started.

**Measured.** In this pass's `audit_post.py` rows (which read the voice's own cost on its block, `audit_jlate.py`),
on the tip, **8 of 59 repeat hits that started measured exactly the record they found** (KICK and TOM at 150,000:
both repeats of each; two HAT and two SNARE hits). On the tip `jhatk` passes because its two HAT repeats happen to measure 35,676 then 35,677:
**one cycle apart.** On trial F below (two instructions fewer in `measured()`), the same scene plays every hit
(late 2, 0, 0, 0 by the voice's cost) and `jhatk` reports "every hit starts (3 of 4)" and fails: the fourth hit
measured 35,680 on a record of 35,680 (`data/r38_trial_F_jhatk.log`, `r38_trial_F_hat_g0.log`).

**Why it matters.** Any change that moves a HAT strike by a cycle (the engine work on `perf/engines` will) can
turn the gate's `jhatk` red with nothing wrong, or keep it green by luck.

**Fix (the runner only, 0 DSP bytes).** Read a start from the voice having run on the block, not from the record:
on a refused strike block the slot's voice does not run at all (every refused row here has no voice event), so
"the first block from the trigger on which this slot's voice ran with a strike's cost" is the start; the after-clock
hooks `jhatk` already has give the cost. Or keep the record test and add `or` the slot's AT word equal to this
block. **The scene that holds it:** `jhatk` itself with a KICK row at 150,000 (its repeats measure 30,090 twice on
the tip: today's reading would call both not started).

## F88. On SAFE no JUNCTION type starts a hit above ENTRY 168,200, with the frame ending 94,000 to 109,000 cycles inside P - TAIL; OFF plays HAT and SNARE whole at 185,000. The walk's own floor. Sound and function; SAFE (LOOSE by reading)

**The smallest reproduction** (tip `4159270b`, SAFE):

    scripts/audit_post.py --scene j:KICK --k 1.28 --tail 348000 --gmode 0 --every 16 --nb 56 --entries 170000

**SAFE, tip `4159270b`** (late: blocks after the trigger, per hit):

| type | 150,000 | 170,000 | 185,000 |
|---|---|---|---|
| KICK | 4 of 4, late 1, 1, 0, 0 | **0 of 4** (end -109,352) | **0 of 4** (end -94,352) |
| SNARE | 4 of 4, late 2, 2, 0, 0 | **0 of 4** | **0 of 4** |
| HAT | 4 of 4, late 2, 2, 0, 0 | **0 of 4** | (0 by the line) |
| CLAP | 4 of 4, late 2, 3, 1, 1 | **0 of 4** | **0 of 4** |
| TOM | 4 of 4, late 1, 2, 0, 0 | **0 of 4** | **0 of 4** |
| CYMBAL | 0 of 4 (130,000: 4 of 4, late 2, 2, 0, 0) | 0 | 0 |

**OFF, the same tip:** SNARE 170,000 and 185,000: 4 of 4 on time, 54 of 56 heard, end -60,939 and **-45,939**. HAT
185,000: 4 of 4 on time, end -47,154. (Report 37: HAT 200,000 4 of 4 with the first cut once; 212,000 none.)

**Why.** `gbefore` sets a JUNCTION trigger's expectation to `JUNCTION_FLOOR` (53,000, KICK's table), takes
`budget_strike`'s halfway credit off it (20,834 at these figures: 32,166), and `guard_expect` then keeps
`max(that, its own figure)`. So no JUNCTION strike is asked less than 32,166 against LIMIT, whatever its seed or
record says: a KICK that measures 30,090 and whose seed asks 26,500 is refused from
235,418 - 35,070 - 32,166 = **ENTRY 168,182** on, and so is every other type. `--ask 2` shows 32,166 on each of
those blocks (KICK 170,000 here: asked 53,000, then 39,750, then 32,166 on every block after, where its seed's
half table is 26,500).

**On the owner's unit's line** (ENTRY = 20,700 + about 12,600 a stock slot; his calibration run): 168,200 is
between 11 and 12 slots. **With 12 or more of the 16 voices last used by a stock machine, no JUNCTION drum plays
on SAFE; OFF plays them to 14.** One JUNCTION voice alone; other RIFT voices before it in the walk move the line
down. **Harness limits:** K 1.28 is the unit's figure for FASCIA; JUNCTION's K on a unit is not measured, and the
35,070 before the voice is the runner's stretch at that K. ENTRY is constant in a run. Nothing ran on a unit.

**The gate does not see it:** `jlumbre` runs at K 1 and TAIL 310,000, where LIMIT is 273,300 and 185,000 fits.

**Fix: trial H below (0 bytes for the floor; with G, D and F `fascia.asm` is 36 bytes smaller than the tip).**

## F89. A parameter lock on QUAL, TOPO, O2, O4 or PULS on alternate steps of a JUNCTION track: every hit is asked the table and costs the cold strike. Sound (timing) and DSP time; SAFE; OFF pays the time only

**Reproduction** (`--jalt`, new: every other hit and the blocks to the next one play the panel with these knobs):

    scripts/audit_post.py --scene j:HAT --k 1.28 --tail 348000 --gmode 0 --every 16 --nb 72 --entries 150000 --jalt O2=100

| GUARD | ENTRY | result (tip `4159270b`) |
|---|---|---|
| SAFE | 125,000 | 5 of 5 on time; **each strike costs 49,439 to 49,522** (a repeat of one panel: 35,680) |
| SAFE | 150,000 | 5 of 5, **every hit 2 blocks (1.45 ms) late**, each 49,454 to 49,544 |
| OFF | 150,000 | 5 of 5 on time, each 49,439 to 49,522 |

**Why.** STRIKE[t] holds one record a slot, tagged with TYPE and those five knobs. Each hit finds the other
panel's tag: `guard_expect` asks the table (70,000), the refusal seeds the record at 1, and the seed's two steps
are the two blocks. `JFALL` cannot help: there is never a measure of the same tag to fall. And each change of
panel is a HIT_CACHE miss: +13,800 cycles a hit on any GUARD setting. Above 165,300 (the seed's line; by
arithmetic, not run) none of the hits play on SAFE. A lock on OPEN, DEC or TUNE is not in the tag and does not do this.

**Not measured:** a lock on every fourth step (by reading: the locked hit and the one after it are each cold and
late; the rest are repeats); other types. **Fix, not built:** on a tag that differs only above the TYPE bits, ask
`min(table, 1.5 x the record)` instead of the table (the knobs move a strike by at most 25 %, `STRIKE_KNOBS`'
note); by reading four or five instructions, about 16 to 20 bytes, which trial G would pay. The HIT_CACHE half
(a second cache entry) is the engine work's. **The scene that would hold it:** `jhatk` with the panel alternating:
every hit within one block at ENTRY 150,000.

## 2. Trials F, G and H (direction 1's room and direction 3's hats; scratch trees, nothing committed but the diff, every switch off)

| trial | what | `fascia.asm` | `perc.asm` |
|---|---|---|---|
| tip `4159270b` | | 162,554 (6 free) | 10,666 |
| **F** `junction.AUD_JNOQ` | `measured()` asks the record as it is, not x 1.25 (the zero-byte variant of report 37's Q1); half the table and the table still bound it; the deadline cuts what does not fit | **162,546 (-8)** | 10,666 |
| **G** `guard.AUD_HALFC` | the halfway credit `(HARD - LIMIT) >> 1` kept as one word a block by `tail_limit` (in `perc.asm`, which has its own room) and read by `budget_strike` and by F74's line in place of working it out twice | **162,520 (-34)** | 10,686 (+20) |
| G + **D** `junction.AUD_JHARD` | report 37's trial D with G's word: two instructions before `guard_expect`'s last MAX, where it was six | 162,528 (-26; **D costs 8 bytes, not 26**) | 10,686 |
| **H** = G + D + F + `fascia.AUD_JFLOOR` | `JUNCTION_FLOOR` 53,000 -> 26,500 (the least `guard_expect` itself asks: KICK's half table) | **162,518 (-36, 42 free)** | 10,686 |

G's word in the trial is `GUARD + 0x3C` (0x2DE03C): not named in `guard.py` and in no `.asm` at `4159270b` by grep,
inside the reviewed span "the guard's words"; **`memmap` was not run on it, and the image's size (the 1 MiB
preflight) was not checked: no build here.** The credit differs from the tip's by at most one cycle (the tip
shifts a negative number, G a positive one). A runner scene that pokes LIMIT or HARD after the entry must poke the
word too: `gfloor` does, and failed (a) twice on G until its poke was added (in the diff); with it 8 of 8.

**SAFE, HAT, a hit every 16 blocks** (late per hit; "-": not run):

| ENTRY | tip | F | G + D | H |
|---|---|---|---|---|
| 150,000 | 2, 2, 0, 0 | 2, **0**, 0, 0 | **0, 0, 0, 0** | 0, 0, 0, 0 (end -82,154: OFF's row) |
| 160,000 | 2, 4, 1, 1 | 2, 2, **0, 0** | 1, 1, 0, 0 | - |
| 168,000 / 170,000 | 0 of 4 | 0 of 4 | 2, 2, 0, 0 (168,000) | **2, 0, 0, 0** (170,000) |
| 175,000 | 0 | 0 | 0 of 4 | - |
| 185,000 | 0 | 0 | 0 | **4 of 4: 2, 3, 1, 1** (end -47,120; OFF: on time, -47,154) |
| 195,000 | 0 | 0 | 0 | 0 of 4 (OFF plays to 200,000, the first hit cut once) |

**SAFE, other types:** CYMBAL 130,000: tip 2, 2, 0, 0; F 2, 0, 0, 0; G + D 1, 0, 0, 0. CYMBAL 140,000: tip
2, 3, 1, 1; F 2, 1, 0, 0. CYMBAL 150,000: tip 0 of 4; F 0 of 4; G + D 2, 2, 0, 0; H 2, 0, 0, 0. CYMBAL 160,000:
G + D 2, 3, 1, 1. CYMBAL 170,000 and 185,000 on H: 0 of 4 (its seed asks 56,500 - 20,834; by arithmetic its line
is 164,700; OFF plays it to 185,000 with the first hit cut once). **KICK on H: 170,000 late 1, 0, 0, 0; 185,000
late 2, 2, 0, 0** (the tip: 0 of 4 at both).

**The runner's steps:**

| step | F | G + D | H |
|---|---|---|---|
| `jorgan` (K 2 asserted, K 3 reported) | passes: K 2 ducks 0, 0, 0, 0, KILLS 0; K 3 ducks 0, 1, 1, 1 | passes: K 2 no duck, KILLS 0; K 3 ducks 1, 1, 0, 0 | passes: K 2 no duck, KILLS 0; K 3 ducks 1, 1, 0, 0, KILLS 1 |
| `dcrush` | **passes, every check**: K 2 SAFE skips 18, flicker 0 on every track, latest end 430,184, KILLS 0; shortest hit CYMBAL 23, TOM 22 | passes: K 2 SAFE skips 11, flicker one on track 6, latest end 501,666 (the deadline 500,001; the check allows + 41,666), KILLS 0; CYMBAL 19 (report 37's D + E row) | passes: K 2 SAFE skips 10, flicker one on track 6, latest end 501,666, KILLS 0; CYMBAL 20; K 3 SAFE KILLS 2 |
| `jlumbre` | passes, **its control holds** | not run (report 37: D's five checks pass, the control stops being one) | not run |
| `jhatk` | fails by its reading only (F87); its control no longer bites at 150,000 (F plays the second hit without a fall; at 160,000 it still needs one) | its six checks pass (HAT 0, 0, 0, 0; CYMBAL 1, 0, 0, 0); the control fails as a control (4 of 4: D plays them without the fall) | not run |
| `fretrig` (G touches FASCIA's strike line) | - | passes SAFE and OFF, 5 of 5, worst end 276,207 and 276,208 (the tip: 276,202, 276,203) | - |
| `fsingle` | - | passes (906 s) | - |
| `fstress` | - | A 0.517, **B 0.795**: unchanged | - |
| `gfloor` | - | 8 of 8 with the word poked | - |

No tip `dcrush` ran beside these (the build session's passed on `4159270b`), so F's "skips 18" has no before from
this bench.

**What I would rank, and what each costs.**

1. **F87's reading first** (the runner only): without it `jhatk` cannot judge F or anything else that moves a strike.
2. **G** on its own merits: 34 bytes back in the span that has 6, for 20 in `perc.asm`, behaviour within a cycle.
   It is the room E's successors and stage 2's first pieces need.
3. **F**: frees 8 more, puts the second hit on time at 150,000 and the repeats on time at 160,000; `jorgan`,
   `dcrush`, `jlumbre` pass. The record then asks exactly what the last strike cost: a strike that grows (a knob
   in the tag's blind spot, a slower block) is cut by JUNCTION's own deadline instead of refused. `dcrush` K 2 is
   its acceptance scene and holds (KILLS 0).
4. **D by G's word, with the floor (H)**: SAFE then plays what OFF plays whole, a block or two late at the top
   (HAT and KICK to 185,000: 13 stock slots on the owner's line, where the tip stops under 12). Its price, plainly:
   at K 2 `dcrush`'s latest end moves from 430,184 (F) to 501,666, 1,666 past the scene's deadline and inside its
   allowance; `dcrush` K 3 SAFE KILLS are 0 on F, 1 on G + D and 2 on H (reported, not asserted); `jlumbre`'s and `jhatk`'s controls stop being controls
   and need moving (ENTRY up, or the switch off). I did not run H's `jlumbre`, LOOSE, or two JUNCTION voices with a
   held FASCIA note beside them at K 1.28; the last is the scene I would want before H ships.

## 3. Limits of this pass

- **Harness:** one JUNCTION voice a run in every `audit_post.py` row; ENTRY constant but for the spike row; K 1.28
  is FASCIA's unit figure, not JUNCTION's; nothing on a unit; LOOSE not run (by reading it takes SAFE's path with
  its easing). `audit_jlate.py` calls a block a strike when the voice cost over 20,000 cycles: right for every row
  here, not a general rule.
- **Not run:** `memmap` and the image size on G; H's `jlumbre`, `fstress`, `fsingle`; the trials one at a time
  beyond the table (D without G; the floor without D); a tip `dcrush`, `jkept`, `gchord`, `fkeep` (queued three
  passes now; the build session's `gchord` and `fkeep` on `0adc667f` are the only runs); F89's fix; anything else
  of direction 3 (F11's click next).
- **Standing asks.** 1: nothing new has held on a unit. 2: the crossing ledger not re-read this pass (the time
  went to the trials); the two RIFT rows of report 37 stand as they were. 3: not landed.
- Findings F1 to F89. Undecided: F87, F88, F89.
- Next: whatever answers this report; H beside a held FASCIA note and on LOOSE if it is wanted; F89's fix built
  and sized; then F11's click on the tip.

---

# Thirty-ninth report, 2026-12-18 afternoon (the scheduled 13:47 ET firing): the page-slip and late-block ports checked (F64's two fixes, in as DN2 mk2's F28 and F30); `04f275da` and trial H's build checked; the scene report 38 asked for before H is turned on; F90, the long soak has no stock load and no "does every note come back" check

No message came with the firing. The build session is paused until Saturday 08:00 ET (the bench's `RESUME.md`), so
this report is for its pick-up list. **Every table names its GUARD setting and its commit.** SAFE first. Measured on
`wip/engines` `b3bb6e9b` ("the tip" below: `perf/engines` `69450763`, which is 0.62-t2, plus the three ports) and on
`trial/f88-h` `99b448a2` ("H"). K 1.28 and TAIL 348,000 (the owner's calibration figures) unless a row says otherwise.
Nothing built, nothing flashed; scratch worktrees only.

**No unit risk found. No new decision for the owner.** One thing below is evidence for a decision he already has
(D1, in his to-do doc).

## 0. My own earlier statements, corrected or completed

- **F64 (report 24) said stock's audio task "takes one notification" and never said what its wait call is handed.**
  That evidence had a hole I had not seen: the runner entered the loop with whatever R4, R8 and R12 the snapshot
  held, so "one at a time" was measured for one set of registers only. Closed today (section 1): the outcome is the
  same for six different sets, and the routine loads its own wait (all ones: for ever) before it uses it.
- **Report 38, trial G:** I wrote that `GUARD + 0x3C` (0x2DE03C) was "unnamed and unread at `4159270b` by grep;
  `memmap` not run". Checked again on `b3bb6e9b`, as the rule on free words asks: no `.asm` of the tip names it, no
  C file does, and the port of F28 took a different word (SLIPS, 0x2DE130). On H only `perc.asm` (1 store) and
  `fascia.asm` (3 reads) name it. `memmap` is still not run on it here (the laptop's gate has the recorder).
- **Report 38's limits** said LOOSE "by reading takes SAFE's path". Measured on H today (section 2): the same as
  SAFE at ENTRY 150,000 and 170,000; at 185,000 it differs (the KICK rings on where SAFE stops it).

## 1. Checked (a)

| commit | what it is | what I did | result |
|---|---|---|---|
| `04f275da` | F87 taken: `jhatk` reads a start from `j_trig` being entered; a KICK row at 150,000; `TAKEN-stability.md` report 38 | read the step; ran `jhatk` on the tip (SAFE) | **passes** (249 s): HAT 150,000 late 2, 2, 0, 0; CYMBAL 130,000 late 2, 2, 0, 0; KICK 150,000 4 of 4, third and fourth on time; the control 1 of 4. The reading no longer depends on the record changing |
| `99b448a2` (`trial/f88-h`) | trial H built behind four switches (`HALFC_WORD`, `JNOQ`, `JHARD`, `JFLOOR_LOW`) | regenerated (six generators, `--assemble`); compared with report 38's diff; ran its `jhatk` (SAFE) | regenerates unchanged; **`fascia.asm` 162,194 (the tip's 162,230 less 36), `perc.asm` 10,686 (+20): report 38's H to the byte**; `jhatk` passes (418 s): HAT 170,000 late 2, 0, 0, 0; **HAT 185,000 late 2, 3, 1, 1; KICK 185,000 late 2, 2, 0, 0** (report 38's rows); worst end 271,191 of 318,667; the control at 185,000 1 of 4 |
| `9a2b220c` | DN2 mk2's F30 = **F64's fix 1** (the band 600,000..733,000; `guard.PERIOD_BAND`) | regenerated; ran `lateguard` | unchanged; `perc.asm` still 10,666 (two literals, 0 bytes, as report 24 measured); **passes**: after one block of 1.6 frames LIMIT is 401,040 on every block; the control (the old band patched in) moves it |
| `9279fee1` | DN2 mk2's F28 = **F64's fix 2** (a skipped pass flips the output page; `page_slip.asm`, 38 bytes at sw 0x16f6c0; SLIPS at 0x2DE130) | read the source and the layout; decoded stock's parcels by hand; ran `pageslip`; **two tests of my own** (below) | regenerates unchanged; **passes**: stock slips in the two scenes, the build in none of eight, one skipped pass flips the page and counts |
| `b3bb6e9b` | DN2 mk2's F34 (VERIFY and SCAN 256 words a block) | read only | one constant; `smp.asm` regenerates unchanged (25,070). Not run: `test_sampler` and the sample steps are the laptop's (the bench's pick-up list has them) |
| `61e6e674` to `9b5ab057`, `38909bf9`, `e13be778` | the engine work (SILT steps 1 to 5, IVLOOP_DEC, ORGAN step 1) | regenerated `b3bb6e9b` and `e13be778` | both unchanged: `fascia.asm` 162,230 and 161,060 (1,500 free). **Bit-exactness not checked here**: it is the runner's `silt`, `fascia`, `soak` and `jorgan`, which the laptop's batches run |
| `c4105e3a` (`wip/lsoak`) | the long soak | read; one chunk run | F90 below |

**The page flip, the two things I wanted to know before it goes into a build** (`scripts/audit_slip_regs.py`, new;
the stock image and the build's section 7 made from `b3bb6e9b`; CPython, 5 s each):

1. *Can the wait return with nothing taken, so that the build flips the page when the DMA has not moved?* The loop's
   top is the call itself (`CJUMP 0xb891fa (DB)` at sw 0x1c9fe7; the jump back at 0x1c9ffb is `JUMP (PC, -0x14)`,
   to 0x1c9fe7, so `page_slip.asm`'s `JUMP 0x1c9fe7` is the same target). Nothing before the call loads an argument.
   Stepping the call (`docs/audit/data/r39_slip_regs_stock.txt`): it enters the critical section, then loads
   R8 = 1 and R4 = 0xFFFFFFFF itself (the instructions at sw 0xb89209 and 0xb8920b), long before R0 takes the
   count (sw 0xb89247). That is FreeRTOS's `ulTaskNotifyTake` with its wait compiled in as all ones, "for ever",
   and "may block indefinitely" beside it. **So the routine does not time out and hand back 0: a pass is skipped
   only with two or more notifications waiting, and the build's flip cannot fire on an idle DMA.** This is read
   from the registers, not from a decode of the routine, and the waiting path itself was not run (the runner
   cannot block a task). DN2 mk2 has had the same flip on units since its v1.05 (12-15).
2. *Does what `page_slip.asm` leaves in R8 (the SLIPS count) reach the call as an argument?* One pass with 1, 2 and
   3 notifications waiting, entered with R4, R8, R12 = (0, 0, 0), (all ones, 1, 0), (all ones, 7, 0), (1, 0, 0),
   (0, 0, 1), (5, 9, 3):

| image, `b3bb6e9b` (no GUARD setting: stock's loop) | 1 waiting | 2 waiting | 3 waiting |
|---|---|---|---|
| stock, all six register sets | ran, 0 left, page 0 -> 1 | skipped, 1 left, **page stays 0** | skipped, 2 left, page stays 0 |
| the build, all six register sets | ran, 0 left, page 0 -> 1 | skipped at 0x16f6d0, 1 left, **page 0 -> 1** | skipped, 2 left, page 0 -> 1 |

   The same for every set: R8 is free there, as the port's comment says.

What I did not do: `memmap` on SLIPS and the page word (the gate's); the ColdFire side reads neither word; nothing
on a unit. **Both halves of F64 are now in the tree as report 24 proposed them, and I found nothing against either.**
An overrun then costs the blocks it covers and nothing after, which also takes "until a power cycle" off F1, F23,
F29, F30, F36 and F40.

`TAKEN-stability.md`, report 38: read. F87 taken, F88 taken as trial H behind its scenes, F89 deferred. Backlog 0.

## 2. The scene report 38 asked for before H: two JUNCTION voices beside a held FASCIA note (direction 1 and 3)

`scripts/audit_jpair.py` (new). Track 0 a HAT hit at blocks 2, 18, 34 ..., track 1 a KICK at 10, 26, 42 ..., track 2
FASCIA's vibraphone struck at block 1 and never released; ENTRY constant in a run. A hit "starts" on the block
`j_trig` is entered for its track and the track is heard (F87's reading). 130 blocks on SAFE, 72 on LOOSE and OFF.
"FASCIA heard" is the blocks the held note sounds; P - TAIL is 318,667 and HARD 277,085 in every row.

**SAFE, the tip `b3bb6e9b` against H `99b448a2`:**

| ENTRY | tip: HAT late | tip: KICK late | tip: FASCIA heard | tip: worst end | H: HAT late | H: KICK late | H: FASCIA heard | H: worst end |
|---|---|---|---|---|---|---|---|---|
| 130,000 | 1, 0, 0, 0, 0 (72 blocks) | all 0 | 71 of 72: whole | 276,104 | all 0 | all 0 | **129 of 130: whole** | 277,518 |
| 150,000 | 2, 2, then 0 | 1, 1, then 0 | **24 of 130**: blocks 2 to 11, then 109 to 122 | 279,153 | **all 0** | **all 0** | **38 of 130**: blocks 3 to 26, then 109 to 122; the HAT's first ring stopped at block 10 | 279,218 |
| 170,000 | **none of 8** | **none of 8** | **128 of 130: whole** | 267,847 | 2, then 0 | 1, then 0 | **10 of 130**: blocks 2 to 11, not back by 129 | 275,804 |
| 185,000 | none (72 blocks) | none | 0: never starts | 228,171 | heard from block 8 (its hit was at 2), 3, then 0 | 2, 2, then 0 | 0: never starts | 273,025 |

At 185,000 on H each drum's ring is stopped by the other's next hit (HAT heard 21 to 28, 34 to 42, 50 to 58; KICK
28 to 34, 42 to 50, 58 to 66): v0.48's rule (a drum voice left out three blocks is stopped until its next note)
with room for one ring and one strike, not two rings and a strike.

**H `99b448a2` on LOOSE and OFF** (72 blocks):

| GUARD | ENTRY | HAT late | KICK late | FASCIA heard | worst end |
|---|---|---|---|---|---|
| LOOSE | 150,000 | all 0 | all 0 | 24 of 72: blocks 3 to 26 | 279,047 |
| LOOSE | 170,000 | 2, then 0 | 1, then 0 | 10: blocks 2 to 11 | 275,800 |
| LOOSE | 185,000 | heard from block 8, 3, then 0; each ring stopped by the KICK | 2, 2, then 0; **the KICK rings on** (one block out at 27) | 0 | 278,273 |
| OFF | 150,000 | all 0 | all 0 | **10**: blocks 1 to 10, cut at the KICK's first strike, not back | 261,573 |
| OFF | 170,000 | all 0 | all 0; each ring stopped by the HAT's hit | **2**: blocks 1 and 2 | 267,944 |
| OFF | 185,000 | all 0; each ring stopped | all 0; each ring stopped | 2 | 282,084 |

No block of any row ends past P - TAIL (the nearest: OFF 185,000, 36,583 inside). KILLS 0 in every row.

**What the frame holds, from the per-block rows** (`--detail 1`; the tip, SAFE, ENTRY 150,000; cycles at K 1.28):

| | a ringing block | its first strike | a repeat strike |
|---|---|---|---|
| vibraphone (FASCIA) | 36,220 | 58,125, then 37,421 | - |
| HAT | 30,150 to 30,450 | 49,172 | 35,582 |
| KICK | 27,600 falling to 22,450 over four blocks | 41,621 | 29,863 |
| from our entry to the first walk voice | 35,900 (a harness figure: the runner's clock counts stock's handler before PERC too) | | |

Three ringing voices need 88,900 cycles and HARD leaves 91,150 from where the first walk voice begins: **they fit
with about 1,100 to 1,800 to spare (the walk's own steps between voices take the rest), and any strike takes that**. So at this ENTRY the scene sits exactly on the edge.

**What happens to the held note, block by block** (the tip, SAFE, 150,000):

| block | what | the vibraphone |
|---|---|---|
| 10 | the KICK's first hit: asked 53,000, refused (one block late) | runs (36,224) |
| 11 | the KICK strikes (41,621); the HAT runs; the clock is then at 257,900 | asked 36,224: 293,900 against HARD 277,085: **left out** (heard: the fade) |
| 12 | KICK 27,624, HAT 30,207 | asked 36,083: about 3,000 over: **left out a second block**. The rest begins (`REST_HOLD` 32) |
| 13 to 44 | the rest | silent. On 14 to 17 it would have fitted by about 1,800; on 18, 19 and 26 (a drum's strike refused, one voice running) by 30,000 |
| 45 to 108 | back from a gap of two or more: asked **1.5 x WHOLE** (`RETURN_MARGIN` 1), WHOLE falling 1/256 a block | silent: 1.5 x WHOLE is 47,400 at block 45 against a real cost of 36,220 and room for about 36,900 |
| 109 | WHOLE has fallen to 24,726 (1.5 x: 37,089) | **back**, at its real 36,330: our part ends 276,368 to 277,768 |
| 114 | the HAT strikes | out one block, back at 115 (a gap of one: no margin; F55's `RETURN_MIN`) |
| 122, 123 | the KICK strikes; its ring is 27,000 the block after | out two blocks: the same again from here |

So: **a two-block overload costs the held note 97 blocks (65 ms), and it is then heard for 14 blocks (9 ms) before
the next one.** The length of the hole is not the overload's: it is `REST_HOLD` (32) plus the time WHOLE takes to
fall by a third (ln 1.5 / ln (256/255) = 104 blocks from the last measured block) less the room there is. A voice
is dropped when the room is under 0 and comes back only when the room is over half its own cost (18,100 cycles for
the vibraphone); between the two it plays in pieces. H does not change any of this (its row at 150,000 is the same
from block 26 on); it only moves which hit sets it off.

This is F55's residue (report 20; `TAKEN-stability.md`, report 20: "after a rest the return still waits for WHOLE's fall"),
not a new finding: no number. It is measured here in the scene a player makes (drums over a held note) for the
first time, and it is what the owner's D1 calls "a held chord can duck under busy drums".

**What I would take from it.**

1. **For H's decision: nothing in this scene speaks against turning H on.** Its worst ends on SAFE and LOOSE are
   273,025 to 279,218 (the tip's top row: 279,153), 39,400 or more inside P - TAIL; every hit the tip refuses at
   170,000 and 185,000 plays, on time from the third hit. What it costs is stated in the 170,000 row and
   should be said in the release's notes: **where the tip keeps the held note and plays no drum, H plays the drums
   and the held note stops at the first kick** (10 blocks of 130 where the tip has 128). That is the owner's rule
   of 12-11 (the new note takes the room), and OFF does the same and more (2 blocks). The acceptance scenes
   `TAKEN-stability.md` lists for H do not include a held voice beside the drums; `audit_jpair.py`'s 150,000 and
   170,000 rows would be that scene (asserting only what is wanted: every hit starts, the third on in time, no end
   past P - TAIL).
2. **For D1** (may a new note end a note still held): the figures above are what "thinned until there is room"
   means today at the edge: 65 ms out, 9 ms in. `STEAL_HELD` on would make it "out until its next note", which is
   what happens at 170,000 anyway (no room while both drums ring). If D1 stays "no", the return rule is the thing to
   change, and the cheapest candidate is the one `TAKEN-stability.md` already names under report 19 ("the floor at
   the last measured WHOLE, one word a slot"): the voice comes back when its real cost fits with a small margin,
   and stays out, whole, while it does not. I did not build it today. Report 34's size table has what `REST_HOLD`
   and `RETURN_MARGIN` cost in `fascia.asm` (686 bytes together) if D1 is "yes" and they can go.
3. **A drum's ring costs as much as a held note.** A HAT at its bench panel costs 30,200 cycles on every block of
   its ring, with no fall in 16 blocks; the KICK settles at 22,450. Beside a 36,220 vibraphone that is why three
   voices fill the frame at ENTRY 150,000. If the engine work reaches JUNCTION (`fprof` has `FPROF_JTYPE`), the
   HAT's ringing block is the figure that moves this scene; its strike is not.

**Limits of the scene, plainly.** A hit every 16 blocks is 94 hits a second: it packs into 87 ms what a pattern
spreads over seconds, so "24 of 130" is not what a bar sounds like; the per-event figures (97 blocks out after a
two-block overload) are what carries over. ENTRY is constant in a run. One held note, one patch. K 1.28 is FASCIA's
unit figure; JUNCTION's K on a unit is not measured. OFF and LOOSE were run on H only. The tip's rows at 130,000
and 185,000 are 72 blocks. Nothing on a unit.

## F90. The long soak (`wip/lsoak` `c4105e3a`) starts our part at the frame's start and asks only "inside the frame": the guard never has to act in it, and a note that never starts again passes. Test gap; SAFE; the runner only

**What the step does** (read; `step_lsoak`). Each block's MARK0 is poked to the block's own base: our part begins
at the frame's start, ENTRY 0, where a unit's is 120,000 to 222,000. TAIL is not set (the runner has no stock tail).
The frame check is `OURS_END - MARK0 < P`, the whole 666,667, where a unit's line is P - TAIL (318,667 at the
owner's figures). The other checks: every block returns, every sample finite, nothing wiped, and at K 1 every voice
equal to its model and KILLS 0.

**Measured** (`c4105e3a`, SAFE, K 1, seed 1, `LSOAK_BLOCKS=250`: the first chunk; 487 s, 1.95 s a block, so 10,000
blocks are about 5.4 hours here):

| check, `c4105e3a`, SAFE, K 1 | result |
|---|---|
| all six | pass |
| worst end of our part | **428,271 of 666,667** |
| SKIPS, KILLS after 250 blocks | **0, 0** |

A part of 428,271 cycles is 109,600 past the unit's line with no stock track at all, and 259,600 past it at ENTRY
150,000; the soak calls it inside the frame. And in 250 blocks of sixteen tracks changing machine and striking at
random the guard left out nothing once: admission, the strike records, the steals, the rest and the return (what
reports 13 to 39 are about, and where every lasting fault so far was found) did not run. At K 2 and 3 the clock
makes them run, but with the whole frame as room, and what is then asked is still "returns, finite, inside P".

**What passes that should not.** (a) A block past P - TAIL. (b) Silence: F86's hat (its first hit and then none),
F53's fourth SILT track, F45's held note that never came back are each finite, inside the frame and, at K 2 and 3,
not compared with a model. The soak as written would have passed every one of them.

**Fix (the runner only; 0 DSP bytes).**

1. **A second flavour at the unit's figures**, beside today's (which stays as the model-equality soak, where the
   guard must not act): TAIL poked to 348,000, ENTRY drawn per chunk from 120,000, 150,000, 170,000, 185,000 with a
   busy block (215,000) now and then, K 1.28 as well as 2 and 3, the frame check against P - TAIL: asserted at
   K 1.28, reported above it. `jhatk`'s `at_perc` has the four pokes.
2. **A coda, the poke test as a soak property:** after the run (or each chunk, on a copy of the state), 64 calm
   blocks (ENTRY 100,000, K 1, no events), then every RIFT track struck once, four blocks apart: each must be heard
   within three blocks of its strike. "After any history, a calm frame plays every note" is the one statement
   that catches a word that does not fall, whichever word it is. About 130 blocks, four minutes, a coda.
3. **OFF as well as SAFE** (`LSOAK_GMODE`): testers run OFF as their workaround.
4. Three seeds, not one (`LSOAK_SEED` is there).

**The scene that holds it** is the soak itself with 1 and 2. I did not build them today.

## 3. Standing asks, limits, next

- **Standing ask 1** (carry proven fixes across): nothing new has held on a unit. The page flip and the band came
  the other way and are checked above.
- **Standing ask 2** (the crossing ledger, read today, last updated 09:17 ET): its three RIFT rows marked "no
  answer found" (F28 and F30 of 12-15; the L2 tables of 12-05; whether recording clear was built) are all answered
  by `claude/REPLY-rift-to-dn2mk2-f28-f30-f34-and-ledger-2026-12-18.md` (12:14 ET) and, for F28, F30 and F34, by
  the three commits checked above. Nothing of RIFT's is open in it. The "should cross" row on a poke test for
  worst-case words: RIFT has `fwhole` in the gate and `audit_post.py --poke` (WHOLE, COST, STRIKE, STRIKEC, PEAK);
  JUNCTION's record was poked in report 38.
- **Standing ask 3** (S1): the long soak exists on a branch and has not finished a run that I can read. RIFT's side
  for QA's comparison: 10,000 blocks (6.7 s of sound) a run, about 2 s a block here (5.4 hours a run), one process a K (1, 2,
  3), sixteen tracks changing machine at random; 0 DSP bytes; what it caught: nothing yet on record; F90 is what it
  cannot catch as written.
- **Not done:** `memmap` on H's word and on SLIPS; H's `dcrush`, `jlumbre`, `jorgan`, `fretrig`, `fsingle`,
  `fstress` (the laptop's trial rounds have them); OFF and LOOSE on the tip in the new scene; F89's fix; F11's click
  (again not reached: the time went to the ports and the scene).
- Findings F1 to F90. Undecided: F90.
- **Next pass:** whatever answers this; the tip's own `dcrush` at K 2 beside H's if H is not yet decided; the
  return rule tried as a trial (the floor at the last measured WHOLE, sized) if D1 is still open; F11's click.

# Fortieth report, 2026-12-18 late afternoon (a firing at 16:13 ET, the minute `506c39e2` landed; no message): the build session's question on trial H answered (what JHARD does to `jorgan` and `drel`, with the blocks); a rule that keeps H's busy rows without the regressions, tried by a hook (trial I); `e57190c4` (STEAL_HELD) measured on; `65e731bc`, `97819def`, the ORGAN steps checked

GUARD is named on every table; everything is **SAFE** unless a row says otherwise (OFF and LOOSE were not run this
pass: the question and its scenes are SAFE's). The tip is `perf/engines` `506c39e2`; H is `trial/f88-h` `99b448a2`
(the switches HALFC_WORD, JNOQ, JHARD, JFLOOR_LOW all on, on `04f275da`). Runs: `docs/audit/data/r40_*`. Nothing here
ran on a unit. No unit risk. No new finding number: this pass is an answer, a check and a trial.

## 0. My own earlier statements, corrected

1. **Report 38 said H passes `jorgan`. That was true on `4159270b` and it was luck: about 2,500 cycles of it.** On
   `99b448a2`, the same four switches after the engine work's steps 1 to 4, `jorgan` K 2 fails here exactly as the
   build session found (section 2). I reported a pass without its margin. A scene that passes by under 1 % of the
   band it tests should have been reported as "on the edge", with the figure.
2. **Report 39 said "nothing in this scene speaks against turning H on".** It was one scene, and I had not run H's
   other acceptance steps (the report said so). The build session's rounds did, and they speak against it.
3. **Report 39 gave 97 blocks as 65 ms.** `TAKEN-stability.md` counts two blocks as 1.45 ms; by that 97 blocks are
   about 70 ms and 14 are about 10 ms. Blocks are the measure; I give blocks here.

## 1. Checked (a)

| commit | what it is | what I did | result |
|---|---|---|---|
| `506c39e2` | `TAKEN-stability.md`: H switch by switch, F88 deferred, a question to me | read; reproduced the two real regressions on `99b448a2` | section 2. Still undecided from report 39: F90 and its Q1 to Q3 (backlog 1) |
| `e57190c4` | `guard.STEAL_HELD`, off (the owner's D1) | regenerated the tip; turned it on in a scratch tree, regenerated, ran report 39's scene | **off: every object unchanged (`fascia.asm` 161,040). On: 161,002, 38 bytes less.** The scene below |
| `65e731bc` | `lsoak` on the working branch | read | the step still sets MARK0 to the period's start and pokes no TAIL: **F90 stands as written** (ENTRY 0: the guard never has to act) |
| `97819def` | a slot's preview goes through `entry_check` | read only; not run | it covers the slot path (`of_slot`). **+DRIVE's preview takes the other path (`at_offset`, `PREVIEW_AT`) and is untouched**: it plays whatever int16 words are in its clamped stretch of the pool. So this does not answer "+DRIVE previews very loud" (direction 3); that stays open, unmeasured here |
| `38909bf9`, `f1cc7d93`, `0c3f74ae` | SILT step 5, ORGAN steps 1 and 2 | regenerated the tip | unchanged, 161,040. Bit-exactness is the runner's `silt`, `organ`, `jorgan`: not run here on the tip |
| `0e504027` | two stale unit tests fixed | not run (no pytest pass this time) | - |

**STEAL_HELD on, the tip, SAFE, K 1.28, TAIL 348,000, ENTRY 150,000** (`audit_jpair.py --kinds HAT,KICK --entries
150000 --nb 130 --detail 1`; a HAT and a KICK every 16 blocks beside one held vibraphone; LIMIT 235,418, HARD 277,085):

| | STEAL_HELD off (report 39, `b3bb6e9b`) | STEAL_HELD on (`506c39e2` + the switch) |
|---|---|---|
| the held vibraphone | heard 24 of 130 blocks, in pieces: out 97, in 14, out again | **heard blocks 2 to 11, stolen at block 12, silent to the end** (10 of 130) |
| the drums | every hit starts | every hit starts; HAT late 2, 2, then 0; KICK 1, 1, then 0 |
| worst end | report 39's row | 273,907 (44,760 inside P - TAIL); KILLS 0 |

It does what its comment says, and it is what the owner's rule of 12-11 describes. Three things for whoever turns it on:

- **SKIPS goes on counting the stolen voice for 97 blocks** (6 at block 12, 105 at block 108). The stolen slot is
  still tested every block and every refusal counts, until 1.5 x its falling WHOLE fits at block 109; then it runs as
  an ended voice (587 cycles) and its rest word clears. So the FUNC line's SKIPS and the skip mask would show
  "thinning" for about 97 blocks after every steal of a held note, though nothing is being thinned. Cosmetic; a
  stolen slot could skip the count (not sized).
- **No runner scene holds it.** `audit_jpair.py`'s 150,000 row is one: every drum hit starts; the held track, once
  silent, stays silent (no pieces); no end past P - TAIL.
- One ENTRY, one patch, SAFE only. LOOSE, OFF, a chord, and a held ORGAN or STRATA voice were not run.

## 2. The question: what JHARD changes that ducks `jorgan`'s chord at K 2 and restarts `drel`'s hits, and whether the floor's credit can reach 185,000 without it

**Short answer.** JHARD lets a JUNCTION strike in up to the halfway line (LIMIT + (HARD - LIMIT) / 2) by its table
or record. The band between LIMIT and HARD is what the voices *behind* the strike in the walk live on: a sounding
voice is tested against HARD. A strike let in on the credit takes half that band by its estimate, and more by its
real cost (at K 2 a strike costs more than its table: TOM 72,212 against 61,000). Whoever is behind is left out. One
left-out block is a hole in a drum's hit (`drel`'s restart). Two in a row is a 32-block rest for a held voice
(`jorgan`'s duck) or a steal for a released one. Without the credit the same strike waits a block and nobody behind
it loses anything. **And no, the floor alone cannot reach 185,000**: the arithmetic is below.

New tool: `scripts/audit_walk_detail.py` (a runner scene's own code with every walk test and every voice's start
and end by block; `--step jorgan --case 2:0` or `--step drel`).

**`jorgan`, K 2, TAIL 0, SAFE, `99b448a2`** (LIMIT 401,040, HARD 500,001, HALFC 49,480; clocks are cycles after
MARK0). Block 4 is the first beat: all six drums struck, the four ORGAN notes sounding at 23,700 to 26,000 each
(each asks 1.25 x that, about 29,600 to 32,400, against HARD).

| block 4 | H (JHARD on) | H with the credit taken back to 0 (the hook of section 3; the tip's rule for this block) |
|---|---|---|
| KICK, SNARE, HAT, CLAP | asked 3,520 / 31,520 / 20,520 / 48,520; all run; the clock is then 386,604 | asked 53,000 / 81,000 / 70,000 / 98,000; all run; 386,604 |
| TOM (t4) | asked 11,520, and starts at 387,028: 398,548 against LIMIT 401,040, **in by about 2,500**; runs 72,212, to 459,240 | asked 61,000: refused, kept (it plays at block 5, one block late) |
| HAT (t5) | refused, kept | refused, kept (plays at block 6) |
| ORGAN t6 | runs, to 484,528 | runs |
| ORGAN t7, t8, t9 | about 484,900 + 31,200 is over HARD: **all three left out** | all three run; the walk ends 490,048 |
| block 5 | t9 at 485,160 + 32,397: over HARD, **left out a second block: its 32-block rest begins** | every voice runs (458,754) |
| the chord | t9 silent from block 5 to block 36: the duck | no duck, KILLS 0 (t9 is left out for the one block 6, when the kept HAT strikes; the fade covers it and the scene counts none) |

That margin is why my H passed on `4159270b`: the engine work since made the four strikes before TOM a little
cheaper, and TOM's test crossed LIMIT. The verdict flips on a figure that small because the scene sits where one
more strike decides it, and JHARD decides it for the strike.

**`drel`, K 1.3, TAIL 328,000, ENTRY 120,000, SAFE, `99b448a2`** (LIMIT 255,414, HARD 297,081, HALFC 20,833;
clocks after MARK0). HAT (t2) and a cymbal (t5) ring, released at 18; KICK, SNARE, CLAP, TOM are struck at 26.

| block | H | what it costs |
|---|---|---|
| 26 | SNARE asked 55,167 (76,000 less the credit), and starts at 199,519: **in by under 1,000**; runs 51,097 | the cymbal t5 behind it is left out (it is on the tip too: stolen at 27 on both) |
| 27 | TOM asked 24,917: in; runs 46,959, to 267,105 | the HAT t2 behind it: left out at 27 and 28, back for block 29, left out again and stolen at 31. **On the tip the HAT rings through to the end of the run** |
| 28 | CLAP asked 24,667: in; runs 57,672, to 274,532 | **TOM, struck one block ago, is left out at 28 and 29**: the one-block hole in t4's hit that `drel` reports as a restart |

The tip's rows (`r40_tip_drel_506c39e2.log`): HAT whole to the end, TOM whole from 28, CLAP never starts (the tip
loses that note; H plays it from 28), worst end 289,819. So on H three strikes arrive one block sooner and two
sounding drums pay with a hole each.

**The other two "regressions" are controls that the credit moves, not faults.** `dstrike` on H: every check passes
but CYMBAL's three controls ("the table speaks: left out"). They start the walk (measure + table) / 2 = 89,411
before LIMIT and expect the table to be refused; with the credit the table asks 49,480 less and fits. Moving the
control's start by the credit (`uu = limit + HALFC - rm - pre`) should make it bite again; not tried. `jlumbre`: the
control is at 185,000, where the table less the credit now fits even with the seeds cleared; **at 206,000
(`J_CTL_E=206000`) it bites again (0 of 3) and every real check passes** (run with section 3's hook, which gives a
lone SNARE the full credit, as H does).

**Can the floor's credit reach 185,000 without JHARD? No.** Without JHARD a JUNCTION strike asks
max(floor - HALFC, its table or record, never under half the table), against LIMIT. At K 1.28 and TAIL 348,000,
LIMIT is 235,418 and the first walk voice starts about 35,900 after our entry. At ENTRY 185,000 that leaves 14,500
to LIMIT; at 170,000, 29,500. The least any type can ask is KICK's half table, 26,500, and a measured KICK asks
its record, 29,863 (HAT 35,000 and 35,589). Nothing fits at 185,000 and a measured repeat does not fit at 170,000,
which is the build session's "0 of 4" on every row without JHARD. Only something that takes the credit off the
table or record gets there. The question is when it is safe to give.

## 3. Trial I: the credit only as far as nobody is behind (tried by a hook in the emulator, NOT by DSP code)

**The rule.** At a JUNCTION strike's test, let REMAIN be what the walk slots still to come this block cost last
time (the sum of their WHOLE words; not the strike's own slot, not a stolen slot, not an idle slot's few hundred
cycles). The credit is `max(0, min(HALFC, (HARD - LIMIT) - REMAIN))`. A drum alone in the walk (F88's case: twelve
stock slots and a hat) gets H's whole credit. A drum in front of a chord gets none and waits a block, as on the tip.

**How it was tried.** `audit_walk_detail.py --behind 1` hooks the one instruction on `99b448a2` where JHARD takes
HALFC off the strike's ask (`R10 = R10 - R12` at 0xbdf2c2) and puts the rule's credit in R12 first, computed in
Python from the DSP's own words. It shows what the rule would decide. Its DSP code is not written.

| scene on `99b448a2`, SAFE | H (the build session's rounds; mine where run) | trial I by the hook |
|---|---|---|
| `jorgan` K 2 (judged) | fails: t9 ducks 32 blocks | **passes: ducks 0, 0, 0, 0, KILLS 0** (credit 0 on every strike: 99,500 behind) |
| `drel` | fails: t2 and t4 restart | **passes**; the tip's rows but for a block here and there; worst end 296,307 (limit 338,667) |
| `jhatk` with the 170,000 and 185,000 rows | passes | **passes, every row identical to H's** (nothing behind: the whole credit). HAT 185,000: 4 of 4, late 2, 3, 1, 1; KICK 185,000: 4 of 4 |
| `jlumbre` | the control at 185,000 does not bite | every real check passes; the control bites at 206,000 |
| `dstrike` | CYMBAL's three controls | the same as H (one voice: the whole credit); the control needs moving, above |

**Where the rule is rough, and what I did not run.**

- My hook adds REMAIN as it is; a sounding voice is tested at 1.25 x its WHOLE. The DSP rule should scale REMAIN the
  same way (REMAIN + REMAIN / 4), or a strike with a little credit left can still cost the voice behind it a
  block. In `jorgan`, `drel` and `jhatk` the outcome cannot differ (REMAIN is over the band, or 0). In `jlumbre` it
  could (a ringing KICK of 17,000 to 23,000 behind the SNARE left it 17,400 to 19,500 of credit); its rows show no
  hole.
- A voice that is resting keeps its WHOLE and is counted as behind though it will not run: the credit is withheld
  when it could be given. Safe, not generous.
- A cymbal struck with two others at `drel`'s block 2 starts on the credit, sounds two blocks and is left out for
  good (H and I both; the tip has the same four-block blip at blocks 50 to 53). The credit does not cause it: three
  ringing voices do not fit there at 1.25 x. Admission that counts same-block strikes would refuse it cleanly.
- Not run with the hook: `dcrush`, `jorgan`'s K 3 rows, `gfloor`, `fretrig`, `fsingle`, `fstress`, LOOSE, OFF,
  `audit_jpair.py`'s held-note rows (there REMAIN is the vibraphone's 36,200, under the band of 41,667: 5,400 of
  credit unscaled, none at 1.25 x), `memmap`.

**Its DSP cost, estimated, not built.** One word a block (the sum of the walk's WHOLE words still to come): add each
voice's cost as it runs (3 instructions in the shared after), move it at the walk's start (3), subtract a slot's
WHOLE as the walk passes it (3 in the shared before), and at JUNCTION's `guard_expect` about 6 in place of H's 2.
About 13 instructions more than H, once, in the shared walk code: 50 to 80 bytes by this object's mix of short and long instructions. `fascia.asm` is 161,040 on the tip
(1,520 under 162,560 by the engine work's own figure); H itself is 36 under its base; STEAL_HELD on frees 38.
The scenes that would hold it: `jorgan` K 2, `drel`, `jhatk`'s busy rows, and `audit_jpair.py` at 150,000 and
170,000.

**Why this matters beyond the hats (direction 1).** This sum is admission at note-on in its smallest form: a strike
fits if the clock, its ask and what the voices behind it need stay under HARD. It could replace three guesses the
guard makes today for this path (the halfway credit, the lowered floor, the quarter). When the sum fails, the same
place can apply the owner's rule: end the oldest voice (the walk's last) on that block with its fade and take its
cost out of REMAIN. That would not wait for two left-out blocks, so there would be no hole and no 32-block rest.
I have not built that. **The same credit already exists on the tip for every walk machine's floor**
(`budget_strike`, v0.58), so a FASCIA strike in front of sounding voices may displace them today the way H's drums
did. Not measured; it is the first thing I would run next.

## 4. Standing asks, limits, next

- **Standing asks.** 1: nothing new has held on a unit. 2: the crossing ledger was not re-read this pass (the time
  went to the question). 3: `lsoak` is on the working branch unchanged; RIFT's side is in report 39.
- **Harness limits.** ENTRY is constant in each run; the runner's clock is K x instructions; `jorgan` runs with no
  tail measured (HARD - LIMIT is 98,961 there, 41,667 on a unit with a tail), so its block-4 figures are the
  scene's, not a unit's. Trial I's decisions are a hook's.
- **The bench** was rebuilt (the container was fresh): the bench's bundles, selache by cargo, PyPy 3.11.15, the
  project's five stock files checked against the manifest. Scratch worktrees `rift` (`506c39e2`; STEAL_HELD turned
  on for one run and restored) and `rifth` (`99b448a2`, untouched but for my tools). Nothing built, nothing
  committed from them, one runner at a time, no helper agents.
- Findings F1 to F90. Undecided: F90, and report 39's Q1 to Q3.
- **Next:** whatever answers this; a FASCIA strike in front of a held chord on the tip (does `budget_strike`'s
  credit duck it); trial I as DSP code if the build session wants it sized exactly; then F11's click.

# Forty-first report, 2026-12-18 evening (the scheduled 19:47 ET firing, no message): `58c3828d` (L2_REFRESH) checked; the evidence against "a stale first copy" re-read (the record does not say which firmware was on the unit before 0.62-t1, and DN2 mk2 leaves the same READY word); F91 (the sample machines' L2 copy has the same fault and no refresh); F92 (the refresh word, negative, writes outside the copy); trial J

GUARD: none of these scenes is about the guard. They run at ENTRY 0 as the tip's own `l2stale` does (SAFE as the
snapshot has it; no guard word acts), so no row differs by GUARD setting; OFF and LOOSE were not run. The tip is
`perf/engines` `a7893ad3`; "copy once" is `59b3f9ed` (0.62-t3's VERSION commit, the last tree before L2_REFRESH:
FASCIA's copy as 0.62-t1 and t2 have it). Runs: `docs/audit/data/r41_*`. Nothing here ran on a unit. No unit risk.

## 0. My own earlier statements, corrected

Nothing to withdraw from report 40. One thing I did not see when I read LEAN's stage 4 in reports 31 to 33: I
checked that the L2 copy holds the same words as DDR and that no RIFT word overlaps it, and never asked what the
copy holds when READY is already set on the first block. The build session found that (`l2stale`).

## 1. Checked (a)

| commit | what it is | what I did | result |
|---|---|---|---|
| `58c3828d` | `fascia.program.L2_REFRESH`: after the first full copy, 32 of the copy's 621 words again every block while READY holds; runner step `l2stale` | regenerated `fascia.asm` at the tip (unchanged, 161,226 bytes); ran `l2stale`; read `ftl2` in the listing; my own scene `audit_l2stale.py` on the tip and on copy once | **the port is right.** `l2stale` passes here (heard 3 of 3, control 3 of 3). The refresh is 45 instructions, **186 bytes** (161,040 to 161,226). Section 2 has what it heals and how fast |
| `a7893ad3` | `l2stale` among the default steps | read | nothing to add |
| `59b3f9ed` | 0.62-t3's VERSION and ColdFire chunk | not checked (no ColdFire bench set up this pass) | - |

**Instruction forms (a negative result worth having).** The emulator cannot show the tester's fault, so one thing
to rule out was an instruction the unit runs differently from the emulator. `scripts/audit_asm_forms.py` reduces
every line of the generated SHARC sources to its form (registers and numbers generalised) and lists the forms a
newer commit uses that the older never did, in any object: **0.62-t1 against v0.61: none** (229 forms each; a finer
pass that keeps the index registers' class and each loop's first two instructions: also none). LEAN brought no
instruction shape that v0.61 had not already run on units. The tip against v0.61: one, `R8 = BTGL R8 BY 0` in
`page_slip.asm` (DN2 mk2's F28 port; whether DN2 mk2's released object holds the same instruction I did not check).

## 2. What a wrong first copy sounds like, and what the refresh heals (the scene, both trees)

`scripts/audit_l2stale.py`: the DSP starts cold, READY holds its magic, the link's copy of the table in DDR is wrong
from block 0 and right from block 4; a vibraphone (note 67) struck at blocks 30, 36 and 66. The control is the same
frames with DDR right throughout. "Peak" is the largest sample of a strike's first six blocks.

| tree | what is wrong in DDR on blocks 0 to 3 | strike at 30: peak (control 0.01373) | largest difference from the control | words of the L2 copy still wrong at block 72 |
|---|---|---|---|---|
| copy once `59b3f9ed` | all 621 words zero | **0 (silent), all three strikes** | the whole note | 604 |
| copy once | 2 bits flipped (table word 243 bit 8, sine word 79 bit 30) | **0.00783 (57 % of the control)** | 0.00888 | 2 |
| copy once | 4 bits flipped, bit 30 each (seed 5) | **0.00533 (39 %)** | 0.01159 | 4 |
| copy once | 4 bits flipped, bit 30 each (seed 6) | 0.01373 | 0 (no difference in this note) | 4 |
| copy once | 8 bits flipped (seed 1) | 0.01358 | 0.00024 | 8 |
| copy once | 8 bits flipped (seed 2) | 0.01373 | 0.00001 (0.00008 at block 66) | 8 |
| copy once | 64 bits flipped (seed 4) | 0.01202 | 0.01834 (larger than the control's peak: a different waveform) | 63 |
| tip `a7893ad3` | 8 bits flipped (seed 1) | 0.01373 | 0 | 0 |
| tip | 4 bits flipped, bit 30 each (seed 5) | 0.01373 | 0 | 0 |

Read with care: seven cases, one patch, one note. What they say:

- On copy once, **whatever DDR held on the first block READY read its magic is FASCIA's table until the DSP image
  is loaded again**: the count in the last column never falls.
- **Silence needs the sine (or most of the table) wrong.** A few wrong bits give anything from no audible change to
  a note at 39 % of its level with another waveform. So a tester's "no sound at all" points at a whole region that
  was another firmware's, not at a few decayed bits.
- On the tip every case is the control to the last bit by block 30. The refresh starts the block after the first
  copy and takes 21 blocks for all 621 words, so a note struck in the 21 blocks after DDR comes right can still
  read old words (see trial J's row in section 4, where the cycle is longer and such a note came out 2.7 times the
  control's peak). On a unit that window is 14 ms at the end of the link's table send, seconds before anyone plays.
- **Poke tests on the tip** (direction 2's habit: force the word, watch it recover). The flag forced to 0 at block
  33: one full copy on that block, the notes at 30 and 36 the control's to the bit. The refresh word: F92.
- **Cost, counted from the listing, not measured:** about 128 instructions, 32 DDR reads and 32 L2 writes on every
  block READY holds, at the walk's entry, on every project (FASCIA on a track or not). The fresh-eyes session's
  `rprof` gives the leaf as 430 instructions a block (its lead 8: that is this refresh, not a copy re-running).

## 3. The evidence that set "a stale first copy" aside does not hold as recorded

The bench's RESUME (18:05) says the tester "came from v0.61", that v0.61 and 0.62-t1 send the same link tables, and
so a stale copy would have held the right words: "lead 1 does NOT explain his case ... the real cause is unknown".
Saturday's plan follows from that (0.62-t3 with `L2_TABLES` off).

What the bench's own record holds (the handoff's 16:55 update, `discord/followups.md`): after the report **he went
back to v0.61 and FASCIA works there**. Nothing in it says what was on the unit when he flashed 0.62-t1. The
follow-up question that would have asked ("was the unit restarted right after flashing LEAN from v0.61?") is marked
superseded and was not put to him.

Why it matters: **DN2 mk2 writes the same word at the same address.** `TABLE_MAGIC` 0x4D4E5442 at pool + 128 MB
- 128 KB - 512 (0x8BFDFE00), in both firmwares' `sampler/machines.py` and `link.c` (DN2 mk2 `stab/stereo-v111`
read today), and DN2 mk2 keeps its own tables (the Machinedrum's and the Monomachine's) in the same 512 KB before
it. A unit that goes from DN2 mk2, or from RIFT v0.56 or older, to a LEAN build, and whose DSP memory keeps its
content over the restart that follows a flash, shows READY's magic on the first block with another firmware's words
where RIFT's sine goes. That is the first row of the table above: FASCIA silent for the session, every other
machine right as soon as the ColdFire has sent RIFT's tables, and v0.61 (which reads DDR) fine on the same unit.
Many testers run both firmwares.

I cannot say that is what happened: whether the DSP's DDR keeps its content over that restart is a unit question
(harness limit: the emulators start from a snapshot, and no scene models a restart). It is the one cause on the
table that produces total silence in the emulator, and the record does not exclude it. Two things would settle it:

1. **One question to the tester** (the build session's channel check, by its rules): which firmware was on the unit
   immediately before 0.62-t1, and did he power the unit off between the flash and the silent FASCIA.
2. **Five minutes on the owner's unit, with two builds that are both already cleared and published**: DN2 mk2 (any
   release), then 0.62-t1 flashed over it without powering off in between; FASCIA's default vibraphone on a new
   project; then off for 30 s, on, the same note. Silent, then sounding: the cause is proven and DDR survives the
   restart (which also decides how much F91 matters). Sounding both times: DDR does not survive, lead 1 is dead for
   this tester, and Saturday's plan stands as written. (In his to-do doc as item 22.)

For Saturday's choice between `L2_TABLES` off and L2_REFRESH on: under this cause both cure FASCIA. They differ in
what a pass on the tester's unit proves. With the copy off, a pass says only "something about the copy". With the
copy on and the refresh, a pass says "a stale or overwritten copy, healed", and a failure says the cause is
elsewhere in LEAN, which the copy-off build could never tell. Neither covers F91.

Also read, and not the cause: the RAM check (`CMD_PROBE`) fills 256 KB at 143 MB and at 399 MB, not the table area
(127.4 MB); the loader refuses a slot whose range touches the table area (`slot_range`); the tables are sent once a
power-on (`smp_tables` 0, 1, 2) and READY is never cleared before them.

## F91. The sample machines' L2 copy (`sampler.program.tables_l2`, since v0.49) is taken once, on the first block a sample voice is rendered with READY set, and `58c3828d` does not refresh it. Sound; every GUARD setting; every release since v0.49

- **Smallest reproduction** (SAFE as the snapshot has it, ENTRY 0, tip `a7893ad3`):
  `audit_l2stale.py --what smp --zero 1`: ONESHOT's kick on track 0 from block 0, the reader's table in DDR zero on
  blocks 0 to 3 and right from block 4, struck at 30, 36, 66.

| tree | DDR on blocks 0 to 3 | strike at 30 (control 0.04591) | at 36 (0.04680) | at 66 (0.04591) | words of the L2 copy wrong at block 72 (of 1,541) |
|---|---|---|---|---|---|
| tip `a7893ad3` | zero | **0** | **0** | **0** | **1,541** |
| tip | 8 bits flipped (seed 1) | 0.04591 | 0.04680 | 0.04591 | 8 (not read by this note at this pitch) |
| trial J (section 4) | zero | 0 | 0 | 0.03615 | **0** |

- **What it needs on a unit:** the same as section 3 (READY's magic kept over a restart with other words in the
  table area), and a sample machine on a track when the project loads, so that a sample voice is rendered before
  the ColdFire has sent the tables. From DN2 mk2 the words at RIFT's `SMP_TABLES_DDR` (table area + 0x13100) are
  DN2 mk2's; I did not read what DN2 mk2 keeps at that offset. The table is the reader's interpolation
  coefficients, so a partly wrong copy is a sample that plays distorted for the session ("slight distortion on a
  sample" is on the open list with no cause; I have no evidence tying the two).
- **Severity:** sound, and only if a unit keeps DDR over a restart (unknown, section 3). Not a unit risk: the
  output passes the same sanitizer as any voice.
- **Fix, two ways, the build session's to choose:**
  - **Trial J (built in a scratch tree, the diff in `docs/audit/data/report41_trial_j.diff`):** the refresh's cycle
    takes the reader's table as a third region (and F92's clamp). **+74 bytes in `fascia.asm`** (161,226 to
    161,300), nothing in `smp.asm`; the cycle is 70 blocks (47 ms) instead of 21. Measured above: the copy is whole
    again at block 72. Its price is in section 4.
  - **The protocol (not built; C and 14 bytes):** `link.c` sends READY's range as zeros before TABLES (one more
    `K_` kind), and the walk's entry clears FASCIA's flag when READY is not the magic (sized in a scratch tree:
    **+14 bytes**, 161,240; today only a walk slot that needs tables clears it, in `notready`). The sample voices'
    `nrdy` path already clears theirs. Then a copy taken before the ColdFire's send is thrown away by the send
    itself, for both tables, and L2_REFRESH becomes a second line of defence that could be dropped for its 186
    bytes if the room is needed (it would still be the only thing that heals an overwritten copy).
- **The scene that would hold it:** `l2stale` with a second run on ONESHOT (the reader's table zero until block 4,
  the kick heard at a strike past the cycle).

## F92. The refresh word (0x200A69B8) is tested with signed compares: a negative value passes, and the refresh writes 32 words outside the copy. Function (robustness); only after something else has corrupted that word

- The leaf tests `kw >= 21` and nothing below 0 (`COMP`, `IF LT`). A negative `kw` becomes the chunk index:
  `(kw << 5)` words from the table's start, and `MIN` keeps a negative.
- **Poke test on the tip** (`--pokekw 20:-1`): the block after, 21 of the 32 L2 words below the copy
  (0x200A5F80..0x200A6000) hold DDR words from below FASCIA's table; `kw` is 0 again on the next block and the notes
  are the control's. `--pokekw 20:-2`: 53 of the 64 words below, two blocks. That room is free today (the reader's
  table ends at 0x200A5818).
- A value far below zero does not heal in one block: `kw` counts up by one a block and the address moves 128 bytes
  a block through whatever lies under the copy; from about -4,200,000 it would reach L1. Nothing in RIFT writes that
  word but this leaf, so this needs a first fault elsewhere. I raise it because the leaf was written to heal
  corruption and should not be able to spread one.
- **Fix:** `kw = MAX(kw, 0)` after the first test: **+6 bytes** (161,232), in trial J; with it `--pokekw 20:-1`
  changes none of the 64 words below (measured on J).
- **The scene that would hold it:** `l2stale`'s block-40 poke extended by `kw = -1` and a read of the 32 words
  below the copy.

## 4. Trial J's price (scratch tree at `a7893ad3`, nothing committed but the diff)

| what | tip | trial J |
|---|---|---|
| `fascia.asm` | 161,226 (1,334 free) | 161,300 (1,260 free) |
| the refresh's cycle | 21 blocks, FASCIA only | 70 blocks: FASCIA's table 10, the sine 11, the reader's 49 |
| FASCIA all zero until block 4, strikes at 30 and 36 | the control's (healed by block 25) | **0.03716 and 0.03751 against 0.01373 and 0.01387: 2.7 times the level**, by my reading of the cycle the table's first 96 words are still zero until blocks 71 to 73; the control's at block 100 |
| the reader's table zero until block 4 | never heals (F91) | healed by block 72 |

The loud wrong notes in J's column are a note struck inside the cycle, with words half old and half new; on the tip
the same window is 21 blocks. On a unit both windows close seconds before a note. If J is taken and the window
matters, FASCIA's two regions can keep their 21-block turn by taking every other block (not built). Not run on J:
`fstress`, `fsingle`, `memmap` (the reader's L2 table gains a second writer, `fascia.asm`: a reviewed share to
add), the unit tests.

## 5. Standing asks, limits, next

- **Standing ask 1** (carry proven fixes across): nothing here has held on a unit. For DN2 mk2's side to know now,
  not as a fix: its v0.86 sample table in L2 is part of its DSP image (`PLATE_L2_LOAD` follows it), not copied from
  the link, so DN2 mk2 does not have F91. It is the other half of section 3: its READY word is what a RIFT LEAN
  build would find.
- **Standing ask 2** (the crossing ledger, read): the row "2026-12-05, L2 tables, no answer found" is answered by
  the source: RIFT took it in v0.49 (`sampler.program.tables_l2`), in its own way (copied from the link, since
  RIFT's image has no room for the table). That own way is F91.
- **Standing ask 3:** `lsoak` unchanged since report 40.
- **Harness limits, said plainly:** no scene restarts the DSP, so "READY survives a restart" is an assumption in
  every row here, the build session's `l2stale` included; the corruption is poked, not produced; one patch and one
  sample; the refresh's cost is counted, not measured.
- **Not done:** OFF and LOOSE (the scenes do not involve the guard); the fresh-eyes session's items (input to the
  build session, not to me; read only for its lead 8); the tip's unit tests; trial I as DSP code, the FASCIA strike
  in front of a held chord (report 40's next steps: displaced by the hold on LEAN, which blocks the next build);
  F11's click.
- Findings F1 to F92. Undecided: F90, F91, F92, and report 40's trial I.
- **Next pass:** whatever answers this; if the unit check or the tester's answer says DDR survives a restart, the
  protocol fix sized in C; else report 40's list.

# Forty-second report, 2026-12-19 morning (the build session's firing at 06:33 ET, `a488c52a`: the fresh-eyes session's F3 "open for the auditor"): the question answered at the unit's figures; F93 (SAFE and LOOSE: a FASCIA strike the deadline meets on its own strike block is silent for its note, in a frame with room: a snare beside a vibraphone at ENTRY 60,000); trial K (the cut strike struck again whole on the next block, +154 bytes)

**GUARD: every table says its setting. SAFE first (`--gmode 0`, the default users run); OFF and LOOSE for the one
scene, section 3.** The tree is `wip/f3` `a488c52a` (0.62-t3's source `731a9dd5` plus the `GM_PROBE` commit and
`TAKEN-stability.md`; `guard.py` and the walk are 0.62-t3's). `0ef72815` landed on `wip/f3` during the pass (the
fresh-eyes engine code, every new switch off; `guard.py` unchanged): the main scene was run again on it, section 3.
The unit's figures as in reports 38 to 40: K 1.28, TAIL 348,000 (LIMIT 235,418, HARD 277,085 after the frame's
start). Runs: `docs/audit/data/r42_*`; the tool is `scripts/audit_strikecut.py`. Nothing here ran on a unit. No
unit risk.

## 0. My own earlier statements, corrected

Nothing to withdraw from report 41. One thing I had not measured before and should have when FKEPT_HALF came out
of my report 17: what becomes of the strike "FASCIA's own checks cut" when the half is an under-guess. I proposed
the half and never followed the cut voice past its strike block. That is F93.

## 1. Checked (a)

- **`731a9dd5` (0.62-t3: `L2_TABLES` off).** Regenerated here: every object comes out as committed; `fascia.asm`
  160,880 bytes, the image 1,046,098 of 1,048,575 (2,477 free). With the copy off FASCIA reads its tables from DDR
  as v0.61 does, so report 41's F92 (the refresh word) is not in this build; F91 (the sample machines' copy,
  since v0.49) is unchanged by it and still undecided. My report 41 said a pass with the copy off cannot name the
  cause; `TAKEN-stability.md` now says the same ("the copy comes back only after a unit confirms t3 and the cause is
  found"). Nothing against the choice.
- **`1eb694c6` (`GM_PROBE`).** Read; my tool runs the same scene with the same clock and gives its rows to the
  figure (heard [0], [0, 1], [1, 3], [3, 5], [5, 7], [7, 9], [9, 11], then [11]; KILLS 7, DROPS 3).
- `TAKEN-stability.md`: no decision yet on F90, F91, F92 or trial I. Backlog 3.

## 2. The question (b): a FASCIA strike the deadline meets on its own strike block

`TAKEN-stability.md`, 2026-12-19: *"a voice the deadline meets on its strike block has made no sound; should its
cut strike cost (what it ran) be kept dear, and should it be kept (KEPT) rather than left to drop?"*

**Short answers.** Not dear: the dearness is what keeps the note silent at the unit's figures (F93). Not KEPT
through the guard's KEPT bit either: a kept FASCIA strike is asked next to nothing and would be let in and cut
again. Struck again from inside FASCIA, tested by the walk as the sounding voice it already tests, at what it ran:
trial K, section 4. **And at K 3 neither changes guardmark's count:** that scene's loss is the load.

### 2.1 guardmark's scene at its own figures (SAFE, K 3, no stock part, no tail: LIMIT 401,040, HARD 500,001; `a488c52a`)

| block | the walk (clock after the frame's start, what the test asked, what ran) | heard |
|---|---|---|
| 2 (the strike) | t0 asked 9,039 (the floor less HARD - LIMIT), ran 85,797 to 402,126 (316,329); t1..t15 refused (clock 404,000 + 9,039 over LIMIT), kept | [0] |
| 3 | t1 (kept) asked **-20,221**, ran 99,117 to 415,266 (316,149); t2 (kept) asked **-20,221** at 417,105, ran to 563,076 (145,971): met by the deadline; the rest past the deadline | [0, 1] |
| 4 | t3 whole (316,206); t4 let in at 407,124, cut (145,839) | [1, 3] |
| 5 to 8 | the same: one kept strike whole, the next let in behind it and cut | two a block |
| 9 on | one voice (t11) sounds; a sounding block of this patch at K 3 costs about 250,000 and our part ends at 342,000; nothing else fits | [11] |

What the rows say:

- **A kept FASCIA strike asks less than nothing at these figures**: half of (the floor less half of HARD - LIMIT:
  108,000 - 49,480, FKEPT_HALF after F82's line), less the other half (budget_strike): -20,221. Any kept strike is let in while the clock is under HARD less
  TRIG_ROOM. That is the design ("FASCIA's own checks cut an under-guess"), and the cut is where the note goes.
- **"Heard" slots 0, 1, 3, 5, 7, 9 play two blocks each (1.3 ms) and are then left out to the end**: of sixteen
  notes one sounds, six are two-block ticks, six are cut on their strike block, three are dropped after KEEP_MAX.
  At K 3 a second sounding voice needs 250,000 more than the frame has. No rule about the cut strike changes that:
  trial K gives the same rows to the slot (section 4). **K 3 is past what a unit reaches (the brief: not beyond K 2);
  I leave the scene here.**
- The cut slot's words after its strike block: on 1, dead 1, cost and WHOLE 164,218 = what it ran x 3/4
  (STRIKE_EASE) x 1.5 (WHOLE_BUMP). It is a sounding voice to the walk from then on, never a strike again.

### 2.2 The same thing at the unit's figures: F93

## F93. SAFE and LOOSE: a FASCIA strike the deadline meets on its own strike block is silent for its note, though the frame has room for it from the next block on. Sound (a note lost; a ghost of it 90 ms later in one scene). `a488c52a` and `0ef72815`; by the source since v0.59 (WHOLE_BUMP, RETURN_MARGIN, FKEPT_HALF), no released tree run

**The smallest reproduction (SAFE, K 1.28, TAIL 348,000, ENTRY 60,000: a light project).** Two FASCIA tracks,
03_vibraphone on track 1 and 20_snare_wires on track 2, one trig each on the same step.

    ... scripts/audit_strikecut.py --n 2 --patches 03_vibraphone,20_snare_wires --k 1.28 --tail 348000 --entry 60000 --nb 24 --detail 2-8

| block | the walk | heard |
|---|---|---|
| 2 (the strike) | vibraphone asked 66,333, ran 95,320 to 153,461 (58,141); snare asked 66,333 at 154,248 (220,581 under LIMIT 235,418: let in), ran to 286,656 (132,408 of the 134,900 its strike costs): met by the deadline | vibraphone |
| 3 | vibraphone 96,258 to 133,949; snare (now a sounding voice, WHOLE 148,959) asked against HARD: 134,240 + 148,959 = 283,200 over 277,085: left out | vibraphone |
| 4 | the same | vibraphone |
| 5 on | left out two blocks: RETURN_MARGIN asks WHOLE x 1.5 (221,000): left out; WHOLE falls 1/256 a block (147,222 at block 5, 137,215 at block 23) | vibraphone |
| 23 (the run's end) | our part ends at 134,461 of a frame whose HARD is 277,085 | vibraphone |

**The snare is never heard in 24 blocks, and by its WHOLE's fall would not be for about 110 blocks (73 ms).** Its
strike costs 134,900 cycles and from block 3 the frame has 143,000 free: it fits. KILLS 1; DROPS 0; the slot is not
in SKIPMASK on its strike block (the CPU mark does not show it).

**Why.** Three figures, each reasonable alone:

1. The ask is under the strike. A slot's first FASCIA note is asked FASCIA_FLOOR (108,000, whatever K is) against
   HARD (66,333 against LIMIT here); a kept note 64,400 against HARD (22,749 against LIMIT). Snare wires' strike is 134,900 at K 1.28, the bell's 79,900, the
   vibraphone's 58,100. So a strike that starts in the window where the ask fits and the strike does not is let in
   and cut. For a kept strike the window is wide: at these figures it asks 22,749 and is let in up to 212,000,
   where a bell strike must start by 197,000 and a snare-wires strike by 142,000.
2. The cut block's cost is kept at 1.125 x what it ran (3/4 by STRIKE_EASE, then x 1.5 by WHOLE_BUMP), into WHOLE.
   WHOLE_BUMP was made for a held voice's cut try (F45: the next try about 26 blocks on). Here the voice ran 98 %
   of its strike, and 1.125 x that is 14,000 more than the strike costs.
3. Left out two blocks, the return asks WHOLE x 1.5 (RETURN_MARGIN, made so a held voice's return is one it can
   keep). The voice that returns is then a voice whose strike block was discarded: its exciter has run, its output
   was the deadline's fade from nothing.

**What comes back, and when (SAFE; one snare-wires note alone at ENTRY 120,000, where its strike cannot fit; the
clock set to K 1.0 from block 14 on, where it can; `--n 1 --entry 120000 --kdrop 14:1.0 --nb 150`).** Struck and cut
on block 2. Silent to block 136, with room for its sounding block from block 14. **On block 137, 90 ms after the
trig, the voice returns: peak 0.23 fading in, where its strike block peaks at 0.52.** A late, attack-less piece of
a note nobody is playing any more.

**How often (SAFE, K 1.28, TAIL 348,000; chords struck on one step; `r42_*`):**

| scene | ENTRY 60,000 | ENTRY 90,000 | ENTRY 120,000 |
|---|---|---|---|
| vibraphone + snare wires (2 tracks) | **snare cut on its strike block, never heard** | both whole (snare a block late) | not run |
| bell, vibraphone, snare wires (3) | **snare cut, never heard** | snare cut; heard from block 4 without its strike block | not run |
| vibraphone, snare, vibraphone, snare (4) | **both snares cut, never heard** | one snare cut, heard without its strike block; the two oldest left out | not run |
| three tubular bells (3) | all whole | **the third cut**: heard from block 4, its first block (peak 0.42 whole) gone, coming in at 0.095 | all whole, a block apart; the oldest left out |
| four vibraphones (4) | all whole | whole; the oldest left out after two blocks | whole; the oldest left out |
| three snare wires (3) | whole, a block apart; only the newest keeps sounding (one fits) | the same | **all three cut, never heard** (one strike cannot fit: v0.60's "silent, never a piece", as designed) |

So the cut has two outcomes. Where the dear cost still fits on the next block, the note plays from its second block,
faded in, without its attack (the bell: 13 dB down on its first sounding block against the whole note). Where it
does not, the note is silent. "Left out" rows (the oldest of four) are the walk's ordinary rule and not this finding.

**Also seen, not new:** on a block a strike is cut our part ends 7,000 to 13,600 cycles past HARD (288,000 to
290,700 against 277,085; the deadline is read every fourth mode and the post stage follows). P - TAIL is 318,667,
so 28,000 remain. Trial K does not move it.

**Fix: trial K, section 4.** Severity: sound. The runner scene that would hold it: section 5.

## 3. F93 on the other settings, on the newest commit, and how wide the ENTRY band is

One scene (vibraphone + snare wires on one step, K 1.28, TAIL 348,000), every row from `r42*_vs2_*`:

| GUARD | tree | ENTRY | the snare |
|---|---|---|---|
| SAFE | `a488c52a` | 40,000, 50,000 | whole, on the strike block (it ends before HARD) |
| SAFE | `a488c52a` | **60,000, 70,000** | **cut on its strike block, never heard (24 and 12 blocks)** |
| SAFE | `a488c52a` | 80,000, 90,000 | refused on the strike block, kept, whole on the next |
| SAFE | `0ef72815` (the newest `wip/f3` when measured) | 60,000 | cut, never heard: the same |
| LOOSE | `a488c52a` | 60,000 | cut, never heard: the same |
| OFF | `a488c52a` | 60,000 | cut on its strike block; **heard from the next block without its strike block** (first block 0.281 against the whole strike's 0.521; OFF asks a sounding voice nothing, so it is back at once) |
| SAFE | trial K | 60,000, 70,000 | struck again whole on the next block (0.52119) |
| SAFE | trial K | 80,000 | as the tip (no cut to begin with) |
| OFF | trial K | 60,000 | struck again whole on the next block (0.52119) |

The band on SAFE is where the first note's ask fits and its strike does not: the snare starts at ENTRY + 94,250
behind the vibraphone's strike; let in while that + 66,333 is under LIMIT (ENTRY up to about 75,000), cut while
that + 134,900 is over HARD (ENTRY over about 48,000). A lighter first voice or a heavier second one moves it; the
third bell's band behind two bells' strikes sits at ENTRY 90,000 (section 2.2's table). So the testers' workaround,
OFF, does not give the whole note either; it gives the note without its attack.

## 4. Trial K: the cut strike is struck again, whole, on the next block it fits (scratch tree at `a488c52a`; `docs/audit/data/report42_trial_k.diff`; nothing committed but the diff)

Three small parts, each behind its own switch in the diff:

| part | where | what | `fascia.asm` |
|---|---|---|---|
| `fascia.program.STRIKE_AGAIN` | `died()` | met by the deadline with `blocks` 0 (its strike block): `pending` = 1. The voice's next block runs `strike()` again from the note and velocity it kept. `strike()` sets FSTRUCKW as ever, so gafters records and eases that block as a strike (F79's path) | with the next: +60 (160,940) |
| `guard.CUT_STRIKE_NEAR` | gafters' `ease()` | a FASCIA strike block the deadline met keeps 11/16 of what it ran, not 3/4: after `killed()`'s x 1.5 the slot's cost and WHOLE are 1.03 x what it ran, not 1.125 x. So the walk lets the voice back where what it ran, and 3 % more, fits before HARD | |
| `fascia.program.STRIKE_LATE` (4) | `normal()` | a strike due with no trigger this block, in a slot the walk has left out more than 4 blocks in a row (the walk's `strikes` word, still set when the voice runs): `pending` and `on` cleared, DROPS + 1. No late strike, no ghost | +94 (161,034) |

All three: **+154 bytes** (`fascia.asm` 161,034; the image 1,046,212 of 1,048,575, 2,363 free; under 0.62-t2's
162,554). No new word: the slot's `strikes`, FASCIA's `pending` and `blocks`, DROPS.

**The same scenes on K (SAFE, K 1.28, TAIL 348,000):**

| scene | tip `a488c52a` | trial K |
|---|---|---|
| vibraphone + snare, ENTRY 60,000 | snare never heard | **snare struck again on block 3: 134,240 to 269,162 (134,922), peak 0.52119 as its whole strike; plays on.** Its record is kept (STRIKE 134,922); our part ends at 271,304 that block, 229,500 after |
| three bells, ENTRY 90,000 | the third without its first block (0.095) | **the third struck again on block 4: its eight first blocks to the figure those of the same note uncut at ENTRY 60,000 (0.42192, 0.11031, 0.17802 ...)** |
| bell, vibraphone, snare, ENTRY 60,000 | snare never heard; bell and vibraphone sound | snare whole on block 4; vibraphone sounds; **the bell (the oldest) is left out from block 4** |
| vibraphone, snare, vibraphone, snare, ENTRY 60,000 | two vibraphones | the second vibraphone and one snare; the first vibraphone (the oldest) left out; the other snare silent |
| three snare wires, ENTRY 120,000 (cannot fit) | silent, KILLS 3 | **the same rows (ends within 20 cycles): no second cut, KILLS 3** (1.03 x what it ran does not fit, so it is not let in to try) |
| guardmark's scene, K 3 | section 2.1 | the same slots heard and never heard, KILLS 7, DROPS 3 |
| one snare, ENTRY 120,000, the load gone at block 14 | the ghost at block 137 (0.23, fading in) | **no ghost**: let in on block 115, 113 blocks after its cut: dropped, DROPS 1, the slot idle, silent to block 149 |

**What K costs in sound.** Two rows change who plays: with the snare whole, the oldest voice is the one left out
(the bell; the first vibraphone). That is the owner's rule of 12-11 (the new note takes the room), and it is D1's
open half when the oldest is held: K makes the new note win in these two scenes where today it loses silently.
A cut-and-again strike is one block (0.67 ms) late.

**What K does not do.** It does not stop the first cut: the strike block is still spent to the deadline (our part
to 288,000 on that block, as today). A slot whose patch strikes over its ask is cut and struck again on every
such note. Stopping the first cut means asking a strike what it costs, which is the lock-out FKEPT_HALF and
FSTRIKE_CAP were made against; K makes the cut cheap (a block late) so the ask can stay generous.

**The peak word (direction 2).** After a cut strike WHOLE is 1.03 x what it ran and falls 1/256 a tested block as
before. After a STRIKE_LATE drop the slot is idle and WHOLE stays; the same patch's next note is asked at least
that WHOLE (FSTRIKE_SAME_WHOLE), which is now within 3 % of what its strike ran, where today it is 12.5 % over.
The band in which a same-patch note is refused though it fits narrows from 12.5 % of the strike to 3 %; it does
not close (F74's residue; FSTRIKE_SAME_FALL is off).

**Regression on K (the runner's own steps, SAFE as each scene sets it):**

| step (on K, all three parts on) | result |
|---|---|
| `guardmark` (the gate's own, 3 blocks a case) | PASS, every check (MARK 65534 and its control, STEAL, KEPT, KEEP_MAX, DROPS, SMEAR KEPT); 367 s |
| `fstress` | PASS: A 0.517, B 0.795, the tip's figures as `TAKEN-stability.md` gives them |
| `fretrig` | PASS (SAFE and OFF at ENTRY 166,000: every note starts, 5 of 5; worst end 276,217) |
| `fsingle`'s "every" row alone (`FS_HEAVY=118700 FS_KIND=every`: snare wires on every strike where it cannot fit) | PASS: no note is a cut piece (0 of 7); worst end 294,402 (the tip's figure for this row not run here) |
| the three switches off | every object as the tip's, to the byte |

**Not run on K:** the whole of `fsingle` (15 minutes), `grest`, `qr12`, `jorgan`, `gchord`, `fkeep`, `soak`, `lsoak`,
`memmap` (K writes no new word; the voice now reads the walk's `strikes` word of its own slot), the unit tests,
LOOSE. Not tried: a note-off that arrives between the cut and the second strike; VOICES above 1 on the track; a
VOICES-1 retrigger whose strike is the one cut (its `blocks` is 0 the same way, so it should be struck again too:
not measured). The model never cuts, so a struck-again note runs one block behind the model's, as any cut block
already differs from it today.

## 5. The scene that would hold it, and guardmark's MARK check

- **A runner scene `fcut`** (or two rows in `fsingle`): vibraphone on track 0 and snare wires on track 1, struck on
  one block, K 1.28, TAIL 348,000, ENTRY 60,000, SAFE: every struck slot is heard by the strike block + 2 with its
  whole strike's peak, or is counted in DROPS; and one snare-wires note at ENTRY 120,000 with the clock at K 1.0
  from block 14: no slot's first heard block is more than 6 blocks after its trig. On the tip the first check fails
  (never heard) and the second fails (block 137). `scripts/audit_strikecut.py` prints both.
- **guardmark's MARK check and TWIN_FAST.** The check ("SKIPMASK is exactly the slots silent on the strike block")
  fails with any cheaper strike because a slot cut on its strike block is silent and not marked. With K that slot's
  note is a block late, as a kept note's is, and a kept note is marked. Two ways, yours: mark it (in `killed()`,
  on a FASCIA strike block: SKIPMASK |= the slot's bit; about 5 instructions, not built), or let the check accept a
  slot whose strike ran and was cut (KILLS moved). I would mark it: the page's CPU flag then shows the late note.

## 6. Standing asks, limits, next

- **Standing ask 1** (carry proven fixes across): nothing here has held on a unit. DN2 mk2's FASCIA guard has
  the same ancestors (a floor under the heaviest strikes, a cut block kept dear); whether it has F93 I did not
  check. If K is taken and holds, it is a candidate for the crossing.
- **Standing ask 2** (the ledger): not re-read this pass; the time went to the question. Report 41's Q2 (the "L2
  tables" row) still wants one line.
- **Standing ask 3:** `lsoak` unchanged; F90 undecided.
- **Harness limits, said plainly.** ENTRY is constant in each run and the stock's part is a number, not stock code;
  the clock is K x instructions; all tracks are struck on one block from silence, each slot's first note (no
  STRIKE record), so the first-note floor speaks in every row: a slot that has struck this patch before is asked its
  record (at most the floor) and the band moves. One note and one velocity a patch. "Heard" is a peak over 1e-6 in
  the slot's buffer. F93's releases are named from the source (WHOLE_BUMP, RETURN_MARGIN and FKEPT_HALF are
  v0.59's); no released tree was run.
- **The bench** was rebuilt (the container was fresh): the bench's bundles, selache by cargo, PyPy 3.11.15, the
  project's five stock files against the manifest. Scratch worktrees `rift` (`a488c52a`, my tool only), `rift2`
  (`a488c52a` + trial K; left with the three switches off, the tip's objects to the byte), `rift3` (`0ef72815`,
  my tool only). Nothing built, nothing committed from them but the diff; one runner at a time; no helper agents.
- **Not done:** `6d7366b6` (STRATA TICK_L1 on; landed at 07:44 ET, during the write-up: not read); `0ef72815`'s
  engine code beyond regenerating it and one scene; the tip's unit tests; trial I as DSP code and the FASCIA strike
  in front of a held chord (report 40's list); F11's click.
- Findings F1 to F93. Undecided: F90, F91, F92, F93, and report 40's trial I.
- **Next pass:** whatever answers this; if K is taken, its port checked with the scenes above plus a note-off
  between the cut and the second strike, and VOICES 2; `6d7366b6` and the fresh-eyes switches as they are turned on
  (each cheaper strike moves F93's band, so `audit_strikecut.py` on each); then report 40's list.

# Forty-third report, 2026-12-19 afternoon (the scheduled 13:47 ET firing, no message): `a2a33754` checked (the ports of F91, F92, F93); the build session's question on lsoak's open CONTOUR case answered (it is a stolen voice waiting for room to take its rest, not the quiet count); F94 (a note-off between a cut strike and its second strike is lost); F95 (a retrigger's cut strike block steps to the old note's level: a click); F96 (STRATA and CONTOUR cut a sounding note dead on a retrigger: a step six times the note's own slew, by the model itself); F97 (a stolen slot is asked and refused every block); trial L (+10 bytes)

**GUARD: SAFE on every table unless its row says otherwise** (`audit_strikecut.py --gmode 0`; OFF is `--gmode 2`).
Tree: `wip/f3` at **`a2a33754`** (the newest commit of the working line; `perf/engines` is at `731a9dd5`, 0.62-t3's
source, and `wip/f3` is built on it). Unit figures K 1.28, TAIL 348,000 (LIMIT 235,418, HARD 277,085) unless a row
says otherwise. Runs: `docs/audit/data/r43_*`. Tools: `scripts/audit_strikecut.py` (new `--retrig`, `--kind`, the
voice's `off` and `sat` words printed), new `scripts/audit_lsoak_rest.py`, new `scripts/audit_retrig_step.py`.
**No unit risk in anything below.**

No correction to an earlier report this pass.

## 0. In short

1. **`a2a33754` is trial K as I gave it, to the line, and behaves as the trial did** (section 1). The pair scene:
   the snare is struck again on block 3 with its whole strike's peak (0.52119); three bells: the third's blocks to
   the figure; guardmark's scene at K 3: the same slots. The runner's `fcut` and `l2unready` pass here (243 s). Two
   things the trial had not been run for, run now: **GUARD OFF** also strikes the cut snare again whole (before: it
   played without its strike block), and **a VOICES-1 retrigger whose strike is cut** is struck again whole on the
   next block.
2. **F91's port reads right** (section 2): the magic can only follow the tables; a load restarted in the middle
   sends the zeros again. `READY_CLEARS` costs 5 cycles a block at K 1.28. Nothing found against it.
3. **Your question, "should a left-out block count as quiet?": the quiet count is not what made that case**
   (section 3). Read block by block with the same seed: the CONTOUR voice on track 3 was **stolen**
   (`STEAL_RELEASED`: released, left out on blocks 568 and 569 while notes were struck). A stolen voice takes its
   rest (`on` = 0) only on a block the walk runs it, and the walk went on asking its last cost (7,389) and
   refusing it for 31 more blocks; on block 601 it fitted, ran and rested. The model runs it at once, so `on`
   differs on exactly those blocks. Output is 0 on both, a new note is not delayed (`stolen_check` runs before the
   trig). **No change to the quiet rule is needed.** For lsoak: excuse a track-block whose `stolen` word is set
   as the block begins (state only, output 0 on both). F97 is the small real thing in it.
4. **F94 (function, narrow): with `STRIKE_AGAIN` a note-off that lands between the cut and the second strike is
   lost.** `strike()` clears the voice's released word. Measured: note-off on block 3, the uncut vibraphone has
   `off` 1, the snare struck again has `off` 0. It only matters to a bounded voice (`sat`), which is the one a
   note-off exists for in FASCIA: it would ring on after the key is up. Trial L fixes it.
5. **F95 (sound, a click; in every release since v0.50, not new with K): a retriggered FASCIA note whose strike
   block is cut plays a second fade from the old note's last unfaded sample.** The fade block ends at 0.0, the cut
   strike block starts at +0.0999 and ramps down: a step of 0.10 on a note that was at 0.15. Trial L: the strike
   clears that word, the cut block is silence.
6. **F96 (sound, a click; by the models, so in every release that has the machines): STRATA and CONTOUR cut a
   sounding note dead when it is struck again.** In a free frame, no guard involved, model and DSP equal: STRATA
   goes from +0.17868 to exactly 0 across the block boundary and its trig block is all zeros (the note also starts
   a block late); CONTOUR from -0.11236 to -0.01463. Those steps are 6.6 and 5.4 times the largest step the note
   makes by itself. ORGAN, SPALL, LIGATURE and FASCIA cross smoothly (0.2, 0.6, 0.0, 0.7). The step can be as
   large as the note's level at that sample (peaks 0.67 and 0.49 here). Fix: one faded block of the old sound, as
   ORGAN and FASCIA do; a model change, so yours and the owner's ears (his to-do, item 24).
7. **Trial L** (section 7; scratch tree at `a2a33754`, `docs/audit/data/report43_trial_l.diff`): F94 and F95,
   two switches, **+10 bytes** (`fascia.asm` 161,428 of 162,560). On it the
   struck-again snare keeps its note-off, the cut retrigger block is silence, and the runner's `fascia` (bit-exact
   to live.py, its bounded-and-released patch too), `fkeep`, `fcut` and `fretrig` pass.
8. **A note, not a finding: STRATA's new floor** (section 8). At these figures the default patch's strike runs
   26,150 and its steady block 23,113; the floor asks 61,000. The first note is refused from ENTRY about 160,500;
   by the walk's own tests at the patch's true cost it would start and play on until about 195,000. It is report
   32's FASCIA first-note figure again, with STRATA's numbers. The heaviest panel I could set (nine controls at
   127) strikes at 56,627, under the floor. One question on the floor's units (Q2).

## 1. `a2a33754`, F93's port (`STRIKE_AGAIN`, `STRIKE_LATE` 4, `CUT_STRIKE_NEAR`)

The three hunks are `report42_trial_k.diff`'s, unchanged. The same scenes, **SAFE, K 1.28, TAIL 348,000, `a2a33754`**:

| scene | trial K (`a488c52a` + the diff, report 42) | the port `a2a33754` |
|---|---|---|
| vibraphone + snare, ENTRY 60,000 | snare struck again on block 3: 134,240 to 269,162, peak 0.52119 | **the same: 134,254 to 269,196 (134,942), peak 0.52119, then 0.28142, 0.16526**; ends 288,858 on the cut block, 271,339, then 229,5xx |
| three bells, ENTRY 90,000 | the third struck again on block 4 (0.42192, 0.11031, 0.17802 ...) | **the same eight peaks**; the oldest bell left out from block 3, as on the tip before K and on the trial (the three do not fit: 229,194 with two) |
| guardmark's scene (16 snares, K 3, no TAIL, ENTRY 0) | heard 0, 1, 3, 5, 7, 9, 11; KILLS 7, DROPS 3 | **the same slots, KILLS 7, DROPS 3** |
| runner `fcut` | - | **PASS**, all four checks (pair: first heard 2 and 3, the snare's first block 0.52119 against its solo 0.52119; ghost: nothing heard, DROPS 1, 150 blocks) |
| **GUARD OFF**, vibraphone + snare, ENTRY 60,000 (not run on the trial) | - | **the snare is struck again on block 3, whole (0.52119)**; report 42 section 3 had OFF playing it without its strike block. KILLS 1 |
| **a retrigger whose strike is cut** (not run on the trial): both struck at block 2 at K 0.8 (they fit), the clock at K 1.28 from block 14, both struck again at block 15 | - | block 15 the old snare's fade (0.14945), block 16 its strike cut (`pend` 1, `dead` 1), **block 17 struck again whole: 0.52119, 0.28142, 0.16526**. KILLS 1, DROPS 0. F95 is what block 16 sounds like |
| **a note-off on block 3**, vibraphone + snare, ENTRY 60,000 | - | sound as the first row; **the snare's `off` is 0 after it, the vibraphone's 1: F94** |

**What `STRIKE_LATE` now reaches (said so it is not a surprise).** The drop is for any strike due on a block with
no trig in a slot the walk has left out more than 4 blocks in a row. That is the cut strike struck again, and it is
also a VOICES-1 retrigger whose strike block (the block after its fade) the walk keeps out for more than 2.7 ms:
before K that note was struck whenever the slot was let in, however late; now it is dropped and counted in DROPS.
KEEP_MAX (6 blocks) already does the same to a kept trig, so the two are of a kind. Not measured: I had no scene
that leaves a retriggered slot out five blocks.

**Not run on the port:** VOICES above 1 on the track (my tool has one voice a track); LOOSE; the whole of
`fsingle`; `lsoak` with FASCIA cut (K 1 cuts nothing).

## 2. `a2a33754`, F91's and F92's ports (`LINK_UNREADY`, `READY_CLEARS`, `L2_KW_CLAMP`)

Read, and the runner's `l2unready` run here: PASS (both kicks the control's, 0 of 1,541 L2 words wrong at the end).

- **The magic can only follow the tables.** `next_range()`: the zeros are sent whenever the tables are due and the
  range in hand is neither the tables nor READY (`l_unready` = 1); the tables only from the zeros' range; the
  magic only from the tables' range, and `l_unready` was cleared on the way into the tables. Every place that
  resets `l_kind` while `smp_tables` is 1 (`smp_load()` again, the retry) lands on the first test and sends the
  zeros again. I found no path that reaches READY's range with `l_unready` still 1 after the tables.
- **Once a session.** `smp_tables` goes 0, 1, 2 and never back, so READY is unready only at power-on. A sample
  load in the middle of a session does not zero it. (A build with no tables at all, `tbl_bytes()` 0, never sends
  the zeros or the magic: a stale magic would then stand for the session. No real build has that.)
- **The window that is left** is the one before the zeros arrive (the link starts once the +Drive is up): a
  sample voice played in it reads the stale copy, and the copy is thrown away when the zeros land. That is
  inherent and short; it is said so the unit check (the owner's item 22) is read with it in mind.
- **Cost:** our part of an idle block is 5 cycles longer at K 1.28 (99,420 against 99,415 on the trial tree).
- **F92's clamp** is only emitted with `L2_TABLES`, off in this tree: read, not run.

## 3. The question: lsoak at K 1, seed 1, CONTOUR on track 3, blocks 569 to 599 ("should a left-out block count as quiet?")

`scripts/audit_lsoak_rest.py` runs the runner's own `lsoak` (nothing changed) and reads track 3's words as the walk
begins and ends on each block. **SAFE (the step sets it), K 1.0, seed 1, 620 blocks, `a2a33754`.** My block
numbers count from 0; yours seem to be one lower for the same blocks.

| block | what the words show |
|---|---|
| 542 | the note-off: RELEASED 1. The voice plays on (its own buffer peaks 0.25 to 0.50 a block) |
| 540 to 567 | the slot's quiet count rises by one a block (7 to 34) while its own buffer is loud: the count listens after the track's AMP, and in this harness that is silent (a harness matter, section 9). QUIET_N is 64 on every one of these blocks, not 1,500: SKIPS moves on every block from about block 500 (track 9 is left out on each), which is F21's rule |
| 568 | the walk leaves the voice out (its `strikes` word 1; cost eased 13,135 to 9,852); CLICKLESS's fade, peak 0.082 |
| 569 | left out again (2): **`stolen` set** (`STEAL_RELEASED` 2, notes struck within `STRIKE_QUIET`). Cost 7,389. Silent |
| 570 to 600 | **`stolen` 1, `on` 1, the slot left out on every block** (`strikes` 3 to 33, SKIPS + 1 a block for it, its cost 7,389 unchanged, its bit not in SKIPMASK). The model, run on the DSP's memory, sees `stolen` and sets `on` 0: your "model 0, DSP 1" |
| 601 | the walk lets it in: it runs, **rests (`on` 0, `stolen` 0, cost 392)** |
| 603 to 605 | SKIPS stops moving (603); QUIET_N reads 1,500 again (605) |

So: the quiet count was 36 when the voice was stolen and played no part (it reached 64 on block 597, while the
voice was still waiting; had the voice run then, the quiet rule would have rested it too, which is right for a
released voice silent after its AMP for 43 ms on a full frame).

**The answers.**

- *Should a left-out block count as quiet?* It makes no difference to this case, and I would leave it. A left-out
  block is silent after the AMP, the count is of silence after the AMP, and the count only matters to a released
  voice. Not counting it would keep a released, silent voice costing on the frames that have least room.
- *For lsoak's check:* excuse a track-block when the slot's `stolen` word (`FSC_L.stolen + 4 t`) is nonzero as the
  walk begins and the outputs agree (state only). It is by construction: the guard has ended the voice and the
  voice has not yet been run to record it. Counting them is worth it ("excused: n stolen and waiting").
- *Is anything wrong on the unit?* Not for the ear: the voice is silent from the steal, and a note on that slot
  runs `stolen_check` before its trig, so it starts clean on its own block. One small thing is F97.
- One difference between machines seen while reading: ORGAN's rest clears `fading` with `on`; CONTOUR's, SPALL's and
  STRATA's clear `on` only. I found no path where `fading` is 1 at a rest for those three; said in case you know one.

## F97. A stolen slot is asked its last cost and refused on every block until the frame has room for it. Function (a counter and a threshold), no sound

- **What:** the steal sets the slot's `stolen` word; the rest itself is done by the voice on the next block it
  runs. The walk still tests the slot at its last cost grown a quarter (7,389: about 9,200), and on a frame that
  stays full refuses it block after block. Each refusal goes through `skipped()`: SKIPS + 1, the slot's `strikes`
  + 1.
- **Measured (section 3's run, SAFE, K 1.0, `a2a33754`):** 31 blocks (21 ms) between the steal and the rest; SKIPS
  rose by 31 for a slot that was already silent and would have cost 392 cycles to rest.
- **What it does:** (1) SKIPS on the FUNC line counts a resting voice as a voice being left out, one a block.
  (2) SKIPS moving holds QUIET_N at its floor (64 blocks, 43 ms) for as long as the stolen slot waits. On these
  blocks the frame was full for other reasons too (track 9), so nothing changed here; a stolen slot that is the
  only thing refused would by itself keep "the frame is dropping voices" on. (3) The time a steal frees for the
  new notes is freed at once either way (the slot is not run), so the budget is not hurt.
- **Fix, if you want the counters true (about 6 instructions, 36 bytes; not built):** in the walk's `before()`, a
  slot whose `stolen` word is set is expected at IDLE_FLOOR, not at its last cost. It then runs on the next
  block, rests for 392 cycles, and SKIPS stops. Or do the rest in `skipped()`'s steal itself for the walk's
  machines (the three life words are at the same offsets in every walk voice: `on` = 0 there), which is 3
  instructions, but the model check then needs the same.
- **The scene that would hold it:** lsoak's own check, once stolen-and-waiting blocks are counted: the count
  should be 0 or 1 a steal.
- **Direction 2 (a word that must fall):** the stolen slot's cost word does not ease while it waits (7,389 on all
  31 blocks). It cannot lock the slot: a note asks its floor, not this word, and the wait ends when the frame has
  9,200 cycles. Said because it is the shape the DN2 mk2 lesson warns of, and here it is bounded by the next note.

## F94. With `STRIKE_AGAIN`, a note-off between the cut strike and the second strike is lost. Function (a bounded FASCIA note that rings on after its key is up); new with `a2a33754`

- **Where:** `FP.strike()` ends with `off` = 0 (a new note is not released). The voice's block reads the frame's
  note-off first (`off` = 1), then strikes. For a real trig that order is the frame's (a note-off before the
  note on one block belongs to the old note). For a strike struck again there is no new note: the note-off is
  this note's, and the second strike wipes it. The same for a note-off the guard kept from a left-out block
  (KEPT_OFF) and delivers on the block the voice is let back in.
- **The smallest reproduction (SAFE, K 1.28, TAIL 348,000, `a2a33754`):**
  `audit_strikecut.py --n 2 --patches 03_vibraphone,20_snare_wires --k 1.28 --tail 348000 --entry 60000 --off 3 --detail 2-6`:
  after block 3 the vibraphone (not cut) has `off` 1; the snare (cut on block 2, struck again on block 3) has
  `off` 0, and keeps 0.
- **Who hears it:** only a voice the level guard has bounded (`sat`): FASCIA ignores a note-off otherwise. A
  bounded voice is one that would not die by itself, so the lost note-off is the one that mattered: it rings until
  the track's next note. The window is the one to five blocks (0.7 to 3.3 ms) between the trig and the second
  strike: a very short note at a fast tempo, or a kept note-off. Rare; not seen on a unit; I did not build a
  bounded patch to hear it.
- **Before K:** a cut strike was never struck again, so its note-off stayed (and released the cut piece).
- **Fix (trial L, +2 bytes):** the released word is cleared by the trig (`note_on`), not by the strike, in the
  model and the DSP alike (`live.OFF_AT_NOTE_ON`). A strike with no trig then keeps what the frame said since
  the trig. It changes one more case, and for the better: a note-off on a VOICES-1 retrigger's fade block (after
  the trig, before the strike) is lost today too, in the model as well; with L it releases the new note.
  **Measured on L:** the same scene, the snare's `off` is 1 after block 3; its sound the same (0.52119, 0.28142).
- **The scene that would hold it:** `fcut`'s pair with a note-off on block 3: the struck-again slot's `off` word
  is 1 at block 4.

## F95. A retriggered FASCIA note whose strike block is cut plays a second fade from the old note's last unfaded sample: a step. Sound (a click, under load only); since v0.50 by the source, not new with K

- **Where:** `died()` writes `zl x (1 - ramp)`; `zl` is the last sample of Z as the voice computed it
  (`run_block`'s end), before any fade. A VOICES-1 retrigger fades the old sound over one block (to 0.0) and
  leaves `zl` at the unfaded last sample. If the deadline then meets the new note on its strike block, `died()`
  starts that block at `zl`.
- **Measured (SAFE, K 1.28 from block 14, TAIL 348,000, ENTRY 60,000, `a2a33754`;
  `r43_port_vs2_retrig15_samples.json`):** the snare's fade block 15 ends ..., 0.0033, 0.0025, **0.0**; the cut
  strike block 16 begins **0.0999**, 0.0966, 0.0934 ... 0.0032, 0.0; block 17 is the second strike. The step is
  0.0999 on a note whose block peak was 0.149: the old note's level, whatever it was.
- **Without K** the same block is played the same way (the code is v0.50's); K adds the whole strike after it.
- **Fix (trial L, +8 bytes):** `strike()` clears `zl` (`ZL_AT_STRIKE`): a strike block the deadline meets fades
  from silence, which is silence. No model change (the model's strike block writes `zl` at its end as before).
  **Measured on L:** block 16 is zeros (peak 0.0), block 17 the whole strike (0.52119), as before (`r43_trialL_vs2_retrig15_samples.json`).
- **The scene that would hold it:** the retrigger row of section 1 as a third part of `fcut`: the cut strike
  block's first sample is 0.

## F96. STRATA and CONTOUR cut a sounding note dead when it is struck again (VOICES 1): a step at the block boundary. Sound (a click on every retrigger of a ringing note); the models do it, so every release with these machines

- **How found:** STRATA's `fsingle` rows (section 8) show one silent block in every eight with SKIPS 0. That
  block is the trig's.
- **Measured (`audit_retrig_step.py`; one track, the long soak's default knobs, note 48, struck at block 4 and
  again at block 28 while it sounds; a free frame, KILLS 0, SKIPS 0, model and DSP equal on every block; the
  machine's own buffer, before the track's filter and AMP; `a2a33754`):**

| machine | the note's own largest step (blocks 12 to 27) | the step into the second trig's block | times its own | the trig's block |
|---|---|---|---|---|
| **STRATA** (DETH 127) | 0.02698 | **0.17868** (+0.17868 to 0.00000) | **6.6** | **all zeros**; the new note is first heard a block later (0.0235, 0.0527 ...) |
| **CONTOUR** | 0.01798 | **0.09773** (-0.11236 to -0.01463) | **5.4** | the new note, from near zero |
| JUNCTION KICK | 0.00893 | 0.02424 | 2.7 | the new kick (its own attack is larger than this step: not a click I would chase) |
| SPALL | 0.01761 | 0.01038 | 0.6 | continuous |
| FASCIA vibraphone | 0.02839 | 0.02108 | 0.7 | the old note's fade (0.18093), the strike a block later |
| ORGAN | 0.01122 | 0.00126 | 0.2 | continuous |
| LIGATURE | 0.11348 | 0.00132 | 0.0 | continuous |
| SILT | - | - | - | the default panel had only reached 0.0008 after 24 blocks: no reading (a harness matter) |

- **What it is:** `strata.live.Voice.note_on` zeroes every partial's phase and level; the old sound stops at the
  sample before the block. The step is the old note's value at that sample: up to its level (the first note
  peaked 0.67 here; CONTOUR's 0.49). After the machine come the track's filter and AMP, which do not take a step
  out of their input.
- **Who hears it:** anyone playing a STRATA or CONTOUR line whose notes overlap their own ring, which at STRATA's
  DETH 127 (the default since v0.55) is every note after the first. It is a tick at each new note, louder when
  the old note is loud. It is not on the bug list by that name; "the click when switching" (F11) is the machine
  change, a different path. So this is a candidate cause, not a confirmed report: the owner's item 24 is two
  minutes of listening.
- **Fix (not built; a model change, so the owner's ears and your renders):** on a trig while `on`, the trig's
  block is the old sound's last sample faded to zero over the block, and the new note starts as it does today.
  STRATA's trig block is silent today, so for STRATA the fade fills a block that is otherwise empty and the new
  note is no later than now. Per machine: one word (the last sample; SPALL-style voices have room), the 32-sample
  ramp the guard's CLICKLESS already has as code (`skipped()`'s fade from LASTS: about 12 instructions as a
  routine both could call), about 70 to 90 bytes in all. `fascia.asm` has 1,142 free at `a2a33754`. A better
  STRATA fix is a crossfade (the old partials kept running one block), which costs a second render of that block.
- **The scene that would hold it:** `audit_retrig_step.py`'s row as a runner check on `strata` and `contour`:
  the step into a retrigger's block is at most twice the note's own largest step.

## 7. Trial L: the released word cleared at the trig, and the strike clears the last-sample word (scratch tree at `a2a33754`; `docs/audit/data/report43_trial_l.diff`; nothing committed but the diff)

| part | where | what | `fascia.asm` |
|---|---|---|---|
| `fascia.live.OFF_AT_NOTE_ON` (model and DSP) | `Voice.note_on` / `_strike`; `FP.voice`'s `note_on` / `FP.strike` | `off` = 0 at the trig, not at the strike (F94) | +2 (161,420) |
| `fascia.program.ZL_AT_STRIKE` (DSP; the model never cuts) | `FP.strike` | `zl` = 0 before the strike's set-up (F95) | +8 (161,428) |

| scene (SAFE, K 1.28, TAIL 348,000) | `a2a33754` | trial L |
|---|---|---|
| vibraphone + snare, ENTRY 60,000, a note-off on block 3 | the struck-again snare's `off` 0 | **`off` 1**; the sound the same (0.52119, 0.28142, 0.16526) |
| the retrigger whose strike is cut (section 1's row) | block 16 begins 0.0999 after block 15 ended at 0.0 | **block 16 all zeros**; block 17 the whole strike, 0.52119 |
| runner `fascia` (every audition patch, the runaway loop bounded then faded at its note-off, the idle rule, a steal and p-locks: bit-exact to the model and live.py) | - | **PASS**, every check |
| runner `fkeep`, `fcut`, `fretrig` (SAFE and OFF at ENTRY 166,000: 5 of 5 notes, worst end 276,224) | - | **PASS** (975 s for the four steps) |
| the two switches off | - | not regenerated this pass (the diff adds nothing outside its two `if`s) |

**Not run on L:** `fstress`, `guardmark`, `fsingle`, `soak`, the unit tests (`live.py` changes: `test/` has FASCIA
model tests I did not run), LOOSE. `fascia`'s runaway-loop scene releases its note long after the strike, so it
does not exercise the one block L changes in the model (a note-off on a VOICES-1 retrigger's fade block); that
case is argued, not measured.

## 8. A note: STRATA's floor of 61,000 (`a460c4e4`) at the unit's figures

**SAFE, K 1.28, TAIL 348,000, `a2a33754`; one STRATA track, note 48, DETH 127, the other fifteen slots idle (the
walk reaches the slot about 34,700 cycles after ENTRY).**

| row | what ran |
|---|---|
| `fsingle` `FS_MACH=STRATA`, ENTRY 140,000 and 155,000 | 5 of 5 notes start; worst end 203,109 and 218,109 (the limit 318,667) |
| the same, ENTRY 165,000, 170,000, 175,000, 180,000 | 0 of 5: never heard, kept and dropped. Worst end 204,061 to 219,061 |
| the default patch, ENTRY 155,000 (`--kind strata`) | the strike block **26,150**, the blocks after **23,113** |
| nine controls at 127 (COHE, RING, BED, DENS, TURB, EROD, BLUR, DRV, FLOW), ENTRY 100,000 | the strike block **56,627**, the blocks after 52,090 |
| the default patch, ENTRY 165,000 and 222,000 | refused on the trig's block and every block after (the walk's test adds 40,166, which is the floor less half of HARD - LIMIT) |

- The asks the walk adds, read at its test: on the trig's block 40,166 (the floor less 20,834, half of HARD - LIMIT:
  the floor against the line halfway between them, 256,252); on a sounding block the last cost grown a quarter
  less 41,667 (HARD - LIMIT: the cost against HARD). I read the two bounds from those constants and from where
  the rows turn (155,000 starts, 165,000 does not); I did not trace the compare itself.
- So the first note is refused from a clock of 195,252, ENTRY about 160,500. At its true cost (26,150) the same
  test would pass until ENTRY about 195,400, and the sounding voice (28,900 asked) would hold until ENTRY about
  213,000. **The floor keeps the default patch silent from ENTRY 160,500 to about 195,400 where it would start and
  play on.** That is arithmetic from the measured costs, not a run with a lower floor.
- This is the shape report 32 gave for FASCIA (a first note is let in on a fixed number, not on what it costs),
  so I do not number it again. A STRATA strike record (as FASCIA's STRIKE[t]) would not help: it is the slot's
  first note that is refused. What would is direction 1's admission on a measured figure a patch, or a second,
  lower floor for a panel with COHE, RING and BED at 0 (the walk would have to read three knobs: not costed).
- The heaviest panel I set strikes 7 % under the floor at K 1.28. Yours ("every mechanism on", 51,807) is heavier
  than mine if rprof's figure is at K 1: 51,807 x 1.28 = 66,313, which is 8.7 % over 61,000 (**Q2**). STRATA has
  no deadline of its own, so a strike over its floor runs on: by at most 5,300 cycles here, inside HARD's 41,600 of
  margin to P - TAIL. No risk; the question is only which unit the x 1.15 rule is in.
- GUARD OFF at ENTRY 222,000: not run (my command line was wrong; the row printed nothing).

## 9. Standing asks, limits, next

- **Standing ask 1** (carry proven fixes across): K has passed no gate and no unit yet. F96 is a model property of
  two RIFT machines DN2 mk2 does not have. Nothing to draft.
- **Standing ask 2** (the ledger, read this pass: the bench's `feedback/CROSSING-LEDGER.md`): two RIFT rows still
  say "no answer found". "L2 tables" (2026-12-05): report 41's Q2, one line from you. And the row for DN2 mk2's
  `audit_reserve.py --poke` ("RIFT has no such test on record"): RIFT has it, the runner's `fwhole` (v0.59, F45:
  WHOLE forced to 250,000, the voice back within 560 blocks) and reports 17 and 21's poke tables; the row can be
  closed by QA with that pointer.
- **Standing ask 3** (S1): `lsoak` ran here for 620 blocks at K 1 (1.9 s a block under PyPy). What it caught is
  section 3: one by-construction difference, and that at K 1 with ENTRY 0 and no TAIL the guard is leaving a
  voice out on every block from about block 500 (worst end 472,688): the K 1 run is already a full-frame run
  (F90, taken for the next run).
- **Harness limits, said plainly.** ENTRY is a constant and the stock's part a number, not stock code. The clock
  is K x instructions. Section 3's quiet count is of the track after its AMP, and in lsoak's frames that is silent
  while the machine's own buffer is loud: whether the AMP there is closed by the frame's sound or by the note's
  age I did not trace, and it does not bear on the answer. F96 is measured on the machine's own buffer, before
  the track's filter and AMP: what reaches the outputs on a unit depends on the AMP's attack and the filter. One
  note, one velocity, the default knobs for each machine; SILT gave no reading.
- **The bench** was rebuilt (the container was fresh): the bench's bundles, selache by cargo, PyPy 3.11.15, the
  project's five stock files against the manifest. Scratch worktrees `rift` (`a2a33754`, my tools only) and
  `rift2` (`a2a33754` + trial L). Nothing built for a unit, nothing committed from them but the diff; one runner
  at a time; no helper agents.
- **Not done:** the fresh-eyes engine commits (`6d7366b6`, `7753428a`, `d17fd606`) beyond running on top of them;
  VOICES above 1 with K; LOOSE; trial I as DSP code; F11's click; the coupled alternate-pick scene (direction 4).
- Findings F1 to F97. Undecided: F94, F95, F96, F97; report 40's trial I (deferred by you on D1).
- **Next pass:** whatever answers this; F96's fade as a model trial with renders if you want it tried; the
  fresh-eyes switches on `wip/f3` with `audit_strikecut.py --kind`; then direction 4.

# Forty-fourth report, 2026-12-19 evening (a firing at about 18:20 ET, ten minutes after `306447c6`; no message reached the session): your F90 question answered (the over-line strike blocks are the soak's own clock, not the guard: neither lead); lsoak at the unit's figures with the period held, SAFE and OFF; F98 (SILT's new release rests a short note before it is heard); trials M and N

Measured on **`306447c6`** (`perf/engines` and `wip/f3`, the same commit). **GUARD is named on every table; SAFE
first.** K 1.28, TAIL 348,000 (poked), ENTRY as `LSOAK_UNIT` draws it. Nothing built for a unit; nothing of the
scratch trees committed but two diffs.

## 0. In short

- **Your question (TAKEN-stability, 17:55): neither lead.** Blocks 20, 27 and 68 are each the block after a
  "busy" block. The soak models ENTRY by moving MARK0 back from the block's base, so when ENTRY changes between
  two blocks the guard reads a different frame length: **PERIOD 731,667 on blocks 20, 27 and 68** (and 601,667 on
  the busy block before each). LIMIT and HARD follow the period: **HARD 338,022 on those blocks, where the unit's
  is 277,085.** Every one of the three ends at or under that HARD (325,191; 339,926 = HARD + 1,904; 338,883). The
  guard held the line it was given; the line was 60,937 too high. A harness limit, and partly mine: F90's fix 1
  said "ENTRY drawn per chunk with a busy block now and then" and did not say how MARK0 should move.
- **With the period held at P whatever ENTRY is** (`report44_lsoak_fixed_period.diff`, 12 lines of
  `step_lsoak`): seed 1, **SAFE, 1,000 blocks: 0 blocks past P - TAIL, worst end 295,278, all five checks pass**
  (the coda included). **OFF, 250 blocks: 0 past the line, worst 300,351**, KILLS 97 (SAFE: 10 in the same 250).
- **Which line: both, for different jobs.** HARD (P - TAIL - P/16) is where the guard and the deadlines act;
  P - TAIL is what the soak should assert. The P/16 between them (41,667) is the room for what runs after a cut.
  Measured use of it at K 1.28: SAFE 18,193 (44%), OFF 23,266 (56%). The 0.75 P is only HARD's fallback when no
  TAIL was ever read; with TAIL poked it is never the line.
- **Your lead 2 is real as a number, and inside the margin:** a FASCIA strike's longest stretch with no clock
  read is **51,564 cycles at K 1.28** (its first: the strike's setup), more than TRIG_ROOM (40,000) and more than
  P/16. With TRIG_ROOM it can pass HARD by 11,564 before its first check; the worst FASCIA end seen is HARD +
  11,807 (SAFE) and + 18,086 (OFF). It holds at K 1.28; by proportion the margin is used up near K 2.3 (OFF). Section 3's table.
- **F98 (sound; new with `306447c6`; the model, so every setting).** SILT's new rest test reads only the output's
  follower. A note released before its output has passed -80 dBFS rests on the note-off's block and is never
  heard: on the SILT material a BOW, TREMO or GLISS note up to **32 ms**, STACC and SPICC 21 ms, SCRAPE and QUAKE
  11 ms; SKIN and FLUID 2 to 3 ms; FIBER 1 ms on six gestures. Before `306447c6` each of these rang for 0.48 s.
  **Trial M (model only): the follower seeded with 1.0 at the note** makes every one of them sound (SILT BOW,
  0.7 ms note: peak 0 -> 0.011; 32 ms: 0.0001 -> 0.041), and changes nothing where the note was already heard.
  One constant and one store in `note()`; about 12 bytes of fascia.asm's 958 free. Not built as DSP code here.
- **Trial N (optional; 0 bytes; a question more than a finding).** The original soak was by accident a poke test
  of F64's band: a period read 9.75% long (731,667, inside 600,000..733,000) is taken, and the block ends 21,259
  past the true line. With `PERIOD_MAX` 670,000 the original moving-period soak passes its frame check on the
  same 100 blocks (worst 294,184). Whether a unit ever reads a period 0.5% to 10% long is the open question.
- No unit risk. No message to the owner.

## 1. Checked (a)

| commit | what | how checked, `306447c6` | result |
|---|---|---|---|
| `e9866b7d` | lsoak: F90's unit flavour (`LSOAK_UNIT`, `LSOAK_GMODE`, the coda) | read; run 100 and 1,000 blocks | as F90 asked, but for the period (section 2). The coda does what fix 2 said: 64 calm blocks, every RIFT track struck 4 blocks apart, heard within 3. It passed on every run here, SAFE and OFF, after histories with most slots stolen and left out 40 to 200 blocks in a row |
| `d38ed9e5`, `a4cab894` | lsoak names each block past the line | read; its lines reproduced (blocks 20, 27, 68, the same ends as your table but block 20: 325,191 here on `306447c6`, 325,153 on `e9866b7d`) | right |
| `b8fc2d93` | TAKEN: the two leads, a question to me | section 2 | answered |
| `306447c6` | SILT: LONG_TAIL, TUNE_MOD, GLISS_CENTRE | the model read and run (CPython); the DSP side read only | **F98** (section 5). TUNE and GLISS: nothing against them by reading (the clamp is 4..124 semitones before the offset, the word read each block; at 0x4000 it adds +0.0) |
| `fad7dd88`, `c28cddac` | `rstrtplay` (Q-R-29), 0.62-t4's VERSION | not checked: ColdFire steps, no ColdFire bench built this pass | |

## 2. The question (b): which lead, and which line

**What the soak does** (`step_lsoak`, `at_perc`): `MARK0 = base - ENTRY`, `base = (b + 1) x P`. ENTRY is one of
120,000 / 150,000 / 170,000 / 185,000 for a chunk, and 215,000 on 2% of blocks. `guard.entry` takes the frame's
length as MARK0 less the last MARK0. So going into a busy block the length reads P - 65,000 (from 150,000), and
coming out of it P + 65,000. Both are inside `PERIOD_BAND` (600,000..733,000), so both are taken, and `tail_limit`
builds LIMIT and HARD on them.

Read as the walk begins, original soak, **GUARD SAFE**, `306447c6`, seed 1
(`scripts/audit_lsoak_over.py`; `data/r44_lsoak_unit_306447c6_safe_seed1_blocks20_26_27_68_trace.log`):

| block | ENTRY | PERIOD read | LIMIT | HARD | our part ends | against that HARD | against P - TAIL (318,667) |
|---|---|---|---|---|---|---|---|
| 26 (busy) | 215,000 | **601,667** | 178,543 | 216,147 | 262,164 (walk began at 255,693: everything left out) | | inside |
| 20 | 150,000 | **731,667** | 292,293 | **338,022** | 325,191 | -12,831 | **+6,524** |
| 27 | 150,000 | **731,667** | 292,293 | **338,022** | 339,926 | +1,904 | **+21,259** |
| 68 | 150,000 | **731,667** | 292,293 | **338,022** | 338,883 | +861 | **+20,216** |
| a unit's, P 666,667 | | 666,667 | 235,418 | 277,085 | | | |

Block 27, clock read by clock read: the FASCIA strike on track 11 (a kept strike: left out five blocks, the
slot's first FASCIA strike, STRIKE record 0) begins at 192,522; its first deadline read is at 228,986, **36,464
cycles in**; about 60 reads follow, 1,000 to 3,700 apart, the last at 293,464, none past HARD 338,022, so it is not
cut; it ends at 297,776. Then ORGAN, SPALL, SPALL are entered (each fits under 338,022) and the rest left out;
the part ends at 339,926.

- **Lead 1 (FKEPT_HALF): no.** The strike was asked against a HARD 60,937 above the unit's and fitted under it.
  On the same block with the period right (below) the same kept strike is **left out again** (kept; the block
  ends at 274,483): half its floor did not let it in.
- **Lead 2 (the setup before the first read): no for these blocks**, the strike's reads never came near its HARD.
  But the stretch is real: section 3.

**The fix is in the runner** (0 DSP bytes; `data/report44_lsoak_fixed_period.diff`, tried in a scratch tree):
keep MARK0 one period apart and move our entry instead: `base = (b + 1) x P + ENTRY` in both hooks, `MARK0 =
base - ENTRY`, PREV on block 0 one P before that. `OURS_END - MARK0` is ENTRY + K x instructions as before. The
diff keeps the old behaviour under `LSOAK_FIXED_PERIOD=0`.

**Which line.** As the guard is written (`tail_limit`): LIMIT = P - TAIL - P/8 is where expectations are
tested, HARD = P - TAIL - P/16 is where strikes are tested and voices cut, and the stock's tail, held at its
peak, still fits if our part ends by P - TAIL. So:

- the soak's assertion stays **P - TAIL** (a block past it is a frame at risk; a block past HARD is not);
- the soak should also **report the worst end past HARD** as a share of P/16: that is the number that says how
  much of the margin a cut uses, and it scales with K (the table script prints it);
- 0.75 P (HARD with no TAIL read) is not the line when TAIL is poked. If you want the no-TAIL case soaked too,
  that is a third flavour (TAIL 0, the check against P less the tail you believe a unit has), not this one.

## 3. lsoak at the unit's figures with the period held: SAFE, then OFF

`306447c6` + the runner diff only; seed 1; K 1.28; TAIL 348,000; every block's PERIOD read 666,667, LIMIT
235,418, HARD 277,085 (`data/r44_fixp_*_summary.txt`; `scripts/audit_lsoak_over_table.py` makes the tables from
the trace).

| | **GUARD SAFE**, 1,000 blocks | **GUARD OFF**, 250 blocks |
|---|---|---|
| all blocks return / finite / BLOWN 0 | pass | pass |
| blocks past P - TAIL (318,667) | **0** | **0** |
| worst end of our part | 295,278 (block 773) | 300,351 (block 85) |
| blocks ending past HARD | 205 | 102 |
| worst end past HARD, share of P/16 | +18,193, 44% | +23,266, 56% |
| KILLS / SKIPS | 26 / 9,563 | 97 / 2,797 |
| the coda (every RIFT track heard within 3 blocks) | pass (13 tracks) | pass (15 tracks) |

OFF was run 250 blocks, not 1,000 (time); SAFE's first 250 for comparison: worst 294,285, KILLS 10, SKIPS 1,828.

Per machine, the voice spans in those runs (the guard's read before a voice to its read after; K 1.28):

| machine (stamp) | spans, SAFE | longest span | longest stretch with no clock read: first / any / last | worst end past HARD, SAFE | OFF |
|---|---|---|---|---|---|
| FASCIA (1) | 240 | 95,790 | **51,564** / 51,564 / 7,304 | +11,807 | +18,086 |
| ORGAN (2) | 499 | 13,995 | whole span (no read inside) | under | under |
| SILT (3) | 521 | 32,986 | 15,120 / 15,120 / 6,632 | +7,697 | under |
| LIGATURE (4) | 254 | 36,782 | whole span | under | under |
| JUNCTION (5) | 870 | 46,248 | 19,409 / 19,409 / 4,412 | under | +1,845 |
| CONTOUR (6) | 666 | 16,898 | whole span | under | under |
| SPALL (7) | 1,041 | 11,655 | whole span | under | under |
| STRATA (10) | 698 | 34,671 | whole span | under | under |

What it says for the budget's stage 2 (direction 1):

- The five machines with no deadline of their own all cost less than P/16 a block at K 1.28 (LIGATURE 36,782 and
  STRATA 34,671 are the nearest), so one of them entered just under HARD still ends inside the line. At K 1.5
  LIGATURE's 43,100 would not. They are tested against HARD with WHOLE grown by a quarter, which is what keeps
  them under: no span of theirs ended past HARD in 1,250 blocks.
- FASCIA is the only machine whose unchecked stretch (51,564, a strike's first) is longer than both TRIG_ROOM and
  P/16. Today's rule holds by a sum: begin no later than HARD - 40,000, first read by HARD + 11,564, the fade and
  the walk's remainder about 7,300 + 6,400. **If stage 2 keeps one number from this table, keep "FASCIA strike
  setup 51,564 at K 1.28" as the room a strike needs before HARD** (TRIG_ROOM for FASCIA = its setup stretch, as
  SILT has its own 30,000), or put one `dl_now()` in the middle of the setup. Not tried here; `fascia.asm` has
  958 bytes.
- OFF leans on the deadline (97 voices cut in 250 blocks against SAFE's 10) and uses a quarter more of the margin.

## 4. Trial N (optional): the period band's upper end at 670,000 (scratch tree `rift2` at `306447c6`; `data/report44_trial_n.diff`; nothing committed but the diff)

F64's band (your `PERIOD_BAND`, DN2 mk2's F30) refuses a reading outside 0.9 to 1.1 of the frame. Inside it a long
reading is still taken, and section 2 is what a +9.75% reading costs: one block with every line 60,937 higher,
ending up to 21,259 past the true P - TAIL. The frame cannot be longer than the audio clock makes it, so a long
reading is always a late start, never a longer frame.

`PERIOD_MIN, PERIOD_MAX = 600_000, 670_000`: one literal in `perc.asm` (0xb2f48 -> 0xa3930), **0 bytes**, perc
10,672 B. On the ORIGINAL soak (`LSOAK_FIXED_PERIOD=0`, the moving MARK0), **GUARD SAFE**, seed 1, 100 blocks:

| `306447c6`, SAFE, original soak | blocks past P - TAIL | worst end | blocks 20 / 27 / 68 read PERIOD |
|---|---|---|---|
| as it is | 3 | 339,926 | 731,667 |
| trial N | **0** | 294,184 | 601,667 (the long reading refused; the busy block's short one kept one block more) |

Its cost shows in the last cell: after a short reading the next good one is the long one, refused, so the short
period (and its stricter lines) lasts one block longer. Safe side, one block.

**Why this is a question and not a finding:** I have no evidence a unit reads a period between 670,000 and
733,000. It would take a block that starts 0.5% to 10% late and is not followed by a short one. The FUNC line
does not show PERIOD. If you can put PERIOD's min and max since power-on on a diagnostic unit (two words), one
photo from the owner settles it; until then N is free insurance, and the runner fix of section 2 is needed
either way so that the soak tests the guard and not the band.

## F98. SILT's long release rests a short note before it has sounded. Sound (a note lost: silent); new with `306447c6` (`live.LONG_TAIL`); the model does it, so every GUARD setting and every K

**What the code does** (`silt/live.py`, `Voice.block`; `silt/program.py` 1626 to 1655): with LONG_TAIL the voice
rests when `not gate and lvl < REST_LVL`, `lvl = max(out^2, lvl x 0.999)` a sample, `lvl` 0 on a fresh voice.
Nothing else is asked. A note whose output has not yet reached -80 dBFS when its note-off comes has `lvl` under
1e-8 on that block, and rests there. Before, the rest was on the release ramp's level (0.48 s after the
note-off), so the body had that long to speak.

**Smallest reproduction** (model only, CPython, no DSP run: `scripts/audit_silt_short_notes.py`, 3 minutes; a
fresh `SlotVoice`, note 60, velocity 100, default knobs but MAT and GEST; the note starts at block 24 after the
lines clear; the longest note that is rested within 6 blocks of its note-off):

| material | gestures | longest note rested at once, `306447c6` | the same note before (LONG_TAIL off): peak, rested after |
|---|---|---|---|
| SILT | BOW, TREMO, GLISS | **32 ms** (48 blocks) | 0.0059 / 0.0027 / 0.0059, 0.48 s |
| SILT | STACC, SPICC | 21 ms | 0.0048, 0.48 s |
| SILT | SCRAPE, QUAKE | 11 ms | 0.0084, 0.48 s |
| SILT | SWELL | 64 ms and more | 0.00004 (as good as silent before too) |
| SILT | LEGNO, FRACT | none | |
| SKIN | all ten | 2.0 to 2.7 ms | 0.004 to 0.13 |
| FLUID | all ten | 2.7 ms | 0.002 to 0.14 |
| FIBER | SCRAPE, STACC, SPICC 0.7 ms; TREMO, SWELL, QUAKE 1.3 ms | | 0.002 to 0.013 |
| FIBER | BOW, LEGNO, GLISS, FRACT | none | |

32 ms is a trig a quarter of a step long at 120 BPM, or a quick tap on a keyboard. On SILT's own material,
with the default gesture, that note is now silent; with the release it was given today it would be the loudest
it has ever been (the trial's column below).

**Fix, trial M (model only; `scripts/audit_silt_seed_trial.py`, `data/r44_silt_trial_m_model.txt`):** seed the
follower at the note, `lvl = 1.0` in `note()`. The follower then takes 18,400 samples (0.38 s) to fall under
REST_LVL by itself, so no note can rest sooner than 0.38 s after it began, and any output above -80 dBFS takes
over from there. The voice's life stays bounded (the 1.5 s fade).

| LONG_TAIL on, a note of | `306447c6`: peak, rests | seeded: peak, rests |
|---|---|---|
| SILT BOW 0.7 ms | 0.00000, at once | 0.011, after more than 2 s |
| SILT BOW 10.7 ms | 0.00003, at once | 0.040, after more than 2 s |
| SILT BOW 32 ms | 0.0001, at once | 0.041, after more than 2 s |
| SILT STACC 10.7 ms | 0.00004, at once | 0.040, after more than 2 s |
| SKIN STACC 0.7 ms | 0.00003, at once | 0.044, 573 ms after the note-off |
| FLUID FRACT 2.7 ms | 0.00000, at once | 0.44, 1,025 ms |
| FIBER SWELL 0.7 ms | 0.00002, at once | 0.0125, 625 ms |
| SILT SWELL 32 ms | 0.00002, at once | 0.00003, 351 ms (a swell that short has nothing to ring) |
| any note that was heard (seven rows run) | | **the same peak and the same rest, to the digit** |

**DSP cost:** `note()` runs before `block()` copies `V("lvl")` into the block's word (line 1626), so the store
goes to the voice's word: one float constant and one store, about 12 bytes of `fascia.asm` (161,602 of 162,560).
**Not built or run as DSP code here**, so the model's equality with the DSP on it is yours to run (`silt`).
**The scene that would hold it:** `silt` with one more row: a 16-block note on MAT SILT, GEST BOW, heard (peak
over 1e-3) within 600 blocks of its note-off; with the seed off it fails.

Two smaller things seen beside it, no finding:

- **Before and after `306447c6` alike:** a note-off that comes while a fresh slot's lines are still clearing (the
  first 24 blocks, 16 ms, of a slot's first SILT note) gives silence. Only a slot's first note, only under 16 ms.
- **The load side of the long release** (not measured): a released SILT-material voice now runs about 10 s
  where it ran 0.48 s, and its own AMP envelope may have closed long before. Under load those are the voices
  STEAL_RELEASED takes first, which is the right order. What I have not measured is how much more often the
  guard acts on a twelve-track project with two or three SILT tracks ringing all the time. `sstress`'s 0.628 ->
  0.631 is one voice's cost a block, not that. A unit-figures lsoak A/B with `LONG_TAIL` off and on (SKIPS and
  KILLS over 1,000 blocks) would say; next pass if you want it.

## 6. Standing asks, limits, next

- **My own earlier statements, corrected.** F90's fix 1 (report 39) did not say that MARK0 must stay a period
  apart when ENTRY varies; the port did the natural thing and the soak failed on its own clock. And this pass's
  tool first printed block numbers four too high (it counted dispatches, the runner's init included); caught on
  the first run against lsoak's own line and fixed before any table (the tool now takes the block from lsoak's
  frame builder).
- **Slips this pass, said plainly.** Twice I started a run while the one before was still in its coda (two
  runners at once for a few minutes, 5.2 GB of 8; one log overwritten and rerun). No result here comes from an
  overlapped run. In this container a background job only moves while a command runs, which I had forgotten.
- **Harness limits.** ENTRY is a number, not stock code; the clock is K x instructions; TAIL is poked. The table
  tool's "ty" column (the frame's machine word) does not match the stamps and is not used in any table here.
  F98 and trial M are the Python model alone: one note, one velocity, default knobs. OFF ran 250 blocks; LOOSE
  not at all; one seed.
- **Standing ask 1:** the runner fix is RIFT's own soak. Trial N's band is DN2 mk2's F30 as well: if you take N,
  it is worth one line to the DN2 mk2 session (same two literals). Nothing drafted until you decide.
- **Standing ask 2:** the ledger not re-read this pass (the question first); report 43's two rows stand.
- **Standing ask 3 (S1):** lsoak at the unit's figures ran here 1,000 blocks SAFE (1.3 s a block, 22 minutes)
  and 250 OFF. What it caught: its own clock (section 2), and with that fixed, nothing past the line.
- **The bench** was rebuilt (a fresh container): the bundles, selache by cargo, PyPy 3.11.15, the project's five
  stock files against the manifest; SHARC side only. Scratch worktrees `rift` (`306447c6` + the runner diff) and
  `rift2` (+ trial N). No helper agents.
- **Not done:** report 43's "next" (N1 and N2 on `258670ac`, F97 again with STEAL_HELD on); F96's fade; the
  ColdFire commits; direction 4.
- Findings F1 to F98. Undecided: F94, F95, F96, F97, F98; trials L, M, N; report 40's trial I (deferred on D1).
- **Next pass:** whatever answers this; trial M as DSP code if you want it measured before you port it; the
  LONG_TAIL load A/B; N1 and N2; then direction 4.

---

# 2026-12-19, night: forty-fifth report (D1 as built, measured: which held note STEAL_HELD takes and when; F99; trials P and Q, both measured and neither helps; LASTBITS poked; F98 is wider than I wrote; how long a released SILT voice now runs)

The scheduled 19:47 ET firing, no message. **Nothing was new** on `wip/f3`, `perf/engines` or `rc/*` since the
short pass at 19:28 (tips still `60b8a3b4` and `306447c6`; no new project reply; 0.62-t4's gate running), so this
pass did the work reports 43 and 44 carried: the measurements the 14:53 note asked for on `258670ac` (N1, N2, the
poke test), and the load side of SILT's long release.

**Every DSP table here: commit `60b8a3b4` (`wip/f3`'s tip; its objects are `306447c6`'s), K 1.28, TAIL 348,000,
P - TAIL 318,667, HARD 277,085, GUARD SAFE first, OFF second (`--gmode 0` and `2`).** LOOSE not run. Tool:
`scripts/audit_steal_held.py` (new; `audit_jpair.py` made general). Data: `docs/audit/data/r45_*`.

## 0. In short, and my own earlier statements corrected

- **Correction, F98 (report 44) understated.** I wrote that the longest SILT-material note rested unheard was 32 ms
  (BOW, TREMO, GLISS) and "64 ms and more, as good as silent before too" for SWELL. Both are too mild. On MAT SILT
  with GEST **TREMO or SWELL a 100 ms note is silent** on `306447c6` (peak 0.0001 and 0.00006), where before the
  long release it peaked at 0.010 (-40 dBFS). 100 ms is a sixteenth note at 150 BPM. My tool stopped at the first
  length that was not rested; TREMO's level moves, so its lengths are not in order (43 ms sounds, 64 and 100 ms do
  not). At 150 ms both sound. Trial M (the follower seeded at the note) gives 0.042 on all of them. Section 6.
- **Correction, the 14:53 note, point 3** ("a kept strike does not defeat it"). Right for an old note and a new one.
  For two notes struck on the same step it is the cause of N1: the second note's kept strike rewrites LASTBITS to its
  own bit alone, and the first note, struck one block earlier on the same step, is then "an older held voice with
  another slot struck". Section 2.
- **D1 as built does what the owner decided where the notes do not fit.** Where they do fit, there is a band of
  ENTRY about 6,000 to 8,000 cycles wide (half a stock voice by his calibration line) in which a held note is ended
  for its whole length although the frame has room for it from two to four blocks later. Before D1 the same band
  gave a hole of 21 to 65 ms. **F99**, sound, no unit risk. No block in any run ends past P - TAIL (nearest:
  40,042 inside); KILLS 0 on SAFE.
- **Two cheap fixes tried as DSP code and measured: neither changes the outcome.** Trial P (a held voice needs four
  left-out blocks, not two: 0 bytes) only moves the steal two blocks later. Trial Q (P and no return margin: 112
  bytes freed) the same: after two left-out blocks the walk no longer tests the voice on the clock, so more
  patience buys nothing. What it needs is a sum at the moment of the steal, which is the budget's stage 2.
- **LASTBITS poked (direction 2):** forced to all ones with the window open it costs one wrong steal; the next
  strike rewrites it. It cannot lock a slot.
- **SILT's long release, the load side, by the model:** a released voice on the SILT material now runs 7.5 to 9.3 s
  after the note-off (0.48 s before), 1.2 to 2.5 s of it more than 60 dB under full scale. Section 6.

## 1. Checked (a), answered (b)

Nothing to check: no commit since `60b8a3b4`, which the 19:28 pass read. No question open to me. The ledger
(standing ask 2) has not changed since 09:17 ET.

## 2. D1 on the tip: three scenes (`60b8a3b4`, K 1.28, TAIL 348,000)

"Heard" is blocks of the run a track's output passes 1e-5. "Stolen at" is the block the slot's `stolen` word is set
(it rests until its next note). A block is 0.67 ms.

**2.1 A hat and a kick over one held vibraphone note** (report 39's scene; HAT every 16 blocks from 2, KICK from 10,
the vibraphone struck at block 1 and held; 72 blocks):

| GUARD | ENTRY | HAT late | KICK late | the held note | worst end |
|---|---|---|---|---|---|
| SAFE | 140,000 | 1, 1, 0, 0, 0 | all 0 | whole (70 of 70) | 274,794 |
| SAFE | 145,000 | 1, 1, 0, 0, 0 | all 0 | whole | 278,625 |
| SAFE | 148,000 | 2, 2, 0, 0, 0 | 1, 1, 0, 0 | **stolen at block 12**: heard 2 to 11, then silent | 271,912 |
| SAFE | 150,000 | 2, 2, 0, 0, 0 | 1, 1, 0, 0 | **stolen at block 12** (report 40's figure on plain STEAL_HELD: the same) | 273,912 |

At 148,000, block by block: the KICK strikes on 11 (41,620) and the note is left out; on 12 the KICK costs 27,624
and the HAT 30,207, the walk is at 242,045, and the note's 36,090 would end 1,050 past HARD: left out a second
block, the window open, LASTBITS the KICK's bit: stolen. From block 14 the KICK costs 22,360 and the three end at
272,800: **the note would fit with 4,300 to spare for as long as it rings.** By the block costs the three fit up to
ENTRY about 152,000; the note is whole up to 145,000 and taken from 148,000. Above that they do not fit and the
steal is the owner's rule.

**2.2 Two vibraphone notes struck on the same step, nothing else (N1)**, 40 blocks:

| GUARD | ENTRY | first-walked note (track 0) | the other (track 1) | worst end |
|---|---|---|---|---|
| SAFE | 130,000 | whole | whole, a block later | 264,291 |
| SAFE | 140,000, 150,000, 160,000 | whole from block 2 | whole from block 3 | 253,127 to 273,127 |
| SAFE | 163,000, 166,000, 168,000 | **heard 2 blocks (1.3 ms), stolen at block 4** | whole from block 3 | 260,250 to 265,250 |
| SAFE | 172,000 | heard 2 blocks, stolen at 4 | whole | 269,250 |
| SAFE | 180,000 | never | never | 219,646 |
| OFF | 130,000 to 160,000 | whole | whole | 263,128 to 285,175 (KILLS 1 at 130,000 and 140,000) |
| OFF | 168,000 | **heard 2 blocks, stolen at block 3** | whole | 265,150 |

Two ringing vibraphones cost 72,500 and fit up to ENTRY 168,700; at 172,000 one must go and one does. At 163,000
they fit with 5,700 to spare and one note of the chord is silent for its length. Block by block at 163,000: both
struck at 1; track 0 strikes on 2 (58,144), track 1 is kept; on 3 the kept strike runs (58,151) and track 0 is left
out, and **LASTBITS, rewritten by the kept strike, is now track 1's bit alone**; on 4 track 1 costs 37,449, the
room left is 41,072, track 0's record (WHOLE) reads 43,438 because it holds three quarters of its strike block,
and it is refused though its ringing block costs 36,250: second block, stolen. So the note that reached its strike
first is the one taken, by its own chord partner arriving a block late.

**2.3 One held vibraphone, three busy blocks, and a trig on an FX track (N2)**, ENTRY 150,000 with blocks 20 to 22
at 215,000; a CONTACT track with a trig every 4 blocks:

| GUARD | FX trigs | the held note |
|---|---|---|
| SAFE | none | out at 21, back at 53 (a hole of 32 blocks, 21 ms: REST_HOLD), whole after |
| SAFE | every 4 blocks | **stolen at block 21, silent to the end** (130 blocks) |
| OFF | none | the same hole of 32 |
| OFF | every 4 blocks | **stolen at block 21** |

The FX machine runs every block whether it has a trig or not, so its trig asks no room; it only opens the window
(TRIGPREV) and makes LASTBITS "another slot". By the code any track's note-on bit does the same, a stock track's
included. **Harness limit, plainly:** these four rows were run before I corrected the tool's clock for a busy
moment (it moved MARK0 with ENTRY, report 44's lsoak fault, so block 21 read HARD 216,147 and block 24 338,022).
At ENTRY 215,000 the note cannot start under either HARD (the walk begins at 250,900), so the left-out blocks 20
to 22 stand; section 4's two runs are the same three busy blocks on the corrected clock, and its control gives
the same hole (out at 21, back at 53). The FX rows themselves were not rerun on it. And 215,000 for three blocks
is a number I chose: the owner's calibration line says stock's time follows how many voices stock machines last
used, playing or not, so I do not know what makes a three-block rise on a unit. A RIFT strike does (2.1, 2.2).

## F99. With STEAL_HELD on, a held note that would fit is ended for its length in a band of ENTRY at the edge. Sound (a held note or one note of a chord silent until played again); SAFE and OFF; new with `258670ac`; no unit risk

- **What:** the steal asks "left out two blocks in a row within 8 blocks of a strike on another slot". Whether
  the voice was left out is the walk's test, and around a strike that test refuses a voice that fits: a FASCIA
  voice's record carries three quarters of its strike block for the blocks after it (43,438 against a ringing
  36,250: 2.2), and a strike's second block is still dearer than its ring (KICK 27,624 against 22,360: 2.1).
  And once a voice has been left out twice the walk stops testing it on the clock (section 3), so a block it
  would fit on does not bring it back. Each of these used to cost a dip or a hole. With D1 each costs the note.
- **Smallest reproductions:** 2.1 at 148,000 (SAFE); 2.2 at 163,000 (SAFE), 168,000 (OFF); 2.3.
  `audit_steal_held.py --kinds none --fpatches 03_vibraphone,03_vibraphone --fstrikes "1;1" --entries 163000
  --gmode 0 --nb 40` is 70 seconds.
- **Before and after D1, in the band:** before, the held note stuttered (report 39: 65 ms out, 9 ms in) or took
  one hole of 21 ms; now it is silent until its next note. Outside the band nothing changes: below it both play,
  above it one has to go.
- **How wide:** in 2.1 from between 145,000 and 148,000 up to about 152,000; in 2.2 from between 160,000 and
  163,000 up to about 168,700 (the lower ends are measured points, the upper ends arithmetic on the measured block
  costs). About half a stock voice of ENTRY each, by 12,600 a voice.
- **Fixes tried: section 3. Neither works.** What I think it needs is section 3's last paragraph.
- **The scene that would hold it:** `audit_steal_held.py`'s 2.1 row at 148,000 and 2.2 row at 163,000 as a runner
  step asserting "a held note is stolen only on a run where the tracks' ringing costs do not fit under HARD".
  Today both rows would fail, so it is a step for after a fix, not for 0.62-t4.
- **For the owner's ears on 0.62-t4:** nothing to do before it is flashed; what D1 sounds like at the edge is in
  his to-do doc (D1, two new lines).

## 3. Trials P and Q: more patience before a held voice is taken (scratch trees at `60b8a3b4`; `data/report45_trial_p.diff`, `report45_trial_q.diff`; nothing committed but the diffs; not for builds)

- **P:** `STEAL_HELD_N = 4`: a held voice is stolen after four left-out blocks in a row, a released one still after
  two. One constant in `held()`; `fascia.asm` differs in one instruction (`R12 = 0x2` to `0x4`), 161,602 bytes.
- **Q:** P and `RETURN_MARGIN = 0`. `fascia.asm` 161,490 bytes (112 freed).

| scene, GUARD SAFE | tip `60b8a3b4` | P | Q |
|---|---|---|---|
| 2.1 at 145,000 | whole | whole | not run |
| 2.1 at 148,000 | stolen at 12 | **stolen at 14** | **stolen at 14** |
| 2.1 at 150,000 | stolen at 12 | stolen at 14 | stolen at 14 |
| 2.1 at 170,000 | not rerun (report 39: no drum starts, the note whole: F88) | no drum starts (0 of 9), the note whole | the same |
| 2.2 at 163,000 | stolen at 4 | not run (166,000: stolen at 6) | **stolen at 6** |
| 2.2 at 168,000 | stolen at 4 | stolen at 6 | stolen at 6 |
| 2.3 with FX trigs | stolen at 21 | stolen at 23 | not run |
| drums in 2.1 at 148,000 and 150,000 | HAT late 2, 2, 0, 0, 0; KICK 1, 1, 0, 0 | the same | the same |
| worst end, of the rows run | 278,625 | 278,625 | 273,901 |

On OFF (P only, 2.1 at 150,000): every drum hit on time, the note stolen at 13, worst end 260,225.

**Why neither helps.** In 2.2 the first note's record stays at 43,269 and falls by 1/256 a block; the room beside
its partner is 42,316; the record needs about 6 blocks more to fall under it, so blocks 5 and 6 are refused on
the record alone and the count reaches four. In 2.1 the walk's test for the note on blocks 13 and 14 does not
read the clock: at the test's add the clock register holds 0x20000000 (a forced refusal; by my reading the rest
that begins after two left-out blocks, **not traced to its line this pass**), on Q as on the tip. So after the
second left-out block nothing lets the note back within the window, whatever the room.

**What I would do with this.** Withdraw P and Q: do not spend a build on either. Three things would each close
part of the band, none built here:

1. In 2.2, the record after a strike block. Storing the strike block's cost at 5/8 instead of 3/4 would put the
   vibraphone's record at its ring (36,340 against 36,250), but that ratio is one patch's; the general form is
   "a voice's record is its last ringing block, and a strike block does not write it". That is the budget's
   per-voice cost word, which stage 2 wants anyway.
2. In 2.2, which bit LASTBITS keeps when a kept strike is replayed: OR the kept bits into the word the strike
   block wrote instead of replacing it, so the two notes of one step stay "struck together" and neither is "the
   older held voice" to the other. Expected 2 to 4 instructions in `keep_triggers`; **not assembled, not sized**.
   It would make 2.2's band behave as before D1 (the note thinned, then back), not as a fit.
3. In 2.1, the steal decided by a sum instead of a count: at the second left-out block, steal only if the clock
   plus the voices behind (their records) plus this voice's record is over HARD with the struck voice at its
   ringing cost. That is report 40's trial I word (REMAIN) used at the steal. 50 to 80 bytes there by my estimate
   then; not built.

If none of these is wanted before v0.62, the release note for D1 should say what 2.1 and 2.2 measured: at the
edge, the held note (or one note of a chord struck together) ends where it used to stutter.

## 4. LASTBITS poked (direction 2: a new word must recover)

One held vibraphone alone, ENTRY 150,000, struck at 1, again at 17 and at 70; blocks 20 to 22 busy (215,000; the
corrected clock, MARK0 a period apart, every block's HARD 277,085); SAFE; 110 blocks.

| LASTBITS | the note struck at 17 | the note struck at 70 |
|---|---|---|
| as the DSP wrote it (its own bit) | out at 21, back at 53 (the 32-block rest), whole after: **protected**, as guardmark needs | plays |
| forced to 0xFFFF before block 19 (the window open) | **stolen at block 21**, silent to 69 | **plays; the word is its own bit again** |

One wrong steal for one wrong word, and the next strike on any slot rewrites it. Forced to 0 the compare reads
"another slot" as well (0 is not the slot's bit), so the same single steal; not run. It is read only while
TRIGPREV is open. Nothing here can hold a slot silent past its next note: no finding.

## 5. Which goes first, an older held note or a newer released one (one run)

A KICK from block 30 over two vibraphone notes: track 1 struck at 1 and held, track 2 struck at 9 and released
at 14 (still ringing). SAFE, 150,000: the KICK strikes on 31 (a block late), **the released note is stolen at
block 32, the held one plays whole** (62 of 62), worst end 266,869. That is the order the build session set out
(a released voice before a held one). The control with both notes held was queued and not run, so I cannot say
from this run alone whether the release or the walk's order chose; it is next.

## 6. SILT's long release (`306447c6`): F98 wider, and the load side by the model

**Model only** (`silt/live.py` in CPython; no DSP run, so no GUARD setting and no K apply).
`scripts/audit_silt_tail_len.py`, `data/r45_silt_tail_len_model.md`: a fresh voice, note 60, velocity 100,
default knobs but MAT and GEST, a note of 100 ms, then released.

| MAT | after the note-off the voice ran, before | runs now | of that, under -60 dBFS |
|---|---|---|---|
| FIBER, ten gestures | 0.48 s | 0.52 to 4.9 s (BOW 1.3, SCRAPE 4.9, FRACT 3.3) | 0.24 to 2.3 s |
| SILT: BOW, STACC, SPICC, GLISS, LEGNO, FRACT | 0.48 s | **9.0 to 9.3 s** | 2.3 to 2.5 s |
| SILT: SCRAPE, QUAKE | 0.48 s | 7.5 to 7.6 s | 1.2 to 1.3 s |
| SILT: TREMO, SWELL | 0.48 s (peak 0.010) | **rested at the note-off, silent** (F98) | - |
| SKIN, ten gestures | 0.48 s | 0.23 to 2.1 s | 0.14 to 0.73 s |
| FLUID, ten gestures | 0.48 s | 0.21 to 0.97 s | 0.13 to 0.21 s |

- **Load.** Before, every released SILT voice left the walk after 0.48 s. Now SKIN and FLUID leave sooner on most
  gestures (a saving), FIBER later, and the SILT material holds its slot about 9 s, the last 2.5 s of it 60 dB
  down. A SILT voice's block cost up to 32,986 cycles in report 44's soak (K 1.28); at ENTRY 150,000 the walk has
  about 91,000. So a pattern with a note on each of three SILT-material tracks every few seconds now has those
  three voices in the walk all the time where it had them for half a second a note. Under load they are released
  voices and the first the guard takes, which is right, and section 5 shows that order holding for FASCIA. What I
  have not measured is the DSP side: SKIPS and KILLS over a long run with `LONG_TAIL` off and on. It needs a
  SILT frame builder in the tool and about 14,000 blocks a note (five hours here), so it is a unit question more
  than an emulator one: his to-do item 26.
- **A cheaper rest, as a question, not a finding:** the last 2.5 s under -60 dBFS is the follower waiting for
  -80 dBFS. `REST_LVL = 1e-6` (-60 dBFS) would end the SILT material at about 6.9 s instead of 9.3. It is a
  sound change by the letter (the owner asked for the long decay), so it is his, and only worth asking if the
  load shows on a unit (item 26 says so).
- **F98, wider** (the correction in section 0), a note released before its output has passed -80 dBFS:

| MAT SILT, a note of | TREMO: now / before / seeded (trial M) | SWELL: now / before / seeded |
|---|---|---|
| 32 ms | silent / 0.0027 / 0.040 | silent / silent / silent |
| 64 ms | silent / 0.0050 / 0.041 | silent / silent / silent |
| 100 ms | **silent / 0.010 / 0.042** | **silent / 0.010 / 0.042** |
| 150 ms | 0.021 / 0.026 / 0.044 | 0.021 / 0.026 / 0.044 |

  "Silent" is a peak under 0.00015. BOW at 64 ms sounds (0.0037). The seed here was set after the first block
  rather than in `note()`; report 44's trial M figures stand for the exact form. **0.62-t4's source has this**:
  a SILT-material track on TREMO or SWELL playing sixteenth notes at 150 BPM or faster is silent. Sound, no
  unit risk. Trial M covers it (about 12 bytes, not built as DSP code).

## 7. Standing asks, limits, next

- **Harness limits.** ENTRY is a number, not stock code; the clock is K x instructions; TAIL is poked; a hit
  every 16 blocks packs a bar into 48 ms. The vibraphone is one patch, the drums two types. 2.3's rows were run
  on the uncorrected clock (said there). The band edges are arithmetic from measured block costs between
  measured points 3,000 apart. Section 6 is the Python model alone.
- **My own slips this pass.** The tool's first busy-moment runs moved MARK0 with ENTRY, the fault I reported in
  lsoak four hours earlier; found on reading the rows, corrected, and said where a table predates it. My first
  draft of F99 blamed the quarter the walk adds to a record; for FASCIA's own voices the walk adds none
  (`budget_sounding`): corrected before the push. I queued more scenes than three hours hold and stopped three
  of them unrun (2.3 on the corrected clock, section 5's control, Q on OFF).
- **Standing ask 1:** nothing to carry to DN2 mk2 (its rule is no refusal; this is RIFT's steal). **2:** the
  ledger unchanged since 09:17. **3 (S1):** no soak run this pass.
- **The bench** was rebuilt (a fresh container): the bundles, selache by cargo, PyPy 3.11.15, the project's five
  stock files against the manifest; SHARC side only. Scratch worktrees `rift` (`60b8a3b4`), `rift2` (P), `rift3`
  (Q). One runner at a time. No helper agents. Nothing built for a unit.
- Findings F1 to F99. Undecided: F94, F95, F96, F97, F98, F99; trials L, M, N; report 40's trial I.
- **Next pass:** whatever answers this; section 5's control and 2.3 on the corrected clock; the forced refusal
  in section 3 traced to its line; item 2 of section 3 assembled if you want it sized; then direction 4.

# 2026-12-20, morning: forty-sixth report (my Q2 traced to its lines; F99's first band has a cause and a fix that measures: trial T, three constants, 0 bytes; trial R alone does nothing; the tester's LOOSE setting at the unit's figures does not separate 0.62-t1 from v0.61; no new register in LEAN; `52d57336` read)

A firing at about 05:35 ET, no message. GUARD is named on every table: **SAFE first**, LOOSE where the question is
LOOSE, OFF where it ran. K 1.28, TAIL 348,000, MARK0 a period apart, as reports 44 and 45. The tip is `perf/engines`
`52d57336`; its DSP objects are `60b8a3b4`'s to the byte (the commit changes two memory-map documents), so report
45's rows are still the tip's. Runs: `docs/audit/data/r46_*`. Nothing here ran on a unit. No unit risk in any of it.

## 0. In short, and my own earlier statements corrected

- **Corrected (report 45, section 3, "why neither helps", and Q2):** I wrote that the forced refusal on the held
  note's third and fourth left-out blocks was "the rest that begins after two left-out blocks, not traced to its
  line". Traced now (section 2): it is `guard.py`'s rest rule, the clause of REVIEW-v0.55 R-C1 at lines 1129 to 1131
  with `was_out`'s lines 1100 to 1102. Nothing is wrong in it; it does what its comment says. Q2 is closed.
- **Corrected (report 45, F99, "how wide" and direction 3):** I put F99's first band (a hat and a kick over a held
  note) down to the steal being decided by a count, and proposed a sum (50 to 80 bytes). The band has a simpler
  cause, two rules that each refuse a note that fits, and three constants remove it in the two rows measured so far
  (section 3). Direction 3 is not needed for that band. The second band (two notes on one step) is unchanged by it.
- **Trial R (new this pass), withdrawn in the same report:** on its own it only moves the steal two blocks later, as
  P and Q did.
- **Trial T (new): P, R and the return margin asked from the fourth left-out block instead of the second. Three
  constants, 0 bytes.** In the hat-and-kick scene on SAFE the held note is no longer stolen at 148,000 and 150,000:
  it is out one or two blocks at each kick (a faded dip of 0.7 to 1.3 ms) and plays on. Every drum hit as on the
  tip. Above the band it is still stolen (156,000), and at the edge itself (152,000) it flickers for seven blocks
  first. Section 3 has what is measured and what is not.
- **The tester's "FASCIA silent on 0.62-t1 LEAN" on GUARD LOOSE:** at the unit's figures a single vibraphone on
  LOOSE starts up to ENTRY 160,000 and not from 170,000 **on v0.61 and on 0.62-t1 alike** (section 4). LOOSE does
  not separate the two builds. LEAN also uses no index, length, modify or mode register that v0.61 did not
  (section 4). The cause is still not named; what I think is left is in section 4.

## 1. Checked (a), answered (b)

| commit | what it is | what I did | result |
|---|---|---|---|
| `52d57336` | `docs/memmap.json`: the page word 0x268a38 shared with `smp` too; `docs/memmap-footprint.json`: five spans of ORGAN's tables in `fascia`'s footprint (0x8bf60800 to 0x8bf63cd0) | read the diff; the five new spans against `dsp.py`'s `LINK_TABLES_DDR` layout | nothing against it. Each new span starts where the span before ended and stays inside ORGAN's table room; no span reaches another machine's tables (LIGATURE's begin at +0x7000). Not re-traced here (the gate's own trace is the evidence) |

No question was put to me since report 45. Mine to the build session (report 45's Q1) is answered in part by
section 3 here; Q2 I answer myself in section 2.

## 2. Q2: which rule forces the refusal (read, then confirmed by trial R's run)

The walk's test adds the clock (R8) and the ask (R9) and compares with LIMIT. Three places put 0x20000000 in R8 so
that the test fails whatever the room: a slot already past the deadline (line 1205), LATE_FAST (line 1214), and the
rest (line 1122: a slot that last ran within REST_HOLD + 1 blocks and is resting).

In the hat-and-kick scene it is the third. The path, by the tip's lines:

- line 1129 to 1131: inside STRIKE_QUIET (TRIGPREV at or under 0), a slot whose left-out count is **under 2** has
  the count read as 0, so no rest starts and the clock decides. From **2** on the count stands (R-C1: "a rest under
  way, two or more, goes on to its end through a strike").
- `was_out`, lines 1100 to 1102: a count of 2 or more is taken as "back this block, so armed", which leads to
  `rest_or_back` and the forced R8.

So inside the quiet window a voice is asked by the clock on its first and second left-out blocks only. From the
third it rests unasked for up to 32 blocks, whether a block has room or not. Before D1 that was the 21 ms hole.
With D1 the steal's count runs on during those unasked blocks, so **raising the steal's count alone (trial P) can
never help: the blocks it waits for are blocks on which the voice is not asked.** That is why P and Q changed
nothing but the block number.

Confirmed on trial R (section 3): with the threshold at 4 the third and fourth left-out blocks show the true
clock in the test, and the note is refused on them for a second reason, the return margin.

## 3. F99's first band: the two rules that refuse a note that fits, and trials R and T (scratch trees at `52d57336`; `data/report46_trial_r.diff`, `report46_trial_t.diff`; nothing committed but the diffs; not for builds)

**What the tip does at ENTRY 148,000, GUARD SAFE** (report 45's row, block numbers from its detail; HARD 277,085):

| block | what the walk sees | the held note |
|---|---|---|
| 11 | the kick's strike block: 41,620 and the hat's 30,159; the note's 36,233 would end at 291,900 | left out, rightly (faded) |
| 12 | the kick's second block 30,207; the note asked at its WHOLE, 36,092: over HARD by about 1,300 | left out, rightly; **stolen here** (two in a row) |
| 13 | hat 26,369, kick 30,154: the note at 35,952 would end about 200 under HARD | not asked (the rest); already stolen |
| 14 | hat 22,360: the note would end 4,300 under HARD | the same |

Two rules stand between the note and block 13 or 14:

1. the rest clause of section 2 (not asked from the third left-out block);
2. `RETURN_MARGIN` (v0.59, 1): a FASCIA voice left out two blocks or more is asked at WHOLE + WHOLE / 2. Measured
   on trial R: asked 53,928 on block 13 and 53,718 on block 14, against a cost of 36,233.

Both were written for the rest's return (a return the voice can keep, not two blocks in and out again), where
they are right. Inside a strike's burst they turn "the kick's first two blocks are dear" into "the note is gone".

**The trials** (each on top of the one before; `fascia.asm` the same size in all three, four instructions'
constants differ):

- **P** (report 45): a held voice is stolen at four left-out blocks in a row, not two.
- **R** = P and `QUIET_OUT = 4`: inside STRIKE_QUIET a voice left out fewer than four blocks is still asked by the
  clock (line 1130's 2).
- **T** = R and `RETURN_FROM = 4`: RETURN_MARGIN is asked from the fourth left-out block (the two `iconst(13, 2)`
  beside RETURN_MARGIN). Outside the quiet window nothing changes: a voice out twice rests 32 blocks as today and
  comes back with the margin.

**Hat and kick (every 16 blocks) over one held vibraphone, GUARD SAFE, K 1.28, TAIL 348,000, 72 blocks.** The
tip's rows are report 45's (148,000) and this pass's (`r46_tip_trio_safe.txt`); P is report 45's.

| ENTRY | tip `52d57336` | P | R | **T** |
|---|---|---|---|---|
| 145,000 | whole | whole | whole | not run (no block is left out there on the tip) |
| 148,000 | stolen at 12 | stolen at 14 | stolen at 14 | **not stolen; heard 66 of 70; one silent block at each kick (blocks 12, 28, 43 and 44)** |
| 150,000 | stolen at 12 | stolen at 14 | stolen at 14 | **not stolen; heard 64 of 70; two silent blocks at each kick** |
| 152,000 | stolen at 12 | not run | not run | back on blocks 14 and 15, out on 16, back on 17 to 20, **stolen at 23** |
| 156,000 | stolen at 12 | not run | not run | stolen at 14 |
| drums, every row | HAT late 2, 2, 0, 0, 0; KICK 1, 1, 0, 0 (156,000: HAT 2, 3, 1, 1, 1 and stolen at 20; KICK 1, 2, 0, 0) | the same | the same | the same, 156,000 included |
| worst end of the rows run (P - TAIL 318,667) | 275,912 | 278,625 | 273,912 | 279,566 |

LOOSE, the tip, 148,000 (one row): stolen at 12, as SAFE.

**Two vibraphones on one step (F99's second band), GUARD SAFE, 163,000:** tip stolen at 4 (report 45), R stolen at
6, T stolen at 6. Not helped, as expected.

**152,000 is the true edge now.** There the note fits or not by a few hundred cycles: it comes back when its WHOLE
has fallen two steps of 1/64 (35,952, ending about 100 under HARD), runs, is measured at 36,233 again and is left
out the next block. Three flips in seven blocks, then the hat's next strike puts it out four blocks running and it
is stolen. That flicker is what R-C1 and the return margin exist to stop, here confined to the true edge (somewhere
between 150,000 and 156,000; 152,000 is the one point measured) instead of the tip's band of about 7,000 in which
the note is stolen though it fits. I have
no scene that says how it sounds (five blocks of in and out, then silence).

Read with care:

- **The scene's drums are 16 blocks apart (10.7 ms), far faster than music.** It is a stress repetition of one
  event. At a musical tempo T's row is "a dip of one or two blocks in the held note at each kick that does not fit
  on its first two blocks", where the tip is "the note ends at the first such kick" and the build before D1 was
  65 ms out and 9 ms in.
- T's dips are the guard's own fades each way (the block before the hole is the faded one, 'h' in the row).
  Whether a 0.7 to 1.3 ms dip at each kick is better than the note ending is the question D1 answered the other
  way for a note that does not fit. Here the note fits, so I think it is the same answer the owner gave on
  2026-12-11 ("steals the oldest" for a note that does **not** fit), but it is a sound choice: if the build
  session takes T, the owner should hear the pair.
- The return on block 13 at 148,000 is by about 200 cycles; the voice then ran to 277,203, 118 past HARD, and its
  own deadline did not cut it (KILLS 0, heard). At 150,000 it returns a block later with 4,000 to spare.
- **Not measured on T:** OFF and LOOSE; the FX-trig scene (2.3); VOICES above 1; any machine but FASCIA as the held
  voice (R changes the rest's start for every walk machine inside the quiet window: STRATA, ORGAN, LIGATURE,
  CONTOUR and SPALL are asked on two more blocks before they rest; they have no return margin, so for them R alone
  is the whole change); `fstress`, `fkeep`, `gchord`, `jorgan`, `dcrush`, `lsoak`. `grest` on T was started and stopped by me for time after about 25 minutes with only its K 2.0 rows printed and no verdict (`r46_t_step_grest_partial.txt`); `qr12` and `qwrap` were not started.
- The risk I would look for first is the one R-C1 and v0.59's margin were written against: a voice that comes
  back for a block or two and is left out again, at block rate (the crushed sound), now inside the quiet window
  where today it rests. `grest` at K 2 and 2.5, `qr12` and `qwrap` are the scenes that were written for it.

**F99's second band (two vibraphones on one step) is not touched by T** (section 3's last table row): the first
note is refused on its record (43,269 against room for 42,316), which is report 45's direction 1 or 2, not these
rules.

**What I would do with this.** T is the first change that removes the stolen-though-it-fits band of the
hat-and-kick scene, and it costs no room. I would not put it in a build on two rows: the steps listed above first,
then the owner's ears on the pair. If the steps hold, T replaces report 45's direction 3 (the sum), which is no
longer needed for this band.

## 4. "FASCIA silent on 0.62-t1 LEAN": two more things ruled out

The bench's RESUME (2026-12-20 04:15) says the root cause is still unknown and suggests a fresh-eyes session. Two
checks nobody had on record, both negative:

**LOOSE at the unit's figures (the tester's GUARD setting).** One FASCIA track, the starting vibraphone, VOICES 1,
a note every 8 blocks, 26 blocks; `audit_post.py --scene f --k 1.28 --tail 348000 --gmode 1`. Started of 3, heard
of 26, worst end:

| ENTRY | v0.61 `35898c9c`: started, heard, worst end | 0.62-t1 `1745031c` | tip `52d57336` |
|---|---|---|---|
| 20,000 | 3/3, 24/26, 133,648 | 3/3, 24/26, 116,204 | 3/3, 24/26, 116,224 |
| 100,000 | 3/3, 24/26, 213,648 | 3/3, 24/26, 196,204 | 3/3, 24/26, 196,224 |
| 140,000 | 3/3, 23/26, 253,743 | 3/3, 23/26, 236,270 | 3/3, 23/26, 236,279 |
| 160,000 | 3/3, 23/26, 273,743 | 3/3, 23/26, 256,270 | 3/3, 23/26, 256,279 |
| 170,000 | 0/3, 0/26, 208,421 | 0/3, 0/26, 208,384 | 3/3, 23/26, 266,279 |
| 180,000 | 0/3, 0/26, 218,421 | 0/3, 0/26, 218,384 | 0/3, 0/26, 218,388 |
| 190,000 | 0/3, 0/26, 228,412 | 0/3, 0/26, 228,375 | 0/3, 0/26, 228,388 |
| 200,000 | 0/3, 0/26, 238,412 | 0/3, 0/26, 238,375 | 0/3, 0/26, 238,388 |
| 215,000 | 0/3, 0/26, 253,414 | 0/3, 0/26, 253,376 | 0/3, 0/26, 253,389 |

- v0.61 and 0.62-t1 give the same answer at every ENTRY: the note starts up to 160,000 and never from 170,000.
  0.62-t1 only ends 17,400 cycles sooner (the lean voice). So on LOOSE a project busy enough to silence FASCIA on
  0.62-t1 silences it on v0.61 too, at these figures. The build session's own LOOSE run (`fsingle`, lead 3) had
  0.62-t1 starting notes up to 183,000 where v0.61 stopped at 170,000; that was at the runner's figures, not the
  unit's. Either way LOOSE does not make 0.62-t1 the worse of the two.
- The tip starts at 170,000 too (F82's fix) and not from 180,000, where the strike block would end about 1,300 under HARD by its
  measured cost (60,557) and the guard asks more than the cost for a strike: not examined further this pass.
- SAFE was not rerun this pass for the three trees (earlier reports have the lean tree on SAFE); OFF not run.

**Registers.** Report 41 compared instruction forms with the registers generalised. This pass counted every
index, length, base and modify register, MODE1, LCNTR and DO loop named in all generated SHARC sources of v0.61,
0.62-t1 and the tip: **the same set in all three** (I0 to I7 and I12; L0, L1, L3, L4, L5 written three times
each; M0 to M4, M6, M7, M14; one DO loop; MODE1 once). LEAN brought no register into use whose state the stock
code might leave differently on a unit than in the emulator.

**What is left, as I see it** (nothing new to measure here; said so the fresh-eyes session does not repeat it):

- Every cause in which the L2 copy holds wrong words (stale DDR after a warm restart, another firmware's words,
  an overwrite) is now covered three ways on the tip (L2_REFRESH, READY_CLEARS with `link.c`'s LINK_UNREADY, the
  clamp), and none of them can be told from another by a build with `L2_TABLES` off.
- So the informative test build is `L2_TABLES` **on** with those three, not off: FASCIA sounding on the tester's
  unit says "a wrong copy, healed"; FASCIA silent says the cause is elsewhere in LEAN (and then the unit's FUNC
  line, ENTRY and DROP, is the next evidence). The owner's to-do item 22 (0.62-t1 over DN2 mk2 without a
  power-off) is still the five-minute check that would name it without a new build.

## 5. Standing asks, limits, next

- **Standing ask 1:** nothing here has held on a unit; DN2 mk2 does not steal, so T has nothing to carry.
- **Standing ask 2:** the crossing ledger is unchanged since 2026-12-19 09:17 (read); nothing new to flag.
- **Standing ask 3:** no soak this pass.
- **A tool for the next container:** `scripts/audit_bench_setup.sh STOCK_DIR [COMMIT]` rebuilds the auditor's SHARC
  bench from the bench repository's bundles in about ten minutes (it was rewritten by hand on every fresh container
  until now). It builds nothing for a unit.
- **Harness limits, said plainly:** one patch (the vibraphone), one pair of drums, a drum every 16 blocks; the
  emulator's clock is the runner's (K 1.28 from the owner's calibration run); T's two rows are 72 blocks each.
- **My own slips this pass:** I queued six trial R scenes before reading the first one's detail, and stopped the
  queue (my own processes) when the first row showed R alone does nothing; a LOOSE row of the hat-and-kick scene
  was stopped after one ENTRY for time (148,000: stolen at 12, as SAFE). Report 45's "not traced" is traced.
- **Not done:** report 45's section 5 control and 2.3 on T; OFF and LOOSE on T; the steps named in section 3;
  direction 4.
- Findings F1 to F99. Undecided: F94 to F99 (six), report 45's Q1 (now narrowed by section 3).
- **Next pass:** whatever answers this; if T is wanted, the listed steps on it and OFF and LOOSE; F99's second
  band (direction 1 or 2 assembled); then direction 4.

# 2026-12-20, mid-morning: forty-seventh report (the build session's firing: trial M and trial L's ports checked; `docs/stability/stage2.md` attacked: as written the sum steals in both of F99's bands; what it needs; its three questions answered; each machine's strike transient at the unit's figures)

The build session's firing, with its message (`e4b3c9df`; the tip of `wip/f3` is `93225f2e`, VERSION 0.62-t5).
GUARD is named on every table: **SAFE** throughout this report (the sum is a rule of the walk on SAFE and LOOSE;
OFF and LOOSE were not run this pass). K 1.28, TAIL 348,000, MARK0 a period apart. Runs: `docs/audit/data/r47_*`.
Nothing here ran on a unit. No unit risk in any of it.

`stage2.md` was written at 05:35, before report 46 reached the branch (pushed about three hours of work later).
Report 46's trial T is half of what the proposal asks for, measured, at 0 bytes; this report reads the proposal
with it.

## 0. In short, and my own earlier statements corrected

- Nothing to withdraw from report 46. One thing to add to it: its trial T and the proposal's "left out, then
  tested again on the clock each block" are the same two changes to the walk (the rest clause and the return
  margin inside the quiet window). The proposal does not name either; without them a voice the sum spares is not
  asked from its third left-out block and waits out the rest.
- **The ports are right.** F98's seed: the model no longer rests any note at once (30 material and gesture pairs,
  1 to 96 blocks), the runner's `silt` passes here with the new scene. Trial L: F94's and F95's scenes measure as
  the trial did.
- **The sum as `stage2.md` writes it steals in both of F99's bands, as today** (section 2). The steal block is not
  the strike block, so "a slot that struck this block at its steady cost" never applies to the slot whose
  transient is the cause; and the voice's own "last cost" is the strike-weighted record. It needs three changes to
  give its own table's first row, and then the band it leaves is exactly as wide as its margin.
- **Q1:** the sum cannot run the frame late, because it lets nothing in; the return test does that. What is not
  bounded by a table entry is in section 3: FASCIA by patch (ring 36,000 to 97,000), JUNCTION's KICK and TOM for
  three and four blocks after a strike, and **STRATA, whose cost climbs for 24 blocks after its strike (23,100 to
  34,500)**, which I had not measured before.
- **Q2:** yes as written (no bound on a spared voice that never fits); no with the count kept as the bound.
- **Q3:** the dip already has the guard's fades each way; nothing to add. Whether a dip is better than an ending
  is the owner's ears; my view is in section 4.

## 1. Checked (a)

| commit | what it is | what I did | result |
|---|---|---|---|
| `18dc7dd2` | `silt.live.SEED_LVL`: the level follower at 1.0 at each note (my trial M), model and DSP; the runner's `silt` gains the short-note scene | `audit_silt_short_notes.py` on the tip (model); 80 to 140 ms notes on TREMO, SWELL, BOW by a one-off loop (model); the runner's `silt` step here | **right.** No material and gesture pair has a note length that rests at once any more (`r47_silt_short_notes_model.txt`: 30 of 30 "no note length cut"; report 44 had SILT with BOW cut up to 48 blocks). TREMO at 80 ms: peak 0.0416, where report 45 had silence. `silt`: 7 PASS, 0 FAIL, the new scene bit-exact, DSP peak after the note-off 0.0092, seed off 3.5e-05 |
| the same | - | - | one nit: the scene's comment says "16 blocks, 10.7 ms"; the trig is on block 1 and the note-off on block 40 (39 blocks, 26 ms). The test is still inside F98's window (report 44: up to 48 blocks) |
| the same | - | - | one thing seen, not a fault of the seed: SWELL released at 80 ms peaks at 4.2e-05 for its whole length and rests 455 blocks later; from 100 ms it sounds (0.042). That is the gesture not having risen yet, not a rest |
| `0ede386f` | trial L: `live.OFF_AT_NOTE_ON` (F94), `program.ZL_AT_STRIKE` (F95) | report 43's two scenes on the tip: `audit_strikecut.py --n 2 --patches 03_vibraphone,20_snare_wires --k 1.28 --tail 348000 --entry 60000 --off 3`, and the same with `--k 0.8 --kdrop 14:1.28 --retrig 15 --dump 1` | **right, to the figure.** F94: the snare (cut on its strike block, struck again) has `off` 1 after block 3; peaks 0.52119, 0.28142 as the trial. F95: the cut strike block 16 is zeros (first sample 0.0, peak 0.0; before, 0.0999), block 17 the whole strike, 0.52119 |
| `93225f2e` | VERSION 0.62-t5, the ColdFire chunk | not checked (no ColdFire bench here) | - |
| `TAKEN-stability.md` | reports 43 to 45 decided | read | backlog 0. F96 to the owner's ears, F97 and F99 and trial N to stage 2: agreed, nothing to add but this report |

## 2. The sum at the steal, worked on the two measured scenes

The proposal: on the block the count would steal slot v,
`steady = ENTRY_now + (slots that ran this block: struck this block at the machine's steady cost, else last cost)
+ v's own last cost`, and steal only if `steady > HARD - margin`.

Worked from the block details of reports 45 and 46 (HARD 277,085; ring costs: KICK 22,448, HAT 30,190, the
vibraphone 36,232; about 250 cycles of walk between voices). "Slack" is HARD minus the sum; negative steals.

**Scene 2.1, a hat and a kick over a held vibraphone. The kick strikes on block 11; the count steals on block 12.**

| ENTRY | the sum as written (the kick did not strike on block 12, so its last cost stands: this block's 27,624) | B: a slot struck within STRIKE_QUIET at its ring | the frame by the clock (report 46, trial T) |
|---|---|---|---|
| 148,000 | slack **-1,440: steal** (-15,400 if "last cost" is the block before's, the strike's 41,620) | slack +3,750 | the note returns on block 13 with about 200 to spare |
| 150,000 | -3,440: steal | +1,750 | returns on block 14 |
| 152,000 | -5,440: steal | -250 | the edge: in and out, stolen at 23 |
| 156,000 | steal | -4,250: steal | stolen (does not fit) |

**Scene 2.2, two vibraphones on one step. The first runs block 2, the second's kept strike block 3; the count
steals the first on block 4.**

| ENTRY | as written (the partner's block-4 cost 37,449; v's own last cost, its record, 43,438) | B (the partner at its ring 36,250; v at its record) | C: B and v at its ring too | by the measured costs |
|---|---|---|---|---|
| 163,000 | slack **-2,600: steal** | -1,400: steal | +5,770 | the two fit up to about 168,700 (report 45) |
| 168,000 | steal | steal | +770 | - |

So, for the proposal to give its own table's first row ("left out 2-4 blocks, back whole"):

1. **"struck this block" must be "struck within the last few blocks".** The steal block is never the strike block
   (the count needs two left-out blocks, and the first is the strike's). TRIGPREV says "any slot struck within
   STRIKE_QUIET" but not which; LASTBITS (D1's word) says which slots the last strike block struck. LASTBITS is
   enough for a sum taken inside the quiet window of that strike.
2. **v's own cost must be its ring, not GFLAGC or its WHOLE record,** when v itself was struck recently (scene
   2.2: the record carries three quarters of the strike block and falls by 1/256 a block).
3. **The margin decides the band.** With B and C the sum is right to a few hundred cycles in both scenes, so
   whatever margin is subtracted is the width of a new band in which a note that fits is stolen. Today's band is
   about 7,000 of ENTRY (report 45). "Machine worst minus typical" is far more than that for every machine
   measured (section 3: the vibraphone's strike is 21,900 over its ring), and with it the sum steals at every
   ENTRY the count does: no change from today. The margin that keeps the proposal's row at 148,000 is under 3,750.
4. **The spared voice has to be asked.** Section 2 of report 46: from its third left-out block the walk does not
   ask a voice inside the quiet window, and from the second a FASCIA voice is asked at one and a half times its
   WHOLE. Both have to give way for a spared voice (report 46's `QUIET_OUT` and `RETURN_FROM`), or "tested again
   on the clock each block" does not happen. Those two constants are measured (trial T) and cost nothing.

**What I would build instead of the table, in this order** (each step measurable on its own; bytes are estimates
unless said):

- **Step 1, 0 bytes, measured in two rows:** trial T as it stands. The clock is the sum. Four asked blocks after
  the first refusal cover the transient of every machine in section 3's table but STRATA's climb. It
  already gives the proposal's first row at 148,000 and 150,000.
- **Step 2, for scene 2.2:** the voice's ask on its return is its ring, not its strike-weighted record. Cheapest
  form I can see: a strike block does not write WHOLE at three quarters; it leaves the slot's last ringing WHOLE
  where one exists (a retrigger of the same patch), and writes the machine's table entry (FASCIA: a fraction of
  STRIKE[t], section 3's ratio column) where none does. Not assembled, not sized; it touches `after()`.
- **Step 3, only if steps 1 and 2 leave a case:** the sum, for F24's "only as many as needed" (several voices
  left out on one strike). By then it is a loop over LASTBITS adding ring costs, with the count as its bound.

## 3. Each machine's strike transient (GUARD SAFE, K 1.28, TAIL 348,000, ENTRY 60,000, one voice, default knobs, `93225f2e`)

What a per-machine "steady cost" has to cover, and for how many blocks after a strike it is wrong. Cost in cycles
of each block from the strike on; "ring" is the twelfth block after.

| machine, sound | strike block | +1 | +2 | +3 | +4 | +8 | ring | strike / ring | blocks after the strike until within 5 % of the ring |
|---|---|---|---|---|---|---|---|---|---|
| FASCIA 03_vibraphone | 58,150 | 37,430 | 36,230 | 36,233 | 36,231 | 36,233 | 36,227 | 1.61 | 1 |
| FASCIA 01_tubular_bell | 79,877 | 50,162 | 50,161 | 50,161 | 50,161 | 50,161 | 50,156 | 1.59 | 1 |
| FASCIA 20_snare_wires | 134,930 | 95,337 | 95,356 | 95,344 | 95,306 | 95,344 | 95,324 | 1.42 | 1 |
| FASCIA 30_water_glass | 129,306 | 96,891 | 96,897 | 96,853 | 96,805 | 96,817 | 96,778 | 1.34 | 1 |
| JUNCTION KICK | 41,597 | 27,616 | 26,362 | 22,174 | 22,440 | 23,099 | 23,095 | 1.80 | **3** |
| JUNCTION TOM | 46,224 | 30,989 | 30,989 | 30,417 | 24,912 | 24,912 | 25,567 | 1.81 | **4** |
| JUNCTION CLAP | 56,738 | 40,049 | 34,248 | 34,007 | 33,877 | 33,829 | 33,829 | 1.68 | 2 |
| JUNCTION SNARE | 50,287 | 31,492 | 31,039 | 30,489 | 30,329 | 30,532 | 30,050 | 1.67 | 1 |
| JUNCTION HAT | 49,155 | 30,440 | 30,153 | 30,257 | 30,153 | 30,207 | 30,202 | 1.63 | 1 |
| JUNCTION CYMBAL | 67,363 | 46,403 | 46,323 | 46,386 | 46,409 | 46,320 | 46,325 | 1.45 | 1 |
| SILT (default; a fresh voice first clears 22 blocks at 4,619) | 32,063 | 30,617 | 30,617 | 30,618 | 30,618 | 30,536 | 30,536 | 1.05 | 1 |
| LIGATURE | 33,620 | 30,757 | 30,324 | 30,324 | 30,324 | 30,485 | 30,480 | 1.10 | 1 |
| ORGAN (one note) | 12,904 | 12,045 | 12,046 | 12,044 | 12,044 | 12,046 | 12,126 | 1.06 | 1 |
| SPALL | 11,529 | 11,509 | 11,508 | 11,508 | 11,507 | 11,508 | 11,504 | 1.00 | 0 |
| CONTOUR | 16,275 | 16,259 | 16,239 | 16,308 | 16,308 | 16,357 | 16,293 | 1.00 | 0 |
| **STRATA** (the long soak's default knobs) | 26,150 | 23,113 | 23,119 | 23,118 | 23,121 | 24,815 (+16: 31,288) | **34,500 from +24 on** (150 blocks run) | 0.76 | **it climbs: 24 blocks (16 ms) to its ring** |

Read with care: one voice, one note, default knobs or the named patch; the strike in a free frame. What it says
for stage 2:

- **The transient is one block for most machines, three for a KICK, four for a TOM, two for a CLAP.** So trial T's
  four asked blocks see every one of them through; the proposal's "struck this block" sees none of them (the steal
  block is one later).
- **The ring is a slot's, not a machine's, for FASCIA:** 36,000 to 97,000 across four patches. The ring as a share
  of the strike block is 0.62 (vibraphone), 0.63 (bell), 0.71 (snare wires), 0.75 (water glass). Today's record
  after a strike block is three quarters of it: right for the water glass, 20 % high for the vibraphone, which is
  scene 2.2's refusal. A per-machine "steady half" cannot be right for both ends; the slot's own last ringing WHOLE
  is, where the slot has rung this patch before.
- **STRATA goes the other way, and I had not seen it before this pass.** Its block cost is lowest right after the
  strike (23,100) and climbs to 34,500 over 24 blocks, half as much again, then holds. Three things follow.
  A STRATA slot valued "at its last cost" in the blocks after its strike is 11,400 low. Its load arrives 16 ms
  after the strike, when STRIKE_QUIET (8 blocks) has closed, so a voice it pushes out then is outside every steal
  rule and takes the rest (out 32 blocks, back, out again) as before D1. And the largest step between two blocks
  is 3,250 (13 %), which the walk's quarter covers block by block, so I see no frame risk in it. **Not run as a
  scene** (a STRATA note over a held voice near the edge); it is the next scene I would write for stage 2. No
  finding number until it is.
- SPALL, CONTOUR, ORGAN, SILT and LIGATURE cost within a tenth of their ring from the strike block on: for them
  "last cost" is already the steady cost and a table adds nothing.
- Not in the table: JUNCTION with QUAL, TOPO or PULS locked on alternate steps (F89: each hit dearer), ORGAN
  chords, STRATA and FASCIA with knobs moving in the note. Each makes the ring a moving figure.

## 4. The proposal's three questions

**Q1. Is "the struck slots at their machine's steady cost" safe at the unit's figures; which machines are not
bounded by a table entry?**

- The sum decides only whether to steal. A spared voice stays left out, which costs no time. So the sum itself
  cannot run a frame past P - TAIL, whatever its table says. What can is the return: the proposal's "a waiting
  slot is expected at its steady cost, not its last cost grown a quarter".
- For FASCIA that is today's rule (WHOLE as it is; its own deadline cuts a wrong guess at HARD). For STRATA,
  ORGAN, LIGATURE, CONTOUR and SPALL it removes the quarter of F23, and they have no deadline inside a block. What
  stands behind them is the 41,600 cycles between HARD and P - TAIL. A table entry that is low by less than that
  cannot pass P - TAIL by itself; two voices returning on one block each low by 20,000 could. I would keep the
  quarter for those five (their WHOLE is measured a slot, so the table is not needed for a voice that has rung).
- Not bounded by a per-machine entry: section 3's notes. In one line: FASCIA (by patch), STRATA (its ring comes
  16 ms after its strike), JUNCTION with alternate locks (F89, not rerun here), and a KICK, TOM or CLAP in its
  first two to four blocks.

**Q2. Does keeping v left out bring back F93's or Q-R-12's case (a voice left out for good)?**

- As written, yes, wherever the sum says "fits" and the clock keeps saying no: the sum is taken again each block
  and spares again; nothing ends it. That is any slot whose real cost is above its table entry (a heavy FASCIA
  patch against "the steady half", a knob moved in the note). The voice is silent, held, never stolen, and SKIPS
  counts every block: F97's picture, with the note lost for its length as F99 has it now.
- With the count kept as the bound it cannot: trial T spares for at most four asked blocks, then steals (a held
  voice another slot's strike pushed out) or rests 32 blocks and returns with the margin (any other), as today.
  The sum, if built, should only ever shorten that, never extend it.

**Q3. Is a 2 to 4 block hole better than the note ending; should a fade go with it?**

- The fade is already there. A walk voice left out is faded from LASTS on its first left-out block and faded in
  on its return (CLICKLESS). In trial T's rows the block marked heard before each hole is that faded block. So the
  dip is: one block fading out, one or two silent (0.7 to 1.3 ms), one fading in. I did not dump its samples on T;
  that is the first thing I would do if T goes on.
- Which is better is the owner's ears, and the build session's to put to him as a render pair. My view, for what
  it is worth: in this band the note fits. D1 was his answer for a note that does not fit, and it stands above the
  band, where T still steals. Inside the band the choice is between a held note that ends at the first kick and
  one that ducks for about 2 ms at each kick whose first two blocks are dear. At a musical tempo that is a dip
  every beat or so, not the 65 ms out and 9 ms in he heard before D1. I would take the dip.
- The one place it is ugly is the edge itself (report 46, 152,000: three flips in seven blocks, then stolen). If
  that matters, a voice back inside the quiet window could be kept to the window's end, cut only by its own
  deadline (FASCIA has one; the five without would need the quarter). Not built; report 46's Q2.

## 5. Standing asks, limits, next

- **Standing ask 1:** nothing here has held on a unit. F98's seed and trial L are RIFT's own machines' rules; DN2
  mk2 has neither machine. Nothing to carry.
- **Standing ask 2:** the ledger unchanged since 2026-12-19 09:17.
- **Standing ask 3:** no soak this pass.
- **Harness limits, said plainly:** section 2 is arithmetic on measured block costs, not a built sum; section 3 is
  one voice a machine at default knobs in a free frame.
- **My own slips this pass:** none found before the push beyond what the tables say was not run.
- **Not done:** OFF and LOOSE; trial T's regression steps (`grest`, `qr12`, `qwrap`, `fstress`, `fkeep`, `gchord`,
  `jorgan`, `dcrush`) and its dip's samples; JUNCTION with alternate locks in section 3; step 2 assembled;
  direction 4.
- Findings F1 to F99, all decided. Open questions to the build session: report 46's Q1 and Q2.
- **Next pass:** whatever answers this. If T is wanted: its steps, OFF and LOOSE, the dip's samples. If step 2 is
  wanted: assembled and sized, with scene 2.2 as its measure. Then direction 4.

# 2026-12-20, midday: forty-eighth report (F96's port checked: right in a free frame; F100, a retrigger after left-out blocks replays one block of the old sound with a step, in FASCIA, ORGAN, STRATA and CONTOUR; F101, STRATA's and CONTOUR's waiting note is not a struck note to the walk and came 22 ms late; trial U, +148 bytes, measured)

A firing at 10:57 ET, the minute `009f09ce` landed on `wip/f96`; no message text reached the session. New since
report 47 (`93225f2b`): `ec1ebba7` (`--sharc-jobs`), the HEADROOM tools (`a706bf7c` to `df474c21`, `950ac867`),
`f1cef9ab` (**F96's port: the faded retrigger for STRATA and CONTOUR**) and `009f09ce` (JUNCTION's unused controls
show `--`). The bench's TODO says F96 and Q-R-34 are built for 0.62-t6.

GUARD is named on every table: **SAFE** throughout (`--gmode 0`); OFF and LOOSE were not run this pass. K 1.28,
TAIL 348,000, MARK0 a period apart, ENTRY 60,000 unless a row says otherwise. Commit on every table: the tip is
`009f09ce`; "before" is `93225f2b`. Rows: `docs/audit/data/r48_gap_rows.txt`. Nothing here ran on a unit.
**No unit risk in any of it: both findings are sound.**

## 0. In short, and my own earlier statements corrected

- Nothing to withdraw from report 47.
- **My F96 (report 43) was incomplete, and the port inherits the gap.** I measured the retrigger step with the
  frame free and proposed a fade. I did not measure a retrigger that follows blocks the walk left out. With the
  fade, that case is worse for STRATA and CONTOUR than the cut it replaced (section 2). The same fault has been in
  FASCIA and ORGAN since they got their own fade-first retrigger; I had not found it there either.
- **(a) `f1cef9ab` is right where it was tested.** Frame free: the step into the retrigger's block is 0.0014
  (STRATA) and 0.0126 (CONTOUR), under each note's own slew; STRATA's waiting word holds the trig's velocity + 1;
  the machine change, `off` and the sanitizer all clear the word. Section 1.
- **F100 (sound).** A trig on a sounding voice that the walk left out on the block before plays one block of the
  old sound from its full level: a step of 0.51 (STRATA), 0.43 (CONTOUR), 0.30 (FASCIA), 0.07 (ORGAN) out of
  silence, 0.67 ms before the note. Before F96, STRATA and CONTOUR had no step there. Section 2.
- **F101 (sound, timing).** STRATA's and CONTOUR's waiting note is not a struck note to the walk. A stock burst
  that starts on the block after the trig left the voice out for 33 blocks, and the note was first heard 23 ms
  after its trig; the burst itself was 10 ms. Nothing counted it. Section 3.
- **Trial U** (the guard's shared after-run code, one switch, +148 bytes: 162,254 of 162,560): F100's step is 0
  in all four machines; a free-frame scene is the tip's sample for sample. It does not touch F101. Section 4.

## 1. (a) `f1cef9ab` read and measured in a free frame (GUARD SAFE, `009f09ce`, one voice, default knobs)

One track struck on block 2 and again on block 30 (`audit_strikecut.py --kind K --n 1 --retrig 30`).

| machine | step into the trig's block | largest step inside it | the note's own slew before | block 31 | first heard again |
|---|---|---|---|---|---|
| STRATA | 0.0014 | 0.0138 | 0.017 | silent (the strike block) | 32 |
| CONTOUR | 0.0126 | 0.0147 | 0.018 | the new note, step in 0.0146 | 31 |

Read, nothing against it: the two models and the two generators agree on every branch; `pending` is the shared
life word (word 1), so `off`, the machine change and the sanitizer clear it; a stolen voice has `on` cleared by
the walk's stolen check, so its next trig is a plain start.

One thing read and not measured: two trigs on consecutive blocks fade twice, and the second fade block starts
again from 31/32 of the old sound. A sequencer track cannot do that; two MIDI note-ons inside 1.3 ms on a
VOICES 1 track could. F101's reorder (section 3) removes it at 0 bytes.

## 2. F100: a retrigger after left-out blocks replays one block of the old sound, with a step

**Severity: sound.** A click 0.67 ms before the note.

**The cause, named.** `perc.guard`'s after-run code fades in a voice's first block back after blocks it did not
run, except on a block that strikes it: "struck now: its attack as it is". That exception assumes a struck block
starts from silence. For the four machines that fade the old note first, the struck block of a sounding voice is
the old sound under the engine's falling ramp. The voice's state did not move while it was left out, so that
block starts at the level the sound had when it was cut, straight after silence.

**The smallest reproduction** (GUARD SAFE, K 1.28, TAIL 348,000, ENTRY 60,000, `009f09ce`): one track, struck on
block 2, a stock burst on blocks 28 and 29 (`--ebump 28:29:300000`: our entry at 300,000, past HARD 277,085), a
trig on block 30.

| machine | block 28 | block 29 | block 30 (the trig): step in, peak | the same scene, frame free: step in | before F96 (`93225f2b`): step in |
|---|---|---|---|---|---|
| STRATA | faded out (left out) | silent | **0.511**, 0.511 | 0.0014 | **0.000** (its silent strike block) |
| CONTOUR | faded out | silent | **0.433**, 0.433 | 0.0126 | 0.015 (the new note) |
| FASCIA, vibraphone | faded out | silent | **0.304**, 0.304 | 0.0109 | the same code, not run |
| ORGAN | faded out | silent | **0.067**, 0.067 | 0.0012 | the same code, not run |

The step is the old sound's level, 15 to 30 times the note's own slew. Two more rows on STRATA:

- The trig's own block left out (`--ebump 30:30:300000`): the trig is kept and struck on block 31, step 0.146
  (the note was lower by then).
- Left out for 19 blocks (`--ebump 10:28:300000`), the trig on block 30: step 0.158. The sound of 13 ms earlier
  comes back for one block.

**The other walk machines, same scene** (they do not fade first; the same exception applies to them):
LIGATURE 0.196 (its retrigger carries the sound on, so its struck block after a gap starts at full level too);
SPALL 0.038 (its retrigger in a free frame steps 0.053 by itself); JUNCTION KICK 0.021; SILT 0.0008.

**When a unit reaches it.** A sounding voice is left out without being stolen whenever the frame is short and no
RIFT note was struck lately (the steal counts only inside the strike-quiet window), or for one block before the
steal count is reached. Stock tracks filling the frame do exactly that. The next note on that track then clicks.
**Harness limit, said plainly:** every row above uses a forced burst. The one scene I ran without one (six STRATA
tracks retriggered together at ENTRY 150,000) stole its left-out voices first, and a stolen voice starts plain: no
step. I have not produced the click from a pattern alone.

**Scene that would hold it:** the rows above as a runner part: for FASCIA, ORGAN, STRATA and CONTOUR, one voice,
two left-out blocks, a trig; the step into the trig's block under twice the note's own slew.

## 3. F101: STRATA's and CONTOUR's waiting note is not a struck note to the walk

**Severity: sound (timing).** The note comes late; nothing counts it.

With F96 the note starts on the block after its trig. That block carries no trig, so the walk treats the voice
as an ordinary sounding one: no strike floor, no KEPT, and the rest rule's hold applies.

**Reproduction** (GUARD SAFE, K 1.28, TAIL 348,000, ENTRY 60,000, `009f09ce`): one STRATA track struck on block
2, a trig on block 30, a stock burst on blocks 31 to 45 (`--ebump 31:45:300000 --nb 130`).

| block | what |
|---|---|
| 30 | the old sound fades; `pending` 111 |
| 31 to 45 | left out (the burst); `pending` 111 |
| 46 to 63 | **the frame is free (our part ends at 97,616) and the voice is still left out**; 33 blocks in a row |
| 64 | the note's strike block |
| 65 | first heard: **35 blocks, 23 ms, after its trig**; in a free frame it is heard on block 32 |

DROPS 0, KEPT 0 throughout. FASCIA has the same two-block shape and has rules for it (the strike struck again,
`STRIKE_LATE`'s bound and count); STRATA and CONTOUR have none.

**A fix, not built or measured.** (1) Both engines test `pending` before the trig word: a waiting note starts on
any block the voice runs (0 bytes; it also ends the double fade of section 1). (2) The fade block sets the slot's
KEPT bit, so the walk strikes the next block as it does a kept trig: its floor, KEEP_MAX, and a counted drop when
it cannot be kept. About five instructions an engine, 60 bytes for the two, less as one routine. With (2) the
velocity in STRATA's `pending` still stands. I would measure this next if it is wanted.

**Scene that would hold it:** the table's scene; the note heard within KEEP_MAX + 2 blocks of the burst's end,
or counted in DROPS.

## 4. Trial U: a struck block after a gap that is still the old sound is zeroed (+148 bytes)

`docs/audit/data/report48_trial_u.diff` (`perc/guard.py` only; `GAP_OLD`, on in the diff; **not for builds**). In
the after-run gap test, on a block that strikes the slot after a gap: if the voice's `pending` word is still set
after its run, the block was the old sound's fall; it is zeroed and the note strikes on the next block as it
would anyway. Every walk machine's word 1 is `pending`; only the four fade-first machines leave it set after a
struck block (FASCIA's deferred strike too, whose block is silent already).

Bytes: `fascia.asm` 162,106 to 162,254 of 162,560 (306 left). GUARD SAFE, the scene of section 2:

| machine | block 30 step in, tip | trial U | blocks that differ from the tip |
|---|---|---|---|
| STRATA | 0.511 | **0.000** | 30 only |
| CONTOUR | 0.433 | **0.000** | 30 only |
| FASCIA | 0.304 | **0.000** | 30 only |
| ORGAN | 0.067 | **0.000** | 30 only |
| STRATA, the trig's own block left out | 0.146 (block 31) | **0.000** | 31 only |
| STRATA, frame free | 0.0014 | 0.0014 | none: every sample equal |

Not run on it: any runner step (`strata`, `contour`, `fascia`, `fretrig`, `fkeep`, `fcut`, `jorgan`, `lsoak`),
OFF, LOOSE, VOICES above 1. LIGATURE is not covered: its struck block after a gap would need the fade-in itself,
which softens a fresh attack by 0.67 ms; I leave that as a question.

A cheaper form at the engines (skip the fade when the slot did not run the block before, `AT[t] + 1 != BLOCKS`)
would also start the note one block sooner; I did not build it. It would cost about the same bytes in four
places and needs a gap input in each model.

## 5. Standing asks, limits, next

- **Standing ask 1:** nothing here has held on a unit; DN2 mk2 has none of these four machines. Nothing to carry.
- **Standing ask 2:** the ledger was updated by QA at 09:17 today; I did not re-read it this pass (time).
- **Standing ask 3:** no soak this pass.
- **Harness limits:** forced bursts (section 2's note); one voice at default knobs; the track's own buffer as the
  walk leaves it, before the filter and AMP.
- **My own slips this pass:** trial U's first build zeroed the fade block of every retrigger, gap or not (I had
  left out the gap test); the free-frame row caught it, the rows above are from the corrected build, the first
  build's rows are not used. A wait loop of mine ran past its time once with nothing lost.
- **Not done:** OFF and LOOSE; a pattern-only reproduction of F100; F101's fix built; trial U's runner steps;
  the HEADROOM tools and `ec1ebba7` read (not ports of my findings); report 47's open list (trial T's steps,
  step 2 assembled, STRATA over a held voice at the edge); direction 4.
- Findings F1 to F99 decided; F100 and F101 new (backlog 2).
- **Next pass:** whatever answers this. If U is wanted: its runner steps, OFF, LOOSE. F101's fix built and
  measured. A pattern-only scene for F100 (a held FASCIA note beside stock load at ENTRY 150,000 to 222,000,
  retriggered each step).

# 2026-12-20, afternoon: forty-ninth report (LIGATURE out of the build checked; F102, a saved LIGATURE track is handed to stock's FM Tone engine, and the new `ligoff` scene cannot tell; trial V, one table, 0 bytes of code; F100 and trial U at LOOSE and OFF on the new tree)

The scheduled 13:47 ET firing, no message. New since report 48 (`009f09ce`): `e0a1e2a6` (LIGATURE's sample-loop
leaf), `63ce1247` (the hostile-player bench), `8e3c7911` (VERSION 0.62-t6), `5a16925c`, `946dac1e` (HEADROOM
RESULTS), and on `wip/lig-off` `c6ad2c18`, `24cac9cc`, `535afcba` (**LIGATURE out of the build**, for 0.62-t7).
v0.62-t4 was published at 12:15. `TAKEN-stability.md` is unchanged (F100 and F101 not decided yet); no project
reply; no question put to me.

The commit on every table is **`535afcba`** (the tip of `wip/lig-off`) unless a row says otherwise. GUARD is named
on every table. Section 1's scenes have the frame free (K 1, no ENTRY, no TAIL: the runner's own `ligoff` and
`stock` clocks), where the GUARD setting changes nothing; section 3 is K 1.28, TAIL 348,000, ENTRY 60,000 at
**SAFE, LOOSE and OFF**. Rows: `docs/audit/data/r49_ligoff_rows.txt`, `r49_gap_rows.txt`. Nothing here ran on a
unit. **No unit risk found.**

## 0. In short, and my own earlier statements corrected

- Nothing to withdraw from report 48. Its "not done: OFF and LOOSE" is done here for F100 and trial U.
- **(a) LIGATURE out of the build (`c6ad2c18`, `24cac9cc`) read and measured.** The walk, the link's tables, MACHINE
  SEL and the pages are consistent with each other. A FASCIA track beside two type-21 tracks keeps its peak
  (0.06895 with them struck on one trigger word or on all four; the commit's own bit-for-bit check not repeated).
  A ringing FASCIA track whose type becomes 21 fades and goes silent within five blocks, close to a change to
  MIDI. One thing is not as the commit says: **F102**.
- **F102 (function; and a test gap).** With LIGATURE out, a saved LIGATURE track is not silenced on the DSP. The
  machine lookup answers FM Tone for type 21, so stock's FM Tone engine runs on that track with LIGATURE's knob
  words in its parameter slots: 11,200 instructions a block for the track, against 550 once the lookup keeps the
  silent slot. The commit, the code comment and the manual say such a track "plays nothing". The new `ligoff` scene
  reads "peak 0" there, but in the runner a plain FM Tone track also reads peak 0, so that check cannot fail.
  Whether the track is heard on a unit, and how loud, the runner cannot say. Section 1.
- **Trial V** (`docs/audit/data/report49_trial_v.diff`: `dsp.lookup16`, one condition; **0 bytes of DSP code**, three
  table words change: types 21, 23, 24). A type-21 track then costs what a MIDI track costs plus the walk's look at
  the slot, FM Tone and FASCIA tracks are unchanged to the instruction, the saved-project scene reads as on the
  tip and the mid-note change reads exactly as a change to MIDI. Section 2.
- **F100 is the same at LOOSE and at OFF** (step 0.511 STRATA, 0.304 FASCIA: a block that starts past HARD is left
  out on every setting), and **trial U removes it on all three**. U applies unchanged on `535afcba` and is
  136,086 of 162,560 bytes there: with LIGATURE out its 148 bytes are no longer a third of the room. Section 3.
- The hostile-player bench plays at K 1 with the frame free: nothing is ever left out, so F99, F100 and F101 are
  outside its reach as it stands. Section 4.

## 1. F102: a saved LIGATURE track runs stock's FM Tone engine while LIGATURE is out

**Severity: function** (a removed machine's tracks are expected to make a sound nobody chose, and cost frame
time), **and a test gap** (the scene written to hold "silent" passes either way). Not a unit risk by anything
measured: every block returned and every buffer was finite in all runs.

**The cause, named.** `waverider/dsp.py`, `lookup16()`: a type reads `SMP_ENGINE_SLOT` (the slot whose stock path
renders nothing; our programs fill the buffer) only if it is in `SMP_TYPES`, `MNM_TYPES` or `FASCIA_TYPES`; "any
other type reads 0 (FM Tone)". `c6ad2c18` took 21 out of `FASCIA_TYPES`, so entry 21 went from 5 to 0. That is the
rule written for DN2 mk2's PERC and Monomachine sounds ("loads as FM Tone, as stock loads any type it lacks"), and
PLATEAU's 24 and THOLET's 23 have read 0 the same way since v0.21 and v0.17. For those nobody has a saved track.
For LIGATURE testers do.

What the ColdFire does is as the commit says and I did not re-run it: a project's track keeps type 21 (the gate's
`ligload` pokes exactly that), its pages name nothing, a trig is taken; only the stored-sound LOAD turns 21 into
FM Tone.

**Measured** (the runner's own `stock` scene, frame free, 24 blocks: track 0 MIDI, track 1 WaveTone, track 3 FM
Drum, track 4 Swarmer, and **track 2 holding FM Tone's default sound under the type in the row**; every track
struck on blocks 1 and 20 with all four trigger words, as `step_stock` strikes them):

| track 2's type | instructions over the 24 blocks, `535afcba` | over a MIDI track, a block | trial V | over a MIDI track, a block |
|---|---|---|---|---|
| 4, MIDI (nothing rendered) | 4,724,539 | 0 | not run | |
| 0, FM Tone | 4,980,468 | 10,664 | 4,980,468 | 10,664 |
| **21, LIGATURE (out)** | **4,993,726** | **11,216** | **4,737,709** | **549** |
| 24, PLATEAU (out since v0.21) | 4,993,798 | 11,219 | 4,737,781 | 552 |
| 1, WaveTone | 4,928,896 | 8,515 | not run | |
| 18, FASCIA (struck) | 7,558,056 | 118,063 | 7,558,056 | 118,063 |

On the tip a type-21 track costs FM Tone's engine plus the walk's look at the slot. At the unit's K 1.28 that is
about 14,400 cycles a block for each saved LIGATURE track, sounding or not.

With LIGATURE's knob words on track 2 in place of FM Tone's defaults (eight seeded sets, each knob 0 to 127): every
block returns, every buffer finite, and the run's instructions move between 4,977,035 and 4,993,601 with the
words. So the engine reads them as its own parameters.

**Why `ligoff` passes all the same (a harness limit, said plainly).** In the runner's `stock` scene the FM Tone,
WaveTone and FM Drum tracks all read peak 0 over 40 blocks; only the Swarmer is heard (0.0154, from block 2). I do
not know why the runner's FM Tone is silent; it is so with type 0 as with type 21, with one trigger word or four.
So "the type-21 tracks silent (peak 0)" holds in the runner whether the DSP silences the track or plays FM Tone on
it. `ligoff` also sets only word 34 of a note's four trigger words; with all four its rows are the same here
(peak 0, FASCIA's 0.06895 unchanged), for the reason just given.

**What a unit would do, as far as this goes.** The DSP's record for the track says FM Tone and the frame carries
the note, the velocity and the track's own amp, filter and level, so I expect an FM Tone note on each trig, its
SYN parameters being whatever LIGATURE's knobs left in those slots. I cannot hear it here and cannot say how loud.
It is one line for the owner or a tester on 0.62-t7: a saved LIGATURE track, a trig, silence or a tone (his to-do
doc, item 28).

**Scene that would hold it** (either one, in `ligoff`): the DSP record's machine word (+0x1b4) of a type-21 track
reads `SMP_ENGINE_SLOT`, as the `map` step reads it for its own type; or the run's instructions with the two
type-21 tracks stay within 1,000 a block and a track of the same run with those tracks on MIDI.

**Until it is decided:** 0.62-t7's notes and the manual's box should not promise silence for a saved LIGATURE
track on the strength of `ligoff`.

## 2. Trial V: a walk type that is out of the build keeps the silent slot (0 bytes of code)

`docs/audit/data/report49_trial_v.diff` (`waverider/dsp.py` only; **not for builds**): in `lookup16()`, on RIFT a
type at or above FASCIA's reads `SMP_ENGINE_SLOT` whether or not its program is in the build. The table's words for
21, 23 and 24 change from 0 to 5; nothing else in the image moves; no object is reassembled. The stock path for
slot 5 renders nothing, the walk's test of the type matches nothing and leaves the slot, and the sanitizer already
covers 18 to 29.

Measured on it (frame free; the GUARD setting changes nothing there):

- The table above: type 21 and 24 at 549 and 552 instructions a block over MIDI; FM Tone and FASCIA unchanged to
  the instruction.
- The runner's own `ligoff` frame (two type-21 tracks with LIGATURE's panel knobs and with one seeded set, struck
  with one trigger word and with four, a FASCIA pad beside them): type-21 peak 0, FASCIA's peak 0.06895 as on the
  tip, every buffer finite.
- A ringing FASCIA track whose type becomes 21 on block 8, then struck on blocks 12 and 20: every printed figure
  equal to the same change to MIDI (peak 0.00974 to 0.00287 on the change block, 0.00221 to 0.00186 over blocks 9
  to 12, 0.00001 on block 13; no stale block replayed). On the tip the type-21 rows differ from MIDI's from block 9
  on (0.00212 to 0.00174, then exactly 0 from block 13): a second sign that another engine has the slot there.

- The gate's own `ligoff` step on V: **PASS**, every check (the type-21 tracks peak 0, FASCIA equal to its model
  on 40 voice-blocks and bit for bit as alone; 129 s).

Not run on it: `stock`, `map`, the unit tests (`test_waverider_dsp` and
`test_fascia_coldfire` pin the entries for 0 to 5, the Monomachine's and FASCIA's, none of the three that change),
the memmap, and anything on the ColdFire.

The other way to close F102 is to keep FM Tone and say so: the notes then read "a saved LIGATURE track plays as an
FM Tone track until you pick another machine". That is a choice of wording and of what a tester hears, not of
safety; V is my suggestion because it matches what was written and gives the frame its 14,000 cycles a track back.

## 3. F100 and trial U at each GUARD setting, on `535afcba`

Report 48's scene: one voice struck on block 2, a stock burst on blocks 28 and 29 (`--ebump 28:29:300000`), a trig
on block 30. K 1.28, TAIL 348,000, ENTRY 60,000. The step into block 30:

| machine | GUARD | tip `535afcba` | trial U on `535afcba` |
|---|---|---|---|
| STRATA | SAFE | 0.511 | 0.000 |
| STRATA | LOOSE | 0.511 | 0.000 |
| STRATA | OFF | 0.511 | 0.000 |
| FASCIA, vibraphone | LOOSE | 0.304 | 0.000 |
| FASCIA, vibraphone | OFF | 0.304 | 0.000 |

(FASCIA at SAFE on the tip: 0.304 in report 48 at `009f09ce`; not rerun.) The burst starts our part past HARD, and
a block that starts past HARD is left out on every setting, so OFF is no workaround for this click. On U the
block after the trig is the tip's on all five rows (STRATA silent as its strike block is, FASCIA's first sample
-0.00485).

U's size on this tree: `fascia.asm` 135,938 to **136,086 of 162,560** bytes (26,474 free).

The runner's `fretrig` and `strata` steps on U (`535afcba` + the diff, assembled): **both PASS** (`fretrig` SAFE
and OFF, every note starts; `strata` every case bit-exact to the model, 764 s). Not run on U: `contour`, `fascia`,
`fkeep`, `fcut`, `jorgan`, `lsoak`.

**A pattern-only scene tried, and it is not a reproduction** (GUARD SAFE, `535afcba`, `audit_steal_held.py`: a
JUNCTION KICK every 16 blocks, a vibraphone on a second track struck on block 1 and again on block 34 with the
third kick; ENTRY 140,000, 150,000, 160,000; `docs/audit/data/r49_same_step_rows.txt`): the vibraphone is never
left out (0 holes on all three; the kick is the one that waits, 1 or 2 blocks late from 150,000), so no step.
Every F100 row still rests on a forced burst.

## 4. The other new commits

- `e0a1e2a6` (LIGATURE's leaf): not a port of a finding, and out of the build since `c6ad2c18`. Not measured.
- `5a16925c`, `8e3c7911`: a test's control and the version. Read, nothing against them.
- `63ce1247`, the hostile-player bench: read, not run (it is the laptop's). It plays through `lsoak` at K 1 with
  the frame free, where no voice is ever left out. **Test gap, no measurement:** the faults of the last four
  reports (F99's bands, F100, F101) all need left-out blocks, so its seeds cannot reach them. Its model-equality
  check cannot hold under a tight frame, but 1-A's musical check can: the same seeded sessions at K 1.28, TAIL
  348,000 and an ENTRY in the 150,000 to 222,000 range, judged by `musical_check.py`, would put that whole class in
  front of the shrinker.

## 5. Standing asks, limits, next

- **Standing ask 1:** nothing here has held on a unit. If V is taken: DN2 mk2 has the same `lookup16` rule and, as
  far as I know, no machine of its own out of the build with saved tracks; nothing to carry.
- **Standing ask 2:** the ledger is unchanged since 09:17 today. Its one RIFT row still "no answer found" is the
  2026-12-05 L2 tables handoff (older; flagged before).
- **Standing ask 3:** no soak this pass.
- **Harness limits:** the runner's FM Tone, WaveTone and FM Drum are silent in its own stock scene, so nothing
  here says what a type-21 track sounds like; section 1 rests on instruction counts. Section 3 uses a forced
  burst, as report 48 did.
- **My own slips this pass:** my first two scenes took a silent FM Tone control for proof that the scene was
  wrong and cost two runs before I went to the runner's own stock scene and counted instructions instead. The
  first run was stopped by me (my own process) after five of twelve cells.
- **Not done:** `stock` and `map` on V; a pattern-only reproduction of F100 (one scene tried, section 3); F101's fix built; report 47's open
  list (trial T's steps, step 2 assembled, STRATA over a held voice at the edge); direction 4.
- Findings F1 to F99 decided; F100, F101 and F102 open (backlog 3).
- **Next pass:** whatever answers this (V's steps if wanted; U's remaining steps; F101's fix built). Then a
  pattern-only scene for F100, then report 47's list, then direction 4.

# 2026-12-20, late afternoon: fiftieth report (the DSP's build identity `a9597f55` checked: it answers as written, and 0.62-t4's DSP gives the box; F103, four of its eight words lie on the buffer directory; F104, what the gate and the unit check cannot tell; trial W, one constant, 0 bytes of code; a stale length register tried as the other cause of the silent FASCIA: it does not single out FASCIA)

A firing at 16:22 ET, the minute `bdb06d2b` landed on `wip/lig-off`; no message. New since `535afcba`: `a9597f55`
(the identity and the POWER OFF AND ON box), `bdb06d2b` (VERSION 0.62-t7). `TAKEN-stability.md` unchanged; no
project reply; no question put to me. Backlog 3 at the start (F100, F101, F102).

**Every figure here: tip `bdb06d2b`, GUARD SAFE (the runner's default), the frame free.** The guard plays no part
in any of it (no note is refused or left out in these scenes), so OFF was not run. Nothing here is a unit risk.

**No correction to report 49.**

## 1. (a) `a9597f55`, the identity: read and measured

What was checked, and how:

| check | result |
|---|---|
| `test_waverider_dsp.py` (`dsp_id`, `ddr_spans`) | 2 passed |
| the runner's `dspid` | PASS: `0x19bf1a1a 0x4faccd0c`, the control's words give others |
| the runner's `warmflash` (rand, 306,014 words stale) | PASS: track 0 equals the control from block 24 |
| the committed ColdFire chunk (`waverider_code.json`, `c_chunk`) | holds `19bf1a1a` and `4faccd0c` once each: the sums this container computes from the tree. The identity is the same on another machine, and the chunk is current |
| the DSP's answer, timing (`audit_dspid.py`, new) | the command poked at block 1's dispatch, the sequence and sums in the reply after block 2. link.c waits 1,500 periods |
| a partial answer | not possible: the reply's word 14 is `vdone`, set to the command's sequence only when the range is summed (`verify_step`); the command clears it. One verdict from one read is safe |
| the RAM check's areas | 143 MB and 399 MB into the pool: they do not touch the directory page |
| **0.62-t4's DSP** (`52d57336`, no identity in its image), asked the same question | answers in the same block; sums `0, 0` with the page as its image loads it, `0x8a000010 0xc6000050` after a take in buffer 8. **Either way link.c's verdict is 3: the box.** So if the update's restart does leave t4's DSP running, 0.62-t7 will say so |

So the check does what the commit says. The rest of this report is what it does not cover.

## 2. F103 (function, latent; no effect measured on this build): four of the identity's eight words lie on BOUNCE's buffer directory

`dsp.DSP_ID_OFF` is `CMD_OFFSET - 0x40` = `0xec0`, and its assert reads "after LIBID's 128 words (to 0xe20)".
LIBID has 123 words (`REC_FIRST`, to `0xe0c`), and the buffer directory follows it: `machines.BUF_DIR = 0xe10`,
16 halves of 12 bytes, **to `0xed0`** (its own comment: ".. 0xECF"). So:

| identity word | pool offset | is also |
|---|---|---|
| 0 | `0xec0` | half 14's steps word (buffer 8, half A) |
| 1, 2, 3 | `0xec4`, `0xec8`, `0xecc` | half 15's whole entry: address, frames, steps (buffer 8, half B) |
| 4 to 7 | `0xed0` to `0xedf` | nothing |

The DSP reads and writes that directory itself (`sampler/program.py`: `buf_entry` at a note, `buf_dest` at ARM).

What follows from it, each checked:

- **This build's half-15 entry is `address 0x03b994b2, frames 0x7cb7c5ef`.** `entry_check` refuses it (the
  address is below the pool), so a voice on it plays empty. Read from the code, not played. The words are a hash:
  a build whose word 1 falls inside the pool and whose word 2 is a frame count that fits would be trusted, and
  the voice would play pool memory as a take. About 1 build in 400 by the ranges. The ColdFire points a voice at
  a half only after a take (`rt_samp`), and the link's first load sends the page's `0 .. 0xf00` from its own
  copy, so the window is the first seconds after power-on and needs a SAMP word no knob reaches. Small, but it is
  a build lottery.
- **A take into buffer 8 writes over the identity** (measured, `audit_dspid.py`): the identity, then ARM's entry
  for half 15: sums `0xd5c6e911 0x8ba8e88c`; for half 14: `0x7e862703 0x75e53454`. Both read as verdict 3. link.c
  asks once, before the recorder is on (`rt_on` needs `smp_booted == 2`), so today no take can come first. Any
  later use of the identity (asking again, a FUNC line, a test on a played unit) would give a false box.
- The link's first directory load zeroes all eight words on the DSP in any case (the range `0 .. CMD_OFFSET`).
  Fine for one question at power-on; the same caveat for any later one.

**Trial W (built in a scratch worktree, measured; `docs/audit/data/report50_trial_w.diff`): one constant, 0 bytes
of DSP code.** `DSP_ID_OFF = CMD_OFFSET - 0x30` (`0xed0 .. 0xeef`, the 48 free bytes between the buffer
directory and the command block; no constant in `machines.py`, `dsp.py` or `link.c` names that span), and the
assert against `BUF_DIR + BUF_HALVES * BUF_ENTRY`.

| | tip (`0xec0`) | trial W (`0xed0`) |
|---|---|---|
| the build's sums | `0x19bf1a1a 0x4faccd0c` | the same (the hash leaves its own 32 bytes out) |
| the identity alone | verdict 2 | verdict 2 |
| the identity, then a take in half 15 | verdict 3 | verdict 2 |
| the identity, then a take in half 14 | verdict 3 | verdict 2 |
| the two unit tests | pass | pass |

Only `WR_DSP_ID_OFF` changes in the ColdFire chunk, so it must be regenerated; the DSP image's bytes move by 16.
Not run on W: the runner's `dspid` and `bounce` steps, the gate's `dspold`. The scene that would hold it: `dspid`
with a take armed into half 15 before the question, the answer still the build's.

## 3. F104 (test gap, and the unit check's reading): what the box cannot say

1. **The runner's `dspid` pokes the identity itself** ("the harness's test pool wrote over the directory page").
   It proves the DSP sums eight words; that the booted image holds them is left to the unit test's static read
   of `ddr_spans()`. No step asks a DSP started from the built file. The static pieces all agree here (section
   1), so this is a gap, not a fault. A scene that would close it: `dspid` without the poke, on an init whose
   directory page is the image's.
2. **"No box" on the unit has four meanings.** `smp_dsp_id` 2 (this build's DSP: the hypothesis is wrong),
   4 (no answer in a second, or the RAM check timed out), 0 or 1 (never asked, still waiting). Only 3 draws
   anything. The owner's check of 0.62-t7 is "flash over t4, look at a FASCIA page before powering off". If
   FASCIA is silent and there is no box, the build session cannot tell 2 from 4. **Suggestion, ColdFire only, 0
   DSP bytes:** show `smp_dsp_id` as a digit on RIFT SETTINGS' FUNC line (it already carries debug figures), so
   one photo settles it.
3. **Stock to RIFT shows nothing.** If the hypothesis is right, a first install from stock leaves stock's DSP
   running. It answers neither the RAM check nor CMD_VERIFY, `ram_timed` gives 4, and every RIFT machine is
   silent with no box. That is the most common first flash. `ram_timed` is itself the sign that no RIFT DSP is
   there; the box (or a second wording) on 4-by-timeout would cover it. The cost of being wrong is a notice on a
   unit whose link is dead anyway. The build session's call; the commit chose "nothing shown" on purpose.

## 4. Direction 3, the silent FASCIA: a stale length register tried as the other cause

`warmflash` leaves memory stale and starts from the runner's snapshot, whose core registers are a cold start's.
RIFT's walk (`fascia.asm`) reads through I0 to I5 and I12 and never writes their L registers; SMEAR and the
routes save, zero and restore the ones they use. The emulator's own notes (digikit,
`docs/findings/06-sharc-engine-and-startup.md`, `sharcwriters.py`) say stock turns circular addressing on at
startup and never off, that the only L0 to L3 writes they found in stock are loads in a context restore, and that
the manual documents no reset value for the I, M, L and B registers. So a DSP restarted without a full core
reset could hold a non-zero L.

`audit_warm_regs.py` (new): one L register set to `0x40` before block 0, the scene beside a control.

| stale register | the FASCIA scene (vibraphone, track 0) | the runner's stock scene |
|---|---|---|
| L0 | **stock's own code stops in block 0** (`0x1c22d9`) | not run |
| L1 | every block returns; **FASCIA silent** (peaks 0, 0; control 0.0089, 0.0093) | **the stock tracks silent too** (0, 0; control 0.0134, 0.0070) |
| L2 | the control, sample for sample | not run |
| L3 | FASCIA six times quieter and changed (0.0015, 0.0044) | the stock tracks changed and louder (0.026, 0.029) |
| L4, L5, L12 | the control, sample for sample | not run |

`0x4000` in L1 and L3 gives the same FASCIA rows. In every row the register still held the stale value at the
walk's hook in block 1 and to the end: nothing in stock or RIFT clears it.

**Reading.** A stale L1 or L3 does not single out FASCIA: stock's machines go silent or wrong with it. So it fits
the unit only if, after that update, the FM and sample tracks were silent or wrong as well. If they played
normally, this is ruled out (by the emulator). That is one question for the owner; it is in his to-do doc.
**Harness limits:** the value a real unit would hold is unknown; the emulator wraps as its reading of the manual
says, not as a unit was measured to; two scenes, 40 blocks each.

Whatever the cause turns out to be, the table shows a cheap hardening: the walk's entry could zero the L
registers it reads through (seven instructions, about 28 bytes; SMEAR and the routes already do it for theirs).
I do not propose it now: stock would still break with the same stale register, so it would hide one symptom
only.

## 5. Standing asks, limits, next

- **Standing ask 1:** nothing here has held on a unit. DN2 mk2 has no identity check; if 0.62-t7's box appears
  on the owner's unit, the check is worth a handoff then, not before.
- **Standing ask 2:** the ledger is unchanged since 09:17 today.
- **Standing ask 3:** no soak this pass.
- **My own slips this pass:** one shell loop ran past its limit and was stopped (my own process); its two rows
  were run again. My first identity script took single cases only; the identity-then-take rows needed a second
  version.
- **Not done:** W's runner and gate steps; the stock scene for L2, L4, L5, L12; other RIFT machines under a
  stale L; the ColdFire side run in an emulator (none in this bench: link.c and smp_page.c were read only);
  reports 47 to 49's open lists; direction 4.
- Findings F1 to F99 decided; F100 to F104 open (backlog 5).
- **Next pass:** whatever answers this; 0.62-t7's unit result when it comes (the box, or not). Then a
  pattern-only scene for F100, report 47's list, direction 4.


# 2026-12-20, evening: fifty-first report (the F102 / F103 / F104.2 port `c9a507fd` checked: right; the owner's "FASCIA voice dropped while turning FORM, silent until the machine was cleared" reproduced in the runner with the clock scaled: F105, a cut strike's record outlives the knob that caused it, 12 trigs silent on SAFE after FORM is back, and FORM is not in the panel fingerprint; on OFF the strike is retried and cut on every block; F106, 0.62-t8's "--" on SILT's QUAL and DIST is wrong in three of four MODEs)

A firing at 18:10 ET, a minute after `ae3f8123` landed on `wip/t8`; no message text. New since `bdb06d2b`:
`c9a507fd` (my F103, F102, F104.2 into 0.62-t7), `675f9fd0` (`TAKEN-stability.md`: reports 49 and 50 decided),
`2c4952f3` (SILT's "--"), `9f1090ef` (VERSION 0.62-t8), `ae3f8123` (HEADROOM, a host renderer: not read). No
project reply; no question put to me. Backlog at the start: 2 open (F100, F101), 2 deferred with a decision
(F104.1, F104.3). The bench's inbox holds a unit report of 14:43 ET that no pass of mine had taken up
(`HANDOFF-owner-to-rift-fascia-voice-dead-after-form-2026-12-20.md`): direction 2 and 3 at once, so it took the
pass.

**Every figure here: tip `ae3f8123` (0.62-t8). The GUARD setting is named on every table.** Nothing here is a
unit risk: every block in every scene ended at least 28,900 cycles before P - TAIL.

**No correction to report 50.**

## 1. (a) `c9a507fd`: the three ports, read and measured (GUARD SAFE, the frame free; the guard plays no part)

| what | how | result |
|---|---|---|
| F103, the identity at 0xed0 | the runner's `dspid` on the tip; my `audit_dspid.py --off 0xed0` with a take armed into buffer halves 14 and 15 | `dspid` 4 of 4 PASS, the new row included. Takes into halves 14 and 15 no longer reach the identity: `id+take14` and `id+take15` answer this build's sums (`0x135e8e3e 0x0c37f60e`), verdict 2; report 50's rows gave verdict 3. The offset reaches the ColdFire only as `WR_DSP_ID_OFF`, generated by `cpage.py` from `dsp.DSP_ID_OFF`: no second copy to drift |
| F102, type 21 keeps the silent slot | `ligoff` on the tip; `test_waverider_dsp.py` | `ligoff` PASS with its new row (the slot is 5); `test_waverider_dsp.py` and `test_silt_machines.py`: 25 passed, 9 skipped here |
| F104.2, FUNC shows `DSP ID n` unless 2 | read | Does what it says. One thing to know: the line takes the place of `D .. W .. T ../..K`, and 4 is final until power-off (`dsp_id_check` returns at once for 2 and above). A unit whose DSP answered late (more than a second) or whose RAM check timed out, but which runs this build and reports its timing, shows `DSP ID 4` there for the whole session and never the guard's counters. No such unit is known; if one photo ever shows `DSP ID 4` over a FUNC line whose first two rows are alive (TRK, LIM, ENT moving), that is this case and not "no answer" |

Nothing against the port. `r51_port_steps_rows.txt`.

## 2. F105 (sound, player-facing; SAFE, LOOSE and OFF each in its own way; no unit risk): a FASCIA strike the deadline cut leaves a record that outlives the knob that caused it

**The unit report** (0.62-t4, power-cycled; one FASCIA track, VOICES 1, BODA CHIME, BODB GLASS; page 3 reads
0, 78, +18, 0 / 0, 5, 127, 0): the voice dropped out while FORM was turned and no later trig sounded until the
track's machine was cleared. The FUNC photo, taken afterwards: GUARD OFF, `TRK 233K LIM 240K LO 235K`,
`ENT 20K WST -58K DRP 0`, `D 999 W 0 T 349/329K`.

**What the photo says by itself.** W 0: no voice was wiped, so not a non-finite state. DRP 0: no note refused.
D at its ceiling: on OFF a note is cut once, so 999 cuts means a cut on every block, not one a trig. TRK is the
slot's cost word, and on a cut block that word holds what the voice ran before the cut (`guard.DEAD_RAN`), which
is the distance to the line, not the patch's cost: 233K beside LIM 240K reads as "cut at the line", and section
2.2 shows the same word in the runner.

### 2.1 The harness limit, first

At the unit's figures (K 1.28, TAIL 348,000, ENTRY 20,000) this patch, as far as the photos give it, does not
come near the line in the runner. **GUARD OFF:**

| panel (over the vibraphone's: BODA 64, BODB 83, SHIFT 82, SIDE 0, FOLD 5, LPG 127, XMOD 111) | cost a ring block | its strike record | worst end | the line |
|---|---|---|---|---|
| FORM 0 | 80,600 | 123,100 | 181,118 | 277,085 |
| FORM 78 | 85,500 | 128,470 | 186,439 | 277,085 |
| FORM 78, notes 24, 36, 48, 96 | 85,500 to 85,900 | 128,470 | 186,442 | 277,085 |
| FORM 0, then 78 from block 13 (the knob moved in a held note) | 80,600, then 85,900 | 123,150, then 128,470 | 186,439 | 277,085 |

No block is cut, the knob's move costs nothing extra on its own block, and the pitch does not matter. One more
knob at a time on top (17 of 41 cases run before I stopped the sweep for time, `r51_form_knob_sweep.txt`): the
heaviest strike was TYPA at BOW, 153,100. So either pages 1 and 4 of his patch hold what I cannot read from the
photos (the values of page 2 are not shown either; pages 1 and 4 are illegible), or the unit pays about 1.6
times the runner's count for this split two-body patch (the runner's K is one factor for every instruction; the
calibration was made on other patches). **I cannot tell which from here, and say so:** the unit's line is at
240K where the runner's is at 277K, and the unit's strike must have ended past it.

### 2.2 The mechanism, with the clock scaled until the strike crosses the line (K 2.12)

K 2.12 is the scale at which FORM 0's strike ends just under the line (FORM 0's strike record 203,960, FORM
78's 212,780; at K 1.93 and 2.02 nothing is cut, at K 3.3 FORM 0 does not fit either and nothing ever sounds).
The scene: a trig every 8 blocks from block 2; FORM 0; FORM 78 from block 13; FORM 0 again from block 29.
`audit_post.py --panel ...,FORM=0 --panel2 ...,FORM=78 --swap 13 --back 29 --k 2.12 --tail 348000 --entries 20000`.

| GUARD | heard, by block (h heard, . silent; trigs at 2, 10, 18, 26, 34, 42) | blocks cut | notes started |
|---|---|---|---|
| **SAFE** | `..hhhhhhhhhhhhhhhhh...........................` | 1 (block 19) | 3 of 6 |
| LOOSE | the same row | 1 | 3 of 6 |
| **OFF** | `..hhhhhhhhhhhhhhhhh.......h..hhhhhhhhhhhhhhhhh` | 9 (19 to 25, 27, 28) | 6 of 6 |

**On OFF** the strike that does not fit is not ended: it is **entered again and cut again on every block**
(blocks 20 to 25 each: first check at 168,730, cut at 280,198, end 288,629, identical), silent, KILLS one a
block, the slot's cost word 213,211 (what it ran to the cut). That is the photo: D at 999 within a second, TRK
at the distance to the line, DRP 0, a track that makes no sound. It costs the frame up to the line on every
block for as long as it lasts (WST below 0 on the unit; 28,900 cycles inside P - TAIL here). It holds no
record: **on the block FORM went back (29) the waiting strike completed and the note sounded, without a new
trig.** So on OFF the track is silent exactly as long as the knob stays where the strike does not fit, and
clearing the machine "fixed" it by putting the vibraphone's panel back.

**On SAFE and LOOSE** the strike is cut once (block 19), and then the patch is refused, silent, as F61's fix
intends (`FSTRIKE_SAME`, `FSTRIKE_SAME_WHOLE`: the patch the slot was last cut on is asked at least its last
WHOLE). **But FORM back at 0 does not bring it back.** The 200-block run, the slot's WHOLE at each trig:

| trig at block | 26 | 34 | 42 | 50 | ... | 122 | 130 | 138 |
|---|---|---|---|---|---|---|---|---|
| WHOLE asked | 208,269 | 207,456 | 206,646 | 205,839 | (0.39 % less a trig) | 198,719 | 197,943 | 133,594 |
| the note | refused | refused | refused | refused | refused | refused | **starts** | plays |

**Twelve trigs in a row are refused after the knob is back where the patch played a moment before** (blocks
34 to 122; FORM has been 0 since 29; the trig at 26 was refused with FORM still up). Two things make it so:

1. **FORM is not in the panel's fingerprint** (`fascia.program.FP_CHOICES` TYPA, TYPB, BODA, BODB, CTYP, XMOD
   and `FP_ONS` DUST, TZFM, CLIK, FDBK, BUZZ, WATR as on or off). FORM moves this patch's strike by 4.4 %
   (123,100 to 128,470 at K 1.28); HARD at 127 by -2.3 %. To the guard FORM 78 and FORM 0 are the same patch,
   so the cut one's WHOLE stands for both.
2. **That WHOLE falls only on blocks with a trig** once seven blocks have passed (213,214 at the cut; 0.39 % a
   block to block 26; from then on 208,269 on every block without a trig, and 0.39 % less at each trig). It is
   direction 2's class, a word that falls only when the slot is asked: with no trig it never falls, and with
   trigs it needs as many as the gap is wide. Here the gap was 5 %: 12 trigs. On a unit where the cut figure
   is further above what fits, more; a player who gives up after a bar and clears the machine sees a dead
   track.

The owner's photo shows OFF; whether the unit was on OFF when it happened or was switched afterwards is not in
the report. Either way the two rows above are what each setting does.

### 2.3 What would fix it (sizes estimated, **nothing built this pass**; the image room is yours to check)

| | change | DSP bytes (estimate) | what it does to F61 |
|---|---|---|---|
| **A** | the same-patch WHOLE eased on every block the slot is silent (as it already is for the first seven), not only at trigs | 0 to 12 (a test removed or moved; I have not found the line that stops the easing at block 26, so this is the least certain) | a patch that truly does not fit is tried again after about a dozen silent blocks: one tick, then refused again. Today it is tried again after about a dozen trigs, so the tick is already there, only rarer |
| **B** | FORM's top two bits (and HARD's, if wanted) into the fingerprint: 30 of its 32 bits are used, the leaf `fpw` is there | about 40 | none for an LFO inside a quarter of FORM's range; an LFO across a quarter makes "a different patch" on those trigs (tried on its own strike record, the bell-after-the-snare rule) |
| **C** | on OFF: a strike cut at the line is ended, not kept waiting (one cut a note, as SAFE), or is given the block after with nothing else of its own to do | not sized | OFF only; today's every-block retry is also what lets the note sound the moment it fits, so this is a choice, not a clear gain |

A and B answer different halves (A: the word falls without being asked; B: the knob that changed the weight is
seen); B alone should turn the 12 trigs into none in this scene (the next trig after FORM is back is a different
patch, asked its own record 203,960, which fits). **The scene that holds it** is the handoff's `fformkill`,
with one addition it does not have: the runner under-counts this patch, so the scene must scale the clock (K
2.12 on this tree, or ENTRY raised until FORM 78's strike crosses and FORM 0's does not) and then assert, on
SAFE, "FORM back: the next trig sounds", and on OFF, "silent only while FORM is up". On the tip the SAFE half
fails (12 trigs), the OFF half passes.

Not done: the other knobs outside the fingerprint (DEC to VARY: the sweep stopped at MIX); LOOSE beyond the
46-block row; a held note (no trigs) while FORM is turned, on SAFE; A and B built.

## 3. F106 (function, the display; no unit risk; 0 bytes of DSP code): 0.62-t8's "--" on SILT is wrong for QUAL and DIST outside MODE SOLO

`2c4952f3` marks DIST and QUAL "--" on the SILT material at every GEST, and POS on SKIN and FLUID under BOW,
"checked on the models: renders bit-identical across the control's values". Checked here on SILT's live model
(the one the DSP equals), a 174-block note, the control at every option (five values for a knob), MODE at each
of its four (`scripts/audit_silt_inert_mode.py`, `r51_silt_mode_rows.txt`):

| MAT SILT, GEST BOW | MODE SOLO | MASS | MASS-8 | SWARM |
|---|---|---|---|---|
| QUAL (ECO, NORMAL, DEEP): largest difference between renders (the note's peak about 0.03) | 0 | **0.0229** | **0.0219** | **0.0392** |
| DIST (four options) | 0 | 0.000016 | 0.000069 | 0.000016 |
| POS on SKIN BOW, on FLUID BOW (five values) | 0 | 0 | 0 | 0 |

**QUAL changes the sound as much as the sound itself in MASS, MASS-8 and SWARM**, and the page says "--". DIST
changes it a little (54 to 69 dB under the note: audible or not, not "nothing"). The build's check and the
gate's `siltinert` both sit on the default panel, MODE SOLO, where both are inert; the mask is keyed on MAT and
GEST only. Also, from the wider sweep (`audit_silt_inert.py`: every MAT and GEST, the default panel and three
random ones; stopped by me for time after 26 of 40 cells, the POS cells run again alone): **POS on SKIN under
BOW changes the sound on two of the three random panels** (bit-different; I did not size it or find which
other knob makes it matter; the panels are in `r51_silt_inert_pos.txt`); on FLUID under BOW it held on all
four. In the sweep's SILT cells DIST and QUAL also failed to hold on at least one random panel; the partial
rows do not say which, so section 3's table is the evidence, not the sweep.

Fix, the display only: the mask keyed on MODE as well (QUAL and DIST "--" on the SILT material only at MODE
SOLO), and POS on SKIN BOW either sized and kept or dropped. The check that holds it is a unit test over the
model on random panels (this script is one), since `siltinert` reads one panel. t8 is in its pre-gate: this is
for before its gate, if you take it.

## 4. Standing asks, limits, next

- Standing asks: 1, nothing to carry (F105's class, a record that falls only when asked, is the one DN2 mk2
  named first; nothing new for them until A or B is built). 2, the ledger not re-read this pass. 3, no soak.
- Limits: the runner counts instructions at one K; section 2.1 is that limit and decides how far section 2 goes
  (the mechanism reproduced at K 2.12, not at the unit's 1.28). The photos give page 3 only. SILT's rows are
  the model's, not a DSP run (the DSP equals it by the gate's `silt` steps).
- My own slips: I started trial U's remaining runner steps (the tip + U, assembled)
  and stopped them (my own process) after one step when the unit report turned out to be untouched: no row
  from that run is used. Two sweeps stopped by me for time (my own processes): the knob sweep at 17 of 41, the
  SILT sweep at 26 of 40.
- Not done: U's steps; F101's fix built; reports 47 to 50's open lists; direction 4.
- Next pass: whatever answers this (A or B built and the scene; t8's mask); then the unread knobs of F105; U.

---

# 2026-12-20, night: fifty-second report (the probe `fformkill` `1e145507` checked: it reproduces the unit's silent FASCIA track once the clock is 4 % over the calibrated one, K 1.33, with the build session's own heavy panel, on OFF and on SAFE; F105 measured there; trial X built, FORM's quarter in the fingerprint, 44 bytes: no trig refused after the knob is back; trial Y, the existing `FSTRIKE_SAME_FALL`, ticks on every note and is not offered)

The scheduled 19:47 ET firing, no message. New since `ae3f8123`: `1e145507` (the runner probe `fformkill`) and
`f4c698b7` (`fprof`'s FPROF_PANEL), both on `wip/fform`; `TAKEN-stability.md` unchanged; no project reply; no
question put to me. Backlog at the start: 4 without a decision (F100, F101, F105, F106).

**Every figure here: tip `f4c698b7` (`wip/fform`, 0.62-t8's tree plus the two probe commits). The GUARD setting
is named on every table.** Nothing here is a unit risk: the latest end of any block in any run was 282,112
cycles, 35,555 inside P - TAIL (317,667 at TAIL 349,000).

**One thing of report 51 settled, not by me.** Its section 2.1 could not say whether the photos' unread pages
or the runner's clock explained why the patch came nowhere near the line. The build session's heavy values for
the unread controls answer it: with them the strike ends 185 cycles under the line at the calibrated clock
(below). The unread pages are enough; no 1.6-times clock error is needed. Section 2.2's mechanism stands, and
this report measures it at K 1.33 instead of 2.12.

## 1. (a) `1e145507` and `f4c698b7`

`f4c698b7` (FPROF_PANEL) was read, not run: it only lets `fprof` take a panel over `FFORM_PANEL`.

`1e145507`, `fformkill`, run as written with the heavy unknowns its message names. I took them as
`FFORM_EXTRA={"TYPA":50,"TYPB":120,"MIX":64,"FDBK":127,"BUZZ":127,"WATR":127,"VARY":127,"RING":64}` (BOW and
TZFM by their knob ranges); the run gives the commit's own figure, so the guess is the panel it used.

| GUARD | K | later notes | cuts (KILLS) | strike block ends (FORM 0 / FORM 78) | a ringing block ends |
|---|---|---|---|---|---|
| OFF | 1.28 | 10 of 10 | 0 | 269,941 / 275,815 | 232,300 |
| OFF | 1.30 | 10 of 10 | 0 | 273,847 / 279,812 | 235,600 |
| **SAFE** | 1.30 | 10 of 10 | 0 | 273,845 / 279,811 | 235,600 |
| OFF | **1.33** | **0 of 10** | 69 | 279,705 / cut (282,075) | 241,400 |
| **SAFE** | **1.33** | **0 of 10** | 2 | 279,703 / cut (282,071) | 241,400 |

TAIL 349,000, ENTRY 20,000, arm `sweep`; HARD (P - TAIL - P/16) is 276,000. `r52_fformkill_rows.txt`.

- **The commit's finding stands**: no state stays stuck. It is the same reading as report 51's: the cost, not
  a state.
- **The probe fails 4 % above the calibrated clock.** At K 1.33 the note at FORM 0 plays and no note at FORM
  78 ever does, on either setting. The build session's own figures put the unit about there: its `fprof` gives
  this panel 225K on the strike block where the unit's TRK read 233K. If those two are the same quantity the
  unit runs this patch 3.6 % dearer than K 1.28, which is K 1.326. I cannot check that they are the same
  quantity (the photo's TRK may be a cut block's run, as report 51 said), so this is a fit, not a proof.
- **Not reproduced:** the held note dropping while FORM is being turned. In every run the first note rings
  through the whole sweep; only the next strike fails.
- **Three notes on the probe itself.**
  1. Its "slot cost" column reads `guard.COST_SMP`, the sample slots' words: 0 on every block for a FASCIA
     track (it prints `slot cost max 0`). FASCIA's word is the walk layout's (`cost + 4 t`, as
     `audit_post.py` reads it).
  2. It prints `limit 317667`, which is P - TAIL. The line that ends the voice is HARD, 276,000. **A strike
     can end past HARD without being cut**: 279,812 at K 1.30 (3,812 past), on OFF and SAFE alike, and a cut
     block ends up to 6,112 past it. That is the reach of the deadline's last look for this patch; it stays
     35,555 inside P - TAIL.
  3. It has no arm in which FORM comes back, which is where SAFE and OFF differ (section 2).

## 2. F105 again, at K 1.33 with the heavy panel (sound, player-facing; no unit risk)

The same probe with one addition of mine, `FFORM_BACK=76`: FORM is 0 again from block 76 (in
`report52_trial_x.diff`). Trigs in the frames of blocks 50, 58, ... 122; four of them fall while FORM is 78, six
after it is back.

| tree | GUARD | heard by block from 44 (h heard, . silent) | cuts | of the six trigs after FORM is back |
|---|---|---|---|---|
| tip | **SAFE** | `hhhhhhh.......................................................hhhhhhhhhhhhhhhhhhhhhhhh` | 1 | **3 refused**, then 3 sound |
| tip | OFF | `hhhhhhh.......h.......h.......h.hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh` | 22 | 6 sound; the waiting strike completes on block 76 without a trig |
| **X** | **SAFE** | `hhhhhhh.........................hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh` | 1 | **6 sound**; the waiting note starts on block 76, as on OFF |
| Y | SAFE | `hhhhhhh........h.......h.......hhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhhh` | 3 | 6 sound, but see below |

What each setting does on the tip while FORM stays at 78 (the table of section 1, K 1.33):

- **OFF:** the strike is entered and cut on every block except a trig's own (69 cuts in 80 blocks). The track
  is silent and each of those blocks ends at 281,396: a silent voice takes 261,000 cycles of every block for as
  long as the knob stays there. This is the photo's D 999.
- **SAFE:** cut once, then refused; the frame is free again (blocks end at 59,000). It is tried once more at
  the eighth trig and cut (one tick, peak 0.011).

After FORM is back the tip on SAFE refuses three trigs here and twelve in report 51's scene. The count is the
gap between the cut WHOLE and what fits, at 0.39 % a trig, so it varies with the patch.

## 3. Trials (scratch worktree only; nothing committed to a firmware branch, nothing built for a unit)

**Trial X: FORM's quarter into the panel fingerprint** (report 51's option B, built).
`docs/audit/data/report52_trial_x.diff`, switch `AUD_FP_FORM=1`, off by default. Nine instructions at the end
of `panel_fp`: FORM's frame value through the existing leaf `fpw`, `>> 5`, at most 3, shifted in as bits 0 and
1 (the fingerprint goes from 30 bits to 32).

| | tip | X |
|---|---|---|
| `fascia.asm`, resolved | 31,074 instructions, 135,938 bytes | 31,083, **135,982 (+44)** |
| a trig block's cost | | +31 cycles |
| this report's scene, SAFE, K 1.33: trigs refused after FORM is back | 3 | **0** |
| report 51's scene, SAFE, K 2.12 (`--nb 80`): trigs refused after FORM is back | 12 | **0** (9 of 10 started, 1 block cut) |
| report 51's scene, OFF, K 2.12 | `..hhhhhhhhhhhhhhhhh.......h..hhhhhhhhhhhhhhhhh`, 9 cut | the same row, 9 cut |

`r52_trial_x_k212_rows.txt`. What X does not do, and what I did not run:

- A patch whose FORM stays where it does not fit is refused exactly as today. X only stops the refusal
  outliving the knob.
- It sees FORM only. HARD moves this strike by 2.3 % and is still outside; the knobs from DEC on are unread
  (report 51's sweep was not finished, and not resumed this pass).
- **Not run on X:** an LFO or a sound lock carrying FORM across a quarter line on a patch that does not fit.
  Each crossing makes "a different patch", tried at its own strike record, so I expect one cut try a crossing
  (a tick). The gate's `fsingle` PASSes on X (1,211 s, every check; added after the first push). No other gate step, no
  unit test, no memmap.

**Trial Y: `guard.FSTRIKE_SAME_FALL` on** (the switch that exists; +5 instructions, +22 bytes). After FORM is
back no trig is refused, but while FORM is at 78 every note is tried and cut again (cuts on blocks 51, 60, 68;
a heard block before each): the tick a note that F61's fix removed. Not offered; the comment beside the switch
is right.

**Report 51's option A** (the same-patch WHOLE eased on silent blocks too) is still not built. It is the
general answer (any knob, not FORM alone) and the one I know least about.

## 4. For the build session

- **Q1 (F105).** X (44 bytes, FORM only), A (general, unbuilt), or leave it: with the heavy patch the larger
  fact is that one voice's strike does not fit a free frame, which is HEADROOM's work, not the guard's.
- **Q2.** If `fformkill` becomes a gate step: it passes at K 1.28 by 185 cycles and fails at 1.33, so any
  engine change will move it across. A scene that holds F105 needs the clock chosen from the measured strike
  (FORM 0 fits, FORM 78 does not), then FORM back, then: on SAFE the first trig after it sounds; on OFF sound
  returns on that block. On the tip the SAFE half fails and the OFF half passes.
- The probe's cost column and its printed limit (section 1, notes 1 and 2).

## 5. Standing asks, limits, next

- Standing asks: 1, nothing to carry. 2, the ledger not re-read; a project doc dated 2026-12-19 from DN2 mk2 to
  RIFT on the kittito ports appeared at 18:54 ET, addressed to the build session; I did not read it. 3, no
  soak.
- Limits: the runner's one K for every instruction. K 1.33 is my choice of where the strike crosses, 4 % from
  the calibration; the unit's own figure for this patch is not known, and pages 1 and 4 of the patch are the
  build session's guesses, not the owner's values.
- My own slips: the first `fsingle` run on X was cut by my own ten-minute call limit and started again (my
  process). Background jobs in this container only advance while a command runs, which cost about ten minutes
  before I saw it.
- Not done: A built; X under an LFO; X on the other gate steps; the unread knobs; a held note on SAFE; trial
  U's steps; F101's fix; direction 4; F106 was not touched.
- Next pass: whatever answers Q1; X under a FORM LFO if X is of interest; then the unread knobs.

# 2026-12-21, after midnight: fifty-third report (`0717ff42` checked: the F105 port equals trial X, `fformkill` PASSes, FORM locked on alternate notes plays 5 of 5 where the control plays 2 of 5, and its price is a quiet tick a note when FORM moves between two quarters that do not fit; `70150431` checked: QUAL's "--" holds, F107: POS on FLUID under BOW is still wrong; F108: JUNCTION's MEM "--" is wrong on five types, HAT's PNCH and TOPO with PROBE up)

A firing at 23:45 ET, the minute `a8bf1c74` landed on `wip/t8`; no message text. New since `f4c698b7` /
`ae3f8123`: `0717ff42` (F105's trial X ported as `fascia.program.FP_FORM`; `fformkill` a gate part), `70150431`
(F106: SILT's "--" keyed on MODE and narrowed), `a8bf1c74` (`TAKEN-stability.md`: reports 51 and 52 decided);
no project reply; no question put to me. Backlog at the start: 2 (F100, F101, both "open, with stage 2").

**Every figure here: tip `a8bf1c74` (`wip/t8`, 0.62-t8's tree). The GUARD setting is named on every runner
table; the model-only tables do not involve the guard.** Nothing here is a unit risk: the latest end of our part
in any run was 282,112 cycles, 35,555 inside P - TAIL (317,667 at TAIL 349,000).

**Two corrections of my own.**
1. Report 51, section 3: "on FLUID under BOW it [POS] held". It was three panels. It does not hold (F107
   below). Withdrawn.
2. This pass's 00:50 early push said of HAT's eight marks "in level terms they are the same ... I would leave
   those marks". The band measure behind it is Hann-windowed and hides the first milliseconds, and it was the
   default panel only. Corrected in section 3: PNCH and TOPO are live once PROBE is up.

## 1. (a) `0717ff42`: the F105 port and `fformkill` as a gate part

The port is trial X to the instruction (the same ten lines in `panel_fp`, behind `FP_FORM`); `fascia.asm`
135,982 bytes of 162,560. `fformkill` as committed, run here:

| GUARD | notes after FORM is back | KILLS | our part's latest end | verdict |
|---|---|---|---|---|
| SAFE | 6 of 6 | 1 | 282,071 (HARD 276,001, P - TAIL 317,667) | PASS |
| OFF | 6 of 6 | 22 | 282,075 | PASS |

Two arms the commit does not have (scratch only: `docs/audit/data/report53_fformkill_arms.diff`, two
environment switches in the step; **GUARD SAFE** unless said; K 1.33, TAIL 349,000, ENTRY 20,000 as the step):

| arm | tip (`FP_FORM` on) | control (`FP_FORM` off, the tip's tree reassembled in a scratch worktree) |
|---|---|---|
| FORM locked on alternate notes: 0, 78, 0, 78 ... (ten notes, eight blocks apart) | the five FORM 0 notes: **5 of 5 start**; each FORM 78 note is entered and cut once (KILLS 5), latest end 282,073. OFF: 5 of 5, KILLS 34 | **2 of 5** (the notes at blocks 66, 82, 98 refused: the cut at FORM 78 is held against FORM 0), KILLS 2 |
| FORM alternating between two quarters that both do not fit: 100, 78, 100, 78 ... | **every note is entered and cut: one sounding block a note, peak 0.011 to 0.012** (the held note's peak 0.236: 26 dB under), KILLS 10, latest end 282,080 | cut once, then refused: one such block in the nine later notes, KILLS 2 |

- The first row is a gain I had not measured: a FORM lock no longer silences the track's other notes.
- The second row is X's price, and report 52 did not have it: a patch that does not fit, with FORM moving
  across a quarter line from trig to trig (an LFO on FORM), ticks quietly on every note where v0.61's rule
  (F61) made it silent after the first. Report 51's option A (the same-patch WHOLE eased on silent blocks) would
  not have this; it stays deferred, and I am not asking for a change.
- A scene for the second row, if wanted: the arm above, asserting "at most N sounding blocks after the first
  cut". The tip gives 9.
- `fformkill` as a gate part: K 1.33 is 4 % above the calibrated clock and the scene sits 185 cycles from the
  line at K 1.28 (report 52, Q2). An engine change that makes FORM 78's strike fit at K 1.33 turns the SAFE half
  into a pass that tests nothing. The control you printed (FP_FORM off: 3 of 6) is the guard against that only
  if it is run when the scene's numbers move.

## 2. (a) `70150431`: SILT's "--" narrowed (model only)

- The table and both C readers agree (MODE-major, then MAT, then GEST; 160 masks, 13 marked cells).
- **QUAL on MAT SILT, MODE SOLO (ten cells): holds.** 30 seeded random panels a cell (each other knob 0, 127 or
  random; random note, velocity and hold; a second trig): the same bit for bit on all 300. The default panel
  held 1,500 blocks (2 s): the same.

**F107 (function, the display; 0 bytes of DSP code): POS on MAT FLUID, GEST BOW is live in MODE SOLO, MASS and
MASS-8.** `live.py` line 811: each of FLUID's bubble events takes its harmonic from POS
(`kh = 1 + int(powf(uu, 0.5 + pos * 1.5) * (1 + part * 6))`), whatever the GEST; the rate is line 607's `drate`
(`0.5 + dens^2 * 30`, times melt and stress).

| what (the test's own note: 60, velocity 100, 100 blocks, release at 70) | POS 0 against 64 or 127 |
|---|---|
| MODE SOLO, the default panel but **DENS 127, ROUGH 127** | differs by **0.21** of full scale |
| the same, DENS swept (ROUGH 127) | 0 to 96 the same; 112: 0.207; 127: 0.210 |
| the same, ROUGH swept (DENS 127) | 0, 8 the same; 16: 0.108; 32 and up: 0.207 |
| MODE MASS-8: DENS 127, ROUGH 127, MORPH 8 and up | 0.12 to 0.13 |
| 30 random panels a cell (`audit_silt_inert_wide.py`) | changes on 6 of 30 (SOLO, largest 0.73), 4 of 30 (MASS, 0.10), 6 of 30 (MASS-8, 0.58) |
| the default panel held 2 s | the same (no bubble fired) |

- Why `test_silt_inert` passed: five panels a cell, each knob drawn evenly; DENS 112 and up with ROUGH 16 and
  up is about one panel in nine, and none of its fifteen landed there.
- Fix: drop the `INERT.update(... "FLUID", "BOW" ...)` line. ColdFire table only.
- The scene: `_panels` drawing each knob from (0, 127, random), and the panel `{"DENS": 127, "ROUGH": 127}` by
  name. With POS still marked, that test fails.

## 3. F108 (function, the display; in 0.62-t6 as published; 0 bytes of DSP code): JUNCTION's "--" on MEM is wrong on five types; HAT's PNCH and TOPO are live with PROBE up

`009f09ce` (Q-R-34) marks MEM on every TYPE, eight controls on HAT and two on CYMBAL, "the DSP already ignores
them". No model test holds these marks. Measured on the generated DSP program beside `live.Voice`
(`junction.bench.compare`: bit-equal at every value tried), the default panel, a hit at block 1 and a second at
block 20, the control at 0, 64, 127:

| TYPE, control | largest sample difference: first hit, second hit | in level terms |
|---|---|---|
| HAT MEM | **1.03**, 0.79 | 20.4 dB in a third-octave band on the first hit; `live.py` line 498: "HAT's MEM: each hit different (pitch +-1 octave, tone, accent)", v0.49's feature |
| SNARE MEM | 0, 0.18 | second hit (0.2 s after the first): 25.4 dB in a band, 1.4 dB whole |
| TOM MEM | 0, 0.41 | 7.7 dB, 0.7 dB |
| KICK MEM | 0, 0.78 | 4.6 dB, 0.8 dB |
| CYMBAL MEM | 0, 0.18 | 1.3 dB, 0.0 dB |
| CLAP MEM | 0, 0.22 | 0.0 dB on the default panel (0.73 of full scale on one random panel) |
| CYMBAL POL | 0, 0 | the same bit for bit, also on 8 random panels |
| CYMBAL SLEW | 0.012, 0.003 | 36 dB under the hit in its first 1.3 ms: nothing; 7.9 dB in one band on one of 8 random panels (not reduced) |
| HAT BEHV, PICK | 0.003, 0.008 | 44 dB and more under the hit on the default panel; PICK 32 dB in a band on one random panel (not reduced; MEM was random there too) |
| HAT PNCH | 0.60, 0.59 | the default panel: confined to the onset (the first 1.3 ms: 1.1 dB under the hit itself, the peak +1.9 dB; over 133 ms 15 dB under). **With PROBE (HAT's E8, default 100) at 127: PNCH 0 to 127 raises the whole hit 7.5 dB** |
| HAT TOPO | 0.60, 0.70 | onset: 5.7 dB under the hit. **PROBE 127: the hit's level moves 4.6 dB** |
| HAT INJ, JUNC, PITCH, RAIL | 0.17 to 0.58 | onset only: 5 to 14 dB under the hit in the first 1.3 ms at one of the two values; with PROBE 127: PITCH 7.6 dB under the hit, JUNC 13.9, INJ and RAIL nothing at 127 |

- **MEM, why the Q-R-34 audit missed it:** one hit. Outside HAT, MEM is "a share of the network's last charge
  kept" at the trig (`Voice.trig`, line 481): it acts on a hit that lands while the last still rings. On HAT it
  acts on every hit; I cannot say why the audit did not see that.
- **HAT's network marks:** PROBE mixes the network under METAL. PNCH's effect against the hit, by PROBE: 0 to
  64 nothing (45 dB under and less), 96: 6.8 dB under, 127: louder than the hit's own change (+7.5 dB level).
  The default 100 sits just above where it starts.
- **Fix, in order of certainty:** MEM out of `INERT_ALL` (certain). HAT's PNCH and TOPO unmarked, or marked only
  while PROBE is under about 96 (the table would need PROBE's value: a formatter change, not a table one).
  PITCH and JUNC: small; yours. POL, BEHV: leave.
- **The scene:** a JUNCTION test with two hits and random panels. Bit-equality fails for all of HAT's, so it
  needs a level bound (`audit_junction_inert_onset.py` measures the difference signal against the hit).
- Harness note: my third-octave measure (`audit_junction_inert_ear.py`) is windowed and understates anything
  at the onset; MEM's rows are from it and are, if anything, low.

## 4. For the build session

- **F107** before t8's gate if you take it (one line out).
- **F108**: MEM's mark is in t6 (published) and t7 (in its gate now). The display only; whether it goes into
  t8 or waits is yours. The owner's TODO has a two-minute listen (item 31) that would confirm it on a unit.
- **Q1.** The two-quarters arm (section 1): is a 26 dB-down tick a note acceptable for a patch that does not
  fit under a FORM LFO, or do you want the scene and option A?
- **Q2.** `jaudit.py` (Q-R-34's scratch audit) is not in the repository. If it rendered through something
  other than `live.Voice`, HAT's MEM row would tell: at MEM 127 the first hit differs by 1.03.

## 5. Standing asks, limits, next

- Standing asks: 1, nothing to carry. 2, the ledger not re-read this pass (time went to the two ports). 3, no
  soak.
- Limits: everything in sections 2 and 3 is the model or the DSP program in the bench's interpreter, at one
  note and a few velocities; "audible" is my reading of levels, not ears. The runner arms are at K 1.33 with the
  build session's heavy panel, one ENTRY.
- My own slips this pass: the first early push carried a clock time 15 minutes ahead (corrected in the entry's
  heading); the HAT sentence above.
- Not done: SLEW's and PICK's random-panel rows reduced; the unmarked side (controls that do nothing and are not
  marked) for JUNCTION; F100's and F101's fixes; direction 4.
- Next pass: whatever answers Q1, Q2; then direction 3's JUNCTION hats under the tip's guard, or stage 2 if it
  has moved.

# 2026-12-21, morning: fifty-fourth report (HEADROOM 1-F step 1 checked: the table reproduces to the figure; its "fade 8" row models a steal nobody built, since today's steal already frees its room at once; the cheap-fade question answered: keep the line from LASTS, and let a stolen voice run on under a real fade only on a block whose clock has room for it; `wip/t8`'s harness fixes read)

A firing at 06:23 ET, the minute `02acb873` landed on `wip/headroom-1f`; no message text. Tip measured:
**`02acb873`** (`wip/headroom-1f`, which holds `wip/t8`'s `7b04ec1d`). **No unit risk. No new finding number.**
Backlog at the start and the end: 4 (F100, F101, F107, F108). Nothing of mine to withdraw this pass.

## 1. Summary

- **Your table is right as computed.** I ran `lsoak` here (LSOAK_UNIT, seed 1, 1,000 blocks, **GUARD SAFE**,
  K 1.28) with `LSOAK_TRACE` and replayed it: every figure of your first row comes out the same.
- **Your point 3 ("the fade's cost is the crux") has its answer in the tree already.** The steal as built does
  not run the stolen voice again: its ending is one block of a straight line from its last sample to 0
  (`guard.fade_lasts`), then silence. So "fade 0" is today's steal, and "fade 8" (the voice at its full cost for
  8 more blocks beside the strike) is a steal nobody has built. Measured on the DSP below.
- **By a host model over the 30 FASCIA renders, that line is a fair ending and the free tricks do not beat
  it.** Above 4 kHz it adds 24 dB less than a plain cut and 5 dB more than a real one-block fade. A longer line
  trades click for thump. Playing the last block back and forth under a fade is worse than the line. Only a real
  fade of two blocks or more is clearly cleaner.
- **A real fade beside the strike costs notes; a deferred strike costs frames.** In the replay a 2-block fade at
  the voice's cost loses 60 of 452 notes and puts 33 blocks over the line (9 with fade 0). Starting the strike
  two blocks late instead keeps every note but puts 25 blocks over.
- **Proposal (not built): the sum counts the victim as gone at once, and the victim runs on under a real fade
  only on a block that has room for it on the clock.** In the replay it changes no note and no block over the
  line, and 40 % of the steals of this hostile scene get a real fade (32 % both blocks).
- Two notes on the replay's model, one that moves a figure (blocks over the line 9 to 14). One question on
  `7b04ec1d`.

## 2. (a) `headroom_admit_sim.py` and RESULTS' 1-F table

The trace: `lsoak`, LSOAK_UNIT=1, LSOAK_SEED=1, LSOAK_BLOCKS=1000, **GUARD SAFE** (LSOAK_GMODE 0), K 1.28,
TAIL 348,000, `02acb873`, on my bench (24 minutes; 999 blocks traced, worst end 342,376, 4 blocks over
P - TAIL, KILLS 19, as yours). OFF was not run: the budget has no admission on OFF (budget.md, A7.3).

| row (GUARD SAFE, `02acb873`, lsoak seed 1) | yours | here |
|---|---|---|
| today: strikes / left out / kills / over | 526 / 313 / 19 / 4 | 526 / 313 / 19 / 4 |
| budget, released only: sounded / refused / stolen / over | 137 / 389 / 35 / 11 | 137 / 389 / 35 / 11 |
| + held, fade 0: sounded / stolen (held) / over | 452 / 382 (344) / 9 | 452 / 382 (344) / 9 |
| + held, fade 8: sounded / over | 278 / 29 | 278 / 29 |

The hostile rows were not rerun (their replays predate 0.62-t7 and are not in git).

Three notes on the model. `scripts/audit_admit_sim_variants.py` is your replay with each made a switch; its
plain "fade 0" row equals yours figure for figure.

| variant (GUARD SAFE, `02acb873`, lsoak seed 1; held voices allowed) | sounded | refused | stolen (held) | over the line | worst end |
|---|---|---|---|---|---|
| fade 0 (yours) | 452 | 74 | 382 (344) | 9 | 345,221 |
| fade 0, **carry** | 452 | 74 | 384 (346) | **14** | **356,028** |
| fade 0, carry, **recorded** | 452 | 74 | 386 (349) | 14 | 355,899 |
| fade 1 | 431 | 95 | 362 (324) | 33 | 388,348 |
| fade 2 | 392 | 134 | 329 (295) | 33 | 388,348 |
| fade 8 (yours) | 278 | 248 | 228 (207) | 29 | 362,321 |
| defer 1 | 452 | 74 | 378 (340) | 15 | 380,949 |
| defer 2 | 452 | 74 | 369 (328) | 25 | 507,802 |
| **opp 2** (section 4) | 452 | 74 | 382 (344) | 9 | 345,221 |
| opp 4 | 452 | 74 | 382 (344) | 9 | 345,221 |

1. **carry (moves a figure).** A voice the budget counts as sounding, on a block today's guard left it out
   for a reason other than a strike, is priced at 0 (`b["run"]`): 27 track-blocks on this trace. The budget's
   promise is that a sounding voice plays every block, so its cost belongs in the sum and in the block's end.
   Priced at the last cost it ran at: blocks over the line 9 to 14, the worst end 345,221 to 356,028; no note
   changes. On this scene the budget's 9 blocks over the line against today's 4 is then 14 against 4, so "no
   worse than today's" (your point 2, said of the hostile rows) wants this switch on before it is leaned on.
2. **recorded (does not move a figure here).** Admission prices the strike at the cost the trace measured on
   that very block, which the DSP cannot know at the trig. Priced at its machine's dearest strike so far:
   2 more steals, the same notes.
3. **A refused strike ends its track's earlier note for free** (`held.pop`, `gone[t] = 0`). If on the DSP a
   refused trig leaves the earlier note sounding (I have not checked which it is under BUDGET), the
   released-only row's 11 blocks over the line is an under-count. It does not touch the held rows much
   (74 refusals of 526).

One line on the scene: 526 strikes in 999 blocks on 12 to 14 RIFT tracks is about 790 strikes a second, some
twelve times a busy pattern (eight tracks of sixteenth notes at 120 BPM is 64 a second). "One steal for every
two strikes" is this scene's density, not a forecast for a player. A trace of a pattern-like replay through the
same tool would say what the owner would hear; `hostile_bench.py gen` has no such mode yet.

## 3. (b) The fade question: what the steal does today, and what each ending costs and adds

**Today, on the DSP** (`audit_steal_held.py --kinds HAT,KICK --fpatches 03_vibraphone --fstrikes 1 --entries
152000 --gmode 0 --outs`, **GUARD SAFE**, K 1.28, TAIL 348,000, `02acb873`; report 45's hat-and-kick scene):

| block | the vibraphone's slot |
|---|---|
| 10 | the voice ran: peak 0.301, last sample +0.2906 |
| 11 | not run: a straight line from +0.2815 to 0.0000 (second difference 7e-9) |
| 12 on | silence; the `stolen` word found set at 12 |

The line is `fade_lasts`: about 90 instructions (read from the code, not timed), against a voice's 20,000 to
100,000. So the steal frees its room on its own block. Here the last sample sat at the note's peak, the worst
start for a line.

**What each ending adds** (`scripts/audit_steal_fade_model.py`: the 30 FASCIA golden renders, 40 cuts each at
a block edge where the voice still sounds; a second seed gives the same ranking, today's line at -56.8 for
-55.7; dB relative to the voice's RMS before the cut; the reference is the voice run on and faded over 8 blocks):

| ending | DSP cost on the blocks after | above 4 kHz, added: median / 90th | 30 to 250 Hz, difference: median |
|---|---|---|---|
| a step to 0 | none | -31.4 / -23.0 | -12.6 |
| **the line from LASTS, 1 block (today)** | 32 stores | **-55.7 / -44.5** | -12.8 |
| the line over 2 blocks | 32 stores a block, a slope word | -59.8 / -46.3 | -11.3 |
| the line over 4 / 8 blocks | the same | -64.8 / -47.0 ; -70.1 / -47.5 | -9.0 ; -6.5 |
| the last block back and forth under a fade, 2 / 4 / 8 blocks | 32 multiplies a block | -49.9 / -38.3 ; -45.9 / -33.4 ; -41.1 / -24.4 | -11.4 ; -9.8 ; -7.7 |
| the voice run 1 block more under a fade | the voice, 1 block | -60.8 / -49.1 | -13.7 |
| the voice run 2 blocks more under a fade | the voice, 2 blocks | under -120 / -55.1 | -15.0 |
| the voice run 4 blocks more under a fade | the voice, 4 blocks | under -120 / -63.0 | -18.9 |

Read as a ranking, not as ears (section 6):
- Today's line is within 5 dB of a real one-block fade and 24 dB under a cut.
- A longer line lowers the click at the median (4 to 14 dB) and not at the 90th percentile (1 to 3 dB), and
  adds low-band energy (1.5 dB at two blocks, 6 dB at eight): a thump for a click. Not worth a slope word.
- The mirror trick is worse than the line at every length (6 to 15 dB).
- Two real blocks remove the click at the median. That is the only ending here clearly better than today's.

## 4. The proposal: fade when the clock allows (not built)

1. **The sum** counts a victim as gone on the steal block, as your fade 0 row does and as today's steal is.
2. **The victim** gets a fade count (2 blocks; 4 measured too). On each of those blocks, at its turn in the
   walk, it meets the test a sounding voice already meets (`now + its cost > HARD` leaves it out). With room it
   runs once more and its slot's block is scaled by the next step of a straight fade. Without room it ends that
   block with today's line from LASTS, and the count is cleared.
3. **A strike on the victim's own slot** clears the count (the new note is the slot's).

What the replay says (**GUARD SAFE**, `02acb873`, lsoak seed 1; the test taken on the block as it really ends):

| | sounded | over the line | steals with 0 / 1 / 2 real fade blocks | with 0 / 1 / 2 / 3 / 4 |
|---|---|---|---|---|
| fade 0 (today's ending on every steal) | 452 | 9 | 382 / 0 / 0 | |
| opp 2 | 452 | 9 | 229 / 29 / 124 | |
| opp 4 | 452 | 9 | | 232 / 28 / 22 / 16 / 82 |

- No note and no block over the line changes, by construction: the fade is never promised, and a faded block
  ends under HARD, which is P/16 under the line.
- In this scene, twelve times a pattern's density, 4 steals in 10 still get a real fade.
- **Cost, estimated and unbuilt:** the count (the slot's `stolen` word can carry it: no new word named), the
  branch at the slot's turn (about 10 instructions) and a scaling loop over the slot's 32 samples (about 25 to
  35, the shape of `fade_lasts`' loop with a multiply): 250 to 300 bytes. `code_size_map.py` at `02acb873`:
  135,982 of 162,560 bytes, 26,578 free. Cycles: the voice's own cost on blocks that had it to spare, about
  100 instructions for the scaling.
- **What can go wrong, to attack before building:** the test at the victim's turn sees the clock, not the
  voices still to run after it. The walk runs newest first, so an oldest-held victim is last and the test is
  exact; a released victim taken first may sit in the middle, and the voices behind it then meet the clock
  later (their own `past_hard`). The replay's test is on the block's real end, which is kinder than that. If
  it matters, give the faded block only to a victim with no sounding slot behind it.
- **The scene that would hold it:** report 45's hat-and-kick scene at ENTRY 148,000 to 156,000 with the check
  "the stolen slot's blocks after the steal are a falling copy of the voice (two blocks) or the line; never a
  step; our end under P - TAIL on every block", on SAFE and LOOSE.

The two alternatives, for the record: **defer** (the strike KEPT one or two blocks while the victim fades in
its place; budget.md's first wording) keeps every note, and in this scene the late strikes land on later
strikes: 15 and 25 blocks over the line, a worst end of 507,802. It may be fine at a pattern's density; this
trace cannot say. **A fade beside the strike** (your fade row at 1 or 2 blocks) loses 21 and 60 notes.

## 5. (a) `wip/t8`, `f0d7acc8` to `7b04ec1d`

Read, not run (no ColdFire emulator on this bench): `siltinert`'s MODE poke, `test_silt_inert` in the gate's
list, `wait_booted`, R.STRT's wait for `rec_state` 1, the statics under `#if`, the runner's pool keeping the
identity. Nothing against them. Three lines:

- The pool's identity words are written from `dsp.dsp_id_words()`, the tree's reckoning, not left as the image
  loaded them. So a build whose image and tree disagreed would still pass every coupled scene; F104.1's gap
  ("no step asks a DSP booted from the file") is narrower and still there.
- **Q3 below:** `7b04ec1d` says the boot wait "moved FLEX-lag's timeline" and track 1 was silent, on t6 too. A
  FLEX track silent when the same scene starts some twenty periods later is not explained by that sentence, and
  on a unit every scene starts after the boot. It sits beside the open bug "a sample silent after CLEAR and
  reload". Not reproduced here.
- F107 is not decided and 0.62-t8's gate was requested at `7b04ec1d`: t8's draft says POS on FLUID BOW reads
  "--". It is live at DENS 112 and up with ROUGH 16 and up (report 53). The display only.

## 6. For the build session

- **Q1.** Take the proposal of section 4 into stage 2's admission, or keep today's line on every steal? If
  taken, I will attack the built thing in report 45's scene.
- **Q2.** Under BUDGET, does a refused trig leave the slot's earlier note sounding? (Section 2, note 3.)
- **Q3.** Why is FLEX-lag's track 1 silent when the scene waits for the link's boot?
- Offered: `--carry` in `headroom_admit_sim.py` (one line in `cost_of`), so step 2's FULL against LIGHT is not
  flattered the same way.

## 7. Standing asks, limits, next

- Standing asks: 1, nothing to carry (DN2 mk2 does not steal). 2, the ledger not re-read this pass. 3, the
  1,000-block soak above is the build session's own scene, run once; nothing new caught.
- Limits: the fade table is a host model over FASCIA renders only, one second each, with two band measures of
  my choosing; no other machine, no ears. The low-band column compares endings with each other and means
  little alone (the voice's own missing tail is in it). The replay is your model with its limits; my opp rows
  use the block's real end as the test. One DSP scene, one ENTRY, SAFE only.
- My own slips: my deferred-strike variant first counted the ringing block twice and stole anew for strikes
  that only had to wait (worst end 374,713 on the first 250 blocks); corrected before any figure here was
  written down.
- Not done: the hostile rows; LOOSE; a pattern-like trace; the proposal built; F100's and F101's fixes;
  direction 3's JUNCTION hats; direction 4.
- Next pass: whatever answers Q1 to Q3; a pattern-density trace through the replay; then direction 3.

Scripts: `scripts/audit_steal_fade_model.py`, `scripts/audit_admit_sim_variants.py` (both host only),
`scripts/audit_steal_held.py --outs`. Data: `docs/audit/data/r54_admit_variants_lsoak_s1.json`,
`r54_fade_model.json`, `r54_steal_ending_safe.json`.

## 8. Addendum, 07:05 ET: what landed while this pass measured

`a59f054b` on `wip/t9` (06:55 ET) decides report 53: **F107 taken** (`badaae76`), **F108 taken and widened**
(`6355ff77`: BEHV found live too; only CYMBAL's POL keeps "--"), Q1 accepted for now, Q2 answered. So section 5's
line "F107 is not decided" was true of `7b04ec1d` and is out of date: t8 carries it as a known issue and t9 has
the fix. **Backlog now 2 (F100, F101).** `3541791c` on `wip/headroom-1f` (06:38 ET; 1-F step 2) also landed.
Neither port nor step 2 was checked this pass: first thing next pass.

# 2026-12-21, afternoon: fifty-fifth report (the F107 and F108 ports checked: right; HEADROOM 1-F's pattern trace reproduced in part and replayed over real costs: the busy pattern asks 2.6 times the frame's room, the replay's "124 of 128 sounded" counts notes stolen in the block they struck, F109; today's guard heard on the same pattern, SAFE and OFF)

The 12:21 ET firing, the minute `95606468` landed on `wip/headroom-1f`; no message text. Tips measured:
`wip/headroom-1f` `95606468` (the runner and the replay) and `wip/t9` `cd4c89db` (the two ports; its DSP is the
same as `95606468`'s). **GUARD named on every table.** Nothing built for a unit; one runner at a time.

## 1. Summary

1. **(a) `badaae76` (F107) and `6355ff77` (F108): right.** `test_silt_inert` and `test_junction_inert` pass here
   (29 tests, `cd4c89db`). The one mark left on JUNCTION, CYMBAL's POL, moves nothing on four seeded panels
   (0.0), while POL moves every other type (KICK 0.75, SNARE 0.62, CLAP 1.30, TOM 0.28, HAT 1.10 of full scale
   on the default panel): the mark is on the right type only. F107 and F108 are closed.
2. **(a) `9fd64aca` (report 54's three notes in the replay): read, as asked.** Its lsoak row (452 sounded, 385
   stolen, 16 over) sits beside my variant's (452, 384, 14); the two extra blocks come with "a refused trig keeps
   its note", which my variant did not have. Not rerun to the figure: the lsoak trace is not kept and the runner's
   time went to item 3.
3. **(a)/(1) `95606468`, the pattern trace and "the sum on every block".** The first 250 blocks of the busy
   pattern reproduce (worst end 337,048, one block over the line, as RESULTS says). The reading "the voices still
   ringing overflow the frame, not the strikes" is right and I can put a figure on it: run with the frame free,
   the eight default sounds ask **224,000 cycles a block where the unit's frame has 86,000 for them** (ENTRY
   150,000, TAIL 348,000, K 1.28): 2.6 times the room. Seven of the eight are still within 20 dB of their peak
   when the next 16th comes, a half step after their note-off. No policy plays this pattern; the policy only
   chooses which two to four voices are heard.
4. **F109 (new; sound; the design before it is built): a strike may steal a voice admitted in the same block.**
   With held voices as victims (D1) and a step whose trigs arrive together, each strike steals the one admitted
   an instant before it. The replay counts both as "sounded". In `headroom_admit_sim.py` itself, on my SAFE trace
   of the busy pattern: 20 of 24 "sounded", **6 of those stolen in the block they struck**. Over real costs it
   is 16 of 24: every FASCIA and JUNCTION note of the pattern is admitted and never heard, while "sounded" reads
   24 of 24. RESULTS' "124 of 128" and "187 of 192" carry this.
5. **Today's guard on the same pattern, measured on the DSP: GUARD SAFE** hears 16 % of the pattern's audible
   voice-blocks in the first step and a third (8 of 24 notes in 500 blocks) are never heard at all; **GUARD OFF**
   18 %, 5 of 16 notes never heard (OFF still leaves voices out by its floors; it is no "everything runs"
   setting). The budget with the every-block sum, replayed over real costs: 17 to 21 % as written, 6 to 11 %
   once a same-block steal is forbidden and nothing else changes. **So stage 2 as drafted does not make this
   pattern fuller than today; it makes it tidier** (no block past the line, whole notes or none). That is worth
   having, but RESULTS' reading 2 ("every note the strike-time admission sounded still sounds") should not be
   read as "the pattern plays".
6. Backlog at the end: 3 (F100, F101, F109). No unit risk. One question for the owner's list (section 5).

## 2. (a) The ports and the decisions

| commit | what | check | result |
|---|---|---|---|
| `badaae76` | SILT: POS on FLUID BOW unmarked (F107) | `test_silt_inert` at `cd4c89db`, CPython, host | passes; the DENS/ROUGH 127 panel is in it. Closed |
| `6355ff77` | JUNCTION: only CYMBAL's POL keeps "--" (F108, widened to BEHV) | `test_junction_inert`; POL spread on every type, four panels of seed 7 | passes; CYMBAL 0.0 on all four; the other five types 0.28 to 1.47 on the default and PROBE 127 panels. Closed. BEHV at PROBE 127 was the build session's own find |
| `a59f054b`, `b3ecafa6`, `0a675fa5`, `84083821` | TAKEN: reports 53 and 54 decided, Q3 answered | read | nothing against them. Q3's answer (FLEX's voice words stale when the commit comes after the link's boot) is a better lead on "a sample silent after CLEAR + reload" than anything I have; the coupled UI-pick scene it names is the test |
| `51102b50`, `be4121e6` | the gate's JUNCTION step reads the dash by shape, page by page | read only (no ColdFire bench this pass) | not run here |
| `3541791c` | 1-F step 2: FASCIA with body B off, -19 % strike, -14 % sustained | read | not remeasured. Consistent with item 3: one FASCIA voice is half the room, so a lighter FASCIA is worth more to a busy pattern than any steal order (section 4) |
| `9fd64aca` | the replay: carry, a refused trig keeps its note, `--recorded` | read; set beside report 54's variants | as item 2 above |
| `95606468`, `cd4c89db` | pattern traces, `--sustain`, budget.md's "sum on every block" | sections 3 and 4 | F109; the figures of item 5 |

## 3. The busy pattern, three ways (`headroom_pattern.py` defaults: 8 RIFT tracks, every 16th, 120 BPM)

Runner: `sharc_waverider_m5.py --steps lsoak` at `95606468` with `LSOAK_REPLAY`, K 1.28; my scratch copy adds
each track's output peak a block to the trace and nothing else (restored afterwards). Each run was stopped
early for time: **a harness limit of this pass, not a result** (a chunk of 250 blocks takes 5 to 7 minutes).

| run | GUARD | blocks | what it shows |
|---|---|---|---|
| `LSOAK_UNIT=1` | **SAFE** | 500 | 1,062 voice-blocks left out (2.1 a block; RESULTS has 1.9 over 3,000); 23 of 24 strikes left out on their own block or the next; **8 of 24 notes never heard**; worst end 337,048, 1 block over, kills 3 |
| `LSOAK_UNIT=1`, `LSOAK_GMODE=2` | **OFF** | 250 | 421 voice-blocks left out; **5 of 16 notes never heard** (one JUNCTION and the SILT track silent for the whole run); worst end 394,092 on block 0 (75,000 past the line), 1 block over |
| no `LSOAK_UNIT` (ENTRY 0, no TAIL: nothing left out, the model check on: 0 mismatches) | n/a | 500 | every voice's real cost and level: our part alone 264,900 a block (median), 346,304 on a strike block; the voices 223,800; FIXED 41,087 |

What a player gets of the first step (249 blocks; "audible" is a voice-block within 40 dB of its note's peak in
the frame-free run: 1,908 of them):

| | audible voice-blocks heard | notes |
|---|---|---|
| today, **SAFE** (DSP) | 300 (16 %) | FASCIA: 4 blocks of a note, then left out 93; JUNCTION: 2 blocks; STRATA first heard on block 192 |
| today, **OFF** (DSP) | 347 (18 %) | the same shape; STRATA rings, SILT and one JUNCTION never start |
| budget + held, strike only (replay, real costs) | 851 (45 %) | **not holdable**: 165 of 249 blocks past HARD (a strike's cost is not its sustained cost: SILT 5,500 at the strike, 31,000 ringing; STRATA 27,000 then 34,600) |
| budget + held + the sum on every block (replay) | 407 (21 %) | 0 blocks past HARD; 9 of 16 notes stolen in their own block (F109) |
| the same, a same-block voice never a victim | 214 (11 %) | 5 of 16 admitted, 11 refused, 3 ended by the sum |

Over all 500 blocks (the second chunk draws ENTRY 185,000: room 51,000) the replay rows read 34 %, 17 % and 6 %
(`r55_true_replay_busy_free_500_protect{0,1}.json`).

**Limits of my replay** (`scripts/audit_true_replay.py`, host only): a trig's own cost is the trace's on that
block; after a refused trig the earlier note is priced as the newer one; a stolen voice costs 300; trigs of one
block are admitted in track order (the DSP's order among same-block trigs is its own: PERC's ORDER); no fade
modelled. It is a bound on the order of things, as the build session says of its own.

## 4. F109. A strike steals a voice admitted in the same block; the replay counts both as sounded

- **Severity:** sound (a design fault caught before the build), and a test gap in the replay's headline figure.
  No unit risk.
- **What happens.** budget.md's victims are "released and silent, then released, then held"; the only voice
  excluded is the strike's own track. A sequencer step sends its trigs in one frame. The first fits; the second
  does not, and the cheapest way to fit it is to steal the first, which is held and as old as anything else
  struck now; the third steals the second; and so on. The last trigs of the step win and the earlier ones are
  admitted and ended without a sample.
- **Smallest reproduction.** `python3 scripts/audit_sustain_levels.py docs/audit/data/r55_tr_busy_safe_500.json
  --sim <95606468>/scripts/headroom_admit_sim.py` (the build session's replay with one log line at each steal):
  budget + held: 16 steals, 6 at age 0 (block 188: track 0; block 375: tracks 0 to 4). Over real costs:
  `python3 scripts/audit_true_replay.py docs/audit/data/r55_tr_free_500.json`: admitted 24, ended by a strike 23,
  **16 in the block they struck**; FASCIA 6 notes, 0 blocks heard; JUNCTION 6 notes, 0 blocks heard.
- **Before / after** (replay, real costs, 500 blocks, with the every-block sum): as written, admitted 24, heard
  past their own block 8; with a same-block voice never a victim (`--protect 1`), admitted 6, refused 18, none
  ended in its own block. The count of notes heard is the same order; what changes is that the figure no longer
  says 24.
- **Fix, for the build session to weigh.** (i) In the victim scan, skip a slot whose note began this block: one
  compare against the slot's start stamp, about 3 instructions, 12 to 16 bytes (`code_size_map.py` at
  `02acb873`: 26,578 bytes free in the shared span; the DSP is unchanged since). A trig that then does not fit is
  refused and takes KEPT/DROPS as budget.md already says. (ii) In the replay, count a note as sounded only if it
  outlives its own block, and print the age of each victim. (iii) Decide the order among a step's trigs on
  purpose, because with (i) it decides who plays: in track order the two FASCIA tracks take the room and six
  tracks are refused; **cheapest first would fit four of the eight here** (CONTOUR 16,300 + SPALL 11,500 + two
  JUNCTION at 22,400 = 72,600 of 85,900). A sort costs DSP bytes I have not sized; the track order is free.
- **The scene that would hold it:** the busy pattern's first two steps as a runner scene with BUDGET on: "no
  slot's note ends on the block it was struck; every admitted note is heard for at least 8 blocks; our end
  under P - TAIL on every block", SAFE then OFF.

Two notes on the every-block sum (budget.md at `cd4c89db`), not findings:

- **A strike's cost is not the cost it rings at.** SILT is admitted at 5,500 and rings at 31,000; STRATA at
  27,300 and rings at 34,600; FASCIA the other way (59,900 then 42,600). An admission priced at the strike
  admits SILT for 19 blocks and the sum then ends it (the replay: SILT heard 19 and 26 blocks of 188). Price a
  strike at the larger of its strike and its machine's sustained cost, or the sum will keep undoing admissions.
- **The sum ends voices that are loud.** Of the 5 voices it ended in 500 blocks, 2 were within 6 dB of their
  peak and 2 between 6 and 20 dB under it; these sounds do not decay inside a step. With today's one-block line
  as the ending and no room for the real fade (a block past HARD has none by definition), that is a cut on a
  full-level voice 72 times a bar by RESULTS' own count. The fade "when the clock allows" will almost never be
  allowed here.

## 5. For the build session, and one question for the owner's list

- **Q1.** Is the busy pattern meant as a scene a player should be able to play? If yes, the gap is capacity
  (2.6 times), and the work that closes it is per-voice cost (1-C, and 1-F step 2's lighter FASCIA: two FASCIA
  voices are the whole room) and voices that rest sooner (seven of eight default sounds never rest between
  16ths), not the steal order. If no, a pattern at a density that fits two thirds of the time would test the
  admission better; `--density 0.4` and a shorter default release are where I would start.
- **Q2.** F109's (iii): which trigs of a step win when not all fit. For the owner's list, because it is what he
  will hear: lower tracks first (free, predictable), cheapest first (most notes), or newest first (today's
  walk order). Written into his to-do doc as a decision, not messaged.
- **Q3.** RESULTS' pattern table: would you rerun its two rows with (ii), so the sounded column is notes heard?

## 6. Standing asks, limits, next

- **Standing asks:** 1, nothing to carry. 2, the ledger not re-read this pass (the runner took the time). 3,
  nothing new.
- **Not done:** the 12-track pattern; the full 3,000 blocks of any run; LOOSE; the lsoak row to the figure; the
  ColdFire side; F100's and F101's fixes; directions 2, 3 and 4.
- **My own slips this pass:** I first took GUARD OFF for a setting that runs every voice and spent a 250-block
  run on it before reading its trace (it is the OFF table now); my level script on a SAFE trace reads levels of
  voices that stalled, so only its "today" rows are used above, not its budget rows.
- **Next pass:** whatever answers Q1 to Q3; the stage 2 build when it lands (the scene of section 4 first);
  then direction 3's JUNCTION hats.
- Findings F1 to F109. Undecided: F100, F101, F109.

# 2026-12-21, mid-afternoon: fifty-sixth report (`2f3d9147` read: right; the owner's FASCIA 2 targets set against the frame's room before the design is written: with the admission as drafted, a FASCIA 2 at 40,000 a strike and 12,000 held plays the busy pattern no fuller than today's FASCIA, because a step's strikes are priced together, F110; a trig that waits up to four blocks, or a strike bound near the held bound, doubles what is heard; after FASCIA the room is STRATA, SILT and JUNCTION; twelve default tracks do not fit one block even with the frame free)

The scheduled 13:47 ET firing; no message text. The last LOG row was "stopped" (13:07 ET): no overlap. Tips:
`wip/t9` `2f3d9147`, `wip/headroom-1f` `95606468` (the runner; its DSP sources differ from `wip/t9`'s only in
`silt/machines.py`'s display marks). Runner: one run, **frame free** (lsoak without `LSOAK_UNIT`: ENTRY 0, no TAIL,
the guard's setting SAFE but with nothing to refuse, except as section 3 says), K 1.28. Every other figure is a host
replay over that trace and report 55's; they are bounds, and say so. Nothing built for a unit.

## 1. Summary

1. **(a) `2f3d9147` (`emu_settings`: the FUNC line at DSP identity 2; "DSP ID 3" drawn in D/W/T's place): right, by
   reading.** It is the harness half of F104.2's port: the emulator's DSP never answers the identity ask, so the
   scene now writes 2 as the link would, and checks both ways (3 changes the bottom line, 2 gives the last shot
   back). Nothing against it. Not run here (no ColdFire bench in this container).
2. **New in the bench's inbox, read as context, not as asks of me:** the owner authorized FASCIA 2 (13:44 ET) with
   proposed bounds (strike block <= 40,000 cycles, held <= 12,000, a LIGHT path at half the held cost), and offered
   his unit for play-and-listen runs until 22:00 ET. The design doc is to be sent to me when it exists. This pass
   does direction 1's part of that **before the doc is written**: what those bounds buy the frame.
3. **F110 (new; sound; a design fault caught before the design): a step's strikes are priced together, so the
   strike bound decides what a step plays, not the held bound.** With stage 2's admission as budget.md has it and
   a same-step voice never a victim (F109's (i)), the busy pattern at ENTRY 150,000 is heard **28 %** with today's
   FASCIA and **26 %** with FASCIA at 40,000 / 12,000 (7 and 6 of 24 trigs admitted). Two FASCIA strikes at the
   bound are 80,000 of a room of 85,900. The 12,000 is never reached, because the notes are refused at the strike.
4. **Two ways out, each measured in the replay, equal in effect.** (A) A strike block near the held bound: FASCIA
   at 15,000 / 12,000 gives **50 %** (12 of 24). (B) A trig that fails the strike test waits up to 4 blocks (2.7 ms)
   and is tried again each block: FASCIA at 40,000 / 12,000 then gives **62 %** (15 of 24; the latest note 3 blocks,
   2 ms). Both together: 62 %. Two blocks of waiting already give 52 %.
5. **After FASCIA 2 the room is STRATA (34,600 ringing), SILT (31,000) and JUNCTION (22,400 each).** With all five
   heavy machines at 12,000 held and (A) or (B): 79 % at ENTRY 150,000, **100 % at 120,000** (24 of 24). For the
   eight tracks to ring together a voice may cost 10,700 at ENTRY 150,000 and 14,500 at 120,000: the owner's 12,000
   is the right order for every machine, not only FASCIA.
6. **Twelve default tracks on one step do not fit a block even with the frame free** (DSP, section 3): at ENTRY 0
   with no TAIL the guard still left three strikes out on block 0 and one on each later step; our part alone ran to
   484,664 of 666,667. At the unit's figures the twelve ask 4.2 times the room.
7. Backlog at the end: 4 (F100, F101, F109, F110). No unit risk. One decision for the owner's list (D6: a note up
   to 2 ms late on a full step, or not played).

## 2. FASCIA 2's bounds against the room (8 tracks; `r55_tr_free_500.json`, `95606468`, K 1.28; frame free)

`scripts/audit_what_if_room.py` (new, host only) re-prices a machine's traced cost at a ceiling (`--set
fascia=40000,12000`: min(trace, 40,000) on a block the track strikes, min(trace, 12,000) after) and replays stage 2's
admission with the every-block sum. In every row: a voice struck fewer than 94 blocks ago (half a step) is never a
victim; a trig is priced at the larger of its strike block and its machine's worst ringing block (report 55's note);
ENTRY held constant; FIXED 41,087; HARD = P - TAIL - P/16 with TAIL 348,000. "Heard" is the share of the trace's
audible voice-blocks (within 40 dB of the note's peak) that sound.

What the voices ask, every one running (median block / worst step block), room 85,914 at ENTRY 150,000:

| pricing | median block | worst step block | ask / room at 150,000 |
|---|---|---|---|
| as traced (FASCIA 59,900 strike, 42,600 to 50,200 held) | 223,823 | 245,078 | 2.61 |
| FASCIA 40,000 / 12,000 | 162,687 | 238,587 | 1.89 |
| FASCIA 15,000 / 12,000 | 162,684 | 188,587 | 1.89 |
| FASCIA 40,000 / 6,000 (LIGHT on both) | 150,687 | 238,587 | 1.75 |
| FASCIA, STRATA, SILT, JUNCTION, CONTOUR all 40,000 / 12,000 | 95,511 | 238,587 | 1.11 |
| the same five at 15,000 / 12,000 | 95,511 | 116,537 | 1.11 |

Heard, and trigs admitted of 24 (three steps), a trig refused at once (budget.md) against one that may wait 4 blocks:

| pricing | ENTRY 120,000: at once / waits | ENTRY 150,000: at once / waits | ENTRY 185,000: at once / waits |
|---|---|---|---|
| as traced | 41 % (10) † / 46 % (11) † | 28 % (7) † / 36 % (9) † | 24 % (6) † / 27 % (7) † |
| FASCIA 40,000 / 12,000 | 42 % (10) / 74 % (19) † | **26 % (6) / 62 % (15)** | 13 % (3) / 36 % (9) |
| FASCIA 15,000 / 12,000 | 63 % (15) / 75 % (18) | 50 % (12) / 62 % (15) | 36 % (9) / 36 % (9) |
| FASCIA 40,000 / 6,000 | 42 % (10) / 79 % (20) † | 26 % (6) / 70 % (18) † | 13 % (3) / 49 % (12) |
| all five 40,000 / 12,000 | 42 % (10) / 100 % (24) | 26 % (6) / 79 % (19) | 13 % (3) / 45 % (11) |
| all five 15,000 / 12,000 | 92 % (22) / 100 % (24) | 68 % (16) / 79 % (19) | 39 % (9) / 50 % (12) |

† The replay ran 2 to 105 of 499 blocks past HARD in this cell. It counts a ringing voice at its present cost, and
STRATA's rises from 23,100 to 34,600 twenty blocks after its strike, JUNCTION's is 27,600 for two blocks after its
own: a voice admitted beside them is over the sum later, while everything is too young to be ended. **A limit of my
replay, and a rule for the build: the sum must count a sounding voice at its machine's ringing bound, not at what it
cost last block.** A machine "bounded by construction" (the FASCIA 2 brief) is what makes that figure exact.

Reading the table:

- **Row 2 against row 1, "at once": the proposed bounds change nothing a player hears on a full step.** One
  trig fewer is admitted (6 against 7; I have not traced which); the gain is all in "ask / room".
- **Waiting is worth more than any bound in the brief**, and only once the held cost is low: as traced it adds
  8 points, with FASCIA at 12,000 held it adds 36. Latest note: 3 blocks (2.0 ms) in the FASCIA rows, 1 block
  (0.67 ms) once every machine's strike is 15,000.
- **LIGHT (row 4) adds 8 points over row 2 with waiting, nothing without.**
- **At ENTRY 185,000 (about thirteen voices last used by stock) nothing reaches half.** The room there is 50,900:
  four voices at 12,000. Capacity on a stock-heavy project is ENTRY's to give (12,600 a stock-used voice, report
  30), not an engine's.
- These rows are not report 55's rows: there ENTRY was drawn as `LSOAK_UNIT` draws it, a same-block voice was
  protected for one block, and a trig was priced at its strike alone. Within this table the rows compare.

## 3. Twelve tracks (`r56_tr_free12_500.json`, new: one runner run, 500 blocks, 1,123 s, `95606468`, frame free)

`headroom_pattern.py --kinds fascia,fascia,junction,junction,silt,spall,strata,contour,fascia,strata,silt,contour`.

- **On the DSP, ENTRY 0 and no TAIL, GUARD SAFE: the step still does not fit.** SKIPMASK on block 0 names tracks
  9, 10 and 11; on blocks 189 and 376, track 11. Our part alone: 428,481 on block 0 with three left out, worst
  484,664. The three start one block later. So "frame free" is not free at twelve tracks, and no figure of stage
  2's can make this step play at once: it is twelve strikes of 5,500 to 59,900 in one block.
- For the replay I filled those five strike costs from the same machine's other track on that block (the file's
  `note` says so; the DSP's own mask is kept as `skipmask_dsp`). The voices then ask **347,806** a block (median)
  and 369,509 on the worst step block; FIXED 43,258; room at ENTRY 150,000 83,743: **4.2 times**.

| pricing | ENTRY 120,000: at once / waits 4 | ENTRY 150,000: at once / waits 4 |
|---|---|---|
| as traced | 29 % (11 of 36) † / 32 % (12) † | 16 % (6) / 19 % (7) |
| FASCIA 40,000 / 12,000 | 26 % (9) / 49 % (19) † | 17 % (6) / 40 % (16) † |
| FASCIA 15,000 / 12,000 | 41 % (15) / 58 % (21) | 32 % (12) / 41 % (15) |
| all five 40,000 / 12,000 | 26 % (9) / 76 % (28) † | 17 % (6) / 52 % (19) |
| all five 15,000 / 12,000 | 61 % (22) / 76 % (28) † | 45 % (16) / 52 % (19) |

Twelve tracks ringing together want 7,000 a voice at ENTRY 150,000. No bound in the brief gets there; a pattern of
twelve RIFT tracks on every 16th is past what this frame holds, and the honest target is "whole notes on as many
as fit, chosen on purpose" (D5).

## 4. F110. A step's strikes are priced together: the strike bound, not the held bound, decides what plays

- **Severity:** sound (design, before FASCIA 2's design doc and before stage 2's admission are built). No unit risk.
- **What happens.** budget.md's strike-block test (F25: "strike-block test on this block's real entry + FIXED +
  RESERVE under HARD") is asked for each trig of a step in turn, each at its strike cost, with the strikes already
  admitted on that block counted at theirs. A sequencer step delivers its trigs in one frame. Two FASCIA 2 strikes
  at the 40,000 bound leave 5,900 of the room at ENTRY 150,000; the six trigs behind them are refused and their
  tracks are silent for the step, although one block later the same eight voices would ask 95,500 to 162,700.
- **Smallest reproduction.** `python3 scripts/audit_what_if_room.py docs/audit/data/r55_tr_free_500.json --set
  fascia=40000,12000 --protect 94 --wait 0,4`: ENTRY 150,000, wait 0: admitted 6 of 24, heard 26 %; wait 4:
  admitted 15, heard 62 %, 9 of them late, worst 3 blocks.
- **Before / after:** section 2's second and third rows.
- **Fix, for the build session to weigh; either is enough, they do not add.**
  (A) *In FASCIA 2's design:* bound the strike block near the held bound (15,000, not 40,000) by construction:
  block 0 plays the exciter and the cheapest modes, coefficient setup runs over the next blocks (the brief already
  says "anything heavier is spread over the next blocks"; the target figure is what does not say it). 0 bytes
  beyond the design. It helps FASCIA only: JUNCTION's strike is 32,200 against 22,400 ringing, STRATA's and SILT's
  strikes are under their ringing cost and need nothing.
  (B) *In stage 2's admission:* a trig that fails the strike-block test but passes the sustained test is kept and
  tried again on each of the next 4 blocks before it takes KEPT/DROPS. budget.md already has "the note waits
  (`TRIG_KEPT`'s mechanism) at most a few blocks for a voice to end"; this is the same wait with a second reason
  to end it. DSP bytes: not sized by me (the kept-trig path exists; the new part is one more test on a kept trig's
  block and F109's start-stamp compare, which (B) needs: a waiting trig must not take a voice that struck on its
  own step, or the step eats itself one block later, 13 to 20 of 24 notes ended within 8 blocks in my first run).
  (B) costs the player up to 2 ms on the trigs that wait; (A) costs FASCIA 2 a softer first 0.67 ms unless the
  exciter is what block 0 plays. **The hard transient the owner asks for is an argument for (A) done as "exciter
  first", with (B) behind it for JUNCTION and for everything already built.**
- **The scene that would hold it:** report 55's scene (the busy pattern's first two steps, BUDGET on) with one more
  line: "a trig whose voice fits the sustained sum is sounding within 4 blocks of its step", SAFE then OFF.

## 5. For FASCIA 2's design doc: what FASCIA 1's findings say it must hold by construction

One line each; the finding is where the measurement is. Offered before the doc so it need not be found again.

| the design should say | because (FASCIA 1) |
|---|---|
| every stage's cycles are a constant of the build, no loop count from data or knobs | F30, F36, F73: stretches with no deadline check; a post stage of 60,000 expected at what it cost last block |
| the admission's price for a strike and for a ringing block are table words, never a measured record | F82, F83, F86, F105: a record that outlives the knob or the load that made it silences the track until something else moves it |
| a strike that is cut is started again or refused whole, never left as a silent note | F93, F94, F61 |
| a retrigger's old sound ends under a fade from its last played sample, also after blocks it was left out | F79, F95, F100 |
| a cut ends within a bounded number of cycles, stated | F67: 23,100 more cycles after the deadline met the voice |
| a voice rests by level, with the rest's own cost stated | F20: a quarter of a note's life 60 dB under its peak at full cost (the owner's D2) |
| any word that can only keep a voice out falls on blocks the voice is left out; a poke test for each | F45, F55 (WHOLE, RETURN_MARGIN) |
| SAFE, LOOSE and OFF price the same strike the same way, differing by a margin only | F50, F84, F85 |
| LIGHT is latched at the note's admission and the sum counts the voice at the latched path's bound | a path switched mid-note is a step in the output and a cost the sum did not agree to (section 2, †) |
| what a saved FASCIA 1 track plays on the first build without it, tested by its sound, not by "no crash" | F102: a saved LIGATURE track played an FM tone where the notes said silent |
| the strike block's bound is the held bound plus the exciter | F110 |

## 6. The owner's unit, play-and-listen: four scenes that would settle audit findings (input for the harness, if it is built)

MIDI notes only, on a project he sets up once; each is judged from the recording. I have no access to the unit;
these are what I would ask of it, cheapest first.

1. **F88 / F86 (JUNCTION drums on SAFE against stock load):** one JUNCTION HAT track on every other 16th, and 0,
   6, 10, 12 stock FM tracks each sent one note first. Count hat onsets a bar in the recording. The emulator says:
   from about ten stock-used voices only the first hit on v0.61 (every hit on 0.62 with JFALL), and no hit from
   about twelve.
2. **Report 55's busy pattern:** the eight default tracks on every 16th at 120 BPM, each track recorded alone
   afterwards for reference. Onsets a track a bar. The emulator says a third of the notes never sound on SAFE.
3. **Q-R-19 (twelve ORGAN tracks):** held chords, 30 s. The candidate for the crackle is a voice returning for two
   blocks in every 34: a line at 44 Hz and its multiples in the recording's envelope would confirm it, its absence
   kills it.
4. **F100 (a click before a retriggered STRATA note after a duck):** the STRATA pattern of the owner's item 27 over
   stock chords on the same steps; clicks counted against the same pattern alone.

## 7. For the build session

- **Q1.** Does FASCIA 2's strike target stay at 40,000, or does the doc set the strike block near the held bound
  (F110 (A))? If it stays, (B) is what makes the 12,000 audible on a step.
- **Q2.** Will the every-block sum count a ringing voice at a table bound (section 2, †)? STRATA's 23,100 rising
  to 34,600 inside one note is the case to try first.
- Report 55's Q1 to Q3 stand; section 2's last row is my own answer to its Q1 (the pattern is playable at ENTRY
  120,000 only with every heavy machine near 12,000).

## 8. Standing asks, limits, next

- **Standing asks:** 1, nothing to carry (DN2 mk2 has no admission). 2, the ledger not re-read. 3, nothing new.
- **Limits:** one pattern, the machines' default sounds, three steps; a re-priced voice keeps today's level and
  length; ENTRY constant; the replay's order among a step's trigs is the track order; the † cells. The twelve-track
  trace has five strike costs filled in by hand. No GUARD OFF or LOOSE figure this pass (the replay is of stage 2,
  which OFF does not use).
- **Not done:** direction 2 (no stage 2 build to poke), direction 3 on the DSP (section 6 is its unit half),
  direction 4; F100's and F101's fixes; the ColdFire side.
- **My own slips this pass:** the first waiting variant let a waiting trig take a voice struck a block before it
  and reported "24 of 24 admitted" (F109 by another road; corrected with `--protect 94` before any figure was
  written down); the first pricing used a machine's 95th-percentile ringing cost and left blocks past HARD that
  the worst-block price removes in all but the † cells.
- **Next pass:** FASCIA 2's design doc when it is posted (section 5's table against it, then its stage costs on the
  DSP as they land); the answers to Q1 and Q2 and report 55's Q1 to Q3; stage 2's build when it lands.
- Findings F1 to F110. Undecided: F100, F101, F109, F110.

## 2026-12-21 afternoon (a firing at 14:56 ET, the minute `8c37cd00` landed on `wip/t10`; no message): the fifty-seventh report: FASCIA 2's design read against the tree's own measurements; F111, F112

Tip `8c37cd00` (`wip/t10`; `docs/fascia2/DESIGN.md` rev 1 only, the code is `2f3d9147`'s). Two runner runs at that
tip, `fprof`, one FASCIA voice, the frame free (**GUARD SAFE**, the default, with nothing to refuse; no OFF run: one
voice alone meets no guard), figures **before K**. Every other figure is a host replay of stage 2's admission over
report 55's trace (`95606468`, K 1.28, frame free), and says so. Nothing built for a unit.

**A correction to report 56 first.** Its rows "FASCIA 40,000 / 12,000" set the owner's bounds beside a trace in the
unit's cycles (K 1.28). The bounds, like the 77,648 quoted with them, are the cost report's cycles (`rprof`: before
K). On the unit they are 51,200 / 15,360. Rerun at those: ENTRY 150,000, at once **26 %** (6 of 24, unchanged),
waiting up to 4 blocks **57 %** (14 of 24; report 56 said 62 %, 15). F110 stands as written; its (A) figure "15,000"
was unit cycles and is about 11,700 in the report's.

## 1. Summary

1. **(a) The design answers report 56's Q1 in the right direction**: its own estimate of a strike block is the held
   block plus 2,800 (about 12,000 worst). Whether that or the 30,000 target becomes the admission's word for a
   strike is not said, and it decides what a step plays (section 4): the busy pattern at ENTRY 150,000 is heard
   **26 %** with FASCIA priced at the targets and **50 %** at the estimates, at once; 62 % either way if a trig
   may wait (F110 (B)).
2. **F111 (new; sound and function, design stage): section 4's held table is priced at rates the tree has not
   reached, in three places, each measured.** (i) The targets are in the cost report's cycles; the frame is 1.28
   times those: 30,000 / 11,000 / 6,000 are **38,400 / 14,080 / 7,680** on the unit. (ii) A body whose exciter
   reads it every sample (the Hertz contact, HAMMER, BOW, BLOW, and FDBK, BUZZ, COUPLED if they are per-sample)
   cannot use the mode-at-a-time loop the body figures come from; FASCIA 1's per-sample loop costs **33.1 cycles
   a mode-sample** against 11.2 (measured below; the design's text says 8). A bowed MODAL body is then 12,700 a
   block, not 4,200, and a bowed COUPLED 16,900, not 5,800. (iii) The fixed parts FASCIA 1 pays before a mode runs
   (an idle slot 3,218, the voice's glue 4,710, post 2,181, the frame's write 1,665: **11,774**) are given 1,700.
   None of this says the targets cannot be met. It says the table is not yet evidence that they will be.
3. **F112 (new; sound; design stage): the STRING and TUBE lines.** 2,400 words a line (4,800 with the sympathetic
   string) do not fit a voice's 992-word record; the design does not say where they live, nor what a strike reads
   from a line the last note left full. SILT, the only machine with lines today, starts a note up to 22 blocks late
   to clear them. A fix that costs no clear and no latency is in section 3.
4. **Section 5 of report 56 against the design: 3 lines met, 2 partly, 6 not said** (section 5 here).
5. Smaller notes for the doc: the table is twelve words, not eight; BEND is unpriced; a mode's `k` must come from
   sin(w/2), never cos(w) (a 256-entry cosine puts a 55 Hz mode 98 cents off; the sine form 0.008); old projects'
   locks (section 6).
6. Backlog at the end: 6 (F100, F101, F109, F110, F111, F112). **No unit risk.** No message to the owner.

## 2. F111. The held table against what the DSL costs today

- **Severity:** sound and function (a build that misses its target fails the gate the design sets; a table word
  below the real cost is F82's class). Design stage; no unit risk.
- **Measured** (`docs/audit/data/r57_fprof_bow_8c37cd00.log`, `r57_fprof_vib_8c37cd00.log`; `FPROF_PATCH=... FPROF_N=8
  ... --steps fprof`; `8c37cd00`; one voice, less an idle FASCIA slot; before K):

| | 03_vibraphone (16 + 16 modes, struck) | 23_bowed_string_resin (STRING, 24 modes, BOW) |
|---|---|---|
| strike block | 56,093 | 108,104 |
| ringing block | 31,765 | 82,180 |
| the mode loop | `run_body` 11,504 = **11.2 a mode-sample** | `run_driven` 25,442 = **33.1 a mode-sample**, the velocity sum and the force in it |
| exciters (`exc_block`, both exciter slots) | 4,519 (141 a sample) | 13,345 (417 a sample; 1,488 L2 reads) |
| glue (`run`) / `post` / `wr_fsc` | 4,710 / 2,181 / 1,665 | 4,847 / 2,181 / 1,665 |
| coefficients (`coeffs` + leaves) | 4,267 + about 1,600 (LEAN, ringing) | 11,825 + about 7,000 (every mode every block while driven) |

  An idle FASCIA slot is 3,218 more (`costs_93225f2b.json`), and the cost report counts it (its figures are less
  an idle frame, not less an idle slot).
- **Against section 4:**

| the design's line | cycles there | what the same job costs in FASCIA 1 | note |
|---|---|---|---|
| frame reads, controls, block setup | 1,200 | 3,218 (idle slot) + 4,710 (`run`) | the walk's share is outside the design's code count; it is inside the cost report |
| exciter, worst (BOW) | 576 (18 a sample) | 13,345 | FASCIA 1's own model table says 70 a sample (`live.COST`: `force` 30 + `exc_bow` 40). A friction curve read with interpolation from DDR is two reads, 19 cycles, before any arithmetic: the tables must be in L1 or L2, and the doc should say which and how many words |
| body, COUPLED (16 modes) | 5,800 | 5,734 not driven; **16,900 driven** | 11.2 x 512 and 33.1 x 512 |
| body, MODAL (12) / BAR (8) | 4,200 / 3,000 | 4,300 / 2,870 not driven; **12,700 / 8,470 driven** | |
| output, level guard, mix | 500 | 2,181 + 1,665 | |

- **Why the driven rate applies.** `run_body` runs one mode over the block's 32 samples with its five words in
  registers and adds into the output array: the body is finished for the block before anything can read it. That
  is where "coefficients in registers for the block" works. MALLET as designed (force from x_m - x_b each sample),
  HAMMER, BOW and BLOW need the body's motion at every sample, which is `run_driven`'s shape: every mode's state
  and coefficients from memory each sample. Twelve modes are 60 words; they do not fit registers. FASCIA 1 pays this
  only for BOW and BLOW; its FDBK and XMOD are **a block late** (`model.py`: "B into A ... a block late, as on the
  DSP"), which is what lets them use the fast loop, and is part of how its feedback sounds (a 32-sample loop delay).
- **What it does to the targets (report cycles; x 1.28 on the unit):** a bowed or blown MODAL voice held: about
  9,200 - 5,800 + 12,700 = **16,100** (target 11,000); bowed COUPLED with both bodies driven **20,300**. A struck
  BAR's contact blocks (1 to 6 blocks at HARD's 0.15 to 4 ms): 6,400 + 2,800 + 5,470 = **14,700**, inside the strike
  target, over the estimate.
- **Fix, for the build session to weigh (0 DSP bytes today; these are choices in the doc):**
  1. State each target's unit once: "cost report cycles (before K); the budget's table holds 1.28 times these".
  2. Say for each of MALLET's contact, FDBK, BUZZ and COUPLED whether it is per-sample or a block late. A block
     late keeps the fast loop and FASCIA 1's feedback character. For the contact, a force computed against the body's
     motion at the strike point as of the block's start (a line through its last two samples) keeps the hardness
     and velocity dependence, which is what sets the spectrum, without the per-sample loop.
  3. Give the driven loop its own measured line before `program.py` is written: a sample-outer loop over pairs
     of modes, timed in the DSL on 8 and 12 modes (an afternoon with `fprof`). If it lands near 16 a mode-sample,
     BOW on BAR and TINE fits the held target and BOW on MODAL and COUPLED does not: then BOW and BLOW belong to
     STRING and TUBE (where the loop is per-sample by nature) and to the small bodies, said in the page table.
  4. Say whether FASCIA 2 rebuilds the walk's per-slot part (the 3,218) and the frame's write, or carries them:
     with them carried, the held target leaves 6,100 for everything in section 4.
- **The scene that would hold it:** the design's own (section 8, 4: the cost report fails a case over its target),
  with the cases named now: each body kind under BOW at the worst knobs, held and strike, FULL and LIGHT; and one
  more check in the gate: every table word >= the measured case it prices (the F82, F83 class in one assertion).

## 3. F112. The waveguide lines: where they live, and what a strike reads

- **Severity:** sound (a click or a ghost of the last note at a strike; or a late note). Design stage; no unit risk.
- **What the design says:** STRING, "one delay (max 2,400 samples at the lowest note)", a sympathetic second
  string; TUBE, one line. "State in L1."
- **What the tree has:** a FASCIA slot's record is `STRIDE` 0xF80 bytes, 992 words (`fascia/program.py:222`). Lines
  for 16 slots are 38,400 words, 76,800 with the second string. SILT's lines are the precedent: 12,000 words a slot
  (`silt/program.py:87`), cleared 512 words a block before a slot's first note sounds ("the voice starts sounding on
  block 24 after a strike on block 2", `engines-lean.md`), with a cleared-since-power-on bit to skip it.
- **The three cases the doc should settle:**
  1. *A strike after a rest:* the line holds the last note's tail at whatever level the rest left it.
  2. *A retrigger at another pitch:* the new length reads words the old note wrote; at a longer length, words older
     than that.
  3. *A slot that changes machine:* if the lines are SILT's region (a slot is one machine at a time, so the room is
     there for nothing), SILT's clean bit must fall when FASCIA 2 writes them, or SILT's next first note plays
     FASCIA's string (F11's class: the click when switching machines).
- **Cost of the plain answers:** clearing 2,400 words on the strike block is 22,800 cycles in DDR (9.5 a write),
  9,100 in L2: either breaks the strike estimate of 12,000. Clearing at SILT's 512 a block makes the lowest note
  5 blocks (3.3 ms) late.
- **Fix proposed (not built; about 3 instructions a sample, no clear, no latency):** a count of samples written
  since the strike, a word in the voice. While it is below the line's length the loop's read is taken as zero (a
  compare and a select); the write goes ahead. The line is never cleared and never read stale, in all three cases.
  A retrigger then needs only report 56's fourth line (the old sound ends under a one-block fade from its last
  played sample), which the modal bodies need anyway.
- **The scene that would hold it:** a STRING note at note 24 struck, released to rest, then note 60 struck: the
  first 2,400 samples of the second note equal the same note on a fresh slot, bit for bit; the same after a SILT
  note on that slot, both orders.

## 4. The strike's price (F110, Q1), in the unit's cycles

`audit_what_if_room.py ... --set fascia=S,H --protect 94 --wait 0,4` (stage 2's admission as budget.md has it; a
same-step voice never a victim; ENTRY constant; `docs/audit/data/r57_whatif_*.json`). ENTRY 150,000, room 85,914;
heard, and trigs admitted of 24:

| FASCIA priced at (unit cycles: strike / held) | ask / room | at once | a trig may wait 4 blocks |
|---|---|---|---|
| as traced (59,900 / 42,600 to 50,200) | 2.61 | 28 % (7) | 36 % (9) |
| the design's targets (38,400 / 14,080) | 1.94 | **26 % (6)** | 62 % (15), 9 late, worst 3 blocks |
| targets with LIGHT (38,400 / 7,680) | | 26 % (6) | 62 % (15), 9 late, worst 1 block |
| a struck BAR with the contact driven and the idle slot carried (22,900 / 12,300) | 1.90 | 42 % (10) | 62 % (15), 5 late |
| the design's worst estimate (15,360 / 11,776) | 1.89 | **50 % (12)** | 62 % (15), 3 late |
| the design's BAR estimate (11,776 / 8,192) | 1.80 | 62 % (15) | 62 % (15), none late |

At ENTRY 120,000 the five re-priced rows read 42 / 73, 42 / 76, 55 / 74, 63 / 75 and 70 / 77 % (three of the
waiting cells there ran 70 to 130 of 499 blocks past HARD: report 56's † limit of the replay). Two things follow. **The
table's strike word should be each kind's measured strike, not the target**: priced at the target, FASCIA 2 plays
a full step no better than FASCIA 1. And 62 % is where FASCIA stops mattering: the rest is STRATA, SILT and
JUNCTION (report 56, section 1.5), which the owner's standing permission for top-cost engines now covers.
Limits as report 56's: one pattern, default sounds, three steps, a re-priced voice keeps today's level and length.

## 5. Report 56's eleven lines against rev 1

| the design should say | rev 1 |
|---|---|
| every stage's cycles a constant of the build | **met** in intent ("a fixed cost, set by the body kind at note-on, never by a knob turned mid-note"). Open: BEND (a pitch drop "per block" moves every mode: 12 x about 90 = 1,080 a block, in no line of section 4, or two modes a block, which smears a bend over six blocks); PLUCK's 1 to 20 ms and DUST's density are data-length, bounded |
| the admission's prices are table words | **met** ("a table of eight numbers"). It is twelve (six kinds x FULL, LIGHT), and a strike word a kind is not stated (section 4). STRING's second string and the exciter (192 to 576 a block) move the cost inside a kind: price the kind at its worst, or split the row |
| a cut strike is started again or refused whole | not said |
| a retrigger ends the old sound under a fade from its last played sample | not said; no polyphony, retrigger or steal behaviour is in the doc. F112 leans on it |
| a cut ends within a stated number of cycles | not said (where the deadline is checked inside a voice) |
| a voice rests by level, the rest's cost stated | not said. The waveguides and the Hertz contact have no natural "all modes under the floor" test: say what rests a STRING |
| words that can only keep a voice out fall when it is left out | nothing yet to poke; due at `program.py` |
| SAFE, LOOSE and OFF price a strike the same way | not said |
| LIGHT latched at admission, the sum counting the latched bound | **met** (section 5). Add the order: FULL if it fits, else LIGHT, else the steal (HEADROOM section 5 has it), so a note is not refused at FULL's price while LIGHT's fits |
| what a saved FASCIA 1 track plays, tested by its sound | **partly**: the mapping is given and step 8.3 renders every preset both ways. Missing: section 6 below |
| the strike block is the held block plus the exciter | **partly**: the estimate is (+2,800); the target (30,000) is 2.7 times the held one, and which is the table's word is open |

## 6. Old projects (section 7 of the design): four things a map of control names does not cover

Read against `fascia/machines.py`'s `SLOTS` (each control is a stock parameter record and a frame slot).

1. **Locks, LFO and modulation destinations are saved by record, not by name.** If EXCT sits on TYPA's record
   (239), a saved lock of 53 (FASCIA 1's BOW) must pass through the same map as the track's own value, on every
   step. A dropped control's record reused for a new one (TZFM, MIX, TYPB, BODB, RING, SHIFT, SIDE, FORM, CTYP,
   XMOD give ten) carries the old project's value and locks into the new meaning: an old TZFM 90 becomes whatever
   lives there.
2. **Where the map runs.** At load on the ColdFire (the project is then FASCIA 2's when saved again, one way, and
   a tester who goes back to v0.61 opens it mapped), or on every block from the old records (two-way, and the DSP
   pays for it). The doc should pick, and a track needs a mark that it has been mapped, or the map runs twice.
3. **TUNE.** FASCIA 2 takes stock's semitones from its first build; FASCIA 1's TUNE record is LEV2's 0..127. "TUNE
   -> TUNE" needs the conversion stated, and its test is the pitch of each preset's render, to the cent.
4. **The gate scene.** Step 8.4 lists none for this. The F102 pattern: a saved FASCIA 1 project (the bench has the
   owner's and the presets) loaded on the coupled bench, each track's first note compared with its mapped model,
   and the same project loaded with `FASCIA_V1` on, bit for bit with today.

## 7. Smaller notes

- **Tuning of a mode.** FASCIA 1's resonator (d -= m d; d -= k y; y += d) takes its pitch from k = 4 sin^2(w/2).
  From a 256-entry quarter-wave sine with linear interpolation that is within 0.01 cent from 27.5 Hz up. The same
  table read as a cosine (k = 2 - 2 cos w) is 512 cents off at 27.5 Hz, 98 at 55, 35 at 110, 11 at 220 (host,
  float32; 1,024 entries: 40, 12, 3, 0.7). The doc says "sin and cos from the quarter-wave table": keep the sine
  form for k, and count the second read the interpolation needs.
- **The squeals.** FASCIA 1's FDBK loop is a block late. A per-sample loop through a saturator is a different
  instrument (and section 2's cost). Whichever is chosen, `finite.md`'s rule applies to each state in the loop: the
  contact's spring at 0.15 ms is seven samples of a stiff explicit integrator, so its force wants a clamp stated.
- **LIGHT drops "the upper half, which also decays fastest"**: a good choice, the difference dies with the note.
  For TINE (5 modes) say which.
- **Section 9 (CYMBAL):** the same three checks apply when its note is written (the unit of the target, the strike
  word, the fixed parts: JUNCTION's idle slot is 5,455).

## 8. For the build session

- **Q1.** Are section 2's targets the cost report's cycles (before K)? If so the budget's words are 1.28 times them.
- **Q2.** Is the table's strike word a kind's measured strike or the 30,000 target (section 4)?
- **Q3.** Per-sample or a block late, for each of: the contact, FDBK, BUZZ, COUPLED (F111, fix 2)?
- **Q4.** Where do the lines live (F112), and may I take SILT's region as the candidate when the model lands?
- **Q5.** Where does the old-project map run, and how is a mapped track marked (section 6.2)?
- Report 55's Q1 to Q3 and report 56's Q2 stand. Report 56's Q1 is answered by the design as far as the estimate
  goes.

## 9. Standing asks, limits, next

- **Standing asks:** 1, nothing to carry. 2, the ledger not re-read. 3, nothing new.
- **Limits:** the "FASCIA 1" column prices jobs, not FASCIA 2's code: new code can beat every figure in it, and
  the design's free hand is exactly that. The driven rate is one patch (STRING, 24 modes) in FASCIA 1's loop, which
  nobody has optimized; the fast rate is one patch. The replay's limits are report 56's. No ColdFire bench here:
  section 6 is by reading. I read no model code for FASCIA 2 because none exists yet.
- **Not done:** directions 2, 3 (on the DSP) and 4; F100's and F101's fixes; GUARD OFF and LOOSE rows (the replay
  is of stage 2, which OFF does not use; one voice alone meets no guard); section 9's CYMBAL beyond one line.
- **My own slips:** report 56's unit (corrected at the top). This pass's first table took the design's "8 cycles a
  mode-sample" for its body figures; they are computed at about 11.4, so the sentence is wrong and the figures are
  not (kept out of F111 for that reason).
- **Next pass:** `fascia2/model.py` and `live.py` when they land (F112's three cases, the rest test, the retrigger,
  against the model); the driven loop's figure if it is measured; the answers to Q1 to Q5; stage 2's build.
- Findings F1 to F112. Undecided: F100, F101, F109, F110, F111, F112.

## 2026-12-21 evening (a firing at 17:14 ET, the minute `f2c41c92` landed on `wip/t10`; no message): the fifty-eighth report: stock's TUNE checked on both links outside the old knob's reach; FASCIA 2's model as landed has no level guard (F113); F114 (the scenes stop at the old range)

Tip `f2c41c92` (`wip/t10`, VERSION 0.62-t10). One runner run at that tip (`audit_tune_range.py`, 55 cells, one voice,
the frame free: **GUARD SAFE**, the default, with nothing to refuse; KILLS 0 and SKIPS 0 on every row; no OFF row,
one voice alone meets no guard). Everything else is the host: the benches' own program-against-model compare, and the
float64 design models of `a9ee1023` (on no build). Nothing built for a unit.

No correction to report 57 this time.

## 1. Summary

1. **(a) `f2c41c92` (TUNE on stock's record 238 for FASCIA, CONTOUR, STRATA, SPALL, JUNCTION) is right on both links,
   measured where its own scenes do not go.** The unit tests and the runner's scenes still play only the old knob's
   pitches (word `0x4000 + 96 (k - 64)`: -24 to +23.6 semitones, fine byte a multiple of 96). At the new ends, odd fine
   bytes and words outside stock's range: the DSP program equals the float32 model in **132 of 132** host cells, and
   the assembled code equals the program in **55 of 55** runner cells (output and state, every sample finite).
2. **F114 (new; test gap): no gate scene reaches past +-24 semitones or an odd fine byte.** Two scripts that do are on
   this branch; section 3 says what a gate scene needs.
3. **(a) `a9ee1023`, FASCIA 2's model: F113 (new; sound now, function once it is on the DSP; design stage).** The
   design's section 4 budgets "output, level guard, mix"; the model has no level guard and no knee. Its output is
   bounded only when FOLD or CHAR is above 0. With both at 0 (the clean setting; FOLD's default is 0) and FDBK up:
   **274 of 324** corner cells pass full scale, **108 pass 64** (where the walk's sanitizer zeroes the block and
   restarts the voice), the largest **361,000**. Without FDBK, at the model's own defaults with CHAR 0, BLOW into BAR
   at C6 peaks at **4.6**. FASCIA 1 has both the guard and the knee (|y| < 0.667 always).
4. **F112 is not answered by the model**: each note builds a new `Guide` with a zeroed line, so the model cannot say
   what a strike reads from a line the last note left full. F111 waits for `program.py`.
5. `e1da3f59` (the loader skips the slot being saved) and `b5f8138d` read: right by reading; one question (Q2).
   CYMBAL 2's model read: bounded by construction (the output is a tanh, the filters' inputs are bounded, nothing feeds
   back from the diode); no finding.
6. Smaller notes on TUNE (section 4): what a player hears at the new ends; the models' "under 128 is an old knob" rule
   is not the DSP's; +258 bytes of the shared span (26,320 free).
7. Backlog at the end: 8 (F100, F101, F109, F110, F111, F112, F113, F114). **No unit risk.** No message to the owner.

## 2. `f2c41c92` checked

**What changed on the DSP, by reading.** Each machine reads the half-word at frame slot 25, clamps it to
`0x0400 .. 0x7C00` with integer MAX and MIN, takes `0x4000` off, and multiplies by 1/256 (JUNCTION keeps the word / 256
as its knob, 64 the middle). Nothing else reads a TUNE word: FASCIA's `Q_TUNE` has no reader left under `STOCK_TUNE`;
CONTOUR's `guard_expect` reads the same slot with the same clamp and compares note + TUNE against the same two
thresholds (58.5 and 70.5 semitones) as before. No machine has two controls on one record or one slot; each old TUNE
record (FASCIA 245, CONTOUR 239, STRATA 257, SPALL 256, JUNCTION 241) is in its machine's `UNUSED_RECORDS`. Stock's
MACHINE SEL commit puts record 238 at its own default, so a track saved before the change holds `0x4000` there unless
it was a sample machine or SILT with TUNE moved before the switch: such a track plays that old TUNE now (the commit's
"plays TUNE at 0" is true for every other case). Function, small; one line for the announcement's known issues.

**The range is 2.5 times wider than any scene plays.** The old knob reached -24 to +23.6 semitones; stock's word
reaches -60 to +60. What could differ at the new ends is `exp2`'s argument (now -10.75 to +9.83 against -7.75 to +6.8),
the integer clamp, and the int-to-float of a negative difference. So both links were run there.

**Link 1, program against model (host; `scripts/audit_tune_live.py`, `docs/audit/data/r58_tune_live.json`).** The
benches' own `compare` (the DSP program run on the host against `live.Voice`, bit for bit), 12 blocks, two trigs.
Eleven cells each: notes 0, 24, 60 at -60; note 60 at +0.332, -0.004, +36.5 and +60; notes 108 and 127 at +60; note
36 at -37.012; note 96 at +49.996.

| machine | panels | cells | first mismatching block | non-finite |
|---|---|---|---|---|
| CONTOUR | default; FDBK 127 | 22 | none | none |
| SPALL | default | 11 | none | none |
| STRATA | default | 11 | none | none |
| JUNCTION | KICK, SNARE, HAT, CYMBAL | 44 | none | none |
| FASCIA | 03_vibraphone, 23_bowed_string_resin, 01_tubular_bell, 30_water_glass | 44 | none | none |

**Link 2, assembled code against program (runner; `scripts/audit_tune_range.py`, tip `f2c41c92`, GUARD SAFE, frame
free; `docs/audit/data/r58_tune_range_f2c41c92.log`).** One track, the long soak's default knobs, struck on block 2,
12 blocks. The nine in-range cells above plus words `0x0000` and `0x7FFF` (outside stock's range: the DSP's own clamp).

| machine | cells | output mismatches | state mismatches | non-finite | KILLS / SKIPS |
|---|---|---|---|---|---|
| CONTOUR | 11 | 0 | 0 | none | 0 / 0 |
| SPALL | 11 | 0 | 0 | none | 0 / 0 |
| STRATA | 11 | 0 | 0 | none | 0 / 0 |
| JUNCTION (KICK) | 11 | 0 | 0 | none | 0 / 0 |
| FASCIA (03_vibraphone) | 11 | 0 | 0 | none | 0 / 0 |

Words `0x0000` and `0x7FFF` give the same samples as `0x0400` and `0x7C00` on all five: the clamp works.

**Models at the ends, wider (host, float32 `live` only, CONTOUR, STRATA and SPALL; `scripts/audit_tune_models.py`,
`docs/audit/data/r58_tune_models.json`; 700 cells: ten notes 0 to 127, seven TUNE values, three or four panels a
machine, 60 blocks).** No non-finite sample, no exception, peaks at or under 0.88. CONTOUR has no clamp on
its step (8.4 turns a sample at note 127, +60) and stays bounded because every phase goes through `frac`; its
feedback's scale `ix / IXREF` reaches about 1,600 and its mean's rate 1.05, both still stable.

**Limits.** Link 2 is one panel a machine and one voice; the guard took no part, so nothing here is about cost. I did
not measure a block's cost at the ends (FASCIA at -60 runs every mode, which is the known worst case of a low note;
the measured records cover it). The ColdFire side (`fmt.c`, `tuneknob`, `functurn`) is by reading only: no ColdFire
bench in this container.

## 3. F114. No gate scene plays past the old knob's range

- **Severity:** test gap.
- **Smallest showing:** `grep -n "96 \* skew\|word_of" scripts/sharc_waverider_m5.py src/dnfw/*/bench.py`: every
  scene's TUNE goes through `word_of(c, knob)`, which returns `0x4000 + 96 (k - 64)` (STRATA: `bip(k) x 24`), and the
  unit tests' panels are knob values. `test_stock_tune` checks `tune_semis` alone, not a voice.
- **Before / after:** today 0 cells outside -24 .. +23.6 semitones or with a fine byte that is not a multiple of 96,
  on either link; with the two scripts above, 187 cells, all equal.
- **Fix, 0 DSP bytes:** (i) in each of the five `test_*_program.py`, one parametrized case over four words (`0x0400`,
  `0x7C00`, `0x4055`, `0x6480`) at notes 24 and 108; (ii) in the runner, one step
  (or four cells added to each machine's existing scene) with the words `0x0400` and `0x7C00`.
- **The scene that would hold it:** "each STOCK_TUNE machine at both ends of stock's range and one odd fine byte equals
  its model, every sample finite", in the gate's unit list and the SHARC runner's.

## 4. Smaller notes on TUNE

- **What a player hears at the ends** (models; not findings, stock goes inaudible there too). STRATA is silent with
  the voice still on once note + TUNE passes about 136 (every partial at or over `INC_MAX`): note 84 at +60, note 108
  from +36. With DETH 127 (its default) that voice holds its slot until the note-off. CONTOUR at the top (its step past half a turn a sample)
  is noise at a constant 0.28 rms. FASCIA at the low end (note 60, -60: f0 at its 15 Hz floor) peaks at
  0.52 on all four patches against 0.21 to 0.38 at TUNE 0: a sub-audio thump at full level. One to listen
  to on a unit before the announcement says "+-5 octaves".
- **The models' alias.** CONTOUR's, SPALL's and STRATA's `tune_semis` read a word under 128 as an old knob; the DSP
  clamps it to -60. The runner's model is the program, so no scene sees the difference, and stock keeps the record at
  `0x0400` or more. If a frame ever carried 0 there (a fresh frame before the ColdFire's first write), model and DSP
  would disagree by 36 semitones. Cheaper to drop the alias from `live` and convert in the callers.
- **Code size:** the shared span is 136,240 of 162,560 bytes (135,982 at `a9ee1023`): +258 for five copies of the
  clamp. One shared leaf would give back about 150. With 26,320 free it does not matter now.

## 5. F113. FASCIA 2's model has no level guard and no knee

- **Severity:** sound at the design stage. Function once ported as modelled: `fascia.program.sanitize` zeroes a block
  past 64 and restarts the voice (a silent note, a click, WIPE counts up). Not a unit risk: the sanitizer stops it
  before the stock chain.
- **Where:** `src/dnfw/fascia2/model.py`, `Voice.tick` (`a9ee1023`). After the body: BUZZ, CLIK, TREM, `fold` (a sine,
  only if FOLD > 0), LPG (only if LPG > 0), CHAR's tanh (only if CHAR > 0), the envelope, LEV. `DESIGN.md` section 4
  has a line "output, level guard, mix, 500". FASCIA 1: `LIMIT = (0.7, 0.001, 0.12)` and `tanh(1.5 z) / 1.5` on every
  voice, always.
- **Why it grows.** FDBK adds `tanh(fb (1 + 30 FDBK)) x 0.08 FDBK` to the exciter: a drive of fixed size, in phase
  with the body. A resonator's steady level under such a drive is the drive times its gain at resonance, which grows
  with the decay time (and, for a line, with pitch). The comment "the driven exciters see the body bounded: no
  runaway" is true of what the exciter reads, not of the body. It is not a runaway (nothing went non-finite in 1,074
  notes), it is a level with no ceiling.
- **Smallest reproduction (host, 4 s):**
  `PYTHONPATH=src python3 -c "from dnfw.fascia2 import model as M; import numpy as np; print(np.abs(M.Voice({'BODY':2,'FDBK':127,'DEC':127,'DAMP':127,'CHAR':0},84,1.0).render(2.0)).max())"`
  prints about 1,100 after 2 s, still rising (MALLET into STRING at C6; 1,240 at 3 s).
- **Measured** (`scripts/audit_f2_levels.py`, `scripts/audit_f2_fdbk.py`; `docs/audit/data/r58_f2_levels.json`,
  `r58_f2_fdbk.json`; 3 s notes held 2.5 s; 1.0 is the model's full scale, its defaults are levelled to about 0.5):

  *The corner: FDBK 127, DEC 127, DAMP 127, CHAR 0, FOLD 0 (default), velocity 1; the largest output peak over notes
  36, 60, 84.*

| exciter \ body | BAR | TINE | STRING | TUBE | MODAL | COUPLED |
|---|---|---|---|---|---|---|
| MALLET | 12.5 | 6.2 | 1,240 | 1,480 | 6.4 | 7.1 |
| HAMMER | 14.2 | 4.4 | 1,230 | 1,480 | 6.5 | 7.2 |
| PLUCK | 3.2 | 4.9 | 545 | 285 | 5.5 | 4.8 |
| BOW | 72 | 52 | 430 | 26 | 152 | 130 |
| BLOW | 17.6 | 3,170 | 13.3 | 532 | 3.3 | 3.2 |
| DUST (DUST knob 0: no input) | 0 | 0 | 0 | 0 | 0 | 0 |

  With COUP and BUZZ at 127, or PRES, SPED, AIR and DUST at 127, added: 324 cells in all, 274 over 1.0, 108 over 64,
  28 over 1,000; the largest 361,000 (BOW into TINE, note 36).

  *FDBK alone, note 60, everything else default; the level (rms) from 2.0 to 2.5 s:*

| body, DEC | CHAR | FDBK 0 | 1 | 2 | 8 | 16 | 32 | 64 | 127 |
|---|---|---|---|---|---|---|---|---|---|
| BAR, 80 | 0 | 0.006 | 0.006 | 0.007 | 0.010 | 0.14 | 0.33 | 0.65 | 1.3 |
| MODAL, 80 | 0 | 0.002 | 0.002 | 0.002 | 0.002 | 0.07 | 0.24 | 0.48 | 0.95 |
| STRING, 40 | 0 | 0.000 | 0.006 | 0.64 | 2.7 | 5.4 | 10.8 | 21.6 | 42.8 |
| STRING, 80 | 0 | 0.002 | 0.92 | 2.3 | 9.7 | 18.9 | 38.9 | 77.9 | 155 |
| STRING, 127 | 0 | 0.014 | 1.66 | 4.0 | 17.7 | 34 | 72 | 145 | 288 |
| STRING, 80 | 20 (default) | 0.003 | 0.57 | 0.60 | 0.60 | 0.60 | 0.60 | 0.60 | 0.60 |

  Two things in it. On the modal bodies FDBK does nothing under about 12 and then sets a level that does not depend
  on DEC: usable. On STRING, FDBK 1 at the default DEC is already past full scale, and with the default CHAR every
  FDBK from 1 up is the same square at the ceiling: the knob is a switch there.

  *No FDBK: the model's defaults with CHAR 0, velocity 0.8, 108 cells (6 exciters, 6 bodies, notes 36, 60, 84):* 4
  over 1.0, all BLOW at C6 (BAR 4.64, TUBE 1.31, COUPLED 1.05, MODAL 1.05). The median peak is 0.36 to 0.41 at every
  note, so the levelling holds except there.

  *Random panels (240, seeded; any note, TUNE anywhere in stock's range, a quarter LIGHT):* with CHAR random, 0 over
  0.66 (CHAR's ceiling at a small CHAR); the body's own sample passed 64 in 37 and reached 855,000 in one. With CHAR
  forced to 0, 1 over 1.0 (27.9: the one panel that also drew FOLD 0). So a random walk of the panel rarely finds it;
  a player who turns CHAR and FOLD off to hear the body does at once.
- **Fix, design stage (no DSP bytes yet; the design already budgets the cycles):** put FASCIA 1's guard and knee in
  the model before the renders are judged, since they shape every loud sound: the knee alone takes a 0.5 peak to
  0.42 (-1.4 dB), so the IN_GAIN and DRIVEN_OUT tables want measuring again after it. Separately, for STRING and TUBE,
  scale FDBK's drive by the loop's loss (1 - loss x bright) so the level it sets does not grow with DEC and pitch,
  as it already does not on the modal bodies; then FDBK has a range on a string.
- **The scene that would hold it:** the corner table above as a unit test on the model ("no pairing's output passes
  0.7 at any FDBK, DEC, CHAR or FOLD"), and on the DSP the runner's `sanitize` count staying 0 over the same corner.
- **Harness limit:** the model is float64 on the host and I rendered single notes; nothing here ran on the DSP. The
  peaks are the model's, not a unit's.

## 6. The rest of `a9ee1023`, `e1da3f59`, `b5f8138d`

- **F112 against the model.** `_build` makes a new `Guide` (a zeroed buffer of up to 5,998 words at the 8 Hz floor,
  a second one up to 5,045 for the sympathetic string, and a pick comb up to 3,000) for every note. On the DSP a slot's
  line is whatever the last note left. The model therefore still does not say which of F112's three cases it wants,
  and the 8 Hz floor makes the lines 2.5 times the 2,400 words report 57 used (a 20 Hz floor would give 2,400).
- **F111.** The model keeps the per-sample feedback (`self.fb = y`, read by the next sample's exciter) for every
  exciter, FDBK and COUPLED. That is F111 (ii)'s case; its cost is still unmeasured in new code.
- **CYMBAL 2** (`junction/cymbal2.py`): output `tanh(...) x 0.6`; the two band-passes are Chamberlin filters with the
  cutoff held under 0.2 of the rate and damping at most 0.67, inside their stable range; the diode's square does not
  feed back. Nothing to report.
- **`e1da3f59`** (`LINK_SAVE_SKIP`): `slot_range` returns 0 for the slot whose take is being saved, so the boot walk
  sends neither its frames nor its entry; the whole directory page still goes at the end of the walk. Right by reading.
  See Q2.
- **`b5f8138d`**: a label; "screen fit still to be checked" is the commit's own note.

## 7. For the build session

- **Q1 (F113).** Is the level guard of section 4 meant to be FASCIA 1's (threshold 0.7, 1 ms, 120 ms, then the tanh
  knee), and should the demo renders wait for it?
- **Q2 (`e1da3f59`).** A slot skipped by the walk gets no `ssum_set` and no overview copy. If `bad(k)` is true for it
  when the walk reaches the retry loop, `slot_range` is asked again: still 0 while the save runs, a load from the
  +Drive if the save ended meanwhile. Is that second path what `saverace` covers? And `one_due` is dropped (set to
  -1) when it names the slot being saved: can a copy be asked for during a save?
- **F114's two scripts** are `scripts/audit_tune_live.py` (host, under 2 minutes) and `scripts/audit_tune_range.py` (runner,
  about 8 minutes for 55 cells) on `audit/stability`.

## 8. Standing asks, limits, next

- **Standing asks:** 1, nothing to carry.
  2, the ledger not re-read this pass. 3, nothing new.
- **Not done:** directions 1, 2, 3 and 4 (this pass went to (a): the commit the build session fired on, and the model
  the last report said it would read); GUARD OFF and LOOSE rows (one voice, the guard idle); a cost row at TUNE's
  ends; the ColdFire side of TUNE; F100's and F101's fixes.
- **My own slips:** the first corner sweep's top rows mixed the plain corner with the two extra-knob variants; the
  table above is the plain corner and the totals say which cells are which. I first read the random sweep's "0 over
  1.0" as the model being bounded; it is CHAR's and FOLD's doing.
- **Next pass:** the decisions on F109 to F114; `fascia2/live.py` and `program.py` when they land (F112's three cases,
  the rest test, the retrigger); stage 2's build; then direction 2's poke tests on the tip.
- Findings F1 to F114. Undecided: F100, F101, F109, F110, F111, F112, F113, F114.

## 2026-12-21 night (the scheduled 19:47 ET firing; no message): the fifty-ninth report: FASCIA 2 as landed on `wip/f2`, in the walk and under the guard; F113 measured on the DSP (the sanitizer wipes the note); F112's stale line answered; F115 (a retrigger's strike is priced at the faded block's cost; FLOOR is under the heaviest strike)

Tip `262311b9` (`wip/f2`, FASCIA 2 behind `fascia.machines.FASCIA_V1`; the scratch tree with the switch False,
regenerated and assembled, nothing of it committed) and `f4d7a8e9` (`wip/t10`). **No unit risk.** FASCIA 2 is in no
build, so every finding here is at the design stage. GUARD named on every runner table; SAFE first.

No correction to report 58.

### 1. (a) What landed, checked

| commit(s) | check | result |
|---|---|---|
| `284b307`, `631b5d3` (the assembled voice alone) | `scripts/fascia2_sharc.py` run here | 30 of 30 cases PASS, the cycles as DESIGN's table (`r59_fascia2_sharc_262311b9.log`) |
| `4736780`, `ff95806`, `950fe47` (the slot in the walk) | the runner's `fascia2` step, `FASCIA_V1` False, GUARD SAFE with nothing to refuse, frame free | PASS, 15 of 15 cases, 408 s (`r59_fascia2_step_262311b9.log`) |
| `fd0cc3e`, `ce06438` (the lines never cleared; F112) | new scene, section 3 | a line struck long, short, long again equals a fresh model line bit for bit, 3 cells of 112 blocks |
| `979b6aa`, `345ccab` (the float32 model; F113) | the corner table again on `fascia2.live`, then on the DSP | bounded at SAT now, but still far past full scale; the sanitizer wipes the note (section 2) |
| `891c1a2`, `94f40cb`, `f242cd2`, `f4d7a8e` / `1677ea3` (`wip/t10`) | read only (ColdFire and harness; no emulator for them here) | nothing against them; not measured |

A note on the gate's `fascia2` step: its cases are 16 blocks. At block 16 a bowed BAR peaks at 0.004 and a bowed
TINE at 0.012: the driven bodies are compared before they speak (section 3 has how long they take). My 112-block
cells below are still inside the bow's rise for BAR, STRING, MODAL and COUPLED (peaks 0.02 to 0.05); TINE and TUBE
reach 0.49 and 0.29. A harness limit in time, not a mismatch: every block compared was equal.

### 2. F113 on the float32 model and on the DSP (sound, function; design stage)

`live.py` holds every state at SAT = 1,000 and has no bound on the sample that leaves the voice; AMP and LEV follow.
Host, `fascia2.live` at `262311b9`, `scripts/audit_f2_live_levels.py` (2 s notes held 1.5 s):

| sweep | cells | not finite | over 1.0 | over 4 | at or over 64 | largest |
|---|---|---|---|---|---|---|
| report 58's corner (FDBK 127, DEC 127, DAMP 127, CHAR 0, LEV 100) | 324 | 0 | 264 | 240 | 130 | 1,637 |
| the default panel, every EXCT x BODY, CHAR 0 | 108 | 0 | 4 | 0 | 0 | 1.55 |
| 300 random panels, CHAR 0 and FOLD 0 | 300 | 0 | 229 | 163 | 45 | 676 |
| 300 random panels, CHAR and FOLD random too | 300 | 0 | 0 | 0 | 0 | 0.62 |

So: nothing runs away to infinity any more (report 58's 361,000 is 1,637), and with CHAR or FOLD above 0 the output
is bounded at about 0.6. With both at 0 the level is whatever the feedback loop settles at. One knob from the default
panel (CHAR to 0), note 60, vel 0.8, 1 s (`r59_f2live_char0_fdbk.txt`; each cell: peak / first block over 1.0):

| EXCT, BODY | FDBK 0 | FDBK 16 | FDBK 64 | FDBK 127 |
|---|---|---|---|---|
| MALLET, BAR | 0.39 | 6.8 / 38 | 26.8 / 1 | 53.7 / 0 |
| MALLET, STRING | 0.36 | 14.7 / 46 | 61.6 / 17 | 122 / 11 (at 64 on block 548) |
| MALLET, TUBE | 0.36 | 17.1 / 23 | 48.6 / 8 | 90.6 / 5 (at 64 on block 337) |
| BOW, MODAL | 0.55 | 0.76 | 11.7 / 70 | 63.3 / 28 |
| MALLET, TINE | 0.36 | 0.82 | 0.98 | 0.99 |

FDBK 16 with CHAR 0 on a struck BAR is 17 dB over full scale within 25 ms. TINE alone is bounded (its pickup clamps).

**On the DSP, in the walk** (`scripts/audit_f2_walk_loud.py`, one track, frame free, GUARD SAFE with nothing to
refuse: KILLS 0, SKIPS 0; `r59_f2_walk_loud.log`):

| panel | the voice against `live` | what the walk does |
|---|---|---|
| MALLET TUBE, corner, note 96 | equal bit for bit to block 19 (peak 63.3) | block 20 would be 68.7: the sanitizer zeroes it, BLOWN_COUNT 0 to 1, the voice afresh: **silent from block 20 on** with the note still held (`live` goes on to 143) |
| MALLET STRING, corner + COUP, BUZZ, note 96 | equal to block 19 (63.4) | the same: wiped at block 20, silent after |
| MALLET BAR, FDBK 16, CHAR 0, note 60 | equal, 44 of 44 blocks (0.97 at block 42, rising) | nothing; no wipe in 44 blocks |
| the default panel | equal, 44 of 44 (0.43) | nothing |

The slot's buffer at the end of the dispatch (after the stock stages on it) peaks at 4.64 on the block before the
wipe, against 0.03 for the default note: about 43 dB over a default note, then a step to nothing. So on a unit this
is a very loud burst and then a dead note until the next trig, and the FUNC line's WIPE counts one.

**Two cheap bounds tried on the host** (`r59_f2live_knee_trial.txt`; neither built on the DSP):

| | default sounds at CHAR 0 | the table above | DSP cost (estimate) |
|---|---|---|---|
| the sample held to +-1 before AMP and LEV | unchanged bit for bit below 1.0 (the bowed BAR, MODAL, COUPLED and STRING defaults reach 1.1 before LEV and are clipped a little: peaks of 0.55 to 0.62 become 0.50) | every cell 0.50 | 2 instructions a sample, 64 a block, about 4 instructions of code (24 bytes) |
| CHAR's stage always on (drive 1 at CHAR 0) | every default changes: -0.1 to -1.5 dB, a residue 22 to 38 dB down | every cell 0.52 | the stage's 16 instructions a sample on voices that skip it today (about 510 a block) |

The clamp stops the burst and the wipe; it does not make FDBK a usable knob at CHAR 0 (the loop still sits at SAT and
the output is a full-scale square from FDBK 16 up). Report 58's proposal for that stands: FDBK's drive scaled by the
body's loss, decided at the strike. Scene to hold either: the corner table as a unit test on `live` (no sample over
`out_g`), and a runner case where BLOWN_COUNT stays 0 over the two corner panels above.

### 3. F112: the line that is never cleared (answered for the case measured)

`live.Guide` reads 0 until the line has been written once round (`lap`), and the DSP ANDs its reads with a mask reset
at the strike; a length or place word out of range is held inside the line. Measured in the walk, GUARD SAFE, frame
free, 112 blocks each, the DSP against a model whose line starts as NaN (`r59_f2_walk_long.log`):

| cell | trigs (block: note) | blocks differing from `live` |
|---|---|---|
| PLUCK STRING, COUP 80, FDBK 20 | 1: 36, 40: 84, 60: 36 | 0 of 112 |
| BLOW TUBE | the same | 0 of 112 |
| BOW STRING, COUP 80 | the same | 0 of 112 |
| BOW on each of the six bodies | 1: 57, 96: 64, off at 106 | 0 of 112 each |

The third note's line is the first note's length again, with the first note's words still in DDR: nothing of them is
heard. F112's first case is met. Not measured: a slot whose line was last written by another track's machine change,
and a wiped voice (the sanitizer's afresh) striking again.

How long the driven bodies take to speak (host, default panel, vel 0.8; ms to half of the note's level,
`r59_f2live_driven_onset.txt`): BOW on BAR 75 / 133 / 193 at notes 36 / 60 / 84; BOW on STRING 425 / 123 / 50; BLOW
on MODAL 227 / 315 / 294; BLOW on TUBE 36 / 11 / 3. A sixteenth at 120 bpm is 125 ms. Not a finding: a line for the
manual or the owner's ears.

### 4. FASCIA 2 under the guard: its cost in the walk at the unit's clock, and F115

`scripts/audit_post.py`, new scene `f2xN` (N FASCIA 2 tracks, `--f2panel`, `--f2panel2 --swap B`). One track, a note
every 8 blocks (trigs at blocks 2 and 10), K 1.28, TAIL 348,000 (P - TAIL 318,667), `262311b9` with `FASCIA_V1`
False. Cycles here are the DSP's own clock at K 1.28 (the unit's); the owner's bounds, 40,000 a strike and 12,000
held, are cost-report cycles: 51,200 and 15,360 on this clock.

**Cost of the slot, GUARD SAFE, ENTRY 60,000 (frame free), the guard's own before and after reads:**

| panel | strike block | held block | held against 15,360 |
|---|---|---|---|
| the default (MALLET BAR) | 17,625 | 7,600 | 0.5 x |
| HAMMER COUPLED, every colour (`fascia2_sharc.py`'s COLOUR) | 45,898 | 33,100 to 37,400 | 2.2 to 2.4 x |
| BOW STRING, every colour, FDBK 90, COUP 127 | 29,139 | 27,000 | 1.8 x |
| BOW BAR, the same | 39,225 | 32,300 | 2.1 x |
| BOW MODAL, the same | 42,278 | 33,300 | 2.2 x |
| PLUCK COUPLED, the same | 46,140 | 36,400 | 2.4 x |
| BLOW COUPLED, the same | 49,908 | 39,400 | 2.6 x |
| BOW COUPLED, the same | 50,882 | 40,300 | 2.6 x |

Every strike is inside the owner's 51,200. The held bound is met by the struck default and missed by every driven or
fully coloured panel, by up to 2.6 times. DESIGN's own table says as much for the voice alone; these are the first
figures with the slot around it (records, the copy between L2 and L1, the output) and at the unit's clock.

**F115 (function; sound at the frame's edge; design stage).** Two things, one cause: the guard's price for a FASCIA 2
strike is not the strike's.

1. `slot.FLOOR` is 40,000 and the guard compares it on the DSP's clock. The heaviest strike block measured is 50,882
   (BOW COUPLED), 45,898 for the panel DESIGN calls the worst. By the tree's own rule for STRATA (the measure at K 1
   x 1.15) it would be 45,700; at the unit's K with the same margin, 58,500.
2. A trig on a sounding voice fades the old voice on the trig block and strikes on the next. `around()` asks FLOOR
   only on a block with the trig bit; the strike block has none, so it is asked the last block's cost x 1.25.

Measured, GUARD SAFE (`r59_f2post3.log`, `r59_f2post_swap.log`):

| scene, ENTRY | block 10 (the trig) | block 11 | block 12 |
|---|---|---|---|
| HAMMER COUPLED colours both notes, 180,000 | **the sounding voice is left out** (no after-read; our part ends at 217,201): one silent block in the old note | the faded block, 32,455; cost word 25,044 before it (it fell while left out) | the strike, 45,864, ending at 260,960 |
| the default, then HAMMER COUPLED colours from block 10 (a lock on the step), 180,000 | the faded block with the new knobs, 19,228 | **the strike, 45,864, on a cost word of 19,228** (asked 24,035 by `around()`'s rule; the ask not read from the DSP this pass), ending at 261,564 | 37,355 on a cost word of 23,941 (the word rises at most 1.245 x a block) |

At the same ENTRY a first strike is admitted with its before-read at 214,716 and FLOOR 40,000, and at ENTRY 186,000
it is refused: SAFE's line for this slot is between 254,716 and 260,716. Both retriggered strikes above ran past it
(260,960 and 261,564). With one voice that is still 55,000 under P - TAIL, so **no frame overrun was measured**; what
it costs is the room of the voices after it in the walk, and in the first row a one-block hole in the old note before
its fade (the family of F100). The note itself is not lost: it strikes two blocks after its trig.

GUARD OFF, the same COUPLED panel (`r59_f2post_off2.log`): started at ENTRY 195,000 (worst end 278,759, 39,908 under
P - TAIL), refused from 210,000 up: OFF refuses a FASCIA 2 strike too, its edge between ENTRY 195,000 and 210,000 against SAFE's 180,000 to 186,000.
FASCIA 2 has no deadline check inside the voice (FASCIA 1 has): once admitted it runs to its end. By arithmetic, not
measured: the next slot of the walk sees the clock, so the overrun past the guard's line is one voice's under-ask
(22,000 in the second row); at OFF's upper bound that ends about 10,000 under P - TAIL. LOOSE not run.

Direction 2, as far as this goes: the slot's cost word fell on the block it was left out (33,391 to 25,044). No poke
test this pass.

**Proposals (none built):**

- FLOOR from the measure: at least 51,000 x the margin, or a floor by BODY and exciter kind as FASCIA 1's
  `fascia_floor` (a `floor_code`; a 4-entry table would cover struck, driven, COUPLED, COUPLED driven).
- The strike block asked as a strike: `around()` takes the slot's `pending` word beside the trig bit (the slot's
  word is in L2 at a fixed place; an estimate of 5 to 6 instructions, about 36 bytes), or the walk keeps last block's
  trig bits for one block. 0 bytes instead: strike on the trig block when the slot is not sounding (as now) and, on a
  retrigger, price the trig block at FLOOR + the old voice's cost (then the fade and the strike can share the block,
  and the note is a block earlier).
- Scene: `f2x1` with `--f2panel2 --swap`, asserting that the strike block's ask (the `--ask` site) is at least its
  cost, and that our part ends under SAFE's line on it; and the 180,000 row asserting no left-out block between a
  trig and its strike.

### 5. For the build session

- Q1. The clamp or the knee for F113, or FDBK's drive scaled first and a clamp behind it? The renders the owner
  approved were made with CHAR at its default, so none of them shows this.
- Q2. Is the held bound (12,000) meant per panel or for the default sounds? If per panel, section 4's table is 1.8 to
  2.6 times over for every driven or fully coloured panel, and LIGHT (half) would not close it.
- Q3. The sanitizer's afresh on a FASCIA 2 slot: the magic is cleared and `fresh()` runs; the lines stay as they
  are and the next strike resets `lap`. I read that as safe; say if a case is meant to differ.

### 6. Standing asks, limits, next

- **Standing asks:** 1, nothing to carry. 2, the ledger not re-read this pass. 3, nothing new.
- **Harness limits:** the runner's ENTRY is constant in a run; K 1.28 is the owner's unit's figure for FASCIA 1's
  code, not measured for FASCIA 2's (more DDR reads: the lines); the ColdFire side of FASCIA 2 (pages, records,
  old projects) not run; a background job here only advances while a command waits, so the runs are short.
- **Not done:** LOOSE; OFF at the retrigger rows; the ask read from the DSP; two or more FASCIA 2 tracks; a poke test
  (direction 2); directions 3 and 4; `machines.py`'s record choices for old projects (`80d811f`); the ColdFire
  commits measured; F100's and F101's fixes.
- **My own slips:** the first GUARD OFF sweep and the first SAFE sweep sat wholly above the admission line (nothing
  started; six runs that only bound the line from above); the first level sweep ran in the foreground past its
  limit and was restarted shorter (2 s notes, not 3).
- **Next pass:** backlog is 9 with F115, so (a), (b) and tooling only until decisions land: the answers to Q1 to Q3,
  FASCIA 2's guard costs and gate scenes when they land, the poke test on its cost word.
- Findings F1 to F115. Undecided: F100, F101, F109, F110, F111, F112, F113, F114, F115.

## 2026-12-22 morning (a firing at 09:33 ET, the minute `bb80a8fa` landed on `wip/f2`; no message): the sixtieth report: F113's ceiling, F114's test and F115's floor checked on 0.62-t11's source; F100, F101 and F115 (2) checked on `wip/t12`; the gate's list lacks the new test; F116 (the ceiling's gain steps: clicks on held low notes); F117 (SILT 2 still steps after a two-block gap); the poke test on FASCIA 2's cost word

Tips: `bb80a8fa` (`wip/f2`, 0.62-t11's source: FASCIA 2 on, CONTACT out) and `35121310` (`wip/t12`: SILT 2, slim
STRATA, the strike rules). **No unit risk.** Neither tree is gated or in a build. GUARD named on every runner table;
SAFE first. Runner rows: K 1.28, TAIL 348,000 (P - TAIL 318,667, LIMIT 235,418, HARD 277,085).

**A correction to report 59 first.** It named `wip/f2`'s tip `262311b9` throughout; the commit is `262311bb`. Nothing
measured changes.

### 1. Summary

- **The gate's list lacks `test_tune_range.py` (test gap; it fails a gate).** `ship_gate.py` names `test_ungated`,
  and `test_ungated` fails on both trees because the new file is in no list. 0.62-t11's unit step fails as the tree
  stands. Section 3.
- **F113's port is right on the level.** Corner 324 cells: at most 1.38 (was 1,637); 300 random panels with CHAR 0
  and FOLD 0: at most 3.33 (was 676); none near 64. In the walk the two corner panels that were wiped at block 20 now
  equal `live` for 120 of 120 blocks with BLOWN_COUNT 0. FDBK 16 with CHAR 0 on a struck BAR peaks at 0.39 (was 6.8).
  Section 2.
- **F116 (sound; design stage). The ceiling's gain steps down at a block's first sample.** On held low notes of
  MODAL, COUPLED and BAR that is a click many times a second: 37 of 864 plain panels, the step up to 16 times the
  largest step anywhere else in the note. A host trial (Y) removes all but one of them with no louder note. Section 2.
- **F115 (1) is met in what I measured**: nine panels, every strike block under its floor at K 1.28 (the heaviest
  34,506 against 44,000). FASCIA 2's cost fell by about a third since report 59. Section 4.
- **The poke test (direction 2) on FASCIA 2's WHOLE passes**: forced to 100,000 on a held note, it falls 1/256 a
  block while the voice is left out, the voice returns after 125 blocks (83 ms) and sounds on. Section 5.
- **F100, F101 and F115 (2) on `wip/t12` are right in their scenes**, F100 on SAFE, LOOSE and OFF. Section 6.
- **F117 (sound; design stage). SILT 2 keeps F100's step**, one block later: its old note fades on the block after
  the trig, and `GAP_OLD` zeroes only the trig's block. Step 0.044, the note's whole level. Section 6.

### 2. F113's port (`04661836`, `28dde30c`, `10101759`), and F116

**The level, host** (`fascia2.live` at `bb80a8fa`, `scripts/audit_f2_live_levels.py`, 2 s notes held 1.5 s; report
59's figures in brackets):

| sweep | cells | not finite | over 1.0 | over 2 | at or over 64 | largest |
|---|---|---|---|---|---|---|
| report 58's corner | 324 | 0 | 44 (264) | 0 | 0 (130) | 1.38 (1,637) |
| the default panel, every EXCT x BODY, CHAR 0 | 108 | 0 | 0 (4) | 0 | 0 | 0.84 (1.55) |
| 300 random panels, CHAR 0 and FOLD 0 | 300 | 0 | 52 (229) | 10 | 0 (45) | 3.33 (676) |

The build session's own figures (1.38 and 3.03) agree; my random sweep is a different length. The fourth sweep of
report 59 (CHAR and FOLD random) was not run again: it was bounded at 0.62 before the change.

**The level, on the DSP in the walk** (`scripts/audit_f2_walk_loud.py --nb 120`, one track, frame free, GUARD SAFE
with nothing to refuse: KILLS 0, SKIPS 0; `r60_f2_walk_loud.log`):

| panel | the voice against `live` | peak | BLOWN_COUNT |
|---|---|---|---|
| MALLET TUBE, corner, note 96 (wiped at block 20 in report 59) | 0 of 120 blocks differ | 0.47 | 0 |
| MALLET STRING, corner + COUP, BUZZ, note 96 (wiped at block 20) | 0 of 120 | 0.91 | 0 |
| MALLET BAR, FDBK 16, CHAR 0, note 60 | 0 of 120 | 0.39 | 0 |
| the default panel | 0 of 120 | 0.43 | 0 |

F113 is closed as far as I can measure it. FDBK is a usable knob at CHAR 0 now (BAR at note 60: 0.39, 0.40, 0.57,
0.65 at FDBK 0, 16, 64, 127).

**F116 (sound; design stage). The gain's step.** `_ceiling()` follows the block's peak (`lvh`, falling 0.985 a
block). Over CEIL (1.0) the gain eases 15 % of the way to its target each block. Over CEIL_SNAP (2.0) it is set to
the target at once: `og = min(og, t)`, at the block's first sample. A body whose level hovers around 2.0 (a low
COUPLED or MODAL beating, a bowed COUPLED) crosses that line again and again while the eased gain lags behind, so
each crossing is a step of 1 to 4 dB in the gain.

The smallest reproduction, host only (`scripts/audit_f2_ceiling_snap.py`; `live` is the DSP bit for bit in every
cell above): the default panel, BODY COUPLED, EXCT BOW, CHAR 0, note 36, held 0.6 s. 73 steps, each 1.7 to 2.0 dB;
the output's step at those samples is 0.165 against 0.012 for the largest step between two samples anywhere else in
the note.

The scan (the default panel; 6 EXCT x 6 BODY x FDBK 0, 64, 127 x notes 36, 48, 60, 72 x CHAR 0 or its default; 864
cells, 0.6 s held; `r60_f2_ceiling_scan_*.txt`), and report 58's corner (324 cells, 1 s):

| | cells that step | step over twice the largest elsewhere | worst ratio | largest peak |
|---|---|---|---|---|
| scan, the tip | 64 | 37 (30 at CHAR 0, 7 at CHAR's default) | 16.3 x | 0.936 |
| scan, trial Y | 18 | 1 | 4.2 x | 0.936 |
| scan, trial Z | 2 | 1 | 17.6 x | 1.100 (9 cells over 1.0; none at the tip) |
| corner, the tip | 142 | 33 | 15.9 x | 1.381 |
| corner, trial Y | 90 | 11 | 7.9 x | 1.403 |
| corner, trial Z | 89 | 14 | 20.8 x | 2.012 |

Every stepping cell of the scan is at note 36 or 48 (46 and 18 cells), on COUPLED, MODAL or BAR. With CHAR at its
default the saturator after the ceiling softens the step to 2 to 3 times the largest elsewhere. Four cells:

| panel (the default but) | steps in 0.6 s | largest | the output's step there / the largest elsewhere | trial Y |
|---|---|---|---|---|
| BOW COUPLED, CHAR 0, note 36 | 73 | -2.0 dB | 0.165 / 0.012 | 0 steps |
| HAMMER COUPLED, FDBK 64, CHAR 0, note 36 | 55 | -3.8 dB | 0.262 / 0.016 | 2 steps, 0.068 |
| MALLET COUPLED, FDBK 127, CHAR 0, note 36 | 77 | -3.0 dB | 0.259 / 0.017 | 4 steps, 0.015 |
| HAMMER COUPLED, FDBK 127, CHAR default, note 48 | 53 | -3.9 dB | 0.102 / 0.049 | 2 steps, 0.019 |

**Two trials, host only, neither built on the DSP:**

- **Trial Y** (`--trial`): the gain steps only as far as holds this block's peak under 2.0 (`if fb_lv * og > 2:
  og = 2 / fb_lv`), and above CEIL_SNAP it reaches its target by the block's end (the ease at 1 instead of 0.15).
  A note that never passes CEIL is untouched: in the 624 scan cells whose gain never moves at the tip, trial Y's
  peak is equal. Where the tip steps, trial Y's peak is 0.00 to 0.29 dB higher. DSP cost, an estimate: one multiply,
  one reciprocal of the kind the line above it already uses and one select, once a block: 8 to 12 instructions (48
  to 72 bytes; RESUME gives 46,293 bytes of image free on t11).
- **Trial Z** (`--snap 4.0`): CEIL_SNAP at 4.0, nothing else. 0 bytes. It removes the steps from all but 2 of the 864 plain panels, but lets nine of them over full scale (1.10 at most; none at the tip) and makes the steps that remain larger (0.30 against 0.017). Trial Y is the better of the two: fewer loud steps than the tip everywhere and no louder note.

Scene to hold either: the scan as a unit test on `live` (no step at a block's first sample over twice the largest
step elsewhere, for the 864 cells), beside the level test.

**Severity: sound.** What I did not do: listen. The measure is a sample step against the note's own largest step;
at 16 times it is a click by any reading, at 2 to 3 times (CHAR's default) it may pass.

### 3. F114's test, and the gate's list (test gap)

`test/test_tune_range.py` at `bb80a8fa`: 9 of 9 pass here (CONTOUR twice, SPALL, STRATA twice, JUNCTION's four
types; six cells each, 12 blocks, the program against its float32 model, finite). The cells are the ones report 58
asked for: the two ends, an odd fine byte, a high note on top.

`ship_gate.py` does not name it. `test/test_ungated.py` (in the gate's unit list since `3526157c`) then fails:
`test_every_test_file_is_in_the_gate_or_named_here`, `({'tune_range'}, set())`. The same on `wip/t12` at
`35121310`. So as the trees stand the unit step of 0.62-t11's gate fails, early; and until the name is added F114's
cells run in no gate. `docs/audit/data/r60_test_tune_range.log`. Pushed first, at 10:11 ET, in `TO-BUILD.md`.

Not in the test, as report 58 listed: FASCIA 2's own TUNE (its `fascia2` step covers its range or not: not checked
this pass), ORGAN and SILT 2.

### 4. FASCIA 2's cost at the tip, and F115 (1)

`scripts/audit_post.py --scene f2x1`, one track, note 48, a note every 8 blocks, **GUARD SAFE**, ENTRY 60,000 (frame
free), `bb80a8fa`. The guard's own before and after reads, the DSP's clock at K 1.28 (`r60_f2post_*.log`):

| panel | strike block | its floor (`strike_floor`) | held block | held against 15,360 (the owner's 12,000 x 1.28) |
|---|---|---|---|---|
| the default (MALLET BAR) | 14,091 | 25,000 | 6,620 | 0.4 x |
| MALLET MODAL | 16,040 | 25,000 | 7,060 | 0.5 x |
| MALLET COUPLED | 20,124 | 31,000 | 11,100 | 0.7 x |
| BOW MODAL | 20,608 | 31,500 | 16,553 | 1.1 x |
| BOW COUPLED | 25,642 | 37,500 | 20,992 | 1.4 x |
| HAMMER COUPLED, every colour | 27,746 | 37,500 | 18,500 to 18,700 | 1.2 x |
| BOW STRING, every colour, FDBK 90, COUP 127 | 22,876 | 38,000 | 20,851 | 1.4 x |
| BLOW COUPLED, the same | 33,379 | 44,000 | 26,590 | 1.7 x |
| BOW COUPLED, the same | 34,506 | 44,000 | 27,731 | 1.8 x |

Against report 59: the heaviest strike 50,882 to 34,506, the heaviest held 40,300 to 27,731, the default 17,625 /
7,600 to 14,091 / 6,620. **Every strike is under its floor on the unit's clock, by 22 to 44 %.** F115 (1) is met in
these nine panels.

One note for the record, not a finding. The floors are rprof's figures x 1.15 (`test_fascia2_slot.MEASURED`, K 1),
and `35121310` moved SILT 2's and STRATA's floors to x 1.28 but not FASCIA 2's. FASCIA 2's hold anyway because
rprof's figure has the idle walk in it (its MODAL is 21,707; the slot's own strike at K 1.28 is 16,040). If the
MEASURED table is ever re-made from the slot's own reads, x 1.15 would be under the unit's clock.

Q2 is answered (the owner's 12,000 is for the ordinary sounds): the struck panels are inside it, the driven ones 1.1
to 1.8 times over, as the table shows.

### 5. The poke test on FASCIA 2's cost word (direction 2)

One held note (HAMMER COUPLED, every colour), ENTRY 150,000, the slot's WHOLE forced on block 6
(`audit_post.py --poke WHOLE:6:V --every 200`; `r60_f2post_poke*.log`):

| GUARD | poked to | what happened |
|---|---|---|
| SAFE | 100,000 | left out from block 6; WHOLE falls 1/256 a block (61,351 at block 131); **the voice runs again on block 131 and sounds on** (WHOLE then its run's cost, 18,767). 125 blocks out, 83 ms |
| SAFE | 160,000 | left out; WHOLE 101,653 at block 122, still falling when the run ended (170 blocks); by the same rule back at about block 251 |
| SAFE | 400,000 | left out; 352,926 at block 38; by the same rule back after about 480 blocks (0.32 s) |
| LOOSE, ENTRY 180,000 | 400,000 | as SAFE (left out, falling 1/256 a block) |
| OFF, ENTRY 180,000 | 400,000 | never left out: OFF does not ask a sounding voice its WHOLE; the word is the run's cost again on the next block |

The return line fits `RETURN_MARGIN`: the clock (185,060) + 1.5 x WHOLE under HARD (277,085) gives 61,350. The
slot's COST word falls to 0.75 and 0.56 of itself on the first two left-out blocks and then holds; nothing reads it
for the return. A strike asks its floor, not WHOLE (`guard_floor` writes FPW), so a new note would not wait for the
word at all. **No deadlock: the word falls on blocks the voice is left out, and the note comes back.** Not poked:
STRIKE and TAIL for a FASCIA 2 slot (STRIKE reads 0 throughout: FASCIA 2 keeps no strike record), SILT 2's and
STRATA's words on `wip/t12`.

### 6. `wip/t12` at `35121310`: F100, F101, F115 (2), and F117

**F100 (`GAP_OLD`).** Report 48's scene: one track struck on block 2, a stock burst on blocks 28 and 29
(`audit_strikecut.py --ebump 28:29:300000`), a trig on block 30; ENTRY 60,000 otherwise (`r60_t12_f100_*.rows`):

| machine, GUARD | block 30 (the trig): step in | report 48 | the note |
|---|---|---|---|
| STRATA, SAFE | 0.000 (the block is silent) | 0.511 | heard from block 32, as in a free frame |
| STRATA, LOOSE | 0.000 | 0.511 | the same |
| STRATA, OFF | 0.000 | 0.511 | the same |
| CONTOUR, SAFE | 0.000 | 0.433 | block 31 |
| ORGAN, SAFE | 0.000 | 0.067 | block 31 |
| FASCIA 2, SAFE | 0.000 | (FASCIA 1: 0.304) | block 31 |
| **SILT 2, SAFE** | 0.000 | not run | **block 31 is the old note from 0.044: F117** |

STRATA's free-frame rows (no burst) are report 48's sample for sample (0.14641 into block 30, 0.00044 into block
32). The port is right for the four machines it was written for.

**F117 (sound; design stage: SILT 2 is in no build).** SILT 2 handles a trig on a sounding voice over two blocks:
the old note sounds on through the trig's block and fades on the next (`pending` set on both; `cf0dbe3b`). After a
gap, `GAP_OLD` zeroes the trig's block only. The next block is not struck and not back from a gap, so it plays: the
old note's fade from its full level, straight after three silent blocks.

| SILT 2, default knobs, GUARD SAFE | block 29 | block 30 (the trig) | block 31 | block 32 |
|---|---|---|---|---|
| frame free | the note, 0.047 | the old note sounds on, 0.045 | its fade: step in 0.0016, inside 0.0018 | silent (the set-up block) |
| a burst on blocks 28 and 29 | left out | zeroed by `GAP_OLD` | **step in 0.044**, inside 0.0019: 24 times | silent |
| a burst on blocks 27 to 29 | left out | silent (no `pending`: a plain start) | silent | silent; the note rises from nothing, first heard on block 33, no step |

The smallest reproduction: `audit_strikecut.py --kind silt --n 1 --strike 2 --retrig 30 --ebump 28:29:300000
--k 1.28 --tail 348000 --entry 60000 --gmode 0 --dump 1`, then `audit_gap_show.py FILE 0 26 36`. As F100, it needs
a forced burst; I have no pattern-only reproduction.

A fix, not built: in `after()`'s gap test, zero every block on which the voice is back from a gap and `pending` is
still set, not only the struck one, and keep the gap's mark until `pending` clears (the zeroed block must not count
as "ran"). The test and the zeroing are already there; an estimate of 2 to 6 more instructions (12 to 36 bytes).
Or SILT 2's own form: when the slot did not run the block before, skip the sound-on and the fade and set the note
up at once (the note two blocks sooner). Scene: the row above, asserting the step into blocks 30 and 31 is no more
than the free frame's.

**F101 (`WAIT_STRUCK`).** Report 48's scene: the trig on block 30, a burst on the 15 blocks after it
(`--ebump 31:45:300000`), GUARD SAFE:

| machine | left out | first heard | report 48 |
|---|---|---|---|
| STRATA | blocks 31 to 45, the burst's 15 | block 47 (its strike block 46 is silent by design) | left out 33 blocks, heard 23 ms after the trig |
| CONTOUR | the same 15 | block 46 | the same family |

The rest's hold is gone: the note strikes on the first block after the burst. KEPT stays 0 through the wait and
SKIPS counts 15: the waiting note is still uncounted as a kept note. Say if that matters to the FUNC line.

**F115 (2).** `audit_post.py --scene f2x1 --ask 1`, GUARD SAFE, ENTRY 180,000 and 186,000, the default panel then
HAMMER COUPLED with every colour from block 10 (a lock on the step):

| block | what runs | cost | asked (`--ask`) |
|---|---|---|---|
| 10, the trig | the old note's fade with the new knobs | 13,685 | -4,167: the new panel's floor, 37,500, against HARD |
| 11, no trig bit | **the strike** | 27,694 | **-4,167: the same floor** (report 59: the faded block's cost x 1.25, 24,035 for a strike of 45,864) |
| 12 | held | 22,704 | -13,973 (WHOLE) |

The strike is asked as a strike and costs less than its floor. With the heavy panel on both notes at ENTRY 180,000
the sounding voice is no longer left out on the trig block (fade 17,531, strike 27,674): report 59's one-block hole
does not occur there. The costs have fallen, so 180,000 is no longer the edge; I did not search for the new one.
Both blocks of a retrigger now ask the full floor, the trig's block too, where only a fade runs.

Not checked on `wip/t12`: SILT 2 and slim STRATA against their models (the build session's own steps), their floors
against the slot's reads at K 1.28, the runner steps `koff` and `sstress` as changed.

### 7. For the build session

- The gate's list: `test_tune_range` (section 3).
- F116: trial Y, or another form? Trial Z (one constant) trades the steps for notes over full scale.
- F117: the guard's form (one rule for every machine that waits more than a block) or SILT 2's own?
- Q1. Should a note that waits (F101) show in KEPT?

### 8. Standing asks, limits, next

- **Standing asks:** 1, nothing to carry (FASCIA 2 and SILT 2 are RIFT's own). 2, the ledger not re-read this pass.
  3, nothing new.
- **Harness limits:** F116 is measured on the host model only (equal to the DSP in every cell compared, none of them
  a stepping cell); K 1.28 is the owner's unit's figure for FASCIA 1's code; the runner's ENTRY is constant in a
  run but for `--ebump`; F100, F101 and F117 need a forced burst; the ColdFire side of FASCIA 2 and SILT 2 not run
  (no ColdFire emulator here).
- **Not done:** a stepping cell on the DSP; the SAFE edge of a FASCIA 2 retrigger at the new costs; two or more
  FASCIA 2 tracks; SILT 2 and slim STRATA measured under the guard (cost, floors, poke); `wip/s2`'s 45 commits read
  only in part; directions 3 and 4; LOOSE and OFF on the F101 and F115 rows.
- **My own slips:** the poke runs were queued once with `--every` given twice and failed at once (rerun); the first
  SAFE poke (400,000) and the second (160,000) were too high to show the return inside their runs, so the return is
  shown by a third; one host job was started without detaching and was killed by its shell's limit (restarted).
- **Next pass:** the decisions on F116 and F117; SILT 2 under the guard on `wip/t12` or its successor (cost at
  K 1.28 against its floors, the poke test on its words, a stepping scan of its ceiling); then direction 3.
- Findings F1 to F117. Undecided: F116, F117.

## 2026-12-22 late morning (the same firing; its message arrived after report 60 was pushed): the sixty-first report: F116's fix and the gate's list checked at `7fe4d8fe`; slim STRATA (`26b93690`) checked on `wip/t12`

Tips `7fe4d8fe` (`wip/f2`, landed 17 seconds after report 60) and `35121310` (`wip/t12`, which carries `26b93690`).
**No unit risk.** GUARD SAFE on every runner row; K 1.28, TAIL 348,000.

**A correction to report 60's LOG row first.** It said the firing had no message. It had one, delivered after the
pass: "Landed: FASCIA 2 for 0.62-t11 ... `wip/f2`, `bb80a8fa`. Also new: STRATA slimmed bit for bit, `wip/strata`,
`26b93690`." Report 60 covered the first half; this covers the second, and the commit that answered report 60's
first push.

### 1. `7fe4d8fe` checked (F116's fix, the gate's list)

| what | check | result |
|---|---|---|
| `test_tune_range` in `ship_gate.py` | `pytest test/test_tune_range.py test/test_ungated.py test/test_fascia2_driven.py` | 71 passed (`r61_tests_7fe4d8fe.log`); `test_ungated` passes |
| F116: trial Y's rule and CEIL_FALL 0.997 (was 0.985) | report 60's scan, 864 plain panels, host | **0 cells step** (64 before); no block's first sample steps over 1.5 times the largest step elsewhere; largest peak 0.923 (0.936) |
| the same | report 58's corner, 324 cells | 45 step, 4 over twice, worst 3.3 times (142, 33, 15.9 before); largest 1.380 (1.381); none over 2, all finite |
| the level on the DSP | `audit_f2_walk_loud.py`, the two corner panels, 120 blocks | 0 of 120 blocks differ from `live`; peaks 0.47 and 0.91; BLOWN_COUNT 0 |

**F116 is fixed in what I measured.** One thing the slower fall changes, read and not measured: a note that passes
CEIL at its strike keeps its gain down for longer (the held peak takes about 230 blocks, 150 ms, to fall from 2.0 to
1.0; it was about 46). That is the level of loud notes over their first tenth of a second, not a fault. Not done: a
stepping cell on the DSP (there is none left in the scan to run); listening.

### 2. Slim STRATA (`40b5a81a`, `c0561896`, `26b93690`), on `wip/t12`

| check | result |
|---|---|
| `test/test_strata_program.py` | 39 passed (`r61_t12_test_strata.log`) |
| the free-frame retrigger scene of report 48, default knobs | report 48's samples to the fifth decimal (0.14641 into block 30, 0.00044 and 0.02350 on block 32): the slim loop is the old sound in that scene |

Cost and floors, one voice, `audit_strikecut.py --kind strata` and `strata-heavy` (DETH, COHE, RING, BED at 127),
GUARD SAFE, ENTRY 60,000, the walk's own run times at K 1.28:

| panel | strike block | its floor | held block |
|---|---|---|---|
| default (no COHE, RING, BED) | 18,654 | 34,000 | 14,879 |
| heavy | 43,531 | 58,900 | 38,909 |

Both strikes are under their floors on the unit's clock, and the asks read from the DSP are the floors less half of
HARD - LIMIT (13,166 and 38,066). The build session's 52,085 and 47,000 for the old loop are K 1 figures (66,700 and
60,200 on this clock): the heavy voice's held block is down by about a third, the default's by more. Not measured:
STRATA under a crowded frame, the poke test on its words, LOOSE and OFF.

### 3. Standing asks, limits, next

- Standing asks, harness limits and the next pass as report 60. F116 now has a decision and a checked fix.
- Findings F1 to F117. Undecided: F117.
