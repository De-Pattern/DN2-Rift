# The voice budget's stage 2: the sum at the steal (design, 2026-12-20; not built)

Status (2026-12-26): the auditor's answers are in (last section); the second part is next, for the build after 0.62-t16. Stage 1 and v0.59's count-based
steal are on (`guard.BUDGET`, `STEAL_RELEASED` 2, `STEAL_HELD` + `STEAL_HELD_OTHER`, the owner's D1). What is
deferred to here: F24 (two passes: steal only if it makes the strike fit, and only as many as needed), F97 (a
stolen slot refused every block), F99 (a held note ended although the frame has room 2-4 blocks later), F78, F79,
F89, Q1, trial N.

## The question F99 leaves

Today a voice left out `STEAL_RELEASED` blocks in a row while notes are struck is stolen. That count cannot tell
**a strike's transient** (two or three expensive strike blocks, then the frame has room again: F99's band, ENTRY
6-8k wide) from **a lasting overload** (the frame stays full: stealing is right, the owner's D1). Trials P and Q
(more patience) measured that patience alone only moves the steal later: after two left-out blocks the walk no
longer tests the voice on the clock.

## Proposal: test the steady frame at the moment of the steal

At the block where the count would steal slot v, before stealing:

    steady = ENTRY_now + sum over slots that ran this block of their steady cost + v's own last cost (GFLAGC)
    steal only if steady > HARD - margin

- A slot that **did not strike** this block: its last cost (COST_PERC[t], the walk's record), as today.
- A slot that **struck** this block: not its strike cost but its machine's steady cost, from the per-machine
  table stage 1 began (budget.md, "order of work" 1; the auditor's size table, report 37 section 3): for FASCIA
  the sustained cost after the strike (fascia_floor's steady half), JUNCTION's ring, SILT's body.
- **margin**: the same uncertainty stage 1 uses for a strike (F22: machine worst minus typical), so the test is
  not looser than admission's own.
- If the steady frame fits, v is **not stolen**: it stays left out (its state and note kept, as for a walk voice
  since v0.52) and is tested again on the clock each block (F97's fix rides on this: a waiting slot is expected at
  its steady cost, not its last cost grown a quarter).
- If it does not fit, steal as today (the oldest first, the short fade, `LASTS`), and stop stealing as soon as the
  sum fits (F24's "only as many as needed").

## What it should do in the auditor's scenes

| scene | today | with the sum |
|---|---|---|
| report 45 §2.1, ENTRY 148,000 (hat + kick over a held vibraphone) | stolen at block 12, silent for the rest | left out 2-4 blocks, back whole (a short hole, as before D1, but bounded by the strike transient) |
| a held chord under a drum pattern that keeps the frame full | stolen | stolen (unchanged; D1) |
| guardmark's STEAL scene | as today | as today |

## Cost and room

About 30-50 instructions in the walk's steal path (a loop over the ran-this-block mask, one table read a slot),
on the steal block only. fascia.asm has 936 bytes free (161,624 of 162,560 at 0ede386f); the engine work's next
steps (JUNCTION) free more.

## Questions for the auditor

1. Is "the struck slots at their machine's steady cost" safe at the unit's figures (K 1.28, TAIL 348,000), or can
   the sum say "fits" while the next block runs past P - TAIL? Which machines' steady cost is not bounded by a
   table entry (a moving knob, a p-lock on alternate steps: F89)?
2. Does keeping v left out (instead of stealing) bring back F93's or Q-R-12's case (a voice left out for good)? The
   proposal bounds it: each block the sum is taken again, and a lasting overload steals.
3. Is F99's short hole (2-4 blocks) better than its ending? The owner's D1 asked for a clean steal over a voice
   fading in and out; a hole of 1.3-2.7 ms once per strike burst is neither. Say if a fade-out-and-back (the
   left-out block faded from LASTS, as SHORT_STAMPS do) should go with it.

## Evidence for the second part (2026-12-25, the 8-track pattern on 9caf0f4a, all three effects in use)

- All five lost notes are on beats where all eight tracks strike on one block. Each starts (0 to 2 blocks), is left out, and is stolen as a held voice two
  blocks later (STEAL_RELEASED), then rests until its next note.
- The room was there soon after. Track 6 (STRATA), struck at block 562: stolen at 564, and from 565 on the blocks end near 265,600. Its ringing cost, 9,547
  units (12,220 cycles) to 16,768 (21,460), would end them at 278,000 to 287,000, under HARD (292,710). Track 2 (JUNCTION), struck at 375, is the other kind:
  the blocks after it end at 290,000 to 293,000, so there was no room.
- So a steal decided on the sum of the ringing costs, not on two blocks left out during a chord's own strikes, should save the first kind and not the second.
  Not built; the counts are one run each (0.62-t15 lost 2 of 48 in the same pattern).
- A stolen voice's cost word in the trace is its stored estimate, not time spent: blocks add up (13,000 to 16,000 cycles of fixed work) only without it.

## Trial BM (2026-12-25): more patience, the voice still tested on the clock. Not taken

A held voice left out while notes are struck was stolen after 6 blocks in place of 2, and no rest was armed in those blocks, so the walk went on testing it. The 8-track pattern with
the effects in use: 5 of 48 lost, as before (the same blocks, to the count). With SILT's and JUNCTION's own count (STEAL_SHORT) at 6 too: 5 of 48. No block past the line (292,993). So these
five are not ended by that count; what ends them is to be read from the trace first. The change is kept in the bench, `replay/trial_bm.diff`.

## The auditor's answers (report 74, 75), taken into the second part (2026-12-26; not built)

1. **A struck slot is priced at its dearest block of ages 1 to 3**, not at its ringing cost: JUNCTION 30,600, FASCIA 21,800, SILT 19,100, STRATA 12,500, ORGAN 12,000, CONTOUR 11,200, SPALL 8,600
   (cycles at K 1.28), or its own cost word from before the strike where it was sounding. The sum then never says "fits" when the next block does not.
2. **A slot the sum holds is tested by the walk with the sum's own figure and line**, and a held block does not arm the rest (REST_HOLD), or the walk would refuse for 32 blocks what the sum kept. A held slot
   that goes on "fitting" for about 8 blocks without running ends as a steal.
3. **The new strike waits, up to 4 blocks**, not the held note with a hole in it. NEWEST_KEPT had to be in first (F141): a waiting strike on an unlocked track would else go behind every locked voice.
4. From F141's rows: one HAT ends three ringing vibraphones and one CLAP four, where a vibraphone ends one: a strike's two dear blocks steal for good. With the sum it should be one; those rows are a scene for it.

**What is left to gain (0.62-t16 with STRIKE_TO_HARD, 8 tracks, block 938, ENTRY 185,000):** eight tracks struck at once, three notes lost, FASCIA and two JUNCTION. All three are this first kind: from block 942
the blocks end near 277,600, 15,000 under HARD, and a ringing FASCIA costs 4,900. They were stolen two blocks after the strike, at 940 and 941, on what their strikes cost. (The STRATA notes of the section above were
something else: refused with room, `STRIKE_TO_HARD`, TAKEN-stability report 75.)

## The second part as built (2026-12-26, `guard.AFTER_WAIT` 6, for 0.62-t17)

Not the sum at the steal, but what a trace of 0.62-t16 asked for. In a chord's first blocks a voice left out was stolen after two blocks (SILT and
JUNCTION three), although the frame had room from the fourth on, and patience alone (trial BM) changed nothing: the walk tests a voice on WHOLE, which
only a block it runs measures, so it stayed priced at its strike. Now, for a voice struck within STRIKE_QUIET (8) blocks, by its own age:

- it is stolen after six blocks left out at the soonest, and never sooner than before (a lone held note: not at all);
- its WHOLE is eased with its cost word, a quarter on each of its first two blocks out;
- it starts no rest in those blocks, and asks no RETURN_MARGIN when it comes back.

What is left after it is a true shortage (SCOREBOARD): only cheaper voices make room.
