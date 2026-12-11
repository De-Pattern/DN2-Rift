# Who uses which DSP memory (stabilization, step 2)

`scripts/sharc_memmap.py` runs the SHARC runner's own scenes with a recorder on every DSP data read and write and
files each access under the code that made it: **stock**, or one of RIFT's DSP objects (`perc`, `smp`, `fascia`,
`smear`, `pvmix`, `mverb`, `route`, ... from `src/dnfw/waverider/sharc_code.json`). Accesses the harness makes
between instructions (its pokes and reads) are left out.

A **clash** is a word that one of our objects writes and another owner touches, outside the shares listed in
`docs/memmap.json` (each with its owners and why it is safe). Our reads of what stock alone writes (the frame,
the parameters) are inputs, not clashes.

    python scripts/sharc_memmap.py --image STOCK --digikit DK --steps STEP,... --out out/mm/X.json
    python scripts/sharc_memmap.py --merge out/mm/A.json out/mm/B.json ... --out out/mm/all.json

**Proven:** on v0.55's tree it reports LONGHAND's glide words (pvmix) on the recorder's stage (smp),
`0x2df804..0x2df814`, unprompted: the buzz the owner heard, fixed in v0.56. On v0.56's tree that overlap is gone.

**New memory.** `docs/memmap-footprint.json` is each object's reviewed footprint (word spans) from the merged traces of
v0.56's tree, all 54 SHARC gate parts (2026-12-10). Reviewed before it was written: every span past the first baseline
(three groups of scenes) lies in a known structure (the frame, the voice states, the track buffers, SMEAR's mailboxes
and cost words, the link's words, SILT's delay lines, the sine table's last words). A later run that finds an object touching a word outside its spans reports it as NEW memory, and the
check fails until the change is reviewed and the baseline rewritten (`--merge ... --write-baseline`) in the same
commit. Checked against v0.55's tree: `NEW memory for pvmix: 0x2df804..0x2df814`, the LONGHAND bug again, from a
different angle (it needs no other owner on those words).

**Limits.**
- A trace sees only what the scenes run. Code the scenes never reach is not in it.
- Two uses by the *same* object (a table and a take in one pool, a scratch word reused within one walk) are one
  owner to this tool. The static half, every named region's span checked against every other (`docs/memmap.json`'s
  regions and the layout constants), is the next step.
- "Shared" entries are reviewed by hand. An entry says why the share is safe. The tool checks only that the owners
  are the ones named.
