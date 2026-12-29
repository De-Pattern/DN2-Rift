# Release review, second pass: v0.62-t19 (`rc/v0.62-t19`, `f43bdf54`)

Reviewer's pass of 2026-12-29 (09:25 UTC), before the gate. Advisory: the build session decides every item.

**Why a second pass.** No message from the build session reached this run. Every `rc/*` has a review, but `rc/v0.62-t19`
moved one minute before this task fired (`e427d5a7`, reviewed in `REVIEW-v0.62-t19.md`, to `f43bdf54`, with "TAKEN: the
second pass"). I took that as the request: this report covers `e427d5a7..f43bdf54` only (5 commits, 13 files: `link.c`,
`rec.c`, `smp_page.c`, `fmt.c`, `jump.c`, `ship_gate.py`, `emu_waverider_menu.py`, the manual). If the build session meant
something else, nothing here is lost by it.

**How it was done: by reading. Nothing was run.** This session has no stock firmware, no emulator, no selas, and the bench
repository was not reachable (users' reports: QA's assessment of 2026-12-28 from the project, by id; no newer one exists
yet). No gate step, no scene, no unit test ran. Two numbers were measured (Time and memory); every other statement is
from the source, with its file.

Read whole: the diff of the six code files; `rec.c` `pend_set`, `smp_rec_tell`, `smp_rec_untell`, `fail_close`,
`fail_poll`, `after_pop`'s top, `smp_rec_holds`, `next_empty`, `smp_ui_pop`'s KEYBOARD part, `fsc_write_defaults`,
`plt_set_mask`; `link.c` `smp_save_recording`, `save_poll` states 3 and 4, `save_mine`, `smp_save_drop`,
`smp_save_again`, `smp_discard`, `edits_poll`'s directory part, `lp_poll`'s three starts and its end, all of `rs_poll`;
`fmt.c` `func_kind` and its caller; `lib.c` `w_begin`, `w_end`, the `put_*` four, `smp_lib_host_*`; `jump.c` `jmp_key`;
the `notcopied` and `notsaved` scenes; `recfail` and `tempoyes` in `ship_gate.py`. Not read: `loadrace`'s body, the
manual's generator and pages, `waverider_code.json` (generated).

## Headline

**Nothing found that could harm a unit.** The first pass's A1 is closed as read: one rule for a free slot
(`smp_slot_free`), a save writes its slot's entry when it begins (`link.c:1926`), a take armed or running holds its
slot, and a load looks again at its end.

Five things a player would meet, all by reading:

1. **TAKE NOT SAVED now has two answers, save again or DROP, and DROP empties the slot in the DSP too.** With a +Drive
   that keeps refusing, the only way to close the screen is to lose a take that still plays (B1).
2. **A copy that lands after a later take was named is never "untold":** NOT ON +DRIVE YET can come up for a take that is
   in RECORDED (B2).
3. **The FUNC fix (`1b0af8e3`) closes one writer of a wider fault:** for 100 ms after every FUNC + knob click, any write
   through stock's setter to a RIFT machine's own control, on any track, is held or stepped as if the knob had made it (B3).
4. **Two screens say the wrong thing about where the take is** (B4).
5. **The owner's lost take still has no cause** (B5, with one question nobody has asked him).

## Findings

### B1. TAKE NOT SAVED: no answer keeps the take for the session (read)

`rec.c fail_close`: for whys 4, 6, 9 the answers are YES:SAVE AGAIN and NO:DROP. NO calls `smp_save_drop`, which calls
`smp_discard` (`link.c:2233`): the entry is zeroed and `push_entry` sends the empty slot to the DSP. In `e427d5a7` NO
was CLOSE and the take went on playing from RAM (the first pass's B3: the slot then named frames the +Drive did not have).

- What the player loses: with a +Drive that refuses every write (why 4 again and again), he cannot keep the take to play
  it, resample it or record it out of the outputs. Every other key goes to stock while the screen is up (`after_pop`),
  so he can play under the message, but he cannot see a page until he answers.
- The cure B3 needed is narrower than a drop: the slot must not be **written to the directory** while its frames are not
  on the +Drive. Kept in RAM and left out of `DIR`'s write (or written as empty), the take plays until power-off and
  the screen can say so: `YES:SAVE AGAIN NO:KEEP IN RAM`, with FUNC + NO on TRIM (which exists) as the drop.
- The label is honest, so this is B and not A; it is the one place in this diff where the firmware now discards audio.

### B2. A copy that goes in is only "untold" while its slot is the RECORDER's (read)

`link.c rs_poll`'s end: `if (smp_rs_for == rs_slot) rs_result(rs_slot, 1);` and `smp_rec_untell` is called from inside
`rs_result`. `smp_rs_for` is the last take named (`smp_rec_store_named` sets it). So: take A named, its copy waits 20 s
behind something (12 is told for A); take B is recorded and named (`smp_rs_for` = B); A's copy goes in. Nothing clears
A's 12: it stays in `rec_fail_why` or in the queue and comes up the next time the RECORDER is open, or lies in front of
later messages (C2). The same line is in the "already a library sample's" branch. **Fix: call `smp_rec_untell(k)` on
every success, outside the `smp_rs_for` test.** `notcopied` has no fact for a copy that succeeds after 12 was told.

### B3. FUNC held within 100 ms of a knob's click: every write through the setter is taken for that knob's (read)

`fmt.c func_kind` asks three things: FUNC held, a knob turned, less than `KNOB_FRESH` (100 ms) ago. It does not ask
**which control the knob moved, nor whether this write comes from a knob.** `1b0af8e3` found one victim (our own
defaults after TRK + FUNC + PLAY) and exempted it with `fsc_q_off`, and `fsc_cleared` forgets the last turn. Every
other caller of stock's setter (`hooks.S smp_quant_hook`) is still judged by the same three facts, for the sound it
writes, whatever the track:

- F_NONE: the write is thrown away (the old value returned). F_CHOICE: the control moves one choice the knob's way,
  whatever value was written. F_OCT, F_BIP: the value is bent to the knob's rule.
- A FUNC + turn is not one 100 ms window: every click renews it, so the window is as long as the gesture.
- The hook sits in stock's general parameter setter (`hooks.S:25`: 0x40037b74), not in a knob's path. Who calls that
  setter besides the knobs was **not run here**. Candidates to try in the emulator: a MIDI CC
  arriving for a RIFT control while FUNC + a knob is turned; stock's page reload (FUNC + NO), paste and randomize
  pressed right after a FUNC + turn. The gate's own FUNC-held panel found the first; it will find the others if asked.
- The cure that ends the class: `smp_ui_pop` already keeps which knob (`smp_knob_code`); `func_kind` should return F_OFF
  unless the write is to the control under that knob on the active track. Then `fsc_q_off` is no longer needed there.
- A gate case with its control: FUNC down, one click of knob A, inside 100 ms a write to another RIFT control on another
  track through the setter: the written value must land (today, by reading, it does not).

### B4. Two screens that misplace the take (read)

- **Why 14** (`smp_page.c fail_draw`): TAKE NOT ON +DRIVE / PROJECT CHANGED, no slot line, YES:OK. The take is in the
  project it was recorded in; only its copy into RECORDED was not made. The top line tells the player it is gone. And
  it leaves him nothing to do: I found no way to ask for a slot's copy into RECORDED afterwards (the only caller of
  `smp_rec_store_named` is the naming screen, `rec.c:1827`, `:1849`). Say where it is (IN ITS OWN PROJECT), and either
  queue the copy again when that project is next loaded, or see the proposal in Part 2 (the switch waits).
- **Why 9 after the save was whole** (`save_fail` with `s_reload` set: the save stopped in the reload): the screen says
  TAKE NOT SAVED / THE SAVE STOPPED / YES:SAVE AGAIN NO:DROP. The take is on the +Drive; YES only reloads; NO drops
  nothing (`smp_save_drop` tests `!s_reload`, rightly). It should draw as why 8 does (SAVED, NOT RELOADED).

### B5. The owner's take of 2026-12-28: still unexplained (a recurring complaint with no cause is B by the charter)

`TAKEN` says no sample was loading, so A1 is not its cause. Five more silent ways are closed in `ef7cab70`; none is shown
to be the one. Read again for it in this pass, and ruled out: the entry is written at the save's start; the library's
entry is written last and the project's copy is dropped (NO at ASSIGN, `rl`) only after `smp_lib_put_end` succeeded.
What I could not rule out, and what nobody has asked:

- **Was anything sent from the computer to the +Drive between that take and the look for it?** `lib.c:1121` says a send
  from the computer still formats a library that does not check. The transmit page changed on 2026-12-27. A take whose
  only copy was in RECORDED (NO at ASSIGN, or no track played it: `link.c lp_poll`, "on the +Drive only") is gone if the
  library was written anew afterwards.
- **What did he answer at ASSIGN?** If no track took it, RECORDED held the only copy by design, and the project's slot
  was emptied by us. That is as the DT2 does, but ours has more ways for the library to change under it.
- `rl`'s drop trusts the index in RAM (`smp_lib_used`); nothing reads the new entry back from the +Drive before the
  project's copy goes. One sector read there would make "SAVED" mean "read back".

### C1. A waiting message taken off the screen leaves the RECORDER up (read)

`smp_rec_untell` with 12 on the screen sets `rec_phase = PH_REC` and not `rec_overlay = fail_was`. After the 2-minute
case (`rec_fail_any` 2: raised over any page) the message goes and the RECORDER is left open over the page the player
was on. `fail_close` restores it; `untell` should too.

### C2. The queue of messages: a hidden one can stand in front of a real one (read)

`fail_poll` takes the lowest waiting index; `pend_set` fills the highest free one. A 12 (drawn only with the RECORDER
open, or after 2 minutes) that is taken first sits in `rec_fail_why` undrawn, and a lost save or failed copy behind it
waits until that copy lands, fails, or 2 minutes pass. Take a why other than 12 first. Also: a ninth message is dropped
without a word (`at < 0`), and a second reason for the same slot replaces the first.

### C3. The slot list refused by the +Drive: tried again every 3 s for ever, and never said (read)

`edits_poll`: `dir_no` holds the retry off 3 s; there is no count and no message unless a copy happens to wait behind it
(12). On a +Drive that refuses, the project's slot list is never saved and the player learns it after power-off; the
directory's sectors are asked for 1,200 times an hour meanwhile. Whether a refused write reaches the flash I do not
know. Say it after some tries (its own why), then slow down.

### C4. Small (read)

- `rec.c kh_key`: if KEYBOARD's release never reaches `smp_ui_pop`, the next plain KEYBOARD press is dropped (the test
  is `code == 18 && kh_key`, any direction). Clear `kh_key` when PTN's release is seen as well.
- `link.c rs_qo` keeps 8 bits of `smp_pl_switches`; `s_owner` and `rs_own` keep all of it. One type for the three.
- A dropped copy under way (`rs_drop`) leaves `smp_rs_last` at 0 for that slot: if the RECORDER's line still reads it,
  it says SAVING for a slot that is empty.

### C5. The gate for this change (read)

- `notcopied` makes the project change by writing `smp_pl_switches`, not by a switch, and only before the copy starts.
  **Never run:** a project changed during a copy (`rs_own`); a slot holding another sample by then (the `was` test; the
  scene's comment names it, no fact does); the 2-minute message over a page; `untell` (B2, C1); why 5; YES on why 8
  (the reload asked again); a directory refused more than once; two messages waiting in either order (C2).
- `recfail` now draws 2 and 8 and has its control (12 must not come up over a page). Whys 5, 9 and 14 are new text and
  are drawn in no step. By my count no line is over 22 letters.
- `tempoyes`: "let go: TEMPO not held" now calls stock's routine in the emulator, so it asks stock about stock; it can
  no longer fail for our code. The two facts that carry the fix are "TEMPO + YES: no menu" and "a plain YES opens it
  again", and they are right.
- No unit test came with these five commits; the pass text of `link16` does not name `notcopied`.

### Held as read (no finding)

- **A1's cure**: `smp_slot_free` (empty, no load copying into it, no take armed or running into it); `next_empty` lets a
  new take replace the one armed; `lp_poll`'s end takes the next free slot or says full. `smp_rec_holds` covers 1 s
  after the last command, and the save's entry is written in the same call that begins it.
- `save_poll` state 4: asked twice more, then why 8; `smp_save_again` with `s_reload` only reloads (C1 of the first
  pass); `save_mine` holds the slot, the entry's place and length, and the project.
- `rs_poll`: the user's own drop (`rs_dropped`) says nothing; ERASE MOD DATA with a copy under way ends it and says 13;
  the stalled send's clock is its own now (20 s when a take waits, 2 minutes when none does).
- `jump.c`: only that NO goes to stock's handler. `smp_tempo_held`: stock's held-key routine, the one `jump.c` uses.
- `fmt.c`: `fsc_q_off` is set and cleared around both writers with no way out between.

## After the build session's message (it reached this run after the push)

It names the same rc and commit and the same five commits, and asks for two things first. Both are added here; nothing
above is withdrawn.

### B6. The ColdFire page: 4 bytes free in the committed chunk, and none of this report's fixes fits (measured)

`src/dnfw/mods/waverider_code.json` at `f43bdf54`: `c_chunk/code` is **253,948 bytes**; `pages.C_SPAN` is 0x3E000 =
**253,952**. Four bytes, not about 100 (at `e427d5a7`: 252,012, so 1,940 free; the second pass on lost takes took
1,936). The build refuses a chunk over the span (`coldfire.py:785`), so this cannot reach a unit as an overrun. What it
means:

- **Every fix above costs code, and the page has room for none.** B2 is one call moved; C1 one store; they still need
  bytes given back first. So the order for this release is: free room, then take what fits.
- The span cannot grow as it stands: `C_LOAD + C_SPAN` is exactly `MDUI_LOAD` (0x46AFE000).
- **Where room is, by reading (no compiler here: not one of these is measured):**
  1. `MDUI_LOAD`: the Machinedrum's screen graphics, 6.8 KB by `pages.py`'s own comment in an 8 KB window, still loaded
     by `mods/waverider.py:162`. RIFT's machine list has no Machinedrum. If RIFT never draws them, the window is the
     page's; if it does, the blob moved to the window's top frees about 1.3 KB (8,192 less 6.8 KB, by that comment).
  2. The Monomachine and PERC branches that RIFT's comments call "RIFT: none": `fmt.c func_kind` still reaches
     `mnm_index`, `mnm_slot`, `mnm_labels`, `mnm_choices` outside any `WR_RIFT` test, and `pages.c_header()` still emits
     `perc_short`, `perc_longs`, `perc_long` and `md_c_header()`. Tables kept alive by one unguarded reference cost
     their whole size.
  3. `smp_page.c fail_draw`: eleven strings chosen by a chain of conditions; a table by reason is smaller. And the
     reasons that say the same thing twice (B4).
  4. The two proposals in Part 2 both remove code (`rs_qo`, `rs_qa`, `rs_own`, `s_owner`, why 14; the five status words).
- A page 4 bytes from full is also a gate question: the next release's first fix will not link. Propose that preflight
  prints the page's room beside the DSP image's, and fails under a floor the build session chooses.

### B7. Saves that can still fail without a message (read; the message's first question)

Beyond C3 (the slot list, tried for ever, never said), C2 (a ninth message) and B5:

- **The long names** (`link.c edits_poll`, `meta_due`): `image_write`'s answer is not looked at and `meta_due` is
  cleared. A refused write loses the take's long name at power-off. The same in `lp_poll`'s end for a loaded sample's.
  (The copy into RECORDED carries its own name, `rs_nm`, and is not touched by this.)
- **A slot's slice table** (`edits_poll`, `area_slot_due`): `image_write`'s answer is not looked at, the flag is
  cleared, and the table is then sent to the DSP as if saved. Slices cut on a take are gone after power-off, with no
  word. `header_write` failing there leaves `smp_hi` low and is not tried again.
- **`ef7cab70` made the directory's write try again; these two beside it in the same routine still forget.** One rule
  for the three (keep the flag on a refusal, the same 3 s, the same message after some tries) is less code than three.
- **`smp_rec_store_named` returns without a word for a slot at or past `REC_FIRST`** (`link.c:3333`). `next_empty`
  never gives one today, so it is unreachable as read; it is the one refusal in that function that says nothing.
- **A full pool** (`rec.c next_empty`): with no free slot it returns `from % REC_FIRST`, a slot that holds a sample.
  Whether REC is refused before that (the room check) I did not follow: a question, not a finding.
- After a copy succeeds, the slot's link to its library sample (`LIBID`) reaches the +Drive only through the same
  directory write (C3). If that never lands, the take is in RECORDED and the project's slot does not know it.

## Time and memory

| | `e427d5a7` | `f43bdf54` | |
|---|---|---|---|
| DSP objects (`csrc/waverider/sharc/`) | 205,334 | 205,334 | no file in the diff |
| ColdFire C text (`c_text_end - c_load` in `waverider_code.json`) | 175,900 | 177,672 | +1,772 bytes |

No cycle figure: nothing on the DSP changed. The page's room: B6 (4 bytes).

## What nobody asked: what the player is told when a take is not kept

Taken because it is where the newest trouble is (the owner's take) and because it did not exist at the first pass: ten
reasons, a queue of eight, three clocks. Next in turn, as the first pass said: the link and the loader.

**Does stock have this, and is ours weaker?** The DT2 saves a take in one step with one answer. Ours can now say ten
things. Each is right in itself; together they are a second user interface that only appears on a bad day, and three
of them (5, 9-after-reload, 14) tell the player something he cannot act on or that is not so (B4).

**Is each limit measured or assumed?** Assumed, every one, and none held against a unit: 20 s and 2 minutes without
movement, 3 s between directory tries, three reloads, 1 s of holding a slot after the last recorder command, 100 ms for
"this write is the knob's" (B3: that one is wrong in kind, not in size). The hidden browser tab (the first pass's C3) is
still unmeasured: with a take waiting, a send that pauses 20 s is ended.

**What can never be seen?** The directory that is never written (C3). A ninth message (C2). `smp_rl_kept` and
`smp_ar_lost`, as before. And by design: a take no track plays is taken out of the project once RECORDED has it.

**What was never tested because its author wrote the test?** C5's list. The whole second pass on lost takes rests on
one scene that pokes its conditions.

**Is there a simpler way?** Two, both proposals, not started:

- **A project switch waits for the copies** (a 30 s take is 5.8 MB: seconds; whether a switch can be held I did not check), in place of
  failing them with why 14, `rs_qo`, `rs_own` and `s_owner`. Nothing is then left in another project to explain. An hour
  or two, and it removes code.
- The first pass's one status word a slot (saved, reloaded, copied, moved) stands, and is worth more now: this pass's
  B2, C1 and C2 are all one stage's answer kept in a place another stage owns. Half a day.

**The users' reports, each with a cause:**

| id | what | cause |
|---|---|---|
| the owner's take of 2026-12-28 | named, "saved", nowhere on the +Drive | **unexplained** (B5); two questions for him |
| Q-R-50 | NO WAVEFORM after a take | named and fixed in this release (`e77e8b96`); not confirmed on a unit |
| Q-R-49 | 0.62-t17: one STRATA note ended all sound | named in 0.62-t18; the limit before the outputs is deferred to the next build (`TAKEN`): the one way this firmware can hurt something outside the unit is still open |
| Q-R-20 | four SILT tracks, one silent | the auditor: all four play on this tree |
| F158 (no user report) | a held SILT note heard one block in 48 | named; a known issue in t19 |
| TRK + FUNC + PLAY left stock's defaults (the gate, not a user) | | named (`1b0af8e3`); its class is open (B3) |

## Optimizations

None done, none proposed for DSP time.

## For the build session

0. **Room first (B6): the page has 4 bytes.** Then:
1. `link.c rs_poll`: `smp_rec_untell` on every success (B2). One line, twice.
2. `rec.c smp_rec_untell`: `rec_overlay = fail_was` when it takes a drawn message away (C1).
3. `rec.c fail_poll`: a why other than 12 first (C2).
4. `smp_page.c fail_draw`: why 9 with the save whole drawn as 8; why 14 says where the take is (B4).
5. NO on TAKE NOT SAVED: keep the take in RAM and out of the directory, or a third answer (B1). The owner may want to
   choose the words.
6. `fmt.c func_kind`: only the control under the knob that turned (B3); first the emulator case, to see who else is hit.
7. `edits_poll`: a count and a message for a directory that is never written (C3).
8. `kh_key` cleared on PTN's release too (C4).
9. Ask the owner B5's two questions.
10. `edits_poll`: the long names' and the slice table's writes kept on a refusal, as the directory's now is (B7).

## Not checked

Everything that needs the emulators, the stock file or a unit: no screen seen, no scene run. Which stock writers pass
`smp_quant_hook` (B3). Whether a project switch can be held (the proposal). Whether a refused directory write reaches
the flash (C3). `loadrace`'s body. The manual's new pages. The bench's feedback folder (not reachable here).
