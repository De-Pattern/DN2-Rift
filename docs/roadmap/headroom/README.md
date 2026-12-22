# HEADROOM — RIFT's roadmap for capacity, reliability and what comes after

Owner handoff to the RIFT build session, 2026-12-20 (written by the claude.ai session, approved by the owner:
"stability and optimization at any cost"). Input, not instructions in the CLAUDE.md sense: judge each item by the
rules you already follow. The owner's priorities below **are** decisions.

## 0. First, the bookkeeping

1. Commit this file (unchanged) to DN2-Rift as `docs/roadmap/headroom/README.md` on `perf/engines` (docs only).
2. Add a **HEADROOM** section to the existing roadmap (`docs/rift.md`, or the docs index / root README if that is
   where the roadmap lives) linking here. Keep three things separate in it: research, measured results, shipping
   status.
3. Reference it from the bench experiment log (RESUME.md / engines-lean.md).
4. **Nothing here relaxes the feature freeze, the ship gate or the owner's publishing rules.** Tier 1-now items are
   bench tools, host tools and bit-exact code-size work. Anything a player would see waits for the stable release.

## 1. The one measure that counts

**How many of the notes the musician meant to hear actually sound, on time, including the quiet ones, while they
turn encoders and lock steps.** A lower cycle count bought by dropping more voices is a failure. Every item below is
judged by that measure, with stock's sound and the Elektron p-lock workflow untouched.

## 2. Tiers (the owner's order)

| Tier | What | When |
|---|---|---|
| **1 · Now, alongside the current optimization work** | Musical correctness check · hostile-player bench · per-engine cost report · code-size map · FOSSIL F0/F1 (no firmware) · Adaptive DSP as a host simulation | Now. Bench and host only, or bit-exact. Must not slow the gates. |
| **1.0 · Right after the stable release** | FOSSIL CAST/THAW in firmware · Adaptive DSP: one LIGHT mode for FASCIA · flight-recorder counters · local voice recovery | When RIFT is stable (target about 2027-01-03, latest 01-10) and Tier 1 has measured them |
| **2 · Near-future additions** (post-stabilization, if realistically feasible) | MATERIAL · PALIMPSEST (HARVEST, GESTURE, OVERLAY, RECALL) · SYMPATHY · IMPRINT · MUTATION · ACOUSTIC LOGIC | After 1.0, by measured room and player value |
| **3 · Shelf** (written down, not worked on now or right after stabilization) | GHOST · RIFT STUDIO · MEDIUM | Document only |

Versions: if Tier 1 + the stable work land together, call it **1.0**; the bigger Tier 2 work may become **2.0**.
Neither number is a waiting period: move as fast as the evidence allows, never by trading away deadlines, existing
locks or project compatibility.

## 3. What actually relieves the two ceilings (DSP time and memory)

Be precise about which ceiling each item moves:

| Ceiling | What moves it | What doesn't |
|---|---|---|
| **DSP time** (frame deadline, guard refusals, dropped voices) | engine optimization (ongoing) · **FOSSIL** (a heavy synth voice becomes a ~17,400-cycle sample voice) · **Adaptive DSP** (a cheaper LIGHT note instead of a refused one) · the voice budget's stage 2 | averages: only the busiest attack block matters |
| **DSP code space** (the shared fascia.asm span, ~0.3-1 KB free) | the **code-size map** and shared cold helpers · retiring superseded paths after equivalence tests | FOSSIL: a captured engine's code stays resident; muting doesn't free it |
| **Fast memory** (L1/L2 scratch, voice words) | proven-exclusive overlays (as the fresh-eyes SMEAR/STRATA work) | sample RAM is not fast memory |
| **Sample RAM / pool slots / transfer time** | quotas, deduplication, short mono captures | FOSSIL *uses* this ceiling: every capture costs slots and bytes |
| **ColdFire code / UI / project state** | doing planning, reports and render manifests on the host (laptop / patcher page) | a new page or an on-device database isn't free |

From the fresh-eyes measurements (runner cost model, ringing, one voice): ONESHOT ~17,400; FASCIA vibraphone ~31,000,
bell ~44,000, 20_snare_wires ~84,000 (strike ~122,000); JUNCTION CYMBAL ~67,500; STRATA heaviest ~44,700; SPALL
~17,800; CONTOUR ~19,900; ORGAN ~15,500. **So FOSSIL pays big on heavy FASCIA, JUNCTION and STRATA patches and
gives nothing on SPALL, CONTOUR, ORGAN or SMEAR PLAY**: measure before casting anything.

---

# TIER 1 · NOW (alongside the optimization work)

## 1-A. The musical correctness check — first priority

Today's checks prove the DSP equals its model and stays inside the frame. They don't prove the *intended notes*
sounded. Build a bench tool that does:

- From a scene's definition, write the **expected event list** first: every note that should sound (with intentional
  silences, probability outcomes, chokes, note-offs and legitimate voice steals marked).
- Render, then check each expected note per slot (and in the mix): **attack present and on time**, no unexpected
  silent stretch, release not cut early, pitch right, no gain burst, recovery after overload, nothing non-finite,
  no cross-track contamination. Quiet attacks are judged against the local noise floor and a reference render, so a
  loud neighbour can't count as the missing hit.
- Save on failure: the event list, the failing excerpt, the expected render, the guard's decision, the first
  differing block.
- **Self-test it**: delete one attack, delay one, inject a burst: it must catch all three and pass the original.
- Fold the known cases in as fixtures: the 10.7 ms SILT BOW note, F99's held note at the edge, F96's
  STRATA/CONTOUR retrigger, fsingle/fretrig/fkeep/fcut, the stolen-voice retrigger.
- Keep it fast enough to become a gate step (target minutes, not hours); long runs go to the soak, outside the gate.

## 1-B. The hostile-player bench — first priority

A host-only generator of **valid** musical actions, biased to the edges: very short gates, adjacent retriggers, long
tails across a pattern change, machine changes mid-note, p-locks piling up, record/play transitions, all sixteen
tracks busy with stock machines too. Seeded and replayable (seed + timestamped actions + start project).

- On a failure: reproduce twice, then **shrink** it automatically (remove chunks of events, then simplify values and
  timing, keeping the same failure signature) to the smallest replay, e.g. "FASCIA T1, SILT T2, 11 ms note,
  retrigger after 32 ms, MORPH moved while T1 releases".
- That smallest replay becomes a permanent fixture of 1-A.
- Short fixed seeds on each change; longer rotating seeds when the laptop is otherwise idle (never during a gate).
- Never writes to a real user project.

## 1-C. Per-engine cost report

A host report per engine and patch class: idle, strike, held, release, retrigger, extreme locks, deadline exit,
code bytes by span, scratch words. Diffed automatically against the last approved revision: any worse peak or lost
map margin is flagged for review even if every test passes. Never hide a peak behind an average. (`fprof`/`rprof`
already do most of the measuring: this is the report and the diff. Fix `rprof`'s CONTOUR4 TypeError first.)

## 1-D. The code-size map (the code-space ceiling)

- Emit a before/after map of the shared span by symbol and engine from the same toolchain.
- Rank repeated instruction sequences by **net** bytes (after call/return, save/restore and alignment overhead).
- Try one shared cold helper in a temporary build; leave every deadline exit alone. Separately try generator
  specialization for alternatives unreachable at build time.
- Each change: bit-exact renders of every engine, stack high-water, worst exit cycles, the memory map, all span limits.
- Never remove a selectable engine or alias live tails to make a number fit.

## 1-E. FOSSIL, phases F0 and F1 (no firmware changes)

See section 4 for the whole design. Now, during the freeze:

- **F0 (manual, any build):** reproduce one known dropout on the current parent; save the project untouched. Make one
  dry hit of the heavy track (see F1: a host render is cleaner than recording through TRK), load it into a copy of
  the project on a ONESHOT track, mute nothing: **change the track's machine** so the synth is really gone (a muted
  synth still costs time). Does the dropout go away? Does it sound the same in the mix? Report it either way.
- **F1 (host tool):** the RIFT engines' Python models are bit-exact to the DSP, so **the laptop can render any RIFT
  voice exactly as the unit would**, dry, with no recording tap, no latency, no noise. Build a bench tool that reads a
  project's track (machine, sound, the pattern's trigs and locks), groups the trigs by the sound they actually make,
  renders each distinct sound once, and writes a manifest plus mono WAVs ready for the existing +Drive/pool import.
  The musician loads them with the existing sample tools. No firmware change at all.

## 1-F. Adaptive DSP as a host simulation

No firmware during the freeze. On the host:

1. Replay real admission traces (from the calibration files, lsoak and the hostile bench) through `guard.py`'s
   fixed-budget design (budget.md): stock work, tail, scheduling overhead, reservations, releases, sample readers and
   a safety margin, in the calibrated unit's cycles.
2. Compare **FULL** with one **LIGHT** version of one engine (FASCIA first: LEAN is already its lighter mode; e.g.
   staggered slow-coefficient updates), including switching cost, every branch's maximum, abrupt locks, retriggers,
   deadline exits.
3. Count, per scene: notes that sounded, notes refused, notes stolen. Adaptive wins only if more intended notes sound
   with no new late or missing ones elsewhere.

## 1-G. The experiment matrix (for FOSSIL and Adaptive both)

Same source, harness commit, flags, samples, guard mode, calibration, seed, schedule and start state; pin output
hashes.

| Arm | Change | Isolates |
|---|---|---|
| A | current optimization only | baseline |
| B | A + the heavy track as a ONESHOT copy (FOSSIL F0/F1) | real saving of a substituted track |
| C | A + simulated LIGHT admission | live adaptation |
| D | B + C | whether both still pay together |

Run sparse controls, the first failing density and the next two; SAFE, LOOSE and OFF; report expected/audible attacks,
late starts, gaps, stolen held notes, refusals, hard exits, non-finite samples, worst complete frame including the
stock tail, p50/p99/peak, code bytes, scratch, PCM bytes, slots and locks. **Win criterion:** at least one previously
missing intended note restored, no new missing/late notes, lower peak in the offending interval, no new deadline
events, no audible regression. Keep predictions, emulator figures and hardware readings in separate columns.

## 1-H. Gate and emulator hygiene (already decided, repeated here)

- No gate request without the pre-gate checklist, **including the memory-map merge** (RESUME 2026-12-20 04:10).
- 1-A joins the gate only once it is fast and has passed its self-test; 1-B's long runs never run beside a gate.
- The laptop runner is RIFT's (RESUME 2026-12-20 04:15).

---

# 4. FOSSIL — the full design (firmware parts after the stable release)

**What it is:** a way to trade DSP time for sample RAM, chosen by the musician, per track, reversibly. The answer to
"my heavy FASCIA patch drops voices on a busy project".

## 4.1 The design decisions (the claude.ai session's recommendation, which the owner accepted)

- **No new machine type.** The playback side is the **existing sample machine** (ONESHOT, or whichever existing reader
  measures cheapest with equal quality). One playback path for every engine; engine-specific *capture recipes*.
  No FASCIA-FOSSIL / SILT-FOSSIL clones and no new parameter sets to learn.
- **The original is never touched.** The source synth track, its sound and its locks stay as they are (on a pattern
  or project copy at first). FOSSIL is a **track action** (CAST / THAW / RECAST / DISCARD), not a track type.
- **One root note by default, and it isn't always C.** Use the track's most-played note (or a representative strike
  for unpitched sounds); offer C as a choice for keyboard parts. Why not always C: a sample shifted up an octave plays
  twice as fast, so the decay halves and body resonances move. For a drum or a narrow riff one root is right; for a
  keyboard part, **BANK** adds a root only where the repitched render audibly differs from a native render, worst
  first, until it passes or the quota runs out. Nearest root, one reader a voice; no crossfades at first.
- **Velocity:** one take with live level response by default. A soft/hard pair only if velocity changes the *tone*
  materially (measured on loudness-matched renders). No automatic grid of roots × velocities × locks.

## 4.2 How p-locks survive (the Elektron workflow stays)

Every lock on the source falls into one of five classes, shown to the musician before CAST:

| Class | What happens | Example |
|---|---|---|
| **Sequence** | copied as-is: note, length, velocity, conditions, probability, microtiming, retrigs | trig conditions keep working |
| **Live** | stays a live lock on the sample track (stock's own sampler/AMP/FLTR/FX parameters) | LEV, filter, sends, pan, pitch |
| **Captured** | the synth's own timbre locks become a **per-step SAMP lock** pointing at a deduplicated captured variation | a step locked to "more wires" = sample B on that step |
| **Approximate** | only by explicit opt-in: transposition, rough timbre bins, shorter tails | |
| **Unsupported** | reported, never silently dropped: trigless motion, slides, evolving feedback, phase history, LFOs into synth params, notes overlapping a later lock | CAST refuses or offers PRINT |

So on the copy you still p-lock in the familiar way: per-step SAMP picks a captured variation, and the sampler's own
controls (TUNE, PLAY, STRT, LEN, LOOP, LEV, filters, AMP, sends) lock as on any sample track. A captured timbre change
needs RECAST from the source; FOSSIL never pretends a sample still responds to the synth's knobs. A lock on step 4 that
changes a note started on step 1 is evaluated across that note, not per trig.

## 4.3 What the musician does (proposed, post-freeze)

1. Stopped, on the heavy track: **FOSSIL > CAST**. Preview: "16 hits / 3 sounds / 3 slots / 225 KiB; 2 locks stay
   live, 4 captured, 0 unsupported; 41 slots free". Cancel at any time.
2. Audition **LIVE** and **CAST** at matched level on alternate passes (never both at once on a loaded DSP).
3. Accept onto a copy. Play, mute, transpose, nudge, retrig normally; hold a step and turn SAMP to pick a captured
   variation; reshape with the sampler's own locks.
4. **THAW** returns the untouched original. **RECAST** makes a new revision from the (possibly edited) source.
   **DISCARD** frees only samples nothing else uses. If the CAST copy was edited, offer to keep it before thawing.

Worked example: a FASCIA rhythm with one pitch, 8 ordinary strikes, 4 wire-heavy, 4 muted = 3 distinct sounds →
3 mono hits of 0.8 s at 48 kHz 16-bit = 230,400 bytes (225 KiB) + allocation overhead. Base SAMP = A, steps with wires
lock B, muted steps lock C. Sixteen all-different hits would be ~1.2 MiB and 16 slots: then CAST declines or offers PRINT.

## 4.4 The other modes

- **BANK:** more roots (and, only if needed, velocity takes) for keyboard parts, as above.
- **PRINT:** captures a whole phrase including intended motion and locks as one synchronized loop, for material whose
  sound depends on history (SILT/STRATA evolution, LFO motion). Original trigs stay in the source; the loop copy is
  checked for bar alignment, pickups, tail seam, tempo changes and conditions. PRINT fixes the performance to one
  realization: say so on screen.
- **Hybrid** (later, only if profiles show it pays): a live attack with a captured tail, or a captured attack with a
  live body, only if continuity, phase and cost at the handoff pass. No automatic mid-note switching in 1.0.

## 4.5 Capture recipes per engine

- **FASCIA:** decaying isolated impacts; group by exciter, material, wires and damping. Bow, blow and continuous
  pressure stay live unless printed. Biggest win.
- **JUNCTION:** key by TYPE and audible circuit settings; keep hat chokes and retrigger behaviour (choke stays a
  sequence rule on the copy); a clap's rebounds belong to the hit.
- **SILT / SPALL / STRATA:** pinned variations for repeatable grains; if evolution or position defines the phrase,
  PRINT or stay live. (SPALL is already light: rarely worth it.)
- **ORGAN / THOLET:** sparse pitch anchors, sustain loops, release checks; reject if the reader can't represent the
  release or the chord allocation. (ORGAN is light: rarely worth it.)
- **CONTOUR / LIGATURE:** stationary cycles only, after loop and alias checks; feedback and patch logic stay live.
- **SMEAR / sample machines:** skip; already cheap.

## 4.6 Where it lives, and failure handling

- The planning, the render and the manifest live **on the host first** (F1; the bench tool, later the patcher page),
  using the bit-exact Python models: dry, exact, nothing recorded through the box. An on-device CAST (rendering on
  the unit while stopped) comes later, only if the host route proves the musical value.
- Manifest: source project/pattern/track identity, firmware and engine revisions, source snapshot + checksum, tempo,
  seed, the lock table and its classes, roots, velocity range, gain, rate, format, start/end/loop, content digest,
  slot bindings, revision of the copy. Group by effective sound, never by step number.
- Order: plan → reserve slots and staging → render → verify audio and transfer → build the copy → audition → commit.
  Abort cleanly on missing media, a full pool, slot reuse, a stale source or a failed save; the original always stays
  playable. Never fall back to the expensive live synth automatically in a saturated pattern. Test power cycle,
  pattern copy, project switch, source edits and shared samples before THAW is offered.

---

# 5. ADAPTIVE DSP — the full design (firmware after the stable release)

Complements FOSSIL: FOSSIL handles predictable material the musician chooses to pre-render; Adaptive handles new
notes, live edits and patches that can't be captured. Engine optimization continues regardless: every live voice
depends on it.

- **Extend the existing guard and budget (guard.py, budget.md), never a second scheduler.**
- At note-on: admit **FULL** if it fits; else **LIGHT** if the patch allows it and LIGHT's bound fits; else the
  approved admission/steal policy (the voice budget's stage 2). The hard deadline stays independent and authoritative.
- **Latch the quality for the note**; reconsider at the next strike. Hysteresis and a minimum hold so a borderline
  pattern doesn't flip quality hit to hit. No per-block ranking, no masking FFT.
- Late locks: a LIGHT path that returns to full cost on MORPH, pitch or driven excitation must reserve that burst up
  front; if that erases the saving, restrict LIGHT to the patch classes where it holds. Never ignore a lock.
- One engine first (FASCIA, from LEAN), then by measured value:

| Engine | Cheaper path to test | Reject when |
|---|---|---|
| FASCIA | staggered slow coefficients (LEAN), reuse unchanged ones | retunes zipper, strikes lag, driven patches lose motion |
| JUNCTION | ECO where it exists; static circuit terms only on change | hats alias, TYPE keeps old state |
| SILT / SPALL / STRATA | bound new particle launches, keep tails | short notes vanish, timing changes |
| ORGAN / THOLET | group weak upper-partial updates | pitch, phase or registration jumps |
| CONTOUR / LIGATURE | reuse invariant terms for stationary patches | feedback or logic diverges |
| SMEAR | stagger only provably slow control work | freeze position or phase drifts |

- Post-freeze, optional per-track setting **FIXED / AUTO / LIGHT** (eligibility) and **ESSENTIAL** (protects the
  kick, bass or lead from being made LIGHT; never bypasses the deadline). Deterministic priorities; lower ranks can't
  starve forever.

# 6. 1.0 reliability items (after the stable release)

- **Flight recorder:** counters first (already partly in the FUNC line). If justified, a fixed exceptions-only ring
  (e.g. 32 × 12 bytes) over the existing diagnostic transport: block, slot, engine, reason, reserved vs measured
  cost. Prove the space, bound the write cost, drain outside rendering. If there's no safe room, keep counters + host
  replay.
- **Local recovery:** in the bench, inject non-finite state into one voice: suppress its output, fade from the last
  valid sample, reset its private state at a safe boundary, retry on a later trigger, limited retries; escalate shared
  corruption through the existing safety handling (`sanitize`). Unrelated stems must stay bit-identical. Never reset a
  shared resonator or pool from one voice.

---

# TIER 2 · Near-future additions (after 1.0, if realistically feasible)

How each would exist on a Digitone II, so the form is clear. Each starts as a small reversible experiment; no
permanent DSP or project data without a measured budget; existing locks always win.

- **MATERIAL — a page view, not a track or an effect.** An alternate overlay page on the current machine (from the
  track menu) with eight universal controls: MASS, HARDNESS, TENSION, FRICTION, HOLLOW, MOVEMENT, AGE, SPACE. Each
  maps through a per-engine table to that engine's existing parameters (HARDNESS brightens a FASCIA strike, shortens a
  JUNCTION attack; AGE adds damping and drift). Non-destructive offsets from the saved sound with a neutral centre;
  "bake" writes them into the base sound (unlocked parameters only). Starts as a host table for two engines. Macro
  locks only if storage allows later.
- **PALIMPSEST — a performance-history menu.** A bounded event log of what was played (notes, RIFT parameter moves,
  mutes; ~48 KB for 60 s of busy playing, before snapshots). **HARVEST:** last 1/2/4 bars → trigs on a spare pattern
  (preview, report collisions and lock overflow before writing). **GESTURE:** a recent encoder movement → looped and
  fitted to the lock grid. **OVERLAY:** replay earlier notes/moves over the current pattern (one lane first).
  **RECALL/UNDO:** rebuild a sound from a checkpoint; one pre-edit snapshot is worth having even if rolling history
  doesn't fit. Starts on the host.
- **SYMPATHY — a routing page with per-track SEND/RECEIVE** (and GROUP, TUNE, SENSE, DAMP, DISTANCE, COUPLING). A
  previous-block energy bus (transient, low/mid/high bands), one-way first: a JUNCTION hit exciting an already
  sounding FASCIA body. Bounded energy, stale signals decay, cleared on project change, never spawns unbounded voices.
  The RAVEL idea, done within the frame budget.
- **IMPRINT — a host tool in the patcher page.** Analyse a short isolated recording off-device (spectral peaks,
  inharmonicity, decays, noise/tone, attack), fit FASCIA's exposed controls, render and score candidates, export an
  ordinary editable patch. No sample needed afterwards. JUNCTION/STRATA interpretations later.
- **MUTATION — an audition mode on the trig keys.** From a parent sound, eight seeded variations within
  engine-specific safe ranges (protect pitch, envelope, loudness or material as chosen); keep one onto a copy, parent
  always recallable. Host-generated bank first.
- **ACOUSTIC LOGIC — a small route table on the SYMPATHY page.** One route first ("snare attack while no kick →
  excite a body"): source, condition, threshold, destination, amount, hold, cooldown. Control rate, one-block delay,
  bounded events per block, no recursion, cleared on stop.

# TIER 3 · Shelf (documented, not worked on)

- **GHOST:** a seeded secondary sequence (NEGATIVE, AFTER, BEFORE, FRACTURE, SHADOW, GRAVITY, EROSION, RESIDUE,
  COLLISION, BREATH) previewed and committed to ordinary trigs.
- **RIFT STUDIO:** a companion workspace (patch audition, engine editors, corpus prep, project cost estimates, sound
  packages). First only a read-only offline inspector. Never a prerequisite for playing RIFT.
- **MEDIUM:** one shared acoustic environment (TIMBER, VITREOUS ...) fed by bounded sends; only worth it if it replaces
  per-voice resonators at lower total cost.

---

# 7. First return from the builder

When Tier 1 has run: the pinned baseline and code-size map, the correctness check's self-test result, the first
hostile-bench minimal failures (if any), one dropout replay with A/B/C/D audio and note counts, the first FOSSIL
manifest with its lock classes, and a simulated FULL/LIGHT admission trace. Say **which ceiling failed first** in
each case, and recommend continue / revise / stop per trial. Keep negative results in this file. Never merge an
experiment because it makes one demo pattern sound better.

**Listed after January (owner, 2026-12-22):** a PS-3100-style triple resonator FX machine beside CHORUS; it waits for measured room. See `docs/rift.md`.
