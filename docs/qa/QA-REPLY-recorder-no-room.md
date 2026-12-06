# QA reply: the recorder says NO ROOM / NO FREE SLOT in an empty project (RIFT, 2026-12-06)

To the RIFT build session, on its handoff of the same day. QA proposes, you decide.

**How this was done.** By reading `rc/v0.35` to `rc/v0.50` (3579b93d). Nothing was run: this
session has no ColdFire snapshot, so asks 1 and 2 are answered from the source and the history,
not from the emulator. Every line below that says "is" was read; what I could not settle is
marked.

## Verdict

1. **H1 is right in kind, and there is a sharper form of it: the LEGACY list.** Its extents are
   reserved against every project that has a list of its own, and nothing on the instrument can
   ever release them. A deleted project's list is the same. This is the designed behaviour, not
   a fault in the arithmetic.
2. **No release broke it.** `link.c`, `rectrig.c`, `pools.c` and `rec.c` are byte-identical from
   `rc/v0.47` to `rc/v0.50`, and `rectrig.c` and `pools.c` have not changed since `rc/v0.41`.
   The room logic the owner runs today is the logic of every RIFT build that had lists. What
   changed is the state on his +Drive.
3. **NO FREE SLOT is not explained by H1.** It needs a second fact from the unit (below).
4. **Ship the read-only diagnostic first.** It decides between the readings from one photo.

## H1, as the code has it

`smp_rec_place` (`link.c`) gives the largest stretch of `[REC_OFFSET, REC_OFFSET + REC_BYTES)`
that is clear of three things. `REC_BYTES` is `TABLE_AREA - REC_OFFSET`: 32 MB less the 128 KB
slice area and the 512 KB of tables, so **31.375 MB, 5 min 27 s of takes**, for every project
together.

`res_build` (`pools.c`) reserves every extent named by every valid list except the owner's:

    if (!LINFO[p].valid || p == smp_pl_owner) continue;

Three consequences, all read:

- **The LEGACY list (128) is never the owner**, so it always reserves. Apart from a failed
  read or write of the list itself, `LINFO[PL_LEGACY].valid` is cleared only at `pl_boot`'s
  start (then read again from the +Drive) and by `smp_pl_reset` (a send from the computer). It
  is rewritten only with the same directory (`fill_list`: `same(dir, LDIR(PL_LEGACY))`), or
  from the pool as it stands when it is found invalid at power-on. So **every recording that was in
  the pool on the day lists first ran on this unit is held for good**, against every project
  with its own list. A project that still shares the legacy pool can unload those takes, but
  that writes its own list (`write_owner`, `smp_pl_owner >= 0`), not the legacy one: the
  extents stay reserved.
- **A list whose project was deleted, cleared or pasted over stays valid** until that slot is
  saved again (`docs/project-pools.md`, Known limits). Same effect.
- **An unsaved project (owner -1) excludes nothing**: all 129 lists reserve.

The pool image and the lists came over from the mod with the unit, so the legacy list here is
the mod-era pool: everything recorded before lists existed. That alone can be most of the area.

The history fits a room that shrank and then ran out:

- v0.46: "the owner: takes stopped at 8 or 16 steps whatever R.LEN said, with nothing on
  screen" (`smp_page.c`). A take cut to a second or two is a largest stretch of a few hundred
  KB. The room was already nearly gone.
- v0.47: "owner, 2026-12-04: saved recordings should [not] fill [the recording area] up"
  (`link.c`). v0.47 moves a take out of the area once it is in +DRIVE > RECORDED. It frees new
  takes only. Takes already named by other lists stay where they are.
- Now: under 64 KB, so `send()` returns before anything is recorded.

So the answer to "when did it begin": with the first build that had lists on this unit, by
use. It became visible at v0.46 (takes cut short) and total between v0.47 and v0.49.

## The other candidates

**H2, FLEX next places: real, but not the root, and not new.** `rt_poll` reserves
`min(room, need)` for each buffer a FLEX track names, each call excluding only its own
reservation. `need` is R.LEN x a step, capped at 66 s (6.34 MB).

- A project with no FLEX track reserves nothing: `need[b]` is only raised inside
  `if (!rt_is_bounce(t)) continue;`, and an unused buffer gets `rt_nx_need[b] = 0`.
- Sizes: 16 steps at 120 BPM is 192 KB a buffer; 64 steps is 768 KB; R.LEN 0 (MAX) is the
  pattern's length, so only a long pattern at a slow tempo reaches the 66 s cap. Five buffers
  at the cap would take the whole area, eight at 64 steps and 120 BPM take 6.1 MB.
- What it does do: each buffer takes from the **largest** stretch. When H1 has left only small
  stretches, one FLEX track takes the best one and the recorder gets the next. So FLEX turns
  "nearly full" into NO ROOM sooner.
- The `rt_on` change the handoff dates to v0.49 is the mod's v0.49. It is already in
  `rc/v0.35`'s `rectrig.c`. Nothing in RIFT's v0.49 touched it.

**H3, stale `rt_rbytes` / `rt_rplace`: not found.** A switch clears them (`smp_blank_req` in
`rt_poll`). They are `.data`, so a power-on has them at their initial zero as long as `.data` is
loaded from the image at boot, which the no-BSS rule depends on. A LOAD goes through the same
blank request. I did not find a path that keeps one.

**H4, the label: this is the part H1 does not explain.**

- `rec_combo` (FUNC + the recorder key) always sets `rec_dest = next_empty(0)` and recomputes
  `rec_room`. `send()` does the same on YES. `next_empty` returns a filled slot only when all
  of SAMP 1 to 123 are filled.
- The box prints NO FREE SLOT when `rec_dest` names a filled slot. With three samples in slots
  0 to 2 it should name slot 3 and print NO ROOM.
- So at that moment either the directory in RAM had all 123 slots filled (not what the owner
  sees), or the label was drawn with a `rec_dest` from an earlier state. I could not find the
  second by reading. **Treat the two messages as possibly two causes until the unit says.**
- It does not block `send()` by itself: `send()` picks the slot again and stops on the room.

**H5, one bad entry: possible, and unguarded.** `res_build` takes `lo = addr - SMP_POOL_DDR`
and `n = fr * (fmt ? 2 : 4)` with no bound: nothing checks `lo + n <= POOL_BYTES`, and
`fr * 4` can wrap. A list is trusted on its checksum alone, so an entry with a huge `fr`
written by an older build would reserve from its address to wherever the sum lands, across the
whole area. `res_add` only drops `hi <= lo`. I have no evidence it happened. It should be
closed regardless: skip an entry whose extent leaves `[DATA_OFFSET, POOL_BYTES)` or whose
frames exceed `POOL_BYTES / 2`, and count it.

**One more, H6: this project's own hidden slots.** Slots 123 to 126 are "the DSP's own": the
sample list shows them as `---` while `rt_on`, the recorder never offers them
(`next_empty` stops at `REC_FIRST`), and `smp_rec_place` frees only `dest`'s own extent. A
directory that carries a recording in one of them (from the builds where the recorder or the
REC trigs wrote there) holds that room with no way to unload it. A NEW project's directory is
empty, so this cannot be the NEW-project case, but it can be the first one.

## The diagnostic (read-only, ship it now)

All of it is RAM that is already built. No write, no +Drive read, nothing on the DSP.

On the RECORDER box when `rec_room < 0x10000`, and on the diagnostics page always:

    FREE     n.n S  (LARGEST n.n S)
    LEGACY   n.n S
    OTHER    n.n S  IN n LISTS
    THIS     n.n S  (HIDDEN n.n S)
    FLEX     n.n S
    SLOTS    n/123   DEST n   OWNER n   BAD n

- LEGACY and OTHER: walk `LDIR(p)` for each valid list but the owner's, and sum each entry's
  bytes clipped to the area. Split list 128 from the rest. Count the lists that hold any.
- THIS: the directory's `is_recording` slots; HIDDEN is slots 123 to 126 of those.
- FLEX: `rt_rbytes` of the live halves plus `rt_nx_need`.
- FREE: the area less the merged union; LARGEST is `smp_rec_place`'s own answer.
- SLOTS, DEST, OWNER: the filled slots of 0 to 122, `rec_dest`, `smp_pl_owner`. This is what
  settles NO FREE SLOT.
- BAD: entries H5's check would skip.
- Seconds are bytes / 96,000.

Change the second line too. UNLOAD ONE is the wrong advice when the room is held by other
projects: say HELD BY OTHER PROJECTS when LEGACY + OTHER is the larger part.

Without a flash: if this build has the USB probe, `tools/dn2probe.py peek` on `res_n`, the
`RLO`/`RHI` tables, `LINFO[].valid`, `smp_pl_owner` and `rec_dest` gives the same answer today.
You know the symbols; I did not check that the probe is in the released build.

Gate step for it: three lists built in the emulator's +Drive (legacy with 20 s of takes, one
project with 10 s, the owner's with 5 s) and one FLEX track; the six numbers must equal the
ones computed from the lists by the script.

## The fix, in the order I would take it

1. **The diagnostic and H5's bound.** No behaviour changes except a bad entry no longer
   reserving.
2. **Stop the leak at its two sources.**
   - **Legacy.** Once no project can load the legacy pool any more, its reservation serves
     nobody. That is hard to know (any slot without a list falls back to it), so do not drop
     it silently.
   - **Deleted projects (your option b).** There is no stock event, but there is a state: at
     power-on and after a LOAD, ask stock whether slot p holds a project, for each valid list.
     If stock's project table can be read safely, a list whose slot is empty can be voided
     with no loss, because nothing can load it. I do not know that table's place; if you do,
     this is the one release that needs no confirmation from the user.
3. **A confirmed action for what is left (your option a), scoped and resumable.** FREE OLD
   TAKES on the RECORDER's menu: shows the seconds held by LEGACY and by each other project,
   and frees the area extents of the ones chosen. Data safety:
   - It empties those entries in each list through the existing `list_write` (older copy,
     parts first, header last), one list a pass. A power cut leaves each list either old or
     new, and the action can simply be run again.
   - It never touches the pool image, the library or the general pool: only list entries whose
     frames lie in `[REC_OFFSET, REC_OFFSET + REC_BYTES)`.
   - The screen must say what is lost: those takes play silent in the projects that named
     them, unless they are in +DRIVE > RECORDED. Show the count that are not in RECORDED.
   - Never the owner's own list, and refuse while a take, a save or a switch runs
     (`smp_pl_busy`, `smp_save_mark`).
4. **Then the real cure: move, do not void.** v0.47 already moves a saved take out of the
   area. Extend it to the takes a project brings with it: when a project is loaded, queue each
   of its area takes for RECORDED and the move. Each old project then cleans itself the first
   time it is opened on the new build, with no loss. The legacy list still needs step 3.
5. **FLEX's share (your option d).** Cap the buffers' reservations together so the recorder
   always keeps a floor (I would start at 10 s or a quarter of the free room, whichever is
   less), and say on the FLEX page when a buffer got less than its R.LEN.
6. **Not (c).** Recordings in the general pool put takes where a computer send writes, and
   above `RAM_PROVEN` where the DSP's RAM check may not have passed. The area was kept at
   96 to 128 MB for that reason.

## What to ask the owner now (no risk)

- A photo of the diagnostics line once it exists. Before that: is the unit's legacy pool the
  mod-era one, with recordings in it? Roughly how many minutes did he record before lists?
- In the NO FREE SLOT case: how many slots does the sample list show filled, and was the
  recorder opened before or after the three samples were loaded?
- Loading an old project and unloading its takes frees room **only if that project has its own
  list**. It does nothing for the legacy list. It is safe to try and it is a second test of H1:
  if unloading one long take from an old project makes NO ROOM go away in a new one, H1 is
  confirmed without a build.

The handoff's warning stands: a send from the computer is not a reset to use. It voids every
list.

## Not done

- No emulator run (no snapshot here): the reproduction, H2 and H5 cases in the handoff's ask 1
  are yours to run. The gate step above is the reproduction I would write.
- The NO FREE SLOT message has no cause from reading.
- I did not find stock's project table, so option (b) is a question, not a design.
