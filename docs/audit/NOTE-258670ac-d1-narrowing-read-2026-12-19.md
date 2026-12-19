# A short pass beside report 43: `258670ac` (D1 on, narrowed) read, not measured

2026-12-19, the firing at 14:53 ET (the minute `ef1a4460` landed on `wip/f3`; no message text reached the session).

**Why this is a note and not a numbered report.** The LOG's newest row is the 13:47 pass's "started" row with no
"stopped", and that pass pushed `ffd03dd7` (report 43's tools and first data) seven minutes before this firing: it is
still writing. By the one-session rule this pass does (a) and (b) only and stops. It writes this one new file and
touches neither `STABILITY-AUDIT.md`, `TO-BUILD.md` nor `LOG.md`, so the running pass's pushes cannot conflict; its
LOG row is at the bottom here, for the running pass (or the next) to fold in. Nothing below is numbered as a finding:
the running pass owns the next F number.

**What was done, and what was not.** The container was fresh and no bench was rebuilt (the running pass has one;
two passes measuring the same commit is the overlap the rule forbids). Everything below is **by reading the source on
`wip/f3` at `ef1a4460`** (`guard.py`, `fascia/program.py`, `sampler/program.py`, the regenerated objects' addresses,
`memmap-footprint.json`). No runner scene was run; no GUARD setting applies to a reading. Each point says what scene
would measure it.

## (a) `258670ac`: STEAL_HELD on, STEAL_HELD_OTHER

It answers D1 (reports 39 and 40). No question was put to the auditor in `ef1a4460`.

### Checked and right, by reading

1. **The word.** `LASTBITS = GUARD + 0x3C` (0x2DE03C). No object named that address at `a2a33754` (`fascia`, `perc`,
   `smp`, `mverb`, `smear`, `ping`, `page_slip`, `idle_load`, `block_count`, `entry_mark`: 0 hits each); it sits
   between `SKIPS_PREV` (+0x38) and `COST_PERC` (+0x40). `memmap-footprint.json` gains the span for FASCIA and PERC.
   `guard.py`'s comment at QUIET_N says "both words checked free (test_guard_words)"; `test_guard_words.py` is generic
   over the guard's names, so LASTBITS is covered without an edit.
2. **The bit matches the slot.** `keep_triggers` stores `trig_word >> 16` (after KEPT's bits are ORed in), and the
   walk's own tests read "this slot struck" as `(trig >> 16) AND (1 << t)` (`skipped()`, the KEPT_OFF lines). `held()`
   compares LASTBITS with `1 << t` from the same `t_word`. Same numbering.
3. **A kept strike does not defeat it.** A new note left out on its strike block is struck again the next block, and
   that block rewrites LASTBITS to the kept bit, which is still "another slot" for the old held voice. Walked through:
   held A, new B struck at block N and kept: A left out at N and N+1, LASTBITS = B at both, A stolen at N+1. And a lone
   bell kept on its own strike block has LASTBITS = its own bit: protected, as guardmark needs.
4. **Staleness.** LASTBITS is never cleared, but it is read only under `TRIGPREV <= 0` (a strike within STRIKE_QUIET,
   8 blocks), and every strike block rewrites it. Before the first strike after boot the word's value does not matter
   for the same reason.
5. **Q-R-29's `PLAY_GO`** (not an audit item; read in passing): `go()` sets `rst = 2` under `rst == 1 and rmode == 1`,
   the same store `on_play()` makes on the first note. Nothing else differs between the two starts.

### Two things the narrowing does not cover (questions, with the scene that would settle each)

**N1. Two notes struck on one step: the narrowing does not apply, and the later-walked one is stolen two blocks after
its own strike.** With A and B struck in the same block LASTBITS has two bits, so it is "not this slot's bit alone"
for both. If both are let in on their strike block and one is then left out two blocks in a row inside STRIKE_QUIET
(a FASCIA note's sounding blocks cost more than what its strike was admitted on: report 42's F93 figures), it is
stolen: the guardmark symptom ("lost two blocks after its own strike") with a sibling instead of nothing. This may
well be what D1 means (one of two notes that cannot both fit goes for good, where v0.61 thinned both: the Q-R-13
fades), but TAKEN records the narrowing as "a NEW note needs the room", and here neither note is older.
- Severity: sound (a chord note silent for its length on a tight project). Not a unit risk.
- Scene: guardmark's STEAL scene with a second bell struck on the same step, SAFE first then OFF, ENTRY at the unit's
  figures (150,000 and 170,000), K 1.28, TAIL 348,000: which slot is stolen, at which block, and whether the other
  then plays whole.
- If the owner's sense is "never the newest": test `LASTBITS AND (1 << t) == 0` instead of `LASTBITS != (1 << t)`
  (an AND and a zero test in place of the compare: expected 0 to +2 bytes, **not assembled here**). The cost of that
  choice: a same-step pair that cannot both fit is thinned again as before D1. So this is a choice, not a fix; the
  auditor does not recommend it over the tip without the scene's table.

**N2. "Another slot" includes a slot that needs no new room.** CONTACT and CHORUS (the FX machines) pass
`trig=TRIG_WORD` to `around()` like the voices, so a trig on an FX track sets a bit in LASTBITS and TRIGPREV. An FX
machine runs every block whether struck or not, so its trig asks for no room, yet for the next 8 blocks any held voice
left out twice in a row is now stolen (before D1 only a released one was). A pattern with trigs on an FX track every
step or two keeps that window open for the whole pattern.
- Severity: sound, on a frame already tight. Not a unit risk.
- By reading only: whether the ColdFire sends a note-on bit for an FX track's trig was not checked here (no ColdFire
  bench), and whether stock FM tracks' notes reach the word was not checked either (if they do, that is right: they do
  take the frame's time).
- Scene: report 39's held vibraphone at ENTRY 150,000 and 170,000 with one CONTACT slot struck every 4 blocks and no
  other note, SAFE then OFF: is the vibraphone stolen.
- If it is and it should not be: mask LASTBITS with the bits of slots whose machine is a voice before the compare, or
  have the FX machines' strikes not write LASTBITS. Neither is sized here.

### What still wants measuring on `258670ac` (for the running pass or the next)

- Report 40's scene on the tip (held vibraphone beside HAT and KICK, ENTRY 150,000): TAKEN quotes report 40's figures
  (stolen at block 12, worst end 273,907, KILLS 0), which were measured on plain STEAL_HELD at `506c39e2`, not on the
  narrowed switch.
- The poke test direction 2 asks of any new word: LASTBITS forced to all ones, to 0 and to the held slot's own bit
  with TRIGPREV open; it should cost at most one wrong steal or one missed steal and be right after the next strike.
- N1's and N2's scenes.
- Trial I (report 40) against the narrowed switch: both now read "who was struck", and they may share a word.

## (b) Questions to the auditor

None new in `ef1a4460` or `258670ac`. "Report 40's trial I stays deferred to the next pass" is the build session's
note to itself.

## The LOG row this pass owes (to be folded into `LOG.md` by the pass that next writes it)

| time (ET) | commit | what | why | what it changes |
|---|---|---|---|---|
| 14:53 to about 15:15 | this file's commit | **A firing at 14:53 ET, the minute `ef1a4460` landed; no message.** The LOG's newest row was the 13:47 pass's "started" with a push seven minutes old: **another pass still writing, so (a)/(b) only.** New: `258670ac` (D1: STEAL_HELD on with STEAL_HELD_OTHER, LASTBITS; Q-R-29 PLAY_GO), `ef1a4460` (TAKEN). Read, not measured (no bench built, on purpose): the word free and in the footprint, the bit numbering, the kept strike, staleness all right; two questions (N1 a same-step pair is outside the narrowing; N2 an FX track's trig opens the steal window); four things to measure. No shared file touched. No message to the owner (no unit risk, no decision only he can make). Standing asks: not reached. **Stopped.** | (a) the one commit answering D1 | one new document |
