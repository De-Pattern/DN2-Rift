"""v0.27: the frame-time guard (docs/sharc-load.md, "The frame-time guard").

The owner's v0.26 report: two PERC tracks p-locked with a sample track and an FM track
gave a loud click and then no audio at all until a reboot. Each of our voices runs inside
the SHARC's per-frame work (the per-block routine, after the stock machines), and an
exact Machinedrum voice costs up to about 40,000 instructions a block. If the frame's
work runs past the frame, the audio stops.

So before each of our voices the loop asks the core's cycle counter how far into the
frame it is, and plays the voice only if its expected cost still fits under a limit;
a voice that does not fit is silent for that block (its buffer zeroed, its state kept)
and counted. The time a frame has is measured: entry_mark.asm stores EMUCLK as the
handler calls the per-block routine (MARK0), once a frame, so the difference between
two frames' MARK0 is the frame's length in cycles; the limit is about 0.6 of it (the
stock work after our voices, the effects and the mix, took about 0.29 of a frame on the
instrument, docs/sharc-load.md). Each voice's own cost is measured too, around its
render, and the next block expects one and a half times it (at least FLOOR).

Emit only: the DSP code, not the model. The runner's EMUCLK does not move, so there the
guard always plays the voice (and the checks hold every voice to the model as before);
the runner's guard step feeds the clock to make it skip.
"""

from __future__ import annotations

MARK0 = 0x2DE13C                 # entry_mark.asm: EMUCLK as the handler calls the per-block routine
GUARD = 0x2DE000                 # free words between PERC's scratch (to 0x2ddfc8) and idle_load's state (0x2de100)
LIMIT = GUARD + 0x00             # cycles after MARK0 by which our voices must be done
PREV = GUARD + 0x04              # the last frame's MARK0
SKIPS = GUARD + 0x08             # voices left silent, cumulative
START = GUARD + 0x0C             # EMUCLK as the current voice began
PERIOD = GUARD + 0x10            # the last frame's length, cycles
COUNT = GUARD + 0x14             # the zeroing loop's counter
SKIPMASK = GUARD + 0x18          # v0.30: the slots skipped since the ColdFire last heard (bit t), sent and cleared by smp's idle packet
# v0.32: the limit from what the stock does after our voices, measured (the owner's dropouts
# with many voices: the fixed 0.6 of a frame assumed the stock's tail -- the voice chain,
# FX, mix -- took 0.29 of it, as measured with few voices; with sixteen it takes more)
TAIL = GUARD + 0x1C              # the stock's tail after our voices, cycles, held at its peak
PREV_AFTER = GUARD + 0x20        # idle_load's AFTER total at the last entry
PREV_MARK = GUARD + 0x24         # MARK (our entry, block_count.asm) at the last entry
OURS_END = GUARD + 0x28          # EMUCLK as our voices finished (smp.asm's tail)
METER_NOW = GUARD + 0x2C         # v0.32, the load meter: EMUCLK and the idle total at the
METER_IDLE = GUARD + 0x30        # last idle packet (dnfw.sampler.program)
AFTER = 0x2DE12C                 # idle_load.asm: AFTER, cumulative (MARK to the busy stretch's end)
MARK = 0x2DE124                  # block_count.asm: EMUCLK at our entry
IDLE_TOTAL = 0x2DE110            # idle_load.asm: the idle task's cycles, cumulative
COST_PERC = GUARD + 0x40         # 16 words: each PERC slot's last cost, cycles
                                 # FASCIA post stage's last cost (cycles), read before the stage against the deadline
COST_SMP = GUARD + 0x80          # 16 words: each sample slot's
# v0.34: the output guard's record (docs/timing-model.md): which voice went non-finite and
# where its memory first held a non-finite word, so the unit can say what poisons a voice
BLOWN_COUNT = GUARD + 0xC0       # voices wiped, cumulative
BLOWN_INFO = GUARD + 0xC4        # the last: slot | machine type << 8
BLOWN_WHERE = GUARD + 0xC8       # the last: WHERE_NONE, or the first non-finite word's index
BLOWN_WORD = GUARD + 0xCC        # that word's bits
BLOWN_MASK = GUARD + 0xD0        # bit t: slot t wiped since the ColdFire last heard (sent, then cleared)
# v0.49 (a tester's report: an ONESHOT kick crunchy at ~85 % beside SID and three PERC voices): the
# sample voices' time is held back from PERC's, and a sample voice left out twice in a note stops
RESERVE = GUARD + 0xD4           # the sample voices' expected cost this block (sounding or triggered)
LIMIT_PERC = GUARD + 0xD8        # LIMIT less RESERVE: PERC's and the Monomachine's limit
STRUCK = GUARD + 0xDC            # bit t: sample slot t left out once in its current note
STRUCK_FORGIVE = True            # v0.61 (DN2 mk2's F33): STRUCK cleared every 64 blocks, not only by the next note
RES_I = GUARD + 0xE0             # perc_limit's loop counter
GMODE = GUARD + 0xE4             # RIFT v0.31: the GUARD setting this frame (SAFE 0, LOOSE 1, OFF 2; mode())
GSTAMP = GUARD + 0xE8            # RIFT v0.31: the shared walk's machine now (_around_shared's STAMP)
GSHIFT = GUARD + 0xEC            # RIFT v0.31: mode()'s shift (-2 LOOSE, else -32: nothing taken off)
GMASK = GUARD + 0xF0             # RIFT v0.31: mode()'s mask (0 OFF, else all ones)
GFLAGC = GUARD + 0xF4           # RIFT v0.32: a left-out slot's last cost (skipped(): the CPU mark's test)
GSTRK = GUARD + 0xF8            # RIFT v0.32: skipped()'s strikes this note (0: no strikes kept: always eased)
# RIFT v0.34 (fair turns: the runner's mixcut at K3 on LOOSE left CONTOUR, last in the order, out to the end):
# bit t, slot t was left out this block with sound to make (skipped(), as SKIPMASK's); the next block's order
# (perc.program.mnm_ages) puts it just behind the notes struck that block, then clears it
LASTSKIP = GUARD + 0xFC
# RIFT v0.35 (owner, 2026-11-28, on v0.34's fair turns: "heavy overload voices ALTERNATIVE seems better"): no turns.
# Under a real overload the voice last in the order waits, and after STEAL_AT blocks in a row it is stopped cleanly;
# the rest play whole (v0.33's way, which v0.34 changed and never shipped). The turns kept behind this switch.
FAIR_TURNS = False
# RIFT v0.36 (the v0.32 review's B2, deferred then): a note left out on the block it was struck is kept for the
# next block, so it starts one block (0.67 ms) late instead of being lost. skipped() sets the slot's bit here when
# its trigger bit is set; keep_triggers(), first thing at our entry, ORs these into the frame's note-on word (bits
# 16 + t) and clears them. In the state block's zeroed tail, after idle_load's words, before PERC's state.
KEPT = 0x2DE140
# (the v0.33 re-cut's R-B2: a kept note is struck again once, never again: KEPT_NOW holds the bits struck again this
# block. RIFT v0.43 (G-B1): up to KEEP_MAX blocks in a row, counted in KEPT_C0..C2 below)
KEPT_NOW = 0x2DE144
# RIFT v0.42 (QA's deep read of v0.39, A3: read the unit's own numbers, not the model's): the least headroom our
# voices left before LIMIT since the last idle packet (LIMIT - (OURS_END - MARK0), signed), kept by end_mark, sent and
# set back to the largest by smp's idle packet (units 39..42 with LIMIT, the entry and the tail; units 23..38 the slots'
# costs). Zeroed at load (the state block's tail): 0 until the first packet.
WORST = 0x2DE148
# RIFT v0.43 (v0.42's review, G-B1: "a kept note is struck again only once" lost the notes of a chord past what one
# block holds: 4 FASCIA notes on a step, three heard; 8, three): a kept note is kept again while its count of blocks
# kept in a row is under KEEP_MAX, so a big chord comes in a note or two a block, at most KEEP_MAX blocks (4 ms)
# late, instead of losing its last notes. The count is three bit-planes, a bit a slot (KEPT_C0..C2: 0..7); a slot
# whose count reaches 7 (all three bits) is not kept again: the note is lost, as before, after 6 blocks kept.
KEPT_C0 = 0x2DE14C
KEPT_C1 = 0x2DE150
KEPT_C2 = 0x2DE154
KEEP_MAX = 6
# RIFT v0.43 (v0.42's review, S-B1): SILT's cleared-since-power-on bits, a bit a slot (dnfw.silt.program: set on
# every block a slot's lines are clear or hold only SILT's own, out while they clear). The walk's type change resets
# SILT's state with the other machines' (its magic), but not its lines, which no other machine writes: a slot whose
# bit is set keeps them and its note starts at once, instead of 24 blocks (16 ms) late every time the DN2 gives a
# SILT note a voice another machine used. Zeroed at load, so a slot's first SILT note after power-on still clears.
SILT_CLEAN = 0x2DE158
# RIFT v0.50 (the owner, 2026-12-05: never the CPU burst): the voices' hard deadline (JUNCTION's, SILT's), cycles after
# MARK0: with a tail measured, P - TAIL - P/16 (half of LIMIT's P/8 margin), never under LIMIT; with none, P - P/4. A
# voice still running there fades out and ends, so the stock's tail keeps P/16 whatever an expectation said
HARD = 0x2DE15C
KILLS = 0x2DE160                 # RIFT v0.50 (D-B4): voices ended by their deadline, cumulative
# RIFT v0.52 (the v0.52 review's N-B1): the note-offs (the frame's mask 36, low half, bit t) that came on a block the guard
# left the slot out, so the voice never read them: kept_offs() ORs them into the next block's note-off word, as KEPT does
# the note-ons. Before, a note-off on a left-out block was lost: SILT and LIGATURE never rested (a silent voice paying
# its whole block until the next note) and a FASCIA voice never began its release
KEPT_OFF = 0x2DE164
# RIFT v0.53 (the v0.52 review's second pass, D-B1): KILLS as the last voice's after() left it. A voice its deadline met
# this block cost only what it ran before the cut, so its cost word said it was cheap and it was let in again next
# block, to run to the deadline again while the voices after it waited. DEAD_COST: such a block keeps the slot's last
# stored cost (a whole block's, held to COST_CAP; what it ran only when there is none), not eased (REVIEW-v0.53-2 2G-B1),
# so the next block asks what it asked before the cut: never the cut-short cheap, never more than the voice has cost. (REVIEW-v0.53 G-B1: v0.53's first rule kept COST_MASK, read as the
# cap for good: a met voice then waited for 250,000 cycles free whatever it really cost, and a held note stayed out)
KILL0 = 0x2DE168
JTYPE = 0x2DE16C                 # RIFT v0.54 (3E-B1): the TYPE record JUNCTION's expect read this block (STRIKE below)
TRIGNOW = 0x2DE170               # RIFT v0.55: unused (REVIEW-v0.55 T-C1); kept free
DROPS = TRIGNOW                  # stabilization (the Stability Auditor's F4): struck notes dropped after KEEP_MAX blocks kept, cumulative
# stabilization (the Stability Auditor's F16 for F3/F14, ported by hand 2026-12-11 from audit/stability 6b1a5f7): with
# TAIL_TWO the stock's tail is raised only by a reading two readings in a row reach: TAIL = max(TAIL, min(this reading,
# the last one)). One long frame then moves nothing; a load that stays is taken one frame late (the P/8 under LIMIT and
# HARD stand for that frame; F1's generic last resort should be in before this goes on). TAIL_R1 keeps the last
# reading (zero at load). Off: the v0.32 rule, byte for byte. 0x2DE17C: checked free (test/test_guard_words.py).
TAIL_TWO = False
TAIL_R1 = 0x2DE17C
# stabilization (report 11, Ask 3): TAIL_R1 holds the last valid reading always (not only with TAIL_TWO), sent as the
# idle packet's unit 45 for the FUNC line. False: v0.57's (TAIL_R1 only with TAIL_TWO; unit 45 zero)
TAIL_RAW = True
# stabilization (the Stability Auditor's F21, 2026-12-11): quiet_rest's count, set once a block by the walk: the second
# (perc.program.RIFT_QUIET_BLOCKS) while the guard left nothing out on the last block, MNM_QUIET_BLOCKS (43 ms) when it
# did (SKIPS moved since SKIPS_PREV). A silent released voice then gives its time back at once on a full frame, and a
# level dip ends a tail only on a frame that was already dropping voices. Both words checked free (test_guard_words).
QUIET_N = GUARD + 0x34
SKIPS_PREV = GUARD + 0x38
LASTBITS = GUARD + 0x3C          # 2026-12-19 (STEAL_HELD_OTHER): the trigger bits of the last block a slot was struck (keep_triggers)
# DN2 mk2's F28 (its stability audit, 2026-12-14; RIFT 0.62-t3): page_slip.asm counts the audio task's skipped passes
# (each a block lost to a frame's overrun), cumulative. 0x2DE130: the one word of the guard range no code named
# (test_guard_words; idle_load/block_count/entry_mark's asm checked by hand: 0x2de134/138/13c are theirs)
SLIPS = 0x2DE130
# stabilization, the voice budget's stage 1 (docs/stability/budget.md, its last section). BUDGET on: a walk voice on a
# block with no strike of its own meets one test, the last resort: now + WHOLE (its last whole block, this machine's)
# > HARD leaves it out (CLICKLESS's fade). No LIMIT test, no rest rule (REST_HOLD/REST_KEEP), so a sounding voice is
# never thinned while the frame still has room (the owner, 2026-12-11 15:20: an ORGAN chord ducking with six JUNCTION
# tracks). Admission at the strike comes next. Off: v0.56's guard, byte for byte.
BUDGET_STRIKE = True             # v0.58: a strike is tested against HARD under BUDGET (False: against LIMIT, v0.57)
KEPT_QUARTER = False             # REVIEW-v0.57 G-B2 / audit F29: the quarter in the kept window (off: see tested())
EASE_WHOLE = False               # REVIEW-v0.57 G-B1's easing of WHOLE: tried, unsafe (see skipped())
BUDGET = True                    # on from stab/v0.57 (2026-12-11, after jorgan, f23 and the guard scenes); False: v0.56's guard
TRIGPREV = 0x2DE174              # RIFT v0.55: nonzero: a slot was struck within STRIKE_QUIET blocks (keep_triggers)
LASTSTRIKE = 0x2DE178            # RIFT v0.55: BLOCKS when a slot was last struck (keep_triggers)
KEEP_BLIND = 1                   # RIFT v0.55 (REVIEW-v0.55 K-B1): the stamp kept expected at nothing after a rest (FASCIA)
# RIFT v0.56 (REVIEW-v0.55 K-B1, "tested"): a kept voice is expected at its last whole block's cost (WHOLE: what it ran,
# never eased nor grown), against HARD instead of LIMIT: the owner's cadence where it fits, and never a voice entered
# that cannot end by HARD. False: v0.55's KEEP_BLIND
KEEP_TESTED = True
WHOLE_OFF = 0x180                # each slot's WHOLE word, bytes past its cost word (fascia.program.Layout.whole)
STRIKE_QUIET = 8                 # RIFT v0.55: no rest starts within this many blocks of a strike (a strike's load is a burst)
DEAD_COST = True
# stabilization (2026-12-13, the Stability Auditor's F35/F36 seen in the runner): a FASCIA block its deadline met keeps
# max(the slot's stored whole cost, what the voice ran before the cut). A voice whose cost rose in a note (a knob, the
# post effects turned on) was admitted on its old cost and cut on every block, silent, its time spent (KILLS climbing
# a block); what it ran is never more than its cost, so the next block asks at least that, and a voice that cannot end
# by HARD from where it started is left out (rested, eased) instead of entered and cut. False: v0.53..v0.58's rule
# (the stored cost alone; what it ran only when none is stored)
DEAD_RAN = True
# stabilization (2026-12-13, the Stability Auditor's F43, F44; FASCIA now has a deadline check at every stretch, the
# worst left after one fires 19,900 instructions, under P/16 to K 2): FSTRIKE_GROW False: a slot's next FASCIA strike
# expected at its last strike as measured, not x 1.25 (a band of entries where the first note played and no later one
# started). FSTRIKE_EASE True: a FASCIA strike block's cost eased by a quarter for the next block, as JUNCTION's
# (snare wires' strike 159,000, its ring 114,500: the block after a strike was asked 1.25 x the strike and the note
# left out with the frame two thirds empty). FASCIA_WHOLE True: a sounding FASCIA voice tested at its WHOLE, not grown
# by a quarter (EDGE_FASCIA's sounding half alone). All three at False/False/False: 3f66b31..7d1ca2a's rule
FSTRIKE_GROW = False
WHOLE_FALL_SHIFT = 8             # v0.59: WHOLE falls by 1/256 a tested block (1/64 tried: a held pad came back for two blocks
                                 # in 34 under a lasting overload, grest K 2.5: its 32-block rest took 40 % off its true cost)
RETURN_MARGIN = 1                # v0.59: a FASCIA voice back from a gap of two blocks or more (a rest) is tested at WHOLE +
                                 # WHOLE >> RETURN_MARGIN (the auditor's F55: on a one-block dip the margin made a 56-block
                                 # hole where the voice fitted; budget_sounding;
                                 # 0: off). 1/4 tried: grest K 2.5's pad still came back two blocks in 34 (its rest took ~12 % off WHOLE)
STRIKE_SILENT = False            # v0.60 (REVIEW-v0.60 G-B1, F61 fix 1), tried: no effect here; the snare's strike block completes and the block after it is cut (KILLS moves a block later)
PROBE_SILENT = True              # v0.59: a cut try of a held FASCIA voice (WHOLE_FALLS) is silent (killed())
DEAD_RAN_ALL = True              # v0.59 (the auditor's F47): a cut block's run is a floor of SILT's kept cost too (not JUNCTION's: dkept)
SILT_TRIG_ROOM = 30_000          # v0.59 (F48): SILT's TRIG_ROOM (its LIGHT_FLOOR); 0: TRIG_ROOM for all
SSTAMP = 3                       # SILT's cost stamp (fascia.program: around(..., stamp=3))
                                 # with a deadline (SILT let in on a WHOLE measured while it waited was cut on every block: a buzz)
SKEPT_HALF = True                # v0.59 (the auditor's F48, Q-R-20): a kept SILT strike asked half its floor (kept_floor)
FKEPT_HALF = True                # v0.59 budget stage 2: a kept FASCIA strike expected at half (fascia.program.fascia_floor)
FSTRIKE_SAME = True              # v0.60 (REVIEW-v0.60 G-B1, F61): FSTRIKE_OWN only for a patch other than the one last cut
CUTFP = 0x200A7400               # v0.60: each slot's fingerprint of the FASCIA panel its voice was last cut on (16 words;
FPW = 0x200A7440                 # fascia.program.Layout.cutfp); FPW this slot's panel fingerprint on a strike block (the walk)
FSTRIKE_SAME_WHOLE = True        # v0.61: the same patch asked at least its WHOLE (see own())
WHOLE_SLEW = True                # v0.61 (report 29): see _around_shared's after
SLEW_MIN = 16384
FSTRIKE_SAME_FALL = False        # v0.61: WHOLE lowered 1/64 a same-patch strike: OFF with WHOLE_SLEW (WHOLE no longer takes the overlap spike; fascia.asm's span)
FSTRIKE_SKIPCUT = False          # v0.61: a FASCIA voice left out marks its patch as cut too (see skipped())
CUT_STRIKE_NEAR = True           # audit trial K (report 42): a cut FASCIA strike block keeps 11/16 of what it ran (x 1.5: 1.03)
F79_STRUCK = True                # 2026-12-17 (the auditor's F79, report 34's trial 1): FASCIA's strike recorded on the block its voice
                                 # ran strike() (fascia.program.FP.strike sets FSTRUCKW; gafter reads and clears it), not the trigger's
FSTRUCKW = 0x200A7444            # (FPW + 4: in the span the memmap's 0x200a7400..c0 entry holds; nothing else there)
F84_OFF_MIN = True               # 2026-12-17 (the auditor's F84): OFF never stricter than SAFE on a FASCIA strike (_mask_only)
FLOOR_TO_HARD = True             # 2026-12-22: SILT 2's and STRATA's measured floors asked against HARD (floor_to_hard); False: the halfway line
F82_FLOOR_HARD = True            # 2026-12-17 (the auditor's F82, report 35's trial B): a slot's first FASCIA strike (the floor) asked against HARD, as a record is
F83_OFF_RAISE = True             # (gfloor (b): FASCIA's raise kept on OFF, R9 = 0 after the mask)
F83_NO_RAISE = True              # 2026-12-17 (the auditor's F83): FASCIA's trigger block gets no floor - P/8 raise (_mask_only): its own
                                 # record decides (fascia_floor) and its deadline checks cut an under-guess, in every GUARD mode
SFP = 0x200A7480                 # v0.60: each slot's fingerprint at its last strike (16 words): the patch a cut voice was struck with
FSTRIKE_OWN = True               # v0.60: a FASCIA strike expected at its own record alone (_around_shared's before)
FSTRIKE_CAP = True               # REVIEW-v0.58 G-B1: the kept strike only ever lowers the expectation (min with the floor):
                                 # a heavy record on a slot refused the light notes after it, and never fell
FSTRIKE_EASE = True
FASCIA_WHOLE = True
WHOLE_FALLS = True
WHOLE_BUMP = True
# 2026-12-23 (the auditor's F122, reports 65 and 66, trial BD2): DEAD_RAN_EVERY keeps what a cut voice ran as its WHOLE, and for every machine but
# FASCIA that word never fell: cut once, a held note stayed silent for as long as the frame stayed as full, though it fitted again (GUARD OFF too).
# WHOLE_FALLS_ALL: every machine with a deadline of its own falls as FASCIA's does (LIGATURE, stamp 4, has none: not). PROBE_SILENT_ALL: a try the
# deadline cuts is silent for them too, not a piece of the note (SILT and JUNCTION, SHORT_STAMPS, keep theirs: a kept strike is "left out before" too)
WHOLE_FALLS_ALL = True
PROBE_SILENT_ALL = True
OFF_WORD = 0x25C4B0              # the frame's note-off word (perc.program.OFF_WORD, silt's, ligature's)
# (R-C1) after idle_load's state (dsp.IDLE_STATE_DM + IDLE_STATE_BYTES) and before PERC's (dsp.PERC_STATE_DM), inside
# the state block's zeroed load (dsp.STATE_DM .. + STATE_BYTES); test_waverider_dsp holds these against dsp
assert LASTSTRIKE + 4 <= TAIL_R1 < 0x2DE180
assert 0x2DE100 + 0x40 <= KEPT and KEPT_NOW + 4 <= WORST and WORST + 4 <= KEPT_C0 and KEPT_C2 + 4 <= SILT_CLEAN and SILT_CLEAN + 4 <= HARD and KILLS + 4 <= KEPT_OFF and KEPT_OFF + 4 <= KILL0 and KILL0 + 4 <= JTYPE and JTYPE + 4 <= TRIGNOW and TRIGPREV + 4 <= LASTSTRIKE and LASTSTRIKE + 4 <= 0x2DE180
END = GUARD + 0x100
assert END <= 0x2DE100, "the guard's words end where idle_load's state begins (dsp.IDLE_STATE_DM)"   # (the v0.34 review's C4)
STAMP_SHIFT = 24                 # RIFT v0.31: a shared walk's cost word: the cycles (bits 0..23), its machine's stamp above
COST_MASK = (1 << STAMP_SHIFT) - 1
WHERE_NONE = 0xFFFF              # the voice's delay lines held nothing non-finite (its state, input or effects did)
WHERE_DELAY = 0x8000             # | the first non-finite delay-line word's index (0..2047)
LIMIT_DEFAULT = 400_000          # until a frame has been measured: 0.6 of 666,667 (1 GHz, 1,500 frames a second)
FLOOR = 60_000                   # what a voice is expected to cost at least
IDLE_FLOOR = 12_000              # RIFT v0.27: and a slot no note triggers this block (around()'s TRIG)
# RIFT v0.32 (owner, 2026-11-28: "the cpu text is always showing constantly", even on LOOSE): a slot left out is
# flagged for the page's CPU mark only when its last block cost this much: a voice with sound to make. An idle or
# finished slot costs about 1,000 to 3,000 cycles; the lightest sounding voice (DIGIDRUM's kick) well over 8,000
AUDIBLE_COST = 8_000
# RIFT v0.32 (owner: a SILT line cut out for good by a FASCIA note; the runner's mixcut: at three times the
# instructions a struck FASCIA left CONTOUR silent to the end of its note): a voice is stolen (silent until its
# next note) only after this many blocks left out in one note (about 43 ms), not the second: a moment's overload
# costs a block or a few, never the rest of the note. (A voice left out keeps its state, so it resumes where it was.)
# (v0.32, the release review's B4: in a row: a block the voice runs clears its strikes, guard._around_shared)
# RIFT v0.52 (Discord Q-R-12, a second report of Q-R-11: FASCIA and STRATA "disappear ... upon interacting with any
# other track", back only after a machine change; the runner's qr12 at twice the instructions: a held FASCIA pad left
# out while two other tracks played was stolen at 64 and stayed silent for the rest of its note, 100 blocks, long
# after the others stopped): a walk voice is no longer stolen. Left out, it keeps its state and its note and is tried
# again every block (its expected cost eased for the first EASE_AT strikes only), so it comes back as soon as the frame
# has room; the deadline (v0.50) ends a voice that would run the frame over. SHORT_STAMPS (SILT, JUNCTION) keep
# STEAL_SHORT: a drum hit three blocks late is better dropped. (v0.32..v0.51: 64, about 43 ms)
STEAL_AT = 1 << 30
# RIFT v0.48 (owner, 2026-12-04: seven JUNCTION tracks struck together sound crushed; "it should still ... elegantly drop
# out"): the runner's dcrush step showed hits let in and out block by block (x.x.x), never stolen because a block
# a voice ran cleared its strikes. For these stamps of the shared walk (SILT 3, JUNCTION 5: perc/program.py's
# age rule names the same two machines by type) the strikes are kept until FORGIVE blocks run in a row, and
# STEAL_SHORT of them stop the voice until its next note: a hit is heard whole, or from its start to where it was
# stopped, never in pieces. (SILT is a bowed string as often as a hit: the review's G-B1, hence FORGIVE)
# 2026-12-28: SILT is asked as every other machine of the walk is: left out, it keeps its note, rests REST_HOLD blocks and is tried again. With STEAL_SHORT a
# held string struck in a crowd was left out on three blocks of its first four (2 ms) and was silent to its end, with 27,000 cycles free on every block after
# (the 12-track pattern: 2 of 6 SILT notes). JUNCTION's hits stay as they were. False: v0.48's
SILT_RESTS = True
SHORT_STAMPS = (5,) if SILT_RESTS else (3, 5)
# TRIAL 2026-12-23: HARD's margin before the line, P >> this (4: P/16, 41,667 cycles; 5: P/32, 20,833)
HARD_MARGIN = 5
# 2026-12-23 (the auditor's report 67: a voice cut with fifteen RIFT tracks behind it: the walk ended 24,682 to 32,795 cycles after the jump, the reserve
# was 20,833 whatever stood behind). What the walk still does after a deadline is known: about 900 cycles (993 at most) for each slot not yet passed, and
# about 385 a RIFT slot after the last. HARD_BEHIND: HARD stands that many cycles earlier for each RIFT slot still to pass (a stock machine's costs a few instructions; the walk moves it, slot by slot, and
# leaves it as tail_limit set it); HARD_MARGIN2: P >> 7 (5,208) more for the rest. 0 and 0: P/32 alone, as 0.62-t14's first tree
HARD_BEHIND = 1000
HARD_MARGIN2 = 7


def hard_margin(P: int) -> int:
    """HARD's distance before P - TAIL for the walk's last slot (tail_limit); a slot with n behind it: n x HARD_BEHIND more"""
    return (P >> HARD_MARGIN) + ((P >> HARD_MARGIN2) if HARD_MARGIN2 else 0)


DEAD_RAN_EVERY = True              # 2026-12-23 (the auditor's F120, report 64's trial BC): a voice its deadline cut keeps what it ran as its cost,
#                                    every machine's but JUNCTION's (its kept cost stays: dkept); False: FASCIA's and SILT's alone, and a voice whose
#                                    cost rose in a held note was let in and cut on every block, a buzz
OFF_NEVER_STRICTER = True          # 2026-12-23 (F119, trial BB): GUARD OFF asks a sounding voice min(what SAFE asks, 0). False: OFF asked 0, and SAFE,
#                                    whose ask is negative for a voice under (HARD - LIMIT) / 1.25, played voices OFF left out
CUT_FADES = True                   # 2026-12-23 (F121): the block after one a deadline cut fades in (CLICKLESS's fade: the cut block faded to 0, and the
#                                    next began wherever the wave was, a click). Not SILT's and JUNCTION's (keep_last: their RUN would restart)
KEPT_FIRST = True                  # 2026-12-22 (SECOND-LOOK item 1: JUNCTION's kicks 10 of 12 and SILT's notes 5 of 6 never sounded in a busy
#                                    pattern): v0.48 ranks a kept JUNCTION or SILT strike behind the voices already sounding, so it met the same full
#                                    frame on every retry and was dropped after KEEP_MAX. True: from its second kept block it ranks as struck, first
#                                    in the walk, and the voice it leaves no room for is stolen as the oldest (STEAL_HELD, D1). False: v0.48's rank. OFF: measured the same
#                                    day, it turns lost notes into ticks (8 tracks: 15 never + 2 under 5 ms -> 1 + 16; docs/stability/SCOREBOARD.md)
TYPE_ROOM = True                   # 2026-12-22 (the Stability Auditor's F118): JUNCTION's room is its type's floor where that is under TRIG_ROOM
#                                    (CYMBAL 2: 19,000), left in JTYPE by its floor_code; its expect writes the type there after. False: 40,000
# 2026-12-25 (trial BN): a strike is tested against HARD with what it is expected to cost, as a sounding voice is, and TRIG_ROOM asks no more than that.
# The halfway line and the 40,000 are from when most machines had no deadline check of their own; all of the walk's have one now. The owner's pattern on 8
# tracks with the effects in use lost three STRATA notes of 48 to them: struck over a sounding note, the new one waits a block for the old one's fade; it was
# refused with 26,000 cycles free (it costs 17,000) and stolen unheard two blocks later. The machines' floors no longer take half of HARD - LIMIT off
STRIKE_TO_HARD = True
STRIKE_ROOM_OWN = True
TRIG_ROOM = 40_000                # RIFT v0.51: a strike begins only this far before max(HARD, LIMIT) (gbefore, T-B1)
LATE_FAST = True                  # 2026-12-16 (fascia-lean): gbefore's quick exit when already past the deadline
TRIG_KEPT = True                  # RIFT v0.51: ... else it is left out, its note kept (False: v0.50's drop in JUNCTION alone)
STRIKE_EASE = True                # RIFT v0.49 (G-B3): a JUNCTION voice's strike cost kept as 3/4 (gafters)
EASE_STAMP = 5                    # JUNCTION's walk stamp (fascia.program's shared walk)
STEAL_RELEASED = 2                # v0.59 budget stage 2: a released voice left out this many blocks in a row while notes
                                  # are struck is stolen (skipped(released=...); 0: off)
# 2026-12-18 (the voice budget's stage 2, the owner's open D1): True, a HELD voice left out STEAL_RELEASED blocks in a
# row while notes are struck is stolen too (the oldest, as the walk is newest first: a hardware synth's voice steal);
# False, only a released one (v0.59..: a held voice is thinned, never ended). One switch; the owner's answer picks it
STEAL_HELD = True
# the voice budget's stage 2 (the owner, 2026-12-25): when a block is full, first a locked track's released note goes, then the oldest unlocked
# voice (released before held), last the oldest locked one. The walk's last is the first left out, so it is the walk's order: a class bit in
# the sort key (perc.program.mnm_ages). The locked voices come with the settings (link.c voice_locks). False: every voice alike, as before
LOCK_ORDER = True
NEWEST_KEPT = True                 # 2026-12-25 (the auditor's F141, report 75, its trial BN): a note struck on the last strike block (LASTBITS) and still held takes no class of
#                                    LOCK_ORDER: with every ringing voice locked a new note on an unlocked track was its own victim, two blocks and gone
STEAL_HELD_OTHER = True           # 2026-12-19 (guardmark's STEAL with STEAL_HELD on: one held bell, no other note, stolen 2 blocks
# after its own strike): a HELD voice is stolen only when the last strike block struck another slot (LASTBITS is not this
# slot's bit alone): a NEW note needs the room (the owner's D1 as asked). A released voice: as before. False: any strike
# The voice budget's stage 2, second part (2026-12-26; docs/stability/stage2.md): eight tracks struck on one block, and two or three of the notes were
# stolen two blocks later although the frame had room for them from the fourth block on. Patience alone changed nothing (trial BM): the walk tests a
# voice on WHOLE, which only a block it runs measures, so a voice left out after its strike stayed priced at its strike. A NEW NOTE (struck within
# STRIKE_QUIET blocks: its key's age) is stolen after AFTER_WAIT blocks left out at the soonest (never sooner than without this), starts no rest
# before that, asks no RETURN_MARGIN, and its WHOLE is eased with its cost word (its first EASE_AT blocks out, a quarter each). A figure eased too
# far is met by the engine's own deadline. 0: as 0.62-t16
AFTER_WAIT = 6
# (the auditor's F146: a voice let back in for one block measured its WHOLE, was refused, eased again and let in again: single blocks, 375 Hz on and
# off, and never six left out in a row, so never stolen.) WHOLE is eased only while the voice has not run since its strike: left out as many blocks
# in a row as it is old. One that has run has its true price: in when there is room, or stolen at AFTER_WAIT
EASE_UNRUN = True
STEAL_SHORT = 3                   # (2 stopped a HAT that could play on with one faded block: dcrush K3)
# RIFT v0.48: each slot's last sample (its block's last word, written after every block a SHORT_STAMPS voice runs), so a
# left-out block can fade from it: the slot's buffer does not keep it from one block to the next
LASTS = 0x2E4F00
# RIFT v0.48 (the release review's G-B1, G-B4): AT[t] the block a SHORT_STAMPS slot last ran (BLOCKS, the block
# counter), RUN[t] how many it has run in a row. FORGIVE in a row clear its strikes, so a long note (SILT's bowed
# string, a ringing CYMBAL) survives a few bad moments far apart and is stopped only by STEAL_SHORT within about
# 43 ms; and a left-out block fades from LASTS only when the slot ran the block before (else it is silence: a
# LASTS left by an earlier note, before a machine or pattern change, is never faded from). Both in the span
# GUARD_LASTS_DM loads as zeros, after LASTS
AT = LASTS + 0x40
RUN = LASTS + 0x80
# RIFT v0.54 (REVIEW-v0.53-3's 3E-B1: at the ECO default every JUNCTION strike was asked 1.5 to 2 times its cost):
# STRIKE[t] a JUNCTION slot's last strike, measured (bits 0..23) with its TYPE record (above bit 24), kept in gafters on
# a strike block the deadline did not meet; the next strike of the same TYPE record is expected at it x 1.25 (between
# half the type's table and the table), any other at the table (junction.program.guard_expect). JTYPE: the TYPE record
# guard_expect read this block, for gafters. False: v0.53's table alone
STRIKE_EXPECT = True
JSEED_DOWN = True                # v0.61: a refused, unmeasured JUNCTION strike seeds its record (see skipped())
JFALL = True                     # v0.62 (the auditor's F86, report 37, its trial E in two instructions): a refused
                                 # JUNCTION strike's MEASURED record falls by an eighth each block it is refused, so the
                                 # cold first strike's measure no longer refuses every later hit (SAFE: a HAT played its
                                 # first hit and then none from ENTRY ~138,000). False: v0.61's record, left as it is
JSEED_STRUCK = True              # REVIEW-v0.61 J-B1: only on a block that strikes the slot (JTYPE is its own only then)
STRIKE = LASTS + 0xC0
# RIFT v0.58 (the Stability Auditor's F30 (3), F34): FASCIA's strikes kept in STRIKE[t] too, under its own tag (FTAG, above
# STRIKE_SHIFT), on a strike block the deadline did not meet; its next strike is expected at it x 1.25 instead of its floor
# (fascia.program.fascia_floor). Its first note on a slot keeps the floor. False: the floor alone (v0.57)
FSTRIKE = True
FSTAMP = 1                       # FASCIA's stamp (fascia.program's around, stamp=1)
FTAG = (1 << (32 - 18)) - 1      # its tag in STRIKE (STRIKE_TAG's top value; JUNCTION's tags are its TYPE record and knob hash)
# RIFT v0.54 (REVIEW-v0.54 S-B1: a strike after a lighter panel of the same TYPE record was under-expected, up to 1.55 x):
# the tag is the TYPE record (bits 0..6) and a hash of the knobs that move a strike's cost most (QUAL, TOPO, O4, PULS,
# O2; junction.program.guard_expect), 14 bits above STRIKE_SHIFT; the cost below it (held to STRIKE_COST)
STRIKE_SHIFT = 18
STRIKE_COST = (1 << STRIKE_SHIFT) - 1
STRIKE_TAG = (1 << (32 - STRIKE_SHIFT)) - 1
assert STRIKE + 0x40 <= 0x2E5000, "STRIKE ends where JUNCTION's METAL place begins (dsp.JUNCTION_METAL_L1)"
FORGIVE = 64
# RIFT v0.55 (the owner, 2026-12-09: render D over B's one block in three): blocks a left-out voice rests before it is
# tried again (32: about 21 ms). 0: v0.54's, tried again the next block
REST_HOLD = 32
REST_KEEP = 64                    # RIFT v0.55: blocks a voice back from its rest is kept (about 43 ms)
REST_ARM = 8                      # RIFT v0.55: a voice left out within this many blocks of coming back from a gap rests
                                  # (8, about 5 ms: the overload's chop comes back for a block or two; qwrap: bursts 48
                                  # blocks apart, each one block late, are each a dip, not a rest; 64 rested them)
RECENT_OFF = 0xC0                 # RIFT v0.55: RECENT[t] = strikes + RECENT_OFF (fascia.program.Layout.recent)
KEEP_OFF = 0x80                   # RIFT v0.55: KEEP[t] = strikes + KEEP_OFF (fascia.program.Layout.keep: the walk's
                                  # 16 words after its stolen ones, the routines' return words' place until v0.39)
BLOCKS = 0x2DE118                 # block_count.asm: the blocks counted (dsp.BLOCKS_DM), at our entry
# RIFT v0.32 (the runner's fstress: with voices no longer stolen at the second strike, a voice left out again and
# again had its expected cost eased toward nothing, was let in on that, and ran the frame to 0.96): a voice's
# expected cost is eased for its first EASE_AT strikes in a note only, so it is never expected below
# 0.75^2 x 1.25 = 0.70 of what it last cost (as it never was when the second strike stole it)
EASE_AT = 2
# RIFT v0.53 (YT-1, "errors and clicks"; the runner's dtail: a voice left out for one block ramped to 0 from its last
# sample, then came back the next block at full size: a step, heard as a click under load). True: every machine of
# the shared walk (not only SHORT_STAMPS) fades out from its last sample when left out, and a voice that runs after a
# block it did not run (its note not struck this block) fades in over its first block, (j + 1) / 32: a dip of about
# 1.3 ms in place of two steps. False: v0.48..v0.52 (SHORT_STAMPS fade out only; the rest zeroed)
# 2026-12-22 (0.62-t12), the Stability Auditor's F100 and F101 (report 48) and F115 (report 59):
GAP_OLD = True                    # F100, its trial U: see after()'s gap test. False: a trig after a gap steps up to the old sound for a block
WAIT_STRUCK = True                # F101, F115 (2): a slot whose note waits (its `pending` word: the block after a retrigger's fade, a note whose
#                                   lines clear) is asked as a struck one, its floor, no rest's hold: the strike block carries no trigger bit. False: it is not
CLICKLESS = True
# 2026-12-28 (the Stability Auditor's F158, F150): a voice back from a whole rest is let in without its cost being asked; where it did not fit, its one block
# was heard (a 0.7 ms piece every 48 blocks) and it was left out again. True: that block runs and is measured, and if it ended past max(HARD, LIMIT)
# it is silent (its buffer zeroed) and counts as not run, so the next one fades in. Inside: it fades in as before. False: as 0.62-t19
REST_SILENT = True
assert CLICKLESS or not REST_HOLD, "the rest reads AT, which only CLICKLESS's mark() keeps (REVIEW-v0.55)"
COST_CAP = 200_000               # RIFT: a slot's cost word read as this at most (one voice's
                                 # measured worst is far below; 1.5 x this is under LIMIT_DEFAULT)
# DN2 mk2's F30 (its stability audit, 2026-12-14; RIFT 0.62-t3): MARK0 is when a block STARTED, so after a late block
# the next difference is that block's own length, not the frame's: one block of 1.5 frames raised LIMIT to 0.9 of a
# frame and the next blocks ran over. True: a reading outside 0.9..1.1 of the frame (666,667 cycles) is a late block,
# not a new length; the last good one is kept (0.62-t16: half a frame either way, TICK_LEFT gives such a block what is left of its frame). False: v0.27..0.62-t2's band, 300,000..3,000,000
PERIOD_BAND = True
PERIOD_MIN, PERIOD_MAX = (333_334, 1_000_000) if PERIOD_BAND else (300_000, 3_000_000)      # (0.62-t16, the auditor's F140: 0.9..1.1 until then)
# 2026-12-25: a block that started up to a tenth of a frame late still passed that band, and its length raised LIMIT and HARD by up to 58,000 cycles
# in the very block with the least room (the soak's 12-track pattern, block 624: 332,625 where the line is 318,667). The frame's length is the sample
# clock's: 666,667 at 1 GHz, always. A reading counts as this at most (1% over, for the handler's own jitter); a short one stays: it only lowers them
PERIOD_CAP = 673_000                       # None: as before (TICK_LEFT takes its place)
# 2026-12-25, the Stability Auditor's F138, its trial BK (report 73): every limit is counted from this block's own start, so a block that started X late
# was still given a whole frame, and the next one, on time, read a short frame and had its limits lowered: one block 60,000 late silenced a held note for
# 32 blocks. The frame ticks are fixed, so the reading P + X says what is left: P - X; and the reading P - X after it means all of P is there
TICK_LEFT, P_NOM, TICK_SLACK = True, 666_667, 2_000        # (the slack: the handler's own jitter, and the crystals')


def keep_triggers(p, trig_word: int) -> None:
    """v0.36: first at our entry, before anything reads the note-on word: the notes left out on their struck block
    last block (KEPT, bit t) are struck again this block, then KEPT is cleared. Clobbers R0, R1, R12."""
    p.comment("v0.36: a note left out on its struck block is struck again this block (KEPT)")
    p.ld(0, KEPT)
    p.st(KEPT_NOW, 0)
    p.ld(1, trig_word)
    p.lsh(0, 0, 16)
    p.iop(1, 1, "OR", 0)
    p.st(trig_word, 1)
    p.iconst(0, 0)
    p.st(KEPT, 0)
    if REST_HOLD:                              # RIFT v0.55: this block's strikes, and whether any came lately (the rest's test)
        p.lsh(1, 1, -16)                       # (REVIEW-v0.55 T-C1: TRIGNOW no longer kept: nothing read it)
        if STEAL_HELD and STEAL_HELD_OTHER:
            p.ifz(1, "NE", lambda: (p.ld(0, BLOCKS), p.st(LASTSTRIKE, 0), p.st(LASTBITS, 1)))
        else:
            p.ifz(1, "NE", lambda: (p.ld(0, BLOCKS), p.st(LASTSTRIKE, 0)))
        p.ld(0, BLOCKS)                        # TRIGPREV: struck within STRIKE_QUIET blocks (once a block, here, so the
        p.ld(1, LASTSTRIKE)                    # leaf's test is a word: fascia.asm's room)
        p.iop(0, 0, "-", 1)
        p.iconst(1, STRIKE_QUIET)
        p.iop(0, 0, "-", 1)
        p.st(TRIGPREV, 0)                      # (negative or 0: struck lately; the leaf reads LE)
    # RIFT v0.52 (the v0.52 review's N-B1): and the note-offs a left-out slot did not read, delivered now; (its second
    # pass's K-B1) not to a slot with a note this block: a note wins, as the walk's own rule (mnm_ages)
    p.ld(0, KEPT_OFF)
    p.ld(1, trig_word)
    p.lsh(1, 1, -16)
    p.iconst(12, 0xFFFF)
    p.iop(1, 12, "-", 1, "the slots with no note this block")
    p.iop(0, 0, "AND", 1)
    p.ld(1, OFF_WORD)
    p.iop(1, 1, "OR", 0)
    p.st(OFF_WORD, 1)
    p.iconst(0, 0)
    p.st(KEPT_OFF, 0)


def entry(p) -> None:
    """Once a frame, at PERC's entry: the GUARD setting (mode_read), the frame's length, and the limit from it."""
    mode_read(p)
    if DEAD_COST:                              # RIFT v0.53 (D-B1): this block's kills counted from here
        p.ld(8, KILLS)
        p.st(KILL0, 8)
    p.comment("v0.27: the frame's length (MARK0 - the last MARK0) and the limit, 0.6 of it")
    keep = p.label("gkeep")
    ok = p.label("gok")
    fx_spent(p)
    p.ld(8, MARK0)
    p.ld(9, PREV)
    p.st(PREV, 8)
    p.e("R9 = R8 - R9;", "the frame's length")
    p.iconst(10, PERIOD_MIN)
    p.e("COMP(R9, R10);")
    p.jump("LT", keep)
    p.iconst(10, PERIOD_MAX)
    p.e("COMP(R9, R10);")
    p.jump("GT", keep)
    if TICK_LEFT:
        p.st(PERIOD, 9)                        # (F139: the length as read, if_crowded's "where that frame began")
        p.iconst(10, 2 * P_NOM + TICK_SLACK)
        p.iop(10, 10, "-", 9)                  # what is left to the next tick (+ the slack)
        p.iconst(9, P_NOM)
        p.iop(9, 9, "MIN", 10)
    elif PERIOD_CAP:
        p.iconst(10, PERIOD_CAP)
        p.iop(9, 9, "MIN", 10)
        p.st(PERIOD, 9)
    else:                                      # (the review's C7: both switches off is the guard as it was, PERIOD kept)
        p.st(PERIOD, 9)
    p.lsh(8, 9, -1)                            # 1/2 + 1/16 + 1/32 + 1/128 = 0.6016
    p.lsh(10, 9, -4)
    p.iop(8, 8, "+", 10)
    p.lsh(10, 9, -5)
    p.iop(8, 8, "+", 10)
    p.lsh(10, 9, -7)
    p.iop(8, 8, "+", 10)
    p.st(LIMIT, 8)
    tail_limit(p)
    p.place(keep)
    p.ld(8, LIMIT)
    p.e("R8 = PASS R8;")
    p.jump("NE", ok)
    p.iconst(8, LIMIT_DEFAULT)
    p.st(LIMIT, 8)
    p.place(ok)


def mode_read(p) -> None:
    """RIFT v0.31 (the owner, 2026-11-28: "i want an option to lessen or remove it for users"): the GUARD
    setting into GMODE, once a frame, from the two words the ColdFire sends to the WIRE area's end
    (dnfw.sampler.machines.SETS_AREA: SETS_MAGIC, the mode). No magic there (nothing sent yet, garbage
    at power-on): 0, SAFE. Any mode but 1 and 2 acts as SAFE (mode()). Clobbers R8..R11, I4."""
    from ..sampler import machines as SM
    from ..waverider import dsp as D
    p.comment("RIFT v0.31: the GUARD setting (SAFE 0, LOOSE 1, OFF 2) from the ColdFire's words in DDR")
    p.iconst(10, D.SMP_POOL_DDR + SM.SETS_AREA)
    p.seti(4, 10)
    p.ldi(9, 0, 4)
    p.ldi(8, 1, 4)
    p.iconst(10, SM.SETS_MAGIC)
    p.if_(9, "NE", 10, lambda: p.iconst(8, 0), kind="i")
    p.iconst(10, 0xFFFF)                       # (the high half: the locked voices, perc.program LOCK_ORDER)
    p.iop(8, 8, "AND", 10)
    p.st(GMODE, 8)
    p.iconst(9, -32)                           # mode()'s two words, so each voice's test is branch-free
    p.iconst(10, -1)
    p.iconst(11, 1)
    p.if_(8, "EQ", 11, lambda: p.iconst(9, -2), kind="i")
    p.iconst(11, 2)
    p.if_(8, "EQ", 11, lambda: p.iconst(10, 0), kind="i")
    p.st(GSHIFT, 9)
    p.st(GMASK, 10)


def mode(p) -> None:
    """RIFT v0.31: R9, the voice's expected cost, as the GUARD setting has it. SAFE (0, and any word
    but 1 and 2): as it was. LOOSE (1): three quarters of it, so a voice is left out only when the
    frame is nearly full. OFF (2): none, so a voice is left out only once the frame's time up to
    the limit is already spent (the limit itself stays: the stock's tail and the frame's last
    eighth are never given away, so a heavy patch crackles rather than overrunning the frame).
    Branch-free, from mode_read's two words: R9 - (R9 >> -GSHIFT), AND GMASK.
    Keeps R8; clobbers R10, R11."""
    p.ld(10, GSHIFT)
    p.e("R11 = LSHIFT R9 BY R10;")
    if p.run:
        n = -((p.r[10] ^ 0x80000000) - 0x80000000)
        p.setR(11, p.r[9] >> n if n < 32 else 0)
    p.iop(9, 9, "-", 11)
    p.ld(10, GMASK)
    p.iop(9, 9, "AND", 10)


def _floor_after_mode(p) -> None:
    """RIFT v0.41 (the owner, 2026-12-01: FASCIA crushed at three voices on LOOSE): R9 (the last cost, grown)
    eased by the GUARD setting, then raised to R11 (this block's floor: IDLE_FLOOR, or the machine's floor on a
    trigger block) masked by GMASK. Before, mode() came after the floor and LOOSE took a quarter off it too, so a
    struck FASCIA note on a resting slot was expected at 45,000 cycles and cost 95,000 to 113,000: a third note
    fitted on paper and ran the frame late (the crushed sound). A floor is a measured strike, so only OFF
    (GMASK 0) removes it. Keeps R8 and R10 (expect's trigger test); clobbers R11, R12, R13."""
    p.ld(12, GSHIFT)
    p.e("R13 = LSHIFT R9 BY R12;")
    if p.run:
        n = -((p.r[12] ^ 0x80000000) - 0x80000000)
        p.setR(13, p.r[9] >> n if n < 32 else 0)
    p.iop(9, 9, "-", 13)
    p.ld(12, GMASK)
    p.iop(9, 9, "AND", 12)
    p.iop(11, 11, "AND", 12)
    p.iop(9, 9, "MAX", 11)


# RIFT v0.41 (QA's deep read of v0.39, B1): OFF expected nothing, so a voice started whenever the frame was under
# LIMIT, and LIMIT leaves P/8 (83,333 at the nominal frame) at the end: a FASCIA strike (96,000..113,000) could run
# the frame over, the failure the guard exists for (audio gone until a restart). In OFF a struck note is now expected
# at its floor less P/8 (FASCIA and STRATA about 25,000; the light machines nothing): OFF still never leaves a
# sounding voice out, and never lets a strike run past the frame's end.
OFF_MARGIN = 666_667 // 8


def _mask_only(p, floor: int = FLOOR, raise_off: bool = True) -> None:
    """RIFT v0.41: after expect(): the GUARD's OFF expects nothing of a sounding voice (GMASK 0); LOOSE's easing was
    taken before the floor (_floor_after_mode). On a trigger block (R10 not 0) the expectation is at least
    floor - OFF_MARGIN, which only OFF can reach below (SAFE and LOOSE already hold the floor). Keeps R8, R10;
    clobbers R11."""
    if not raise_off and F83_OFF_RAISE and F84_OFF_MIN:
        # (2026-12-17, the auditor's F84 (report 35's trial A, in four instructions): on a trigger block OFF asks
        # min(what SAFE would ask, floor - P/8), never more than SAFE; elsewhere OFF asks nothing. R11 = the masked
        # expectation (R9 itself on SAFE and LOOSE, 0 on OFF), raised on OFF's trigger block; then R9 = min(R9, R11):
        # SAFE's R9, OFF's 0 or its raise. Expectations are never negative)
        # (the auditor's F85, report 36: on OFF, gbefore's _floor_after_mode has already masked the strike's floor and
        # own() copied it: R9 is 0 less (HARD - LIMIT) / 2 here, so the raise could never be reached. Taken as what it
        # is (report 36's trial C, way 1): OFF asks a FASCIA strike nothing; its in-voice deadline holds the frame
        # (QA B1's rule). R9 = min(R9, R9 & GMASK): SAFE's R9; OFF's at most 0)
        p.ld(11, GMASK)
        p.iop(11, 9, "AND", 11)
        p.iop(9, 9, "MIN", 11)
        return
    p.ld(11, GMASK)
    if OFF_NEVER_STRICTER:
        p.iop(11, 9, "AND", 11)
        p.iop(9, 9, "MIN", 11)
    else:
        p.iop(9, 9, "AND", 11)
    off = max(floor - OFF_MARGIN, 0) if raise_off else 0
    # (the second review's 2-G3: the raise tests R10, the trigger bit, which every expect() hook overwrites: no machine
    # with an expect() may have a floor over OFF_MARGIN until the raise comes before expect())
    if off:
        def raise_off():
            p.iconst(11, off)
            p.iop(9, 9, "MAX", 11)
        p.ifz(10, "NE", raise_off)


def _budget_quarter(p) -> None:
    """BUDGET (the auditor's F23; REVIEW-v0.57 G-C1): R12, a voice's WHOLE (masked), grown by a quarter, except on LOOSE,
    which asks WHOLE as it is (LOOSE: more voices, a little less margin). Clobbers R11, R13."""
    p.ld(13, GMODE)
    p.iconst(11, 1)
    p.if_(13, "NE", 11, lambda: (p.lsh(13, 12, -2), p.iop(12, 12, "+", 13)), kind="i")


def _fx():
    """dnfw.waverider.fxrest where the build has it (dsp.FXREST), or None"""
    from ..waverider import dsp, fxrest         # noqa: PLC0415
    return fxrest if dsp.FXREST else None


def _chrest() -> bool:
    from ..waverider import dsp                 # noqa: PLC0415
    return dsp.CHREST


def fx_spent(p) -> None:
    """0.62-t15 (DN2 mk2 v1.17): what the send effects took in the last frame (fxrest.asm's count), read once a frame whatever its length."""
    FX = _fx()
    if not FX:
        return
    p.comment("0.62-t15: the send effects' time in the last frame")
    p.ld(8, FX.SPENT)
    p.st(FX.SPENT_LAST, 8)
    p.iconst(8, 0)
    p.st(FX.SPENT, 8)


def fx_expect(p) -> None:
    """0.62-t15 (DN2 mk2 v1.17): R8 (TAIL, the stock's tail without its send effects) += the highest cost of every send effect that may run this
    frame (docs/fx-rest.md): one that is not resting, or that a send could wake: a track's or an external input's send that is
    not 0, or one from an effect that may run. The sends are the ones this very frame uses (stock works them out before our
    voices run), so an effect left out here cannot wake in it. Emit only. Clobbers R2, R3, R9-R12, I4."""
    from ..waverider import fxrest as FX
    p.comment("0.62-t15 (DN2 mk2 v1.17): and the send effects that may run this frame")
    at, n = FX.INPUT_SENDS
    p.iconst(12, at)
    p.seti(4, 12)
    p.ldpost(9, 4)
    for _ in range(n - 1):
        p.ldpost(12, 4)
        p.iop(9, 9, "OR", 12)                  # R9: any external input's send
    p.iconst(2, 0)                             # R2: a send to the delay from the chorus; R3: to the reverb from either
    p.iconst(3, 0)
    for k, e in enumerate(FX.EFFECTS):
        r = FX.rec(k)
        p.ipass(10, 9)
        p.iconst(12, e.sends)
        p.seti(4, 12)

        def any_send():
            p.ldpost(12, 4)
            p.iop(10, 10, "OR", 12)
        p.loop_r(11, 16, any_send)
        if k:
            p.iop(10, 10, "OR", 2 if k == 1 else 3)
        p.ld(11, r + 4 * FX.R_AGE)
        p.ld(12, r + 4 * FX.R_NEED)
        p.if_(11, "LT", 12, lambda: p.iconst(10, 1), kind="i")

        def may_run(k=k, r=r):
            p.ld(12, r + 4 * FX.R_COST)
            p.iop(8, 8, "+", 12)
            if k == 0:
                p.ld(2, FX.CHORUS_TO_DELAY)
                p.ld(3, FX.CHORUS_TO_REVERB)
            elif k == 1:
                p.ld(12, FX.DELAY_TO_REVERB)
                p.iop(3, 3, "OR", 12)
        p.ifz(10, "NE", may_run)


CHAIN_WAKE = 1000                  # cycles: a track's overdrive (482 instructions in stock) or its sends (420), at K 1.28 about 620 and 540, and the memory's time


def chain_expect(p) -> None:
    """2026-12-27 (the Stability Auditor's report 79, section 3; docs/stability/idle-chain.md): chrest.asm leaves a track's overdrive and sends out while they do
    nothing, so TAIL does not know their price in the one frame that wakes them (a new pattern can wake all sixteen). Counted here for this very frame (stock
    works them out before our voices run): CHAIN_WAKE for each overdrive whose OVER is up now or was in the last frame, and for each track with a send. R8 +=
    what that is more than in the last frame, whose cost TAIL has. Emit only. Clobbers R2, R3, R10-R12, I4"""
    from ..waverider import dsp as D, fxrest as FX
    p.comment("2026-12-27: the tracks' overdrives and sends that wake in this frame")
    ch, de, re = (e.sends for e in FX.EFFECTS)
    assert ch - de == de - re == 0x4C and D.OD_STRIDE % 4 == 0
    p.iconst(3, CHAIN_WAKE)
    p.iconst(10, D.OD_STATE)
    p.seti(4, 10)
    p.iconst(10, 0)

    def od():
        p.ldi(12, 2, 4)
        p.ldi(2, 12, 4)
        p.e(f"MODIFY(I4, {D.OD_STRIDE // 4}) (NW);")
        p.iop(12, 12, "OR", 2)
        p.ifz(12, "NE", lambda: p.iop(10, 10, "+", 3))
    p.loop_r(11, 16, od)
    p.iconst(12, re)
    p.seti(4, 12)

    def sends():
        p.ldi(12, 19, 4)
        p.ldi(2, 38, 4)
        p.iop(12, 12, "OR", 2)
        p.ldpost(2, 4)
        p.iop(12, 12, "OR", 2)
        p.ifz(12, "NE", lambda: p.iop(10, 10, "+", 3))
    p.loop_r(11, 16, sends)
    p.ld(12, FX.CHAIN_WAS)
    p.st(FX.CHAIN_WAS, 10)
    p.e("R10 = R10 - R12;")
    p.iconst(12, 0)
    p.iop(10, 10, "MAX", 12)
    p.iop(8, 8, "+", 10)


def tail_limit(p) -> None:
    """v0.32: LIMIT = min(0.6 P, max(P - TAIL - P/8, P/4)), P the frame's length (R9 on entry).
    TAIL: the last frame's busy stretch after our entry (idle_load's AFTER moved on: the idle
    task ran since) less our own time then (OURS_END - PREV_MARK), held at its peak and eased
    by 1/4096 a frame; a reading that is not between 0 and 0.7 P is not taken. With no reading
    (the runner, or no idle time at all) TAIL stays 0 and the limit 0.6 P, as before.
    Emit only (as the rest of the guard). Clobbers R8, R10-R13."""
    p.comment("v0.32: the stock's tail after our voices, measured, sets the limit")
    no = p.label("tno")
    done = p.label("tdone")
    p.e("R13 = PASS R9;", "P")
    p.ld(8, AFTER)
    p.ld(10, PREV_AFTER)
    p.st(PREV_AFTER, 8)
    p.e("R8 = R8 - R10;", "AFTER's move: the last stretch from our entry")
    p.jump("EQ", no)
    p.ld(10, OURS_END)
    p.ld(11, PREV_MARK)
    p.e("R10 = R10 - R11;", "our own time then")
    p.e("R8 = R8 - R10;", "the stock's tail")
    p.jump("LE", no)
    p.lsh(10, 13, -1)                          # 0.7 P = P/2 + P/8 + P/16 (0.6875)
    p.lsh(11, 13, -3)
    p.iop(10, 10, "+", 11)
    p.lsh(11, 13, -4)
    p.iop(10, 10, "+", 11)
    p.e("COMP(R8, R10);")
    p.jump("GE", no)
    if TAIL_TWO:
        p.ld(10, TAIL_R1)
        p.st(TAIL_R1, 8)
        p.iop(8, 8, "MIN", 10)                 # a reading counts only as far as the last one reached too
    elif TAIL_RAW:
        p.st(TAIL_R1, 8)                       # (Ask 3: the reading itself, for the FUNC line)
    if _fx():
        p.ld(12, _fx().SPENT_LAST)
        p.iop(8, 8, "-", 12)                   # less the send effects: TAIL is the tail without them
        p.e("R8 = PASS R8;")
        p.jump("LE", no)
    p.ld(10, TAIL)
    p.iop(8, 8, "MAX", 10)
    p.st(TAIL, 8)
    p.place(no)
    p.ld(8, TAIL)
    p.lsh(10, 8, -12)
    p.e("R8 = R8 - R10;", "eased by 1/4096 (about 3 s)")
    p.st(TAIL, 8)
    if _fx():
        fx_expect(p)                           # R8 += the send effects that may run
        if _chrest():
            chain_expect(p)                    # .. and the tracks' overdrives and sends that wake
        p.st(_fx().TAILX, 8)
    p.ld(10, MARK)
    p.st(PREV_MARK, 10)
    p.e("R10 = R13 - R8;", "P - TAIL")
    p.lsh(11, 13, -3)
    p.e("R10 = R10 - R11;", "less P/8")
    p.lsh(11, 13, -2)
    p.e("COMP(R10, R11);")
    p.jump("GE", done)
    p.e("R10 = PASS R11;", "at least P/4")
    p.place(done)
    keep = p.label("tkeep")
    p.ld(8, LIMIT)
    p.e("COMP(R10, R8);")
    p.jump("GE", keep)
    p.st(LIMIT, 10)
    p.place(keep)
    # RIFT v0.50: HARD = max(LIMIT, P - TAIL - P/16) with a tail measured; with none, max(LIMIT, P - P/4) (the stock's
    # tail taken as 0.19 P: it measures about 0.29 P with few voices, but no reading at all means no idle time, a frame
    # already full, where the guard's own 0.6 P has spoken first)
    p.ld(8, LIMIT)
    p.ld(10, _fx().TAILX if _fx() else TAIL)
    hk = p.label("hkeep")
    hn = p.label("hnone")
    p.e("R10 = PASS R10;")
    p.jump("EQ", hn)
    p.e("R11 = R13 - R10;", "P - TAIL")
    p.lsh(12, 13, -HARD_MARGIN)
    p.e("R11 = R11 - R12;", "less the margin")
    if HARD_MARGIN2:
        p.lsh(12, 13, -HARD_MARGIN2)
        p.e("R11 = R11 - R12;")
    p.iop(8, 8, "MAX", 11)
    p.jump("", hk)
    p.place(hn)
    p.lsh(12, 13, -2)
    p.e("R11 = R13 - R12;", "P - P/4")
    p.iop(8, 8, "MAX", 11)
    p.place(hk)
    p.st(HARD, 8)


def meter(p, dst: int) -> None:
    """v0.32, the load meter: DST = the DSP's load since the last call, in permille: 1000 -
    1000 x (idle cycles / cycles), idle_load's total against EMUCLK, held to 0..1000; 0 when no
    time passed (the runner's clock does not move) or more than 2^31 cycles (over two
    seconds). Emit only (the runner's model never builds the idle packet). Clobbers R8,
    R10-R13."""
    from .machines import _recip_inline
    if p.run:                                  # the model (dnfw.sampler.live's packets): no clock, 0
        p.iconst(8, 0)
        p.st(dst, 8)
        return
    p.comment("v0.32: the DSP's load since the last idle packet, permille")
    zero = p.label("mzero")
    done = p.label("mdone")
    p.e("R8 = EMUCLK;")
    p.ld(10, METER_NOW)
    p.st(METER_NOW, 8)
    p.e("R8 = R8 - R10;", "cycles since")
    p.jump("LE", zero)
    p.ld(11, IDLE_TOTAL)
    p.ld(10, METER_IDLE)
    p.st(METER_IDLE, 11)
    p.e("R11 = R11 - R10;", "idle cycles since")
    p.iconst(12, 0)
    p.float_(8, 8, 12)
    p.float_(11, 11, 12)
    _recip_inline(p, 10, 8, 13)                # F10 = 1 / cycles (clobbers R12, R13)
    p.fop(11, 11, "*", 10)                     # idle share
    p.fconst(12, 1000.0)
    p.fop(11, 11, "*", 12)
    p.fop(11, 12, "-", 11)                     # 1000 - 1000 x idle share
    p.fconst(12, 0.0)
    p.fop(11, 11, "MAX", 12)
    p.fconst(12, 1000.0)
    p.fop(11, 11, "MIN", 12)
    p.trunc(8, 11)
    p.st(dst, 8)
    p.jump("", done)
    p.place(zero)
    p.iconst(8, 0)
    p.st(dst, 8)
    p.place(done)


def end_mark(p) -> None:
    """v0.32: OURS_END = EMUCLK, as our voices finish (smp.asm's tail). RIFT v0.42 (A3): and WORST, the least
    LIMIT - (OURS_END - MARK0) since the last idle packet. Clobbers R8, R10, R11."""
    p.e("R8 = EMUCLK;", "v0.32: our voices are done")
    p.st(OURS_END, 8)
    p.ld(10, MARK0)
    p.e("R8 = R8 - R10;", "RIFT v0.42: our end, cycles into the frame")
    p.ld(10, LIMIT)
    p.e("R10 = R10 - R8;", "the headroom left before LIMIT")
    p.ld(11, WORST)
    p.e("R10 = MIN(R10, R11);")
    p.st(WORST, 10)


def perc_limit(p, smp_types, smp_state: int, smp_stride: int, on_word: int, trig_word: int,
               frame_type) -> None:
    """v0.49, once a frame after entry(): RESERVE = the expected cost of every sample voice that
    is sounding (its state's ON word) or triggered this block, each as around() expects it
    (its last cost x 1.5, at least FLOOR), at most 3/4 of LIMIT; LIMIT_PERC = LIMIT - RESERVE.
    PERC's and the Monomachine's voices then give way first, and a sample voice (cheap) is not
    starved by them. A sample slot's new note clears its STRUCK bit. FRAME_TYPE(p, d, k2):
    Rd = slot t's machine type from the frame, Rk2 = 2 t. Clobbers R0-R14, I1, I4."""
    p.comment("v0.49: the sample voices' time held back from PERC's")
    p.ld(3, trig_word)
    p.lsh(3, 3, -16)                           # R3: this block's note triggers, bit t
    p.ld(8, STRUCK)                            # a new note: no strikes
    p.iop(9, 8, "AND", 3)
    p.e("R8 = R8 - R9;")
    if p.run:
        p.setR(8, p.r[8] - p.r[9])
    p.st(STRUCK, 8)
    if STRUCK_FORGIVE:
        # v0.61 (DN2 mk2's F33, its handoff of 2026-12-16): a sample voice left out once in a note was stopped on its
        # second left-out block however far apart, and only its next note cleared the bit: a held loop could go
        # minutes without one. Every 64 blocks (BLOCKS & 63, ~43 ms) the strikes are forgiven, as FORGIVE is for SILT
        p.ld(9, BLOCKS)
        p.iconst(10, 63)
        p.iop(9, 9, "AND", 10)
        p.ifz(9, "EQ", lambda: (p.iconst(8, 0), p.st(STRUCK, 8)))
    p.iconst(0, 0)
    p.st(RESERVE, 0)
    from .program import RIFT as _RIFT
    if _RIFT:
        # RIFT v0.28: no PERC or Monomachine voice reads LIMIT_PERC (RIFT has neither engine), so the sixteen
        # slots' RESERVE walk is left out (about a thousand instructions a block): LIMIT_PERC = LIMIT
        p.ld(8, LIMIT)
        p.st(LIMIT_PERC, 8)
        return

    def body():
        p.ld(9, RES_I)
        p.iconst(12, 1)
        p.e("R9 = R9 - R12;", "t")
        if p.run:
            p.setR(9, p.r[9] - 1)
        p.iop(10, 9, "+", 9)
        frame_type(p, 2, 10)                   # R2: slot t's machine type
        p.iconst(14, 0)
        for ty in smp_types:
            p.iconst(12, ty)
            p.if_(2, "EQ", 12, lambda: p.iconst(14, 1), kind="i")

        def sample():
            p.ld(9, RES_I)
            p.iconst(12, 1)
            p.e("R9 = R9 - R12;")
            if p.run:
                p.setR(9, p.r[9] - 1)
            p.iconst(10, 1)
            p.e("R10 = LSHIFT R10 BY R9;")
            if p.run:
                p.setR(10, 1 << (p.r[9] & 31))
            p.iop(10, 10, "AND", 3)            # triggered this block
            p.lsh(12, 9, {128: 7}[smp_stride])
            p.iconst(11, smp_state)
            p.iop(12, 11, "+", 12)
            p.seti(4, 12)
            p.ldi(5, on_word, 4, "sounding")
            p.iop(5, 5, "OR", 10)

            def expect():
                p.lsh(12, 9, 2)
                p.iconst(11, COST_SMP)
                p.iop(12, 11, "+", 12)
                p.seti(4, 12)
                p.ldi(13, 0, 4, "its last cost")
                p.lsh(12, 13, -1)
                p.iop(13, 13, "+", 12)         # x 1.5
                p.iconst(12, FLOOR)
                p.iop(13, 13, "MAX", 12)
                p.ld(8, RESERVE)
                p.iop(8, 8, "+", 13)
                p.st(RESERVE, 8)
            p.ifz(5, "NE", expect)
        p.ifz(14, "NE", sample)
    p.loop(RES_I, 16, body)
    p.ld(8, LIMIT)
    p.lsh(9, 8, -1)
    p.lsh(10, 8, -2)
    p.iop(9, 9, "+", 10)                       # 3/4 LIMIT
    p.ld(10, RESERVE)
    p.iop(10, 10, "MIN", 9)
    p.e("R8 = R8 - R10;")
    if p.run:
        p.setR(8, p.r[8] - p.r[10])
    p.st(LIMIT_PERC, 8)


def around(p, t_word: int, cost: int, buffers: int, voice, rests: int | None = None,
           rest_blocks: int = 0, strikes: int | None = None, steal_at: int = 1,
           limit: int = LIMIT, struck: int | None = None, stop=None, expect=None,
           grow: int = 1, trig: int | None = None, floor: int = FLOOR, shared: str | None = None,
           stamp: int | None = None, floor_code=None, raise_off: bool = True, to_hard: int = 0, twice: int | None = None,
           sounds=None, after=None, off_ask: int | None = None) -> None:
    """VOICE() if it fits, else the slot's buffer zeroed and the skip counted. T_WORD:
    the scratch word holding the slot; COST: the slots' cost words; BUFFERS: the track
    buffers' pointers (0x254a60). v0.36: RESTS (the slots' rest counters) given, a voice
    left out (with STRIKES, the slots' strike counters: left out STEAL_AT times in one note) is stolen: its counter set to REST_BLOCKS, so it rests (silent, free) until
    its next note, as a synth steals its oldest voice. Before, it was tried again the next
    block and, with time short, flickered in and out (DDRW's four-note chord: one block
    two voices, the next one). v0.49: LIMIT the limit word (PERC's: LIMIT_PERC); STRUCK and
    STOP (a sample voice): left out a second time in one note (STRUCK's bit t set by the
    first), STOP() ends the voice until its next note, instead of a crunchy flicker.
    RIFT v0.23 (the owner, 2026-11-24: FASCIA crackles on v0.21, one note): GROW 2 expects the last
    cost x 1.25, not x 1.5 (GROW 1): FASCIA's dispatch. A lone FASCIA voice, its expected cost
    over the limit by a few thousand cycles once the plate (v0.21) lengthened the stock's tail,
    was left out on some blocks: clicks. The limit keeps its P/8 below the frame's end.
    RIFT v0.27 (the owner, 2026-11-25: CPU shown most of the time on SPALL and on ORGAN, nothing
    heard): TRIG (the frame's trigger word, bit 16 + t a note on slot t this block) given, the
    least a voice is expected to cost is FLOOR only on a block that triggers it (the one block
    its last cost says nothing about); on any other block it is IDLE_FLOOR, and the last cost
    x 1.25 speaks for a sounding voice. Before, every slot of the walk, idle ones too, had to
    find 60,000 cycles under the limit: an idle slot costs about 1,000 to 3,000, an ORGAN or
    SPALL voice under 30,000, so the walk's last slots were left out (silent already: nothing
    heard) and flagged with a quarter of the frame still free."""
    # RIFT v0.41 (the second review's 2-G3): OFF's raise on a struck note (_mask_only) tests R10 after expect(), and
    # every expect() overwrites R10: a machine with an expect() must keep its floor at or under OFF_MARGIN
    # (v0.42's review, C1: until v0.42 these two lines sat inside the docstring and never ran)
    assert expect is None or floor <= OFF_MARGIN, (floor, OFF_MARGIN)
    if shared is not None:
        assert stamp is not None and 1 <= stamp <= 0xFF, "a shared walk's slot names its machine (STAMP)"
        _around_shared(p, t_word, cost, voice, limit, expect, grow, trig, floor, shared, stamp, strikes, floor_code, raise_off)
        return
    # RIFT: a walk's slot of its own call (CONTACT's: never stolen) names its machine too (STAMP), as the
    # shared calls do, since its cost word is the walk's
    if stamp is not None:
        assert 1 <= stamp <= 0xFF and not p.run
        p.iconst(9, stamp)
        p.st(GSTAMP, 9)
    skip = p.label("gskip")
    done = p.label("gdone")
    p.e("R8 = EMUCLK;")
    p.st(START, 8)
    p.ld(9, MARK0)
    p.e("R8 = R8 - R9;", "how far into the frame")
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(10, cost)
    p.iop(9, 10, "+", 9)
    p.seti(5, 9)
    p.ldi(9, 0, 5, "this slot's last cost")
    if stamp is not None:                      # measured by this machine, or none
        p.lsh(10, 9, -STAMP_SHIFT)
        p.ld(11, GSTAMP)
        p.iconst(12, COST_MASK)
        p.iop(9, 9, "AND", 12)
        p.if_(10, "NE", 11, lambda: p.iconst(9, 0), kind="i")
    # RIFT (2026-11-13): a cost word no voice measured (garbage, a stale one past any voice's
    # cost) is read as COST_CAP at most and never negative: otherwise the guard could leave the
    # slot out every block, so never measure it again (fgarbage)
    p.iconst(10, 0)
    p.iop(9, 9, "MAX", 10)
    p.iconst(10, COST_CAP)
    p.iop(9, 9, "MIN", 10)
    p.lsh(10, 9, -grow)
    p.iop(9, 9, "+", 10)                       # x 1.5 (GROW 1); RIFT v0.23: x 1.25 (GROW 2)
    if trig is None:
        p.iconst(10, FLOOR)
        p.iop(9, 9, "MAX", 10)
    else:
        p.ld(10, trig)
        p.lsh(10, 10, -16)
        p.ld(11, t_word)
        p.iconst(12, 1)
        p.e("R12 = LSHIFT R12 BY R11;")
        if p.run:
            p.setR(12, 1 << (p.r[11] & 31))
        p.iop(10, 10, "AND", 12)               # this slot's note, this block
        p.iconst(11, IDLE_FLOOR)
        p.ifz(10, "NE", lambda: p.iconst(11, floor))
        if off_ask is not None:                # 0.62-t21 (F167; before the setting's mask: F172, REVIEW-v0.62-t21 B1): what SAFE asks: OFF's margin
            p.iop(12, 9, "MAX", 11)            # before HARD below, so OFF is never the stricter, and never without one
            p.st(off_ask, 12)
        _floor_after_mode(p)                   # RIFT v0.41: LOOSE eases the last cost, never the floor
    if expect is not None:
        expect(p)                              # RIFT v0.20: may raise R9 (keeps R8)
    if trig is None:
        assert off_ask is None
        mode(p)                                # RIFT v0.31: the GUARD setting
    else:
        _mask_only(p, floor)                   # RIFT v0.41: OFF expects nothing of a sounding voice; a strike its floor less P/8
    past_hard(p, skip)                         # RIFT v0.50 (D-B3): past the deadline already: left out, not entered
    p.iop(8, 8, "+", 9)
    p.ld(10, limit)
    if to_hard:
        # 2026-12-26 (SMP_FIT): a voice is held to max(HARD, LIMIT), as the shared walk's are, not to LIMIT. Where nothing is
        # expected (GUARD OFF) it may begin TO_HARD cycles before that: the caller's voice has no deadline check of its own, and
        # TO_HARD is over its dearest block (smpfull holds it)
        p.ld(11, HARD)

        def off():
            p.iconst(12, to_hard) if off_ask is None else p.ld(12, off_ask)
            p.iop(11, 11, "-", 12)
        p.ifz(9, "LE", off)
        p.iop(10, 10, "MAX", 11)
    p.e("COMP(R8, R10);")
    p.jump("GT", skip)
    voice()
    p.e("R8 = EMUCLK;")
    p.ld(9, START)
    p.e("R8 = R8 - R9;", "what the voice cost")
    if twice is not None:
        # 2026-12-26 (the auditor's F143, their report 77's trial BP): a block that rendered the voice twice (a note over the sounding one: the old
        # note's fade, then the new) says nothing of the block after it: half is kept, one render's cost
        p.ld(10, twice)
        p.ifz(10, "NE", lambda: p.lsh(8, 8, -1))
    if after is not None:
        after(p)                               # 0.62-t21 (F166): may raise R8, the cost kept: what the NEXT block needs (keeps I5)
    if stamp is not None:
        p.iconst(10, 0)
        p.iop(8, 8, "MAX", 10)
        p.iconst(10, COST_MASK)
        p.iop(8, 8, "MIN", 10)
        p.ld(10, GSTAMP)
        p.lsh(10, 10, STAMP_SHIFT)
        p.iop(8, 8, "OR", 10)
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(10, cost)
    p.iop(9, 10, "+", 9)
    p.seti(5, 9)
    p.sti(0, 5, 8)
    p.jump("", done)
    p.place(skip)
    if sounds is not None:
        # 2026-12-29: a ringing sample costs under AUDIBLE_COST since read_block: left out it was no voice with sound to make, so it lost its CPU mark and
        # its turn in the next block (LASTSKIP). SOUNDS() (R11: not 0 if it sounds; keeps I5): its cost word is AUDIBLE_COST at least here
        sounds(p)

        def loud():
            p.ldi(9, 0, 5)
            p.iconst(10, AUDIBLE_COST)
            p.iop(9, 9, "MAX", 10)
            p.sti(0, 5, 9)
        p.ifz(11, "NE", loud)
    skipped(p, t_word, cost, buffers, rests, rest_blocks, strikes, steal_at, struck, stop, stamped=stamp is not None,
            trig=trig)
    p.place(done)


def _pending(p, d: int, t: int, tmp: int, i: int) -> None:
    """Rd = slot Rt's `pending` word: word 1 of every machine of the shared walk (fascia.program.VOICE). Clobbers Rtmp, I"""
    from ..waverider import dsp as _dsp
    from ..fascia.program import STRIDE
    assert STRIDE == 4096 - 128 and len({d, t, tmp}) == 3
    p.iconst(d, 8)
    p.iconst(tmp, _dsp.FSC_STATE_L2 + 4)
    p.if_(t, "GE", d, lambda: p.iconst(tmp, _dsp.FSC_STATE2_L2 + 4 - 8 * STRIDE), kind="i")
    p.lsh(d, t, 12)
    p.iop(tmp, tmp, "+", d)
    p.lsh(d, t, 7)
    p.iop(tmp, tmp, "-", d)
    p.seti(i, tmp)
    p.ldi(d, 0, i, "the slot's `pending`")


def _around_shared(p, t_word: int, cost: int, voice, limit: int, expect, grow: int, trig: int,
                   floor: int, shared: str, stamp: int, strikes: int | None = None, floor_code=None,
                   raise_off: bool = True) -> None:
    """RIFT v0.27: around() for a walk whose slots all share the guard's words (FASCIA's: seven machines):
    the test before the voice and the cost after it are leaf subroutines (one copy each), and a voice left
    out goes to SHARED, the walk's one copy of skipped(), which the caller places (and which goes on to the
    walk's next slot; its RESTS given, so it sets I5 itself). The same instructions as around()'s, in the
    same order. Emit only, as the rest of the guard. Clobbers R8..R13, I4 (the rest rule's words), I5, I12.
    RIFT v0.31 (a tester: DIGIDRUM dropping its first notes after it was loaded): the walk's machines share
    each slot's cost word, so a slot switched from a heavy FASCIA patch to DIGIDRUM was expected to cost what
    FASCIA last cost there, and left out (and stolen) until the eased cost came down. Now each cost word
    carries the machine that measured it (STAMP, above bit STAMP_SHIFT; GSTAMP the machine now, set here):
    a cost another machine measured (or garbage) reads as none, so only the floors speak for the first block."""
    assert trig is not None and not p.run

    def absolute(body):
        # the walk's leaves are emitted with FASCIA's scratch addressing on (words as DM(k, I5)); these two
        # run outside a voice, where I5 is not the scratch's base, and set I5 themselves
        def run():
            on = getattr(p, "scr_on", False)
            p.scr_on = False
            body()
            p.scr_on = on
        return run

    def before():
        p.e("R8 = EMUCLK;")
        p.st(START, 8)
        p.ld(9, MARK0)
        p.e("R8 = R8 - R9;", "how far into the frame")
        p.ld(9, t_word)
        p.lsh(9, 9, 2)
        p.iconst(10, cost)
        p.iop(9, 10, "+", 9)
        p.seti(5, 9)
        p.ldi(9, 0, 5, "this slot's last cost")
        p.lsh(10, 9, -STAMP_SHIFT)             # RIFT v0.31: measured by this machine, or none
        p.ld(11, GSTAMP)
        p.iconst(12, COST_MASK)
        p.iop(9, 9, "AND", 12)
        p.if_(10, "NE", 11, lambda: p.iconst(9, 0), kind="i")
        p.iconst(10, 0)
        p.iop(9, 9, "MAX", 10)
        p.iconst(10, COST_CAP)
        p.iop(9, 9, "MIN", 10)
        p.lsh(10, 9, -grow)
        p.iop(9, 9, "+", 10)
        p.ld(10, trig)
        p.lsh(10, 10, -16)
        p.ld(11, t_word)
        p.iconst(12, 1)
        p.e("R12 = LSHIFT R12 BY R11;")
        p.iop(10, 10, "AND", 12)               # this slot's note, this block
        if WAIT_STRUCK and strikes is not None:
            p.ifz(10, "EQ", lambda: _pending(p, 10, 11, 12, 4))     # ... or one that waits (R8, R9, R13 kept)

        def rest():
            p.iconst(11, IDLE_FLOOR)
            p.ifz(10, "NE", lambda: p.e("R11 = PASS R13;"))
            _floor_after_mode(p)                   # RIFT v0.41: LOOSE eases the last cost, never the floor
            if FSTRIKE_OWN:
                # v0.60 (render ahead's fsingle, 2026-12-15): a FASCIA strike is expected at its own record (fascia_floor:
                # its last strike, at most FLOOR; half when kept), never at the slot's last cost grown. That last cost is
                # the voice before's, and after a heavy patch was cut it is the cut voice's: v0.59 at ENTRY 118,700 after
                # a snare-wires strike never started one bell note of seven (refused, kept, refused again, for good),
                # at 118,000 every one by 114 cycles. As FSTRIKE_CAP: a heavy record never refuses a note
                def own():
                    if FSTRIKE_SAME:
                        # v0.60 (REVIEW-v0.60 G-B1, the auditor's F61): not for the patch the slot's voice was last cut on
                        # (CUTFP[t] equal to this block's panel fingerprint): a patch that could not keep its notes is
                        # expected as v0.59 did (refused, silent), not struck and cut on every note (a tick; and it
                        # crushed a held voice beside it). A different patch: its own record (the bell after the snare)
                        p.ld(12, t_word)
                        p.lsh(12, 12, 2)
                        p.iconst(13, CUTFP)
                        p.iop(12, 13, "+", 12)
                        p.seti(4, 12)
                        p.ldi(12, 0, 4, "the panel this slot was last cut on")
                        p.ld(13, FPW)
                        if FSTRIKE_SAME_WHOLE:
                            # v0.61 (perf/driven's cheaper FASCIA; fsingle 'every' at ENTRY 114,000): the same patch is
                            # asked at least its last WHOLE (never eased), not only the slot's eased last cost: a voice the
                            # guard left out (no kill) had its cost word eased down, and the next strike of the same patch
                            # fitted on it, ran three blocks and was out again (a tick a note)
                            def same():
                                p.ld(12, t_word)
                                p.lsh(12, 12, 2)
                                p.iconst(13, cost + WHOLE_OFF)
                                p.iop(12, 13, "+", 12)
                                p.seti(4, 12)
                                p.ldi(12, 0, 4, "WHOLE: the voice's last whole block")
                                # (DN2 mk2's v1.06 lesson, its handoff of 2026-12-16: a figure refusal cannot lower is a
                                # lock-out for good once the load stays. WHOLE falls only on a block its voice is tested; a
                                # slot whose voice has ended keeps it. So each strike of the same patch lowers it 1/64,
                                # stamp kept: a refused patch is tried again within a few notes, and its run measures WHOLE
                                # afresh. R8 (the clock) and R10 (the trigger) are live here: R12, R13 only)
                                if FSTRIKE_SAME_FALL:
                                    p.iconst(13, COST_MASK)
                                    p.iop(13, 12, "AND", 13)
                                    p.lsh(13, 13, -6)
                                    p.iop(12, 12, "-", 13)
                                    p.sti(0, 4, 12)
                                p.iconst(13, COST_MASK)
                                p.iop(12, 12, "AND", 13)
                                # (the Stability Auditor's F74, report 29: the line above was 62,500 cycles the wrong side:
                                # with budget_strike's halfway line a marked vibraphone that fits was refused for good. Now
                                # WHOLE - (HARD - LIMIT) / 2, so after budget_strike the strike's test is the sounding voice's:
                                # entry + WHOLE against HARD. The report's fix 1)
                                p.ld(11, LIMIT)            # (HARD is never under LIMIT: its own definition, above;
                                p.ld(13, HARD)             # the trial's MAX left out for fascia.asm's span)
                                p.iop(13, 13, "-", 11)
                                p.lsh(13, 13, -1)
                                p.iop(12, 12, "-", 13)
                                p.iop(9, 9, "MAX", 12)
                            p.if_(12, "NE", 13, lambda: p.e("R9 = PASS R11;"), same, kind="i")
                        else:
                            p.if_(12, "NE", 13, lambda: p.e("R9 = PASS R11;"), kind="i")
                    else:
                        p.e("R9 = PASS R11;")
                p.ld(12, GSTAMP)                   # (run time: gbefore is one leaf for every machine of the walk)
                p.iconst(13, FSTAMP)
                p.if_(12, "EQ", 13, lambda: p.ifz(10, "NE", own), kind="i")
            if BUDGET:
                def budget_sounding():             # R9 = WHOLE + LIMIT - HARD: R8 + R9 > LIMIT is R8 + WHOLE > HARD
                    p.ld(11, t_word)
                    p.lsh(11, 11, 2)
                    p.iconst(12, cost + WHOLE_OFF)
                    p.iop(11, 12, "+", 11)
                    p.seti(4, 11)
                    p.ldi(12, 0, 4, "WHOLE: its last whole block's cost, and its machine's stamp")
                    p.lsh(11, 12, -STAMP_SHIFT)
                    p.ld(13, GSTAMP)

                    def same():                    # (another machine's, or none: the ordinary test, as R9 has it)
                        p.iconst(13, COST_MASK)
                        p.iop(12, 12, "AND", 13)
                        # (the Stability Auditor's F23: the test is made before the voice runs, on last block's cost, and
                        # nine machines have no deadline of their own inside a block: WHOLE grown by a quarter, as today's
                        # expectation grows (grow 2), so a cost a knob or an LFO raises mid-note is covered for a block;
                        # the next block measures it. A strike block keeps today's test; a machine change reads no WHOLE)
                        if FASCIA_WHOLE:   # (R11: this word's stamp, here the machine's own; FASCIA's is 1)
                            p.iconst(13, FSTAMP)
                            if WHOLE_FALLS:
                                # (the auditor's F45, tried: WHOLE falls by 1/64 on every block it is tested, run or not; a
                                # block that runs stores the measured cost over it (after()), so only a voice left out sees
                                # it fall, and comes back when it fits again. FASCIA only: its own checks cut a wrong guess)
                                def falls():
                                    p.lsh(13, 12, -WHOLE_FALL_SHIFT)
                                    p.iop(13, 12, "-", 13)
                                    p.iconst(11, FSTAMP << STAMP_SHIFT)
                                    p.iop(13, 13, "OR", 11)
                                    p.sti(0, 4, 13)
                                    if RETURN_MARGIN and strikes is not None:   # (REVIEW-v0.59 G-B1: FASCIA's only, inside falls)
                                        # v0.59 (the runner's grest at K 2.5; the auditor's report 18, section 8): a FASCIA voice
                                        # left out last block comes back only with room to spare (R12, its WHOLE, + WHOLE >> RETURN_MARGIN),
                                        # so a return is one it can keep, not two blocks and out again (a 1.3 ms piece of the
                                        # note every ~23 ms, the crackle's candidate). A voice sounding last block: WHOLE as is
                                        p.ld(11, t_word)
                                        p.lsh(11, 11, 2)
                                        p.iconst(13, strikes)
                                        p.iop(11, 13, "+", 11)
                                        p.seti(4, 11)
                                        p.ldi(11, 0, 4, "its strikes: left out last block")

                                        def margin():
                                            p.lsh(13, 12, -RETURN_MARGIN)
                                            p.iop(12, 12, "+", 13)

                                        def chord_or_margin():     # (AFTER_WAIT: a note just struck: no margin. R12 is its WHOLE)
                                            new_note(p, t_word, 13, lambda: None, margin)
                                        p.iconst(13, 2)
                                        p.if_(11, "GE", 13, chord_or_margin if AFTER_WAIT else margin, kind="i")
                                def others():      # (F122: R12 the word, R11 its stamp; the quarter is asked as before)
                                    if WHOLE_FALLS_ALL:
                                        def fall():
                                            p.lsh(13, 12, -WHOLE_FALL_SHIFT)
                                            p.iop(13, 12, "-", 13)
                                            p.lsh(11, 11, STAMP_SHIFT)
                                            p.iop(13, 13, "OR", 11)
                                            p.sti(0, 4, 13)
                                        p.iconst(13, 4)
                                        p.if_(11, "NE", 13, fall, kind="i")
                                    _budget_quarter(p)
                                p.if_(11, "NE", 13, others, falls, kind="i")
                            else:
                                p.if_(11, "NE", 13, lambda: _budget_quarter(p), kind="i")
                        else:
                            _budget_quarter(p)
                        p.ld(13, LIMIT)
                        p.iop(9, 12, "+", 13)
                        p.ld(13, HARD)
                        p.iop(9, 9, "-", 13)
                    p.if_(11, "EQ", 13, same, kind="i")
                # (STRIKE_TO_HARD, 0.62-t16: the whole of HARD - LIMIT comes off, no halfway line: each machine's own deadline check cuts what does not fit)
                def budget_strike():               # v0.58 (a tester's unit, 2026-12-11: GUARD OFF plays one FASCIA voice
                    p.ld(13, LIMIT)                # clean, SAFE and LOOSE never start its notes): a strike is tested against
                    p.ld(11, HARD)                 # HARD, as a sounding voice is, not LIMIT; its expectation (the machine's
                    p.iop(11, 11, "MAX", 13)       # floor, or its last cost grown) is unchanged. R9 + LIMIT - max(HARD, LIMIT):
                    p.iop(13, 13, "-", 11)         # never raised (HARD is not yet set on the first blocks, and the runner's
                    if not STRIKE_TO_HARD:
                        p.ash(13, 13, -1)          # clock does not move). Halfway (fsingle: a strike against HARD itself ran
                                                   # our part 9,000 cycles past P - TAIL at K 3): LIMIT + (HARD - LIMIT) / 2
                    p.iop(9, 9, "+", 13)
                p.ifz(10, "EQ", budget_sounding, budget_strike if BUDGET_STRIKE else None)
            # (with BUDGET the rest rule below stays: a voice the last resort leaves out on two blocks rests REST_HOLD and
            # comes back, as v0.56's; stealing it instead (STEAL_AT 2, tried in the runner's jorgan at K 3) ended the whole
            # chord for good, Q-R-12's fault again: steals wait for admission at the strike)
            if REST_HOLD and strikes is not None:
                # RIFT v0.55 (the owner, 2026-12-09, render D; QA's guard-cadence note: block-rate switching is the crushed
                # sound): a voice the walk left out rests REST_HOLD blocks (about 21 ms), then comes back for REST_KEEP
                # (about 43 ms) in which the walk expects nothing of it (as OFF does), so only the deadline can stop it.
                # Under a steady overload it is out 32 blocks and in 64, with one fade each way, instead of one block in
                # three (a 500 Hz chop). Not on a block that strikes it (a struck note is tried at once), and not SILT or
                # JUNCTION (SHORT_STAMPS: stopped after STEAL_SHORT blocks left out in a row)
                def slot_word(base, d):
                    p.ld(d, t_word)
                    p.lsh(d, d, 2)
                    p.iconst(12, base)
                    p.iop(d, 12, "+", d)
                    p.seti(4, d)

                def rest_rule():
                    slot_word(strikes, 11)
                    p.ldi(13, 0, 4, "its strikes: left out since it last ran (0 at power-on; cleared each block it runs)")

                    def was_out():
                        # (K 1.5 in grest: one left-out block on a strike, then room again; resting it 32 blocks for that
                        # was a 21 ms hole where v0.54 had a 0.7 ms dip.) Only a voice back from a gap in the last
                        # REST_ARM blocks (RECENT) rests: one left out block is one block, a second soon after is a rest
                        slot_word(strikes + RECENT_OFF, 11)
                        p.ldi(11, 0, 4, "the block it last came back from a gap (0: never)")

                        def ever():
                            p.ld(12, BLOCKS)
                            p.iop(12, 12, "-", 11)
                            p.iconst(11, REST_ARM)

                            def armed():
                                p.iconst(11, -REST_KEEP)
                                p.if_(12, "GE", 11, rest_or_back, kind="i")
                            p.if_(12, "LE", 11, armed, kind="i")

                        # (grest at K 2, with STRIKE_QUIET: a rest ended when the arming window closed, 8 blocks on, and
                        # the pad chopped 7 out, 2 in. A voice out two blocks or more since it last ran is resting (or was
                        # left out twice in a row): it goes on resting, armed or not; the window only starts a rest)
                        p.iconst(12, 2)                    # (R13: its left-out blocks since it last ran; two or more: as if
                        p.if_(13, "GE", 12, lambda: p.ld(11, BLOCKS), kind="i")   # back this block, so armed)
                        p.ifz(11, "NE", ever)

                    def rest_or_back():
                        slot_word(AT, 11)
                        p.ldi(11, 0, 4, "the block it last ran")
                        p.ld(12, BLOCKS)
                        p.iop(12, 12, "-", 11)
                        p.iconst(11, REST_HOLD + 1)

                        def back():                # its rest is over: kept REST_KEEP blocks from now, armed to their end
                            slot_word(strikes + KEEP_OFF, 11)
                            p.ld(12, BLOCKS)
                            p.iconst(11, REST_KEEP)
                            p.iop(12, 12, "+", 11)
                            p.sti(0, 4, 12)
                            slot_word(strikes + RECENT_OFF, 11)
                            p.ld(12, BLOCKS)
                            p.iconst(11, REST_KEEP)
                            p.iop(12, 12, "+", 11)
                            p.sti(0, 4, 12)
                        p.if_(12, "LE", 11, lambda: (p.iconst(13, 1 << 29), p.iop(8, 8, "MAX", 13)), back, kind="i")
                    # (qr12 at K 1: a pad left out on the blocks other tracks strike, every second block, rested 32: a
                    # strike's block is a burst, not the steady overload a rest is for. qwrap: the new notes of a wrap's
                    # burst load the next few blocks too, and a second left-out block there rested the pad 7 blocks. So no
                    # rest starts within STRIKE_QUIET blocks of any strike)
                    # (REVIEW-v0.55 R-C1: only where a rest would start, one left-out block; a rest under way, two or more,
                    # goes on to its end through a strike)
                    p.ld(12, TRIGPREV)
                    def in_window():
                        p.iconst(12, 2)
                        p.if_(13, "LT", 12, lambda: p.iconst(13, 0), kind="i")
                        if AFTER_WAIT:
                            def waits():
                                p.iconst(12, AFTER_WAIT)
                                p.if_(13, "LT", 12, lambda: p.iconst(13, 0), kind="i")
                            new_note(p, t_word, 12, waits)
                    p.ifz(12, "LE", in_window)
                    p.ifz(13, "NE", was_out)
                    slot_word(strikes + KEEP_OFF, 11)
                    p.ldi(11, 0, 4, "kept until this block")
                    p.ld(12, BLOCKS)
                    p.iop(11, 11, "-", 12)         # (a difference: right across BLOCKS' wrap, and 0 at load reads as none)

                    def kept():
                        # (REVIEW-v0.55 K-B1: kept blind, a voice with no deadline of its own, STRATA, ORGAN, LIGATURE,
                        # CONTOUR, SPALL, could run the frame past HARD into the stock's tail where it did not fit. Only
                        # FASCIA, whose own deadline cuts it at HARD, is kept so; the others are tested as ever)
                        def blind():
                            p.ld(11, GSTAMP)
                            p.iconst(12, KEEP_BLIND)
                            p.if_(11, "EQ", 12, lambda: p.iconst(9, -(1 << 28)), kind="i")   # kept: expected at nothing

                        def tested():              # RIFT v0.56: R9 = WHOLE + LIMIT - HARD (so R8 + R9 > LIMIT is R8 + WHOLE > HARD)
                            slot_word(cost + WHOLE_OFF, 11)
                            p.ldi(12, 0, 4, "WHOLE: its last whole block's cost, and its machine's stamp")
                            p.lsh(11, 12, -STAMP_SHIFT)
                            p.ld(13, GSTAMP)

                            def same():            # (another machine's, or none: the ordinary test, as R9 has it)
                                p.iconst(13, COST_MASK)
                                p.iop(12, 12, "AND", 13)
                                if RETURN_MARGIN:      # v0.59: the rest's return asks room to spare too (budget_sounding's);
                                    def fmargin():     # FASCIA's only (REVIEW-v0.59 G-B1: the others' WHOLE never falls)
                                        p.ld(11, t_word)
                                        p.lsh(11, 11, 2)
                                        p.iconst(13, strikes)
                                        p.iop(11, 13, "+", 11)
                                        p.seti(4, 11)
                                        p.ldi(11, 0, 4, "its strikes: left out last block")
                                        (p.iconst(13, 2), p.if_(11, "GE", 13, lambda: (p.lsh(13, 12, -RETURN_MARGIN), p.iop(12, 12, "+", 13)), kind="i"))
                                    p.iconst(13, FSTAMP)
                                    p.if_(11, "EQ", 13, fmargin, kind="i")
                                if BUDGET and KEPT_QUARTER:   # (REVIEW-v0.57 G-B2 / F29: the kept window asks what the rest of
                                    _budget_quarter(p)   # the time asks. OFF for v0.57: with it the gate's mixcut silenced a held
                                                         # FASCIA for its whole note at K 3 (its WHOLE never fits again, G-B1);
                                                         # without it, v0.56's kept window, as every scene passed with)
                                p.ld(13, LIMIT)
                                p.iop(9, 12, "+", 13)
                                p.ld(13, HARD)
                                p.iop(9, 9, "-", 13)
                            p.if_(11, "EQ", 13, same, kind="i")
                        p.iconst(12, REST_KEEP)
                        p.if_(11, "LE", 12, tested if KEEP_TESTED else blind, kind="i")
                    p.ifz(11, "GT", kept)

                def not_short():
                    p.ld(11, GSTAMP)
                    p.iconst(13, 1)
                    for st_ in SHORT_STAMPS:
                        p.iconst(12, st_)
                        p.if_(11, "EQ", 12, lambda: p.iconst(13, 0), kind="i")
                    p.ifz(13, "NE", rest_rule)
                p.ifz(10, "EQ", not_short)
            # RIFT v0.50 (the v0.50 review's D-B3): already past the deadline: "now" made far past any limit, so the walk's
            # test leaves the voice out by its own path in every GUARD mode (once here, in the leaf: fascia.asm's room)
            p.ld(11, HARD)                         # (R10, the trigger bit, kept for expect() and _mask_only)
            p.ld(12, LIMIT)
            p.iop(11, 11, "MAX", 12)
            if TRIG_KEPT:
                # RIFT v0.51 (the v0.50 review's T-B1): on a trigger block, TRIG_ROOM sooner: a strike too late to finish
                # by the deadline is left out by the same path, its note kept for the next block (keep_struck), a hit
                # 0.7 ms late in place of none (JUNCTION's trig_deadline dropped it)
                def sooner():
                    if SILT_TRIG_ROOM:             # v0.59 (the auditor's F48, its second line): SILT's strike costs ~33,700 at
                        p.ld(13, GSTAMP)           # K 1.3 and has its own deadline: its room is its floor, not JUNCTION's 40,000
                        p.iconst(12, SSTAMP)       # (silt4's note at block 62 was 301 cycles past HARD - 40,000). R9 kept
                        p.if_(13, "EQ", 12, lambda: p.iconst(12, SILT_TRIG_ROOM), lambda: p.iconst(12, TRIG_ROOM), kind="i")
                    else:
                        p.iconst(12, TRIG_ROOM)
                    if TYPE_ROOM and strikes is not None:
                        p.ld(13, GSTAMP)

                        def typed():
                            p.ld(4, JTYPE)
                            p.iop(12, 12, "MIN", 4)
                        p.iconst(4, EASE_STAMP)
                        p.if_(13, "EQ", 4, typed, kind="i")
                    if STRIKE_ROOM_OWN:            # (its expectation: R9 and what budget_strike took off it)
                        p.ld(13, LIMIT)
                        p.iop(13, 11, "-", 13)
                        if not STRIKE_TO_HARD:
                            p.ash(13, 13, -1)
                        p.iop(13, 13, "+", 9)
                        # (on OFF every expectation is masked to 0, which is not a cost: TRIG_ROOM stays, or a note began 7,000 cycles before the
                        # deadline and was cut on its strike block in place of waiting one: gfloor (b))
                        p.ifz(13, "GT", lambda: p.iop(12, 12, "MIN", 13))
                    p.iop(11, 11, "-", 12)
                p.ifz(10, "NE", sooner)
            p.if_(8, "GT", 11, lambda: p.iconst(8, 1 << 29), kind="i")
        if LATE_FAST:
            # 2026-12-16 (perf/fascia-lean; fstress at K 3: fourteen slots left out after a voice met the deadline, each
            # ~160 instructions here): already past max(HARD, LIMIT): "now" far past any limit and nothing expected,
            # the rest (its expectation, WHOLE's fall, the rest rule) not run. R10 (the trigger bit) and R13 kept.
            # The model's clock never moves (run mode: never taken)
            p.ld(11, HARD)
            p.ld(12, LIMIT)
            p.iop(11, 11, "MAX", 12)
            p.if_(8, "GT", 11, lambda: (p.iconst(8, 1 << 29), p.iconst(9, 0)), rest, kind="i")
        else:
            rest()
    p.iconst(13, stamp)
    p.st(GSTAMP, 13)                           # RIFT v0.31: this slot's machine
    if floor_code is not None:
        floor_code(floor)                      # RIFT v0.58: R13 by the machine (FASCIA: its last strike x 1.25, else the floor)
    else:
        p.iconst(13, floor)                    # R13: the least on a trigger block
    p.call(f"gbefore{grow}", absolute(before))
    if expect is not None:
        expect(p)                              # may raise R9 (keeps R8); R10 is not 0 on a trigger block
    _mask_only(p, floor, raise_off)            # RIFT v0.41: the GUARD's OFF (LOOSE's easing is in gbefore); a strike its floor less P/8 (QA B1)
    p.iop(8, 8, "+", 9)
    p.ld(10, limit)
    p.e("COMP(R8, R10);")
    p.jump("GT", shared)
    voice()

    def after():
        p.e("R8 = EMUCLK;")
        p.ld(9, START)
        p.e("R8 = R8 - R9;", "what the voice cost")
        p.iconst(10, 0)                        # RIFT v0.31: 0..COST_MASK, and this machine's stamp
        p.iop(8, 8, "MAX", 10)
        p.iconst(10, COST_MASK)
        p.iop(8, 8, "MIN", 10)
        # (RIFT v0.53: the slot's cost word's address once, I5, for DEAD_COST's read and the store below)
        p.ld(9, t_word)
        p.lsh(9, 9, 2)
        p.iconst(10, cost)
        p.iop(9, 10, "+", 9)
        p.seti(5, 9)
        if strikes is not None and STRIKE_EASE:
            # RIFT v0.49 (REVIEW-v0.48 G-B3; Discord Q-R-2, a CLAP that "doesn't always trigger"): a SHORT_STAMPS
            # voice's strike block is its dearest, and the next block asks its last cost x 1.25 (grow 2). So the
            # strike's cost is kept as 3/4 of it: the next block asks 15/16 of the strike, what a hit's second
            # block costs at most (the ledger: 0.62 to 0.77 of the strike), not 1.25 x it
            # (the v0.49 review's 2S-B1: JUNCTION's alone, whose strike and later blocks are measured; SILT's second
            # block was not, and a bowed note's may cost what its first did)
            p.ld(10, GSTAMP)
            p.iconst(9, 0)
            p.iconst(11, EASE_STAMP)
            p.if_(10, "EQ", 11, lambda: p.iconst(9, 1), kind="i")
            if FSTRIKE and STRIKE_EXPECT:          # RIFT v0.58 (F30 (3)): FASCIA's strike kept too (JTYPE: fascia_floor's FTAG); not eased
                p.iconst(11, FSTAMP)
                p.if_(10, "EQ", 11, lambda: p.iconst(9, 1), kind="i")

            def struck():
                p.ld(11, trig)
                p.lsh(11, 11, -16)
                p.ld(12, t_word)
                p.iconst(13, 1)
                p.e("R13 = LSHIFT R13 BY R12;")
                p.iop(11, 11, "AND", 13)
                if F79_STRUCK:
                    # (2026-12-17, F79: on a VOICES-1 retrigger the trigger's block runs the old voice's fade; FASCIA's
                    # strike is on the next. FASCIA's record is taken where its voice ran strike(): R10 is GSTAMP here)
                    def fs():
                        p.ld(11, FSTRUCKW)
                        p.iconst(12, 0)
                        p.st(FSTRUCKW, 12)
                    p.iconst(12, FSTAMP)
                    p.if_(10, "EQ", 12, fs, kind="i")

                def ease():
                    if STRIKE_EXPECT:
                        # RIFT v0.54 (3E-B1): its strike measured, for its next strike's expectation; not when the
                        # deadline met it (a cut strike says how full the frame was, not what it costs)
                        def keep():
                            p.iconst(13, STRIKE_COST)
                            p.iop(13, 8, "MIN", 13)
                            p.ld(12, JTYPE)
                            p.lsh(12, 12, STRIKE_SHIFT)
                            p.iop(12, 12, "OR", 13)
                            p.ld(13, t_word)
                            p.lsh(13, 13, 2)
                            p.iconst(9, STRIKE)
                            p.iop(13, 9, "+", 13)
                            p.seti(4, 13)
                            p.sti(0, 4, 12)
                        p.ld(12, KILLS)
                        p.ld(13, KILL0)
                        p.if_(12, "EQ", 13, keep, kind="i")
                    if FSTRIKE and STRIKE_EXPECT and not FSTRIKE_EASE:   # (R10: GSTAMP still; with FSTRIKE_EASE FASCIA's strike is eased too)
                        p.iconst(12, EASE_STAMP)
                        p.if_(10, "EQ", 12, lambda: (p.lsh(12, 8, -2), p.iop(8, 8, "-", 12)), kind="i")
                    else:
                        p.lsh(12, 8, -2)
                        if CUT_STRIKE_NEAR:
                            # (audit trial K, report 42) a FASCIA strike the deadline met on its strike block: 11/16 kept
                            # (so killed()'s x 1.5 leaves 1.03 x what it ran, not 1.125 x): the voice strikes again
                            # (fascia.program.STRIKE_AGAIN) where what it ran, and 3 % more, fits. R10: GSTAMP still
                            def near():
                                p.ld(9, KILLS)
                                p.ld(13, KILL0)
                                p.if_(9, "NE", 13, lambda: (p.lsh(13, 8, -4), p.iop(12, 12, "+", 13)), kind="i")
                            p.iconst(13, FSTAMP)
                            p.if_(10, "EQ", 13, near, kind="i")
                        p.iop(8, 8, "-", 12)
                p.ifz(11, "NE", ease)
            p.ifz(9, "NE", struck)
        if WHOLE_SLEW and strikes is not None:
            # v0.61 (the Stability Auditor's report 29, its trial AUD_WHOLE_SLEW, taken): a FASCIA block's measured cost
            # goes into the slot's words at most a quarter over its last WHOLE (when that is a sounding FASCIA voice's,
            # 16,384 or more). The block after a VOICES-1 retrigger costs the old voice's tail and the new strike once
            # (148,423 against 103,900 a block for snare wires); taken whole into WHOLE it left the voice out on the
            # next block and every note was a three-block piece. FASCIA's in-voice checks back an under-guess. (REVIEW-v0.61
            # G-B2 (1): after the strike record (struck()'s keep()), so a strike is recorded at what it cost, not capped)
            def slew():
                p.ldi(12, WHOLE_OFF // 4, 5, "the slot's last WHOLE")
                p.lsh(13, 12, -STAMP_SHIFT)
                p.iconst(11, COST_MASK)
                p.iop(12, 12, "AND", 11)

                def cap():
                    p.lsh(11, 12, -2)
                    p.iop(12, 12, "+", 11)
                    p.iop(8, 8, "MIN", 12)
                p.iconst(11, FSTAMP)
                p.iconst(10, SLEW_MIN)

                def fresh():                   # (v0.61's step runs, grest K 2.5; REVIEW-v0.61 G-B2 (2)): not a voice
                    p.ldi(11, (strikes - cost) // 4, 5, "its strikes: left out before in this note")   # back from a
                    p.ifz(11, "EQ", cap)       # rest: its first block back is measured whole, as before the slew
                p.if_(13, "EQ", 11, lambda: p.if_(12, "GE", 10, fresh, kind="i"), kind="i")
            p.ld(10, GSTAMP)
            p.iconst(11, FSTAMP)
            p.if_(10, "EQ", 11, slew, kind="i")
        if DEAD_COST and strikes is not None:      # RIFT v0.53 (D-B1): met by its deadline this block: dear next block
            # (REVIEW-v0.53-2 2G-B1: after STRIKE_EASE, so a kept cost is not eased. Its MAX with what the voice ran was
            # not taken: a cut runs to the deadline, which says how full the frame was, not what the voice costs)
            p.ld(11, KILLS)
            p.ld(12, KILL0)

            def killed():                      # RIFT v0.53 (REVIEW-v0.53 G-B1): its last whole block's cost, not COST_MASK
                # (RIFT v0.56, REVIEW-v0.56 W-C1: WHOLE, never eased, where it is kept: the cost word may be eased, and
                # stored back into WHOLE it let a kept voice in where it could not end by HARD)
                p.ldi(9, WHOLE_OFF // 4 if (REST_HOLD and KEEP_TESTED) else 0, 5)
                p.iconst(10, COST_MASK)
                p.iop(9, 9, "AND", 10)
                p.iconst(10, COST_CAP)
                p.iop(9, 9, "MIN", 10)
                if DEAD_RAN:                   # stabilization (the auditor's F35/F36): what it ran before the cut is a floor
                    p.ld(10, GSTAMP)           # of its cost: FASCIA's (stamp 1) R8 = max(the stored cost, what it ran);
                    p.iconst(13, FSTAMP)       # the others as before (JUNCTION's and SILT's short notes end after a few
                    if WHOLE_FALLS and WHOLE_BUMP:   # (F45: a cut block's cost kept half again, so the next try is ~26 blocks on)
                        p.if_(10, "EQ", 13, lambda: (p.lsh(12, 8, -1), p.iop(12, 12, "+", 8), p.iop(9, 9, "MAX", 12)),
                              (lambda: (p.iconst(13, EASE_STAMP), p.if_(10, "NE", 13, lambda: p.iop(9, 9, "MAX", 8), kind="i"))
                               if DEAD_RAN_EVERY else (p.iconst(13, SSTAMP), p.if_(10, "EQ", 13, lambda: p.iop(9, 9, "MAX", 8), kind="i")))
                              if DEAD_RAN_ALL else None, kind="i")   # (F47: SILT's too; JUNCTION's kept cost stays as it was: dkept)
                    else:
                        p.if_(10, "EQ", 13, lambda: p.iop(9, 9, "MAX", 8), kind="i")   # blocks left out: dkept; R11: KILLS, kept)
                p.ifz(9, "NE", lambda: p.iop(8, 9, "MAX", 9))     # R8 = the stored cost (none: what it ran)
                if WHOLE_FALLS and PROBE_SILENT and strikes is not None:
                    # v0.59 (the auditor's report 18, section 2; the runner's grest at K 2.5): WHOLE_FALLS tries a held
                    # FASCIA voice again once its WHOLE has fallen under the room; under a load that lasts the try is
                    # cut by its checks, and its block was a 0.67 ms piece of the note at about -25 dB every ~30 ms.
                    # A cut block of a voice left out before it (its strikes word not 0: the try) is silenced: the
                    # slot's buffer zeroed. The voice comes back (with CLICKLESS's fade in) only on a block it runs whole
                    from . import program as _PPz

                    def probe():
                        p.ld(9, t_word)
                        p.lsh(9, 9, 2)
                        p.iconst(10, strikes)
                        p.iop(10, 10, "+", 9)
                        p.seti(4, 10)
                        p.ldi(10, 0, 4, "its strikes: left out before this block")
                        if STRIKE_SILENT:
                            # v0.60 (the release review's G-B1, the auditor's F61 fix 1): or a strike block the deadline
                            # cut: with FSTRIKE_OWN a strike that cannot finish in the frame was struck and cut on every
                            # note, a two-block tick where v0.59 was silent. Silenced, as a cut try is (R11: KILLS, kept)
                            p.ld(12, trig)
                            p.lsh(12, 12, -16)
                            p.ld(13, t_word)
                            p.e("R13 = -R13;")
                            p.e("R12 = LSHIFT R12 BY R13;")
                            p.iconst(13, 1)
                            p.iop(12, 12, "AND", 13)
                            p.iop(10, 10, "OR", 12)

                        def zero_buf():
                            p.iconst(10, _PPz.BUFFERS)
                            p.iop(10, 10, "+", 9)
                            p.seti(4, 10)
                            p.ldi(10, 0, 4)
                            p.seti(4, 10, "the slot's buffer")
                            p.iconst(10, 0)
                            p.loop(COUNT, 16, lambda: [p.stpost(4, 10) for _ in range(2)], one=13)
                        p.ifz(10, "NE", zero_buf)
                    p.ld(10, GSTAMP)
                    if PROBE_SILENT_ALL:
                        assert not STRIKE_SILENT

                        def not_silt():
                            p.iconst(13, 5)            # (JUNCTION)
                            p.if_(10, "NE", 13, probe, kind="i")
                        p.iconst(13, SSTAMP)           # (SILT, SILT_RESTS or not: its kept strike is "left out before" too)
                        p.if_(10, "NE", 13, not_silt, kind="i")
                    else:
                        p.iconst(13, FSTAMP)
                        p.if_(10, "EQ", 13, probe, kind="i")
                if FSTRIKE_SAME and FSTRIKE_OWN:
                    def cut_on():              # v0.60: the patch this FASCIA voice was struck with, cut (CUTFP[t] = SFP[t])
                        p.ld(9, t_word)
                        p.lsh(9, 9, 2)
                        p.iconst(13, SFP)
                        p.iop(9, 13, "+", 9)
                        p.seti(4, 9)
                        p.ldi(10, 0, 4)
                        p.sti((CUTFP - SFP) // 4, 4, 10)
                    p.ld(10, GSTAMP)
                    p.iconst(13, FSTAMP)
                    p.if_(10, "EQ", 13, cut_on, kind="i")
            p.if_(11, "NE", 12, killed, kind="i")
            if not CUT_FADES:
                p.st(KILL0, 11)                    # (CUT_FADES: at the end, after mark())
        p.ld(10, GSTAMP)
        p.lsh(10, 10, STAMP_SHIFT)
        p.iop(8, 8, "OR", 10)
        p.sti(0, 5, 8)                         # (I5: the cost word, set above)
        if REST_HOLD and KEEP_TESTED and strikes is not None:
            p.sti(WHOLE_OFF // 4, 5, 8)        # RIFT v0.56: WHOLE, the same (eased never: skipped() eases the cost word only)
        if strikes is not None:
            # RIFT v0.32 (the release review, B4): a block the voice ran clears its strikes, so STEAL_AT
            # counts blocks left out in a row (about 43 ms), not scattered over a long note
            def clear():
                p.ld(9, t_word)
                p.lsh(9, 9, 2)
                p.iconst(10, strikes)
                p.iop(9, 10, "+", 9)
                p.seti(5, 9)
                p.iconst(8, 0)
                p.sti(0, 5, 8)
            # RIFT v0.48: a SHORT_STAMPS voice's last sample, for a fade if it is left out later (LASTS); its
            # strikes cleared only after FORGIVE blocks run in a row (RUN, AT)
            def keep_last():
                from . import program as _PPg
                p.ld(9, t_word)
                p.lsh(9, 9, 2)
                p.iconst(10, _PPg.BUFFERS)
                p.iop(10, 10, "+", 9)
                p.seti(5, 10)
                p.ldi(11, 0, 5)                # the slot's buffer
                p.seti(5, 11)
                p.e("R8 = DM(31, I5);", "its last sample")
                p.iconst(10, LASTS)
                p.iop(10, 10, "+", 9)
                p.seti(5, 10)
                p.sti(0, 5, 8)
                p.ld(11, BLOCKS)               # now
                p.iconst(10, AT)
                p.iop(10, 10, "+", 9)
                p.seti(5, 10)
                p.ldi(8, 0, 5)                 # the block it last ran
                p.sti(0, 5, 11)
                p.iconst(12, 1)
                p.iop(8, 8, "+", 12)
                p.iconst(10, RUN)
                p.iop(10, 10, "+", 9)
                p.seti(5, 10)
                p.ldi(13, 0, 5)
                p.iop(13, 13, "+", 12)         # in a row: one more
                p.if_(8, "NE", 11, lambda: p.iconst(13, 1), kind="i")   # after a gap: the first
                p.sti(0, 5, 13)
                p.iconst(12, FORGIVE)
                p.if_(13, "GE", 12, clear, kind="i")
            def mark():                        # RIFT v0.53 (CLICKLESS): the rest's last sample and block too (no RUN)
                from . import program as _PPg
                p.ld(9, t_word)
                p.lsh(9, 9, 2)
                p.iconst(10, _PPg.BUFFERS)
                p.iop(10, 10, "+", 9)
                p.seti(5, 10)
                p.ldi(11, 0, 5)
                p.seti(5, 11)
                p.e("R8 = DM(31, I5);", "its last sample")
                p.iconst(10, LASTS)
                p.iop(10, 10, "+", 9)
                p.seti(5, 10)
                p.sti(0, 5, 8)
                p.ld(11, BLOCKS)
                if CUT_FADES:                      # cut by its deadline this block: as if it had not run it, so its next fades in
                    p.ld(8, KILLS)
                    p.ld(10, KILL0)
                    p.if_(8, "NE", 10, lambda: (p.iconst(10, 1), p.iop(11, 11, "-", 10)), kind="i")
                p.iconst(10, AT)
                p.iop(10, 10, "+", 9)
                p.seti(5, 10)
                p.sti(0, 5, 11)
                clear()

            if CLICKLESS:
                # RIFT v0.53: back after a block it did not run, its note not struck now: its block fades in
                def fade_in():
                    from . import program as _PPg
                    p.comment("v0.53: back after a left-out block: a fade in over this block")
                    if REST_HOLD:                  # RIFT v0.55: and when (RECENT, the rest's arming), if the gap was the
                        p.ld(9, t_word)            # walk's (its strikes: not a first block after power-on or a machine
                        p.lsh(9, 9, 2)             # change), unless a rest's end set it later already
                        p.iconst(10, strikes)
                        p.iop(10, 10, "+", 9)
                        p.seti(4, 10)
                        p.ldi(12, 0, 4)

                        def recent():
                            p.iconst(10, strikes + RECENT_OFF)
                            p.iop(10, 10, "+", 9)  # (R9: the slot x 4, above)
                            p.seti(4, 10)
                            p.ldi(10, 0, 4)
                            p.ld(11, BLOCKS)
                            p.iop(10, 11, "-", 10)
                            p.ifz(10, "GT", lambda: p.sti(0, 4, 11))
                        p.ifz(12, "NE", recent)
                    if REST_SILENT and REST_HOLD and KEEP_TESTED and CUT_FADES and DEAD_COST and strikes is not None:
                        def rested():          # (R12: its left-out blocks since it last ran)
                            p.ld(9, t_word)
                            p.lsh(9, 9, 2)
                            p.iconst(10, cost + WHOLE_OFF)
                            p.iop(10, 10, "+", 9)
                            p.seti(4, 10)
                            p.ldi(10, 0, 4, "what this block cost (after() stored it)")
                            p.iconst(11, COST_MASK)
                            p.iop(10, 10, "AND", 11)
                            p.ld(11, START)
                            p.iop(10, 10, "+", 11)
                            p.ld(11, MARK0)
                            p.iop(10, 10, "-", 11)     # where in the frame it ended
                            p.ld(11, HARD)
                            p.ld(13, LIMIT)
                            p.iop(11, 11, "MAX", 13)

                            def silent():
                                p.iconst(10, _PPg.BUFFERS)
                                p.iop(10, 10, "+", 9)
                                p.seti(4, 10)
                                p.ldi(10, 0, 4)
                                p.seti(4, 10, "the slot's buffer")
                                p.iconst(10, 0)
                                p.loop(COUNT, 16, lambda: [p.stpost(4, 10) for _ in range(2)], one=13)
                                p.ld(10, KILL0)        # mark(): as a cut block (KILL0 is KILLS again at the end)
                                p.iconst(11, 1)
                                p.iop(10, 10, "-", 11)
                                p.st(KILL0, 10)
                            p.if_(10, "GT", 11, silent, kind="i")
                        p.iconst(11, REST_HOLD)
                        p.if_(12, "GE", 11, rested, kind="i")
                    p.ld(9, t_word)
                    p.lsh(9, 9, 2)
                    p.iconst(10, _PPg.BUFFERS)
                    p.iop(10, 10, "+", 9)
                    p.seti(5, 10)
                    p.ldi(11, 0, 5)
                    p.seti(4, 11, "the slot's buffer")
                    p.fconst(12, 1.0 / 32.0)
                    p.e("F9 = PASS F12;", "(j + 1) / 32")

                    def one():
                        p.ldi(8, 0, 4)
                        p.e("F8 = F8 * F9;")
                        p.e("F9 = F9 + F12;")
                        p.stpost(4, 8)
                    p.loop(COUNT, 16, lambda: [one() for _ in range(2)], one=13)   # (R12 holds the step; RIFT v0.53: two a pass, not four: the DSP image's room)
                p.ld(9, t_word)
                p.lsh(9, 9, 2)
                p.iconst(10, AT)
                p.iop(10, 10, "+", 9)
                p.seti(5, 10)
                p.ldi(8, 0, 5, "the block it last ran")
                p.inc(8)                          # RIFT v0.56: was R12 = 1; R8 += R12
                p.ld(11, BLOCKS)
                p.iconst(10, 0)
                p.if_(8, "NE", 11, lambda: p.iconst(10, 1), kind="i")     # a gap
                p.ld(11, trig)
                p.lsh(11, 11, -16)
                p.ld(12, t_word)
                p.iconst(13, 1)
                p.e("R13 = LSHIFT R13 BY R12;")
                p.iop(11, 11, "AND", 13)
                if GAP_OLD and strikes is not None:
                    # (audit trial U, report 48) struck now, back after a gap: a voice still waiting on its note after
                    # this run (its `pending` word, every walk machine's word 1: FASCIA's, ORGAN's, STRATA's and
                    # CONTOUR's fade-first block) has just played its OLD sound from full level under the engine's
                    # fall: a step out of the gap's silence. That block is zeroed; the note strikes on the next block
                    def struck_now():
                        from . import program as _PPg
                        p.ld(9, t_word)
                        _pending(p, 12, 9, 13, 4)          # (after its run)

                        def old():
                            p.ld(9, t_word)
                            p.lsh(9, 9, 2)
                            p.iconst(13, _PPg.BUFFERS)
                            p.iop(13, 13, "+", 9)
                            p.seti(5, 13)
                            p.ldi(13, 0, 5)
                            p.seti(4, 13, "the slot's buffer")
                            p.iconst(8, 0)
                            p.loop(COUNT, 16, lambda: [p.stpost(4, 8) for _ in range(2)])
                        p.ifz(12, "NE", old)
                        p.iconst(10, 0)
                    p.ifz(11, "NE", lambda: p.ifz(10, "NE", struck_now))   # (only after a gap: R10)
                else:
                    p.ifz(11, "NE", lambda: p.iconst(10, 0))               # struck now: its attack as it is
                p.ifz(10, "NE", fade_in)
            # (the review's O1: one stamp test, not two)
            p.ld(8, GSTAMP)
            p.iconst(9, 0)
            for st_ in SHORT_STAMPS:
                p.iconst(10, st_)
                p.if_(8, "EQ", 10, lambda: p.iconst(9, 1), kind="i")
            p.ifz(9, "EQ", mark if CLICKLESS else clear, keep_last)
        if CUT_FADES and DEAD_COST and strikes is not None:
            p.ld(11, KILLS)
            p.st(KILL0, 11)
    p.call("gafter" if strikes is None else "gafters", absolute(after))




def past_hard(p, to: str) -> None:
    """RIFT v0.50 (the v0.50 review's D-B3): before a voice, in every GUARD mode: R8 (how far into the frame now) past
    max(HARD, LIMIT) -> TO, the guard's own left-out path (a faded block, counted, back next frame), instead of
    entering only to be ended by its deadline. Clobbers R10, R11; keeps R8"""
    p.ld(10, HARD)
    p.ld(11, LIMIT)
    p.iop(10, 10, "MAX", 11)
    p.e("COMP(R8, R10);")
    p.jump("GT", to)


def count_kill(p) -> None:
    """RIFT v0.50 (the v0.50 review's D-B4): KILLS += 1 (a voice ended by its deadline). Clobbers R12, R13"""
    p.ld(13, KILLS)
    p.iconst(12, 1)
    p.iop(13, 12, "+", 13)
    p.st(KILLS, 13)

# the owner's two-day order, item 2 (2026-12-23): CONTOUR, SPALL and ORGAN check the frame's deadline too, as the other
# machines do, so none of them can run past HARD by more than a few samples whatever its cost was expected to be. Emit
# only (the model's clock never moves). False: they are held only by the walk's expectation, as before
DL_ALL = True


def cut_ramp(p, t_word: int, n: int = 32) -> None:
    """2026-12-23 (F124): the slot's whole block as a straight line from its last sample (LASTS, kept each block it runs) to 0; from 0 if it did not
    run the block before (AT). For a voice whose block is made in one piece, so a cut one has no good samples of its own. Emit only.
    Clobbers R0..R3, R10..R13, I1, I12"""
    from . import program as PPc
    p.ld(3, t_word)
    p.lsh(3, 3, 2)

    def word(base, r):
        p.iconst(12, base)
        p.iop(12, 12, "+", 3)
        p.seti(1, 12)
        p.ldi(r, 0, 1)
    word(LASTS, 0)
    word(AT, 1)
    p.ld(2, BLOCKS)
    p.iconst(13, 1)
    p.iop(2, 2, "-", 13)
    p.if_(1, "NE", 2, lambda: p.fconst(0, 0.0), kind="i")
    word(PPc.BUFFERS, 12)
    p.seti(1, 12)
    p.fconst(1, 1.0 / n)
    p.fop(1, 0, "*", 1)

    def one():
        p.fop(0, 0, "-", 1)
        p.stpost(1, 0)
    p.loop_par(10, n, one, one=11)


def deadline_word(p, dead: int) -> None:
    """the clock against max(HARD, LIMIT); past it the word DEAD = 1 and the kill counted, once. One leaf for the whole
    program. Emit only. Clobbers R0, R8..R13, I12"""
    def check():
        p.e("R8 = EMUCLK;", "the deadline")
        p.ld(9, MARK0)
        p.e("R8 = R8 - R9;")
        p.ld(10, HARD)
        p.ld(11, LIMIT)
        p.iop(10, 10, "MAX", 11)
        p.iconst(0, 0)
        p.if_(8, "GT", 10, lambda: p.iconst(0, 1), kind="i")
    p.call("dlw", check)
    p.ifz(0, "NE", lambda: (p.st(dead, 0), count_kill(p)))


def timed_samples(p, cnt: int, dead: int, n: int, sample, every: int = 4) -> None:
    """2026-12-25 (SMEAR): p.loop(CNT, N, SAMPLE) with the deadline every EVERY samples, the first too: past it (DEAD, which the caller clears before the
    voice's first loop) no further SAMPLE runs; the caller ends the block (cut_ramp). Emit only"""
    if not DL_ALL or p.run:
        p.loop(cnt, n, sample)
        return
    assert every & (every - 1) == 0

    def one():
        def due():
            p.ld(0, cnt)
            p.iconst(1, every - 1)
            p.iop(1, 0, "AND", 1)
            p.ifz(1, "EQ", lambda: deadline_word(p, dead))
        p.ld(0, dead)
        p.ifz(0, "EQ", due)
        p.ld(0, dead)
        p.ifz(0, "EQ", sample)
    p.loop(cnt, n, one)


def timed_loop(p, cnt: int, outp: int, dead: int, n: int, sample, every: int = 4, prev=None) -> None:
    """p.loop(CNT, N, SAMPLE), its output through the pointer word OUTP. With DL_ALL (emit only) the deadline every EVERY
    samples but the first (DEAD cleared here; with PREV the caller cleared it and may have set it already): past it the block's
    remaining samples are the last one written, halved each time, and SAMPLE is not run. PREV(): R0 = the last sample of
    the block before, for a voice met before its first sample here"""
    if not DL_ALL or p.run:
        p.loop(cnt, n, sample)
        return
    assert every & (every - 1) == 0
    if prev is None:
        p.iconst(0, 0)
        p.st(dead, 0)

    def fade():
        p.ld(12, outp)
        p.seti(4, 12)
        p.ldi(0, -1, 4)
        if prev is not None:
            p.ld(1, cnt)
            p.iconst(13, n)
            p.if_(1, "EQ", 13, prev, kind="i")
        p.fconst(1, 0.5)
        p.fop(0, 0, "*", 1)
        p.sti(0, 4, 0)
        p.iconst(13, 4)
        p.iop(12, 12, "+", 13)
        p.st(outp, 12)

    def one():
        def due():
            p.ld(0, cnt)
            p.iconst(1, every - 1)
            p.iop(1, 0, "AND", 1)
            p.ifz(1, "EQ", lambda: (p.iconst(1, n), p.if_(0, "NE", 1, lambda: deadline_word(p, dead), kind="i")))
        p.ld(0, dead)
        p.ifz(0, "EQ", due)
        p.ld(0, dead)
        p.ifz(0, "EQ", sample, fade)
    p.loop(cnt, n, one)


KEPT_CLEARS = True               # v0.59 (the auditor's F53): a kept SILT strike's cost word cleared (kept_floor)


LIGHT_SPARE = 60_000
LIGHT_ADD, LIGHT_AT = 0x200E2828, 0x200E282C        # in fxrest.asm's state (waverider.fxrest.STATE + 0x28; it loads as zeros): what this frame's notes add;
#                                 the block (BLOCKS) they were struck on
END_MARK_TWICE = False           # True: end_mark at the sampler's tail too, as v0.45..0.62-t14 (F130: LIGHT on every note)


def if_crowded(p, yes, t_word: int, cost: int, full: int) -> None:
    """2026-12-24 (the auditor's F130, F131; REVIEW-v0.62-t15 B8): YES() when a full note struck now would leave less than LIGHT_SPARE before LIMIT.
    The frame it is held against: our voices' end in the last one, less what this slot cost in it (its COST word, only if it ran in it: AT), plus what
    the notes struck so on this frame add (LIGHT_ADD: each its own, LIGHT ones five eighths, less what they replaced), plus FULL, a full note's block.
    So a line on one track is all one way, a chord sees its own notes, and a note after a rest gets no credit for the one that died. OURS_END is the
    walk's end of the last frame until this frame's walk ends; MARK0 less PERIOD is where that frame began. Clobbers R8, R9, R12, I1"""
    def slot_word(base):
        p.ld(9, t_word)
        p.lsh(9, 9, 2)
        p.iconst(12, base)
        p.iop(9, 12, "+", 9)
        p.seti(1, 9)
        p.ldi(9, 0, 1)

    def add(n):
        p.ld(8, LIGHT_ADD)
        p.iconst(12, n)
        p.iop(8, 8, "+", 12)
        p.st(LIGHT_ADD, 8)
    p.ld(8, BLOCKS)
    p.ld(9, LIGHT_AT)
    p.iconst(12, 0)
    p.if_(8, "NE", 9, lambda: p.st(LIGHT_ADD, 12), kind="i")       # (this frame's first)
    p.ld(8, BLOCKS)
    p.st(LIGHT_AT, 8)
    p.iconst(12, 1)
    p.iop(8, 8, "-", 12)
    slot_word(AT)

    def ran():
        slot_word(cost)                        # what it cost there
        p.iconst(12, COST_MASK)
        p.iop(9, 9, "AND", 12)
        p.ld(8, LIGHT_ADD)
        p.iop(8, 8, "-", 9)
        p.st(LIGHT_ADD, 8)
    p.if_(9, "EQ", 8, ran, kind="i")
    p.ld(8, OURS_END)
    p.ld(9, MARK0)
    p.iop(8, 8, "-", 9)
    p.ld(9, PERIOD)
    p.iop(8, 8, "+", 9)
    p.ld(9, LIGHT_ADD)
    p.iop(8, 8, "+", 9)
    p.ld(9, LIMIT)
    p.iop(9, 9, "-", 8)
    p.iconst(12, LIGHT_SPARE + full)
    p.if_(9, "LT", 12, lambda: (yes(), add(full * 5 // 8)), lambda: add(full), kind="i")


def floor_to_hard(p) -> None:
    """2026-12-22 (F82's rule for a machine whose floor is its dearest strike measured, x 1.28): R13, the floor, less half of HARD - LIMIT, which
    budget_strike's halfway line adds back: the floor is asked against HARD. HARD under LIMIT (not yet set): no change. Clobbers R11, R12"""
    if STRIKE_TO_HARD or not FLOOR_TO_HARD:    # (STRIKE_TO_HARD: the test itself is against HARD)
        return
    p.ld(11, HARD)
    p.ld(12, LIMIT)
    p.iop(11, 11, "MAX", 12)
    p.iop(11, 11, "-", 12)
    p.lsh(11, 11, -1)                      # (never negative, by the MAX)
    p.iop(13, 13, "-", 11)


def kept_floor(p, t_word: int, floor: int, cost: int | None = None) -> None:
    """v0.59 (the auditor's F48): R13 = FLOOR, halved for a strike struck again as kept (KEPT_NOW): a refused strike is
    never run, so nothing measures it; the machine's own deadline cuts an under-guess. Clobbers R4, R11, R12"""
    p.iconst(13, floor)
    p.ld(11, KEPT_NOW)
    p.ld(12, t_word)
    p.iconst(4, 1)
    p.e("R4 = LSHIFT R4 BY R12;")
    if p.run:
        p.setR(4, 1 << (p.r[12] & 31))
    p.iop(11, 11, "AND", 4)

    def kept():
        p.lsh(13, 13, -1)
        if KEPT_CLEARS and cost is not None:   # (the auditor's F53: a kept strike's last cost is the note before's, eased
            p.lsh(12, 12, 2)                   # twice and then frozen once the slot is stopped: it asked 0.70 x that, over
            p.iconst(11, cost)                 # the half floor. Cleared, the stamp kept, so the kept strike asks the half)
            p.iop(12, 11, "+", 12)
            p.seti(4, 12)
            p.iconst(12, SSTAMP << STAMP_SHIFT)
            p.sti(0, 4, 12)
    p.ifz(11, "NE", kept)


def keep_struck(p) -> None:
    """R8: this slot's bit if its note was struck this block (or struck again, kept). Kept for the next block
    (KEPT) unless it has been kept KEEP_MAX blocks in a row (RIFT v0.43, G-B1). skipped() and SMEAR's stage
    (v0.42's review, G-C1: SMEAR kept a note once, the old way) both call it, one rule. Clobbers R9, R11-R13."""
    def counted():
        p.ld(11, KEPT_NOW)
        p.iop(11, 8, "AND", 11)            # struck again (a kept note): its count + 1, else a new note: count 1

        def again():                       # the planes' ripple add of R8 (one bit): C0 ^= m, C1 ^= carry ...
            p.ld(11, KEPT_C0)
            p.iop(12, 11, "AND", 8)        # carry into C1
            p.xor(11, 11, 8, 9)
            p.st(KEPT_C0, 11)
            p.ld(11, KEPT_C1)
            p.iop(13, 11, "AND", 12)       # carry into C2
            p.xor(11, 11, 12, 9)
            p.st(KEPT_C1, 11)
            p.ld(11, KEPT_C2)
            p.iop(11, 11, "OR", 13)        # (never past 7: a slot at 7 is not kept again)
            p.st(KEPT_C2, 11)

        def first():                       # count 1: C0 set, C1 and C2 clear for this slot
            p.ld(11, KEPT_C0)
            p.iop(11, 11, "OR", 8)
            p.st(KEPT_C0, 11)
            p.iconst(12, -1)
            p.iop(12, 12, "-", 8)          # ~m (m's bits are a subset of -1's)
            p.ld(11, KEPT_C1)
            p.iop(11, 11, "AND", 12)
            p.st(KEPT_C1, 11)
            p.ld(11, KEPT_C2)
            p.iop(11, 11, "AND", 12)
            p.st(KEPT_C2, 11)
        p.ifz(11, "NE", again, first)
        p.ld(11, KEPT_C0)                  # a count of 7 (all three planes): kept no more
        p.ld(12, KEPT_C1)
        p.iop(11, 11, "AND", 12)
        p.ld(12, KEPT_C2)
        p.iop(11, 11, "AND", 12)
        p.iop(11, 11, "AND", 8)

        def dropped():                     # stabilization (F4): the note is lost; counted for the FUNC line
            p.ld(12, DROPS)
            p.iconst(13, 1)
            p.iop(12, 12, "+", 13)
            p.st(DROPS, 12)
        p.ifz(11, "NE", dropped)
        p.iop(8, 8, "-", 11)
        p.ld(11, KEPT)
        p.iop(11, 11, "OR", 8)
        p.st(KEPT, 11)
    p.ifz(8, "NE", counted)

def fade_lasts(p, t_word: int) -> None:
    """RIFT v0.48 / v0.53: the slot's block (I4 its buffer) a fade from the voice's last sample (LASTS, when it ran
    the block before; once, then 0) to 0 over the block. Shared by skipped() and, from v0.58, the walk's machine
    change (the auditor's F11). Clobbers R8-R12, I5."""
    # RIFT v0.48: a SHORT_STAMPS voice left out fades from its last sample (LASTS: the last block it ran; read
    # once, then 0) to 0 over the block, instead of a step to 0. A last sample not finite or 2 or more
    # in size (its bits' magnitude, so a NaN or an inf counts) starts the ramp from 0: silence, as before
    p.comment("v0.48: a fade from the voice's last sample to 0 over this block")
    last_sample(p, t_word)
    p.fconst(12, 1.0 / 32.0)
    p.e("F9 = F8 * F12;", "a 32nd a sample")
    if LATE_FAST:                      # 2026-12-16 (fascia-lean): the count in R10, four a pass (the same samples)
        p.loop_r(10, 16, lambda: [(p.e("F8 = F8 - F9;"), p.stpost(4, 8)) for _ in range(2)], one=11)
    else:
        p.loop(COUNT, 16, lambda: [(p.e("F8 = F8 - F9;"), p.stpost(4, 8)) for _ in range(2)])   # (RIFT v0.53: two a pass)


def last_sample(p, t_word: int) -> None:
    """R8 = the slot's last sample if it ran the block before (LASTS; taken once), else 0. Clobbers R9-R12, I5"""
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(12, LASTS)
    p.iop(9, 12, "+", 9)
    p.seti(5, 9)
    p.ldi(8, 0, 5, "its last sample (LASTS: the last block it ran)")
    p.iconst(12, 0)
    p.sti(0, 5, 12)                        # once: a second block left out is silent
    # (the review's G-B4: only when it ran the block before; else LASTS is an earlier note's: silence)
    p.iconst(10, AT - LASTS)
    p.iop(10, 10, "+", 9)
    p.seti(5, 10)
    p.ldi(10, 0, 5, "the block it last ran")
    p.inc(10)                          # RIFT v0.56: was R12 = 1; R10 += R12
    p.ld(11, BLOCKS)
    p.if_(10, "NE", 11, lambda: p.iconst(8, 0), kind="i")
    p.iconst(12, 0x7FFFFFFF)
    p.e("R9 = R8 AND R12;")
    p.iconst(12, 0x40000000)
    p.e("COMP(R9, R12);", "|x| >= 2, inf or NaN: from 0")
    p.e("IF GE R8 = R8 XOR R8;")


CHANGE_LINE = True               # 2026-12-27 (the auditor's F11, "a click when switching"): change_take, change_line. False: the old machine cut dead


def change_take(p, t_word: int) -> None:
    """The slot's machine has changed: the sample its old one stopped at is kept for change_line. Emit only. Leaves the slot in R9; clobbers R8, R10-R12, I5"""
    from ..waverider import fxrest as FX
    p.comment("2026-12-27: a machine change: the old machine's last sample")
    last_sample(p, t_word)
    p.st(FX.CHANGE_FROM, 8)
    p.ld(9, t_word)                            # (the walk's raw_type wants the slot in R9)


def change_line(p, t_word: int, buffers: int) -> None:
    """The slot's turn is over (its new machine has run, or was left out): a straight line from the kept sample to 0 is added to its block, so the old
    machine stops in 0.67 ms and the new one is as its model has it. Emit only. Clobbers R8-R12, I4, I5"""
    from ..waverider import fxrest as FX
    p.comment("2026-12-27: .. a line from it to 0 over the block, under the new machine")
    p.ld(8, FX.CHANGE_FROM)

    def line():
        p.iconst(9, 0)
        p.st(FX.CHANGE_FROM, 9)
        p.ld(9, t_word)
        p.lsh(9, 9, 2)
        p.iconst(12, buffers)
        p.iop(9, 12, "+", 9)
        p.seti(5, 9)
        p.ldi(9, 0, 5)
        p.seti(4, 9, "the slot's buffer")
        p.fconst(12, 1.0 / 32.0)
        p.e("F9 = F8 * F12;", "a 32nd a sample")

        def one():
            p.e("F8 = F8 - F9;")
            p.ldi(11, 0, 4)
            p.e("F11 = F8 + F11;")
            p.stpost(4, 11)
        p.loop_r(10, 16, lambda: [one() for _ in range(2)])
    p.ifz(8, "NE", line)


def sample_keep(p, t_word: int, type_word: int, buffers: int) -> None:
    """2026-12-27 (F11, the sample machines): a sample slot's turn is over: its block's last sample, into its word (SMEAR's 0: its own stage keeps
    LASTS). LASTS itself steers the synth walk's fades, so a playing sample leaves it alone. Emit only. Clobbers R8-R12, I5"""
    from ..sampler import machines as SM
    from ..waverider import fxrest as FX
    p.comment("2026-12-27: a sample track's last sample, for a machine change")
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(12, buffers)
    p.iop(10, 12, "+", 9)
    p.seti(5, 10)
    p.ldi(11, 0, 5)
    p.seti(5, 11)
    p.e("R8 = DM(31, I5);", "its last sample")
    p.ld(10, type_word)
    p.iconst(12, SM.TYPE_OF["WERP"])           # (SMEAR)
    p.if_(10, "EQ", 12, lambda: p.iconst(8, 0), kind="i")
    p.iconst(12, FX.CHANGE_SMP)
    p.iop(10, 12, "+", 9)
    p.seti(5, 10)
    p.sti(0, 5, 8)


def sample_hand(p, t_word: int) -> None:
    """The slot is no sample machine's: if it was one's in the last block, the sample it stopped at goes to LASTS as last block's, where change_take
    finds it in this block's synth walk. Once. Emit only. Clobbers R8-R12, I5"""
    from ..waverider import fxrest as FX
    p.comment("2026-12-27: .. handed to the synth walk's change_take")
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(12, FX.CHANGE_SMP)
    p.iop(10, 12, "+", 9)
    p.seti(5, 10)
    p.ldi(8, 0, 5)

    def hand():
        p.iconst(11, 0)
        p.sti(0, 5, 11)
        p.iconst(12, LASTS)
        p.iop(10, 12, "+", 9)
        p.seti(5, 10)
        p.sti(0, 5, 8)
        p.ld(11, BLOCKS)
        p.iconst(12, 1)
        p.iop(11, 11, "-", 12)
        p.iconst(12, AT)
        p.iop(10, 12, "+", 9)
        p.seti(5, 10)
        p.sti(0, 5, 11)
    p.ifz(8, "NE", hand)


def new_note(p, t_word: int, tmp: int, yes, no=None) -> None:
    """(Takes I4 too: whoever reads through it afterwards loads it again.) YES() for a slot struck within STRIKE_QUIET blocks (its key's age: perc.program.mnm_ages, this block's), else NO(). Clobbers R11, TMP (R12, R13), I4"""
    from . import program as PP
    from ..waverider import dsp as _D
    p.ld(11, t_word)
    p.lsh(11, 11, 2)
    p.iconst(tmp, _D.MNM_SCRATCH_L2 + PP.MNM_KEYS_OFF)
    p.iop(11, tmp, "+", 11)
    p.seti(4, 11)
    p.ldi(11, 0, 4, "its key: its age in blocks, and the slot below")
    p.iconst(tmp, (STRIKE_QUIET + 1) << 4)
    p.if_(11, "LT", tmp, yes, no, kind="i")


def skipped(p, t_word: int, cost: int, buffers: int, rests: int | None = None, rest_blocks: int = 0,
            strikes: int | None = None, steal_at: int = 1, struck: int | None = None, stop=None,
            stamped: bool = False, trig: int | None = None, short: bool = False, released: int | None = None,
            walk: bool = False) -> None:
    """around()'s voice left out: stolen or struck, its cost eased, counted, flagged, its buffer zeroed.
    SHORT (v0.48, the shared walk's: the review's G-C2): a SHORT_STAMPS slot (GSTAMP) is stolen at STEAL_SHORT
    and fades from LASTS.
    On entry I5 is the slot's cost word (around()'s), unless RESTS or STRUCK is given (they set it again)."""
    p.comment("no time left in this frame: the voice is silent this block (its state kept),")
    p.comment("and its expected cost eased by a quarter, so it is tried again")
    if rests is not None:
        def steal():
            p.ld(9, t_word)
            p.lsh(9, 9, 2)
            p.iconst(10, rests)
            p.iop(9, 10, "+", 9)
            p.seti(4, 9)
            p.iconst(9, rest_blocks)
            p.sti(0, 4, 9)
        if strikes is None:
            p.comment("v0.36: stolen: it rests until its next note")
            steal()
        else:
            p.comment("v0.36: a strike; at STEAL_AT strikes in one note, stolen: it rests until its next note")
            p.ld(9, t_word)
            p.lsh(9, 9, 2)
            p.iconst(10, strikes)
            p.iop(9, 10, "+", 9)
            p.seti(4, 9)
            p.ldi(9, 0, 4)
            p.inc(9)                          # RIFT v0.56: was R10 = 1; R9 += R10
            p.sti(0, 4, 9)
            p.st(GSTRK, 9)                     # RIFT v0.32: the strikes, for the easing below
            p.iconst(10, steal_at)
            if released is not None and STEAL_RELEASED:
                # v0.59, budget stage 2 (the owner, 2026-12-11: a note that does not fit steals the oldest voice with a
                # short fade; the Stability Auditor's report 17, sections 6 and 9): the walk runs the newest note first,
                # so the voices it leaves out are the oldest. A RELEASED voice (its note-off came, no note since:
                # RELEASED, the slot's word) left out STEAL_RELEASED blocks in a row while notes are being struck
                # (TRIGPREV: within STRIKE_QUIET blocks) is stolen: it fades (CLICKLESS, from LASTS) and rests until its
                # next note, so its time goes to the new notes for good instead of returning after REST_HOLD. A held
                # voice is never stolen here (the owner's D1, open: whether a new note may take a held one)
                def lately():
                    if STEAL_HELD and not STEAL_HELD_OTHER:   # (D1 yes: any voice, held or released)
                        p.iconst(12, STEAL_RELEASED)
                        p.iop(10, 10, "MIN", 12)
                        return
                    p.ld(11, t_word)
                    p.lsh(11, 11, 2)
                    p.iconst(12, released)
                    p.iop(11, 12, "+", 11)
                    p.seti(4, 11)
                    p.ldi(11, 0, 4, "RELEASED: its note-off came, no note since")
                    p.iconst(12, STEAL_RELEASED)
                    if STEAL_HELD and STEAL_HELD_OTHER:
                        # (D1 yes, 2026-12-19) held: stolen as a released one when the last strike struck another slot
                        def held():
                            p.ld(11, t_word)
                            p.iconst(12, 1)
                            p.e("R12 = LSHIFT R12 BY R11;")
                            if p.run:
                                p.setR(12, (1 << (p.r[11] & 31)) & 0xFFFFFFFF)
                            p.ld(11, LASTBITS)
                            p.if_(11, "NE", 12, lambda: (p.iconst(12, STEAL_RELEASED), p.iop(10, 10, "MIN", 12)), kind="i")
                        p.ifz(11, "NE", lambda: p.iop(10, 10, "MIN", 12), held)
                    else:
                        p.ifz(11, "NE", lambda: p.iop(10, 10, "MIN", 12))
                p.ld(11, TRIGPREV)
                p.ifz(11, "LE", lately)
                # (before the SHORT_STAMPS override, which sets STEAL_SHORT after it: a released SILT or JUNCTION
                # voice keeps STEAL_SHORT (3); 2 stopped a HAT that could play on: dcrush K3. The auditor's report 18)
            if short:                          # RIFT v0.48: SHORT_STAMPS' machines stopped at STEAL_SHORT
                p.ld(11, GSTAMP)
                for st_ in SHORT_STAMPS:
                    p.iconst(12, st_)
                    p.if_(11, "EQ", 12, lambda: p.iconst(10, STEAL_SHORT), kind="i")
            if AFTER_WAIT and walk and trig is not None:   # (never sooner than without it: a lone held note is not stolen at all, guardmark's STEAL)
                def wait():                    # (on the window's last block the wait is over: past it nothing is stolen, F146)
                    p.iconst(12, STRIKE_QUIET << 4)
                    p.if_(11, "LT", 12, lambda: (p.iconst(12, AFTER_WAIT), p.iop(10, 10, "MAX", 12)), kind="i")
                new_note(p, t_word, 12, wait)
            p.if_(9, "GE", 10, steal, kind="i")
        p.ld(9, t_word)                        # I5 again: the slot's cost word
        p.lsh(9, 9, 2)
        p.iconst(10, cost)
        p.iop(9, 10, "+", 9)
        p.seti(5, 9)
    if struck is not None:
        p.comment("v0.49: a sample voice left out a second time in this note stops until its next")
        p.ld(9, t_word)
        p.iconst(10, 1)
        p.e("R10 = LSHIFT R10 BY R9;")
        if p.run:
            p.setR(10, 1 << (p.r[9] & 31))
        p.ld(8, struck)
        p.iop(11, 8, "AND", 10)
        p.ifz(11, "NE", stop, lambda: (p.iop(8, 8, "OR", 10), p.st(struck, 8)))
        p.ld(9, t_word)                        # I5 again: the slot's cost word
        p.lsh(9, 9, 2)
        p.iconst(10, cost)
        p.iop(9, 10, "+", 9)
        p.seti(5, 9)
    if rests is None or strikes is None:
        p.iconst(9, 0)
        p.st(GSTRK, 9)                         # (no strikes kept here: always eased, as before)
    p.ldi(9, 0, 5)                             # I5: the slot's cost word, still
    p.st(GFLAGC, 9)                            # RIFT v0.32: its last cost, before the easing (the CPU mark's test)

    def ease():
        p.ldi(9, 0, 5)
        if stamped:                            # RIFT v0.31: the cycles eased, the stamp kept
            p.iconst(11, COST_MASK)
            p.iop(10, 9, "AND", 11)
            p.iop(9, 9, "-", 10)
            p.lsh(11, 10, -2)
            p.iop(10, 10, "-", 11)
            p.iop(9, 9, "OR", 10)
        else:
            p.lsh(10, 9, -2)
            p.e("R9 = R9 - R10;")
        p.sti(0, 5, 9)
        if BUDGET and stamped and EASE_WHOLE:
            # (REVIEW-v0.57 G-B1: under BUDGET a sounding voice is tested on WHOLE, which only a block it runs measures;
            # a voice left out after its cost rose stays out until its next note or until the frame has room for its
            # last WHOLE. Easing WHOLE as the cost word is eased was tried and is OFF: in the runner's f23 (STRATA,
            # entry 150k -> 250k) the eased WHOLE let the heavy voice run and our part ended at 489,469, past
            # P - TAIL (473,334). Out until there is room is the safe side)
            p.ld(9, t_word)
            p.lsh(9, 9, 2)
            p.iconst(10, cost + WHOLE_OFF)
            p.iop(9, 10, "+", 9)
            p.seti(4, 9)
            p.ldi(9, 0, 4)
            p.iconst(11, COST_MASK)
            p.iop(10, 9, "AND", 11)
            p.iop(9, 9, "-", 10)
            p.lsh(11, 10, -2)
            p.iop(10, 10, "-", 11)
            p.iop(9, 9, "OR", 10)
            p.sti(0, 4, 9)
    def one_quarter():                         # AFTER_WAIT: WHOLE too, a quarter of its cycles off, its stamp kept
        p.ld(9, t_word)
        p.lsh(9, 9, 2)
        p.iconst(10, cost + WHOLE_OFF)
        p.iop(9, 10, "+", 9)
        p.seti(4, 9)
        p.ldi(9, 0, 4)
        p.iconst(11, COST_MASK)
        p.iop(10, 9, "AND", 11)
        p.lsh(11, 10, -2)
        p.iop(9, 9, "-", 11)
        p.sti(0, 4, 9)

    def easing():
        ease()
        if AFTER_WAIT and BUDGET and stamped and walk and trig is not None:
            def unrun():                       # R11: its key, the age in the bits over the slot's four
                p.lsh(12, 11, -4)
                p.ld(11, GSTRK)
                p.if_(11, "GE", 12, one_quarter, kind="i")
            new_note(p, t_word, 12, unrun if EASE_UNRUN else one_quarter)
    p.ld(11, GSTRK)                            # RIFT v0.32: eased for the note's first EASE_AT strikes only
    p.iconst(12, EASE_AT)
    p.if_(11, "LE", 12, easing, kind="i")
    p.ld(8, SKIPS)
    p.inc(8)                          # RIFT v0.56: was R9 = 1; R8 += R9
    p.st(SKIPS, 8)
    if FSTRIKE_SAME and FSTRIKE_OWN and FSTRIKE_SKIPCUT and walk:   # (the shared walk's copy only: FASCIA's)
        # v0.61 (perf/driven moved FASCIA's costs; fsingle 'every' at ENTRY 114,000): a FASCIA voice the guard LEAVES
        # OUT is a patch that could not keep its notes as much as one the deadline cuts. v0.60 set CUTFP only on a
        # kill, so a snare that stopped being killed (cheaper) and was left out instead had every repeat admitted at its
        # own record: three blocks, then out (a tick a note). CUTFP[t] = SFP[t] here too
        def skip_cut():
            p.ld(9, t_word)
            p.lsh(9, 9, 2)
            p.iconst(13, SFP)
            p.iop(9, 13, "+", 9)
            p.seti(4, 9)
            p.ldi(10, 0, 4)
            p.sti((CUTFP - SFP) // 4, 4, 10)
        p.ld(10, GSTAMP)
        p.iconst(13, FSTAMP)
        p.if_(10, "EQ", 13, skip_cut, kind="i")
    if JSEED_DOWN and STRIKE_EXPECT and trig is not None and walk:   # (the shared walk's copy only: JUNCTION's)
        # v0.61 (a tester's report 2026-12-16: KICK and SNARE, the snare silent on his unit unless GUARD OFF; the runner's
        # jbusy: at ENTRY 175,000-199,000 the SNARE never once struck, DROPS +1 a note). An unmeasured JUNCTION strike is
        # asked its type's table (SNARE 76,000; it costs about 40,000), and a refused strike is never run, so nothing
        # measured it again: the table was a figure refusal could not lower (DN2 mk2's v1.06 lesson). A refused JUNCTION
        # strike (any block a JUNCTION voice is left out) leaves its slot a record of this TYPE tag at 1 cycle, unless one is there: the next note of the same
        # tag is asked half the table (guard_expect's floor), and the strike it runs is measured and kept as before
        def jseed():
            p.ld(9, t_word)
            p.lsh(9, 9, 2)
            p.iconst(13, STRIKE)
            p.iop(9, 13, "+", 9)
            p.seti(4, 9)
            p.ldi(9, 0, 4)
            p.lsh(9, 9, -STRIKE_SHIFT)
            p.ld(13, JTYPE)

            def seed():
                p.lsh(13, 13, STRIKE_SHIFT)
                p.inc(13)                      # (the low bits are 0: + 1 is OR 1)
                p.sti(0, 4, 13)

            def step():                        # the same tag: a seed (1) one step lower (2); a measure left as it is
                p.ldi(9, 0, 4)
                p.iconst(13, STRIKE_COST)
                p.iop(13, 9, "AND", 13)
                if JFALL:
                    # F86: a measure (cost >= 8) falls by cost >> 3; a seed (1, 2) has cost >> 3 = 0, so its path is
                    # v0.61's (no borrow: cost - cost >> 3 >= 0 stays in the cost bits); the store is unconditional
                    p.lsh(12, 13, -3)
                    p.iop(9, 9, "-", 12)
                    p.iconst(12, 2)
                    p.if_(13, "LT", 12, lambda: p.inc(9), kind="i")
                    p.sti(0, 4, 9)
                else:
                    p.iconst(12, 2)
                    p.if_(13, "LT", 12, lambda: (p.inc(9), p.sti(0, 4, 9)), kind="i")
            p.if_(9, "NE", 13, seed, step, kind="i")
        if not JSEED_STRUCK:                   # (v0.61 as first built: any block it is left out; REVIEW-v0.61 J-B1's control)
            p.ld(10, GSTAMP)
            p.iconst(13, EASE_STAMP)
            p.if_(10, "EQ", 13, jseed, kind="i")
    p.ld(9, t_word)                            # v0.30: and which slot, for the page's CPU flag
    p.iconst(10, 1)
    p.e("R10 = LSHIFT R10 BY R9;")
    if p.run:
        p.setR(10, 1 << (p.r[9] & 31))
    p.comment("v0.52 (N-B1): this slot's note-off, if it came this block, kept for the next (KEPT_OFF)")
    p.ld(11, OFF_WORD)
    p.iop(11, 11, "AND", 10)
    p.ld(12, KEPT_OFF)
    p.iop(12, 12, "OR", 11)
    p.st(KEPT_OFF, 12)
    if trig is not None:
        p.comment("v0.36: struck this block: kept for the next (KEPT); v0.43: kept again up to KEEP_MAX blocks in a row")
        p.ld(8, trig)
        p.lsh(8, 8, -16)
        p.iop(8, 8, "AND", 10)                 # R8: this slot's bit if its note was struck this block (or again)
        if JSEED_DOWN and JSEED_STRUCK and STRIKE_EXPECT and walk:
            # (REVIEW-v0.61 J-B1) the seed only on a block that strikes this slot (R8): JTYPE is written by JUNCTION's
            # expect on its trigger block alone (and by fascia_floor, FTAG, for every FASCIA slot), so on a sounding
            # block it was another slot's tag and the seed replaced this slot's measured record with it. jseed keeps
            # R8 and R10 (keep_struck and the CPU flag below read them)
            def jstamp():
                p.ld(11, GSTAMP)
                p.iconst(12, EASE_STAMP)
                p.if_(11, "EQ", 12, jseed, kind="i")
            p.ifz(8, "NE", jstamp)

        keep_struck(p)
    # RIFT v0.32: only a slot that had sound to make (its last cost AUDIBLE_COST or more; the stamp masked off)
    p.ld(11, GFLAGC)
    p.iconst(12, COST_MASK)
    p.iop(11, 11, "AND", 12)
    p.iconst(12, AUDIBLE_COST)
    if trig is None:
        p.if_(11, "LT", 12, lambda: p.iconst(10, 0), kind="i")
    else:
        # (the release review, B2: or a note struck this block: its last cost is an idle slot's, and a
        # new note left out is lost whole, so it is the drop the player hears most)
        def quiet():
            p.ld(8, trig)
            p.lsh(8, 8, -16)
            p.iop(8, 8, "AND", 10)
            p.ifz(8, "EQ", lambda: p.iconst(10, 0))
        p.if_(11, "LT", 12, quiet, kind="i")
    p.ld(8, SKIPMASK)
    p.iop(8, 8, "OR", 10)
    p.st(SKIPMASK, 8)
    if FAIR_TURNS:
        p.ld(8, LASTSKIP)                      # RIFT v0.34: and for the next block's order
        p.iop(8, 8, "OR", 10)
        p.st(LASTSKIP, 8)
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(10, buffers)
    p.iop(9, 10, "+", 9)
    p.seti(5, 9)
    p.ldi(9, 0, 5)
    # I4, not I5: I5 is the DT2 decimator's, used only pre-modified (its L5 may be a
    # circular length on the unit, which a post-modify would wrap into stock memory)
    p.seti(4, 9, "the slot's buffer")

    def zero():
        p.iconst(8, 0)
        p.loop(COUNT, 16, lambda: [p.stpost(4, 8) for _ in range(2)])   # (RIFT v0.53: two a pass: the DSP image's room)
    if not short:
        zero()
        return

    def ramp():
        fade_lasts(p, t_word)

    if CLICKLESS:                              # RIFT v0.53: every machine's left-out block fades from its last sample
        ramp()
        return
    p.ld(11, GSTAMP)
    p.iconst(10, 0)
    for st_ in SHORT_STAMPS:
        p.iconst(12, st_)
        p.if_(11, "EQ", 12, lambda: p.iconst(10, 1), kind="i")
    p.ifz(10, "NE", ramp, zero)
