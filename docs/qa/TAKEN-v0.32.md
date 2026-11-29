# v0.32: the release review's items, taken, deferred or declined

The review is `docs/qa/REVIEW-v0.32.md` on `qa/v0.32` (`3f5b6cf`, `9bac4bb`, `1b941df`). Every item was judged in the build session. What was taken went into `e57051e` on top of `decd41a`, by hand, not by a merge.

| item | verdict | why / where |
|---|---|---|
| **B1** CONTACT outside the walk's sanitizer | **taken** | `fascia/program.py` sanitize: the range now ends at `max(dsp.FASCIA_TYPES)` (27; CHORUS's 28 in v0.33), so the next machine cannot be missed. It is also in v0.31's file: see the owner's note. |
| B1, second part: two FX tracks sourcing each other (a loop) | **deferred** (v0.34) | The sanitizer now catches a runaway at 64 and resets the voice. Whether an FX source reading another FX track should read × 0 is a design choice for CONTACT phase 1 and CHORUS chaining. |
| B1, found by the gate after the fix: CONTACT's own track read a NaN × 0 | **taken** | `contact/program.py`, `live.py`: at × 0 the source is not read (+0 out); the same in CHORUS (v0.33). |
| **B2** a new note left out: no CPU mark | **taken** | `guard.skipped(trig=)`: the mark is also lit when the slot's trigger bit is set this block. It is passed by FASCIA's walk and by `around()`. |
| B2, the trigger kept for the next block | **deferred** (v0.34) | A note would then start one block late instead of being lost. It changes every machine's note read, so it needs its own runner case. |
| **B3** VOICES 1 left behind after the machine changes | **taken** | `rec.c`: leaving a one-voice machine for another puts a 1 back at DYN (a player's count stays). The sweep no longer resets VOICES between picks; one case sets 3 and checks it is kept. |
| B3, unasked: a FASCIA sound loaded from the browser stays DYN | **declined** | By design (owner: "when picked"). A loaded sound keeps its kit's setting. |
| **B4** the steal counted strikes over the whole note | **taken** | `_around_shared`: a block the voice runs clears its strikes, so 64 means in a row, as the comment says. The clicks of up to 63 left-out blocks are for the owner's ear (noted to him). |
| C1 no case reaches a steal; AUDIBLE_COST and EASE_AT untested; mixcut's control | **deferred** (v0.34) | A 70-block steal case and a SKIPMASK case with its control go with the fair-turns release, which touches the same code. |
| C2 CONTACT eased without end | **deferred** (CONTACT phase 1) | THRU is cheap. It matters once the body costs something. |
| C3 a GUARD set in v0.30 is forgotten once | **taken** (notes) | Said in v0.31's notes and kept in v0.32's. |
| C4 the gate's skipped Monomachine steps leave no trace | **deferred** | One line in the record; next gate-script pass. |
| C5 the " 0.0" leading space | **declined** | Intended: it keeps the sign column aligned. |
| Names in comments (`rec.c`, `guard.py`, `fascia/program.py`) | **deferred** | The next comment pass. Credit to kittito stays: he is credited by his public handle, with his permission. |
| `rc/v0.32` not merged with main's later commits | **noted** | Publishing merges `archive/v35` into `main` (publish32.sh), never overwriting it. |
