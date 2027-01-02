# 0.62-t25: the release review's items (qa/v0.62-t25, b0484283; Part 1, 2027-01-02 03:43 ET), decided by the build session

The items taken before the gate change tests, comments and documents only: the build is byte for byte the one the tests ran on (sha256 090201ef).

| item | decision | why |
|---|---|---|
| B1 TREMO still 15 to 17 dB under BOW on SKIN and FLUID, quiet on SILT | **a known issue in the release notes; not changed** | the owner asked for FIBER's fault to be fixed; the others' levels are a sound choice, kept as today for 1.0 and listed for after it |
| C1 `fascia.asm`: 2,800 bytes left | **decided**: nothing but fixes goes in before 1.0, and the smaller of two fixes is taken. After 1.0 the first step is the unit test of 0x200EA000..0x200FA000 (64 KB kept clear by our own rule, `dsp._check_l2`; the bench's LIGATURE room report). If a fix before 1.0 needs more than is left, ORGAN's tables give way first (15,616 bytes, `PIPES_L2` off: the same sound, dearer) | |
| C2 S2, a SILT voice under a closed AMP envelope | **deferred to after 1.0** | read: stock's level word is understood for even slots only; no note is lost in the three busy patterns (0 of 96, 72, 48), so it isn't worth a risk now |
| C2 ORGAN's cheaper copy | **deferred to after 1.0** | it costs bytes, and only for the copy's 163 ms after power-on |
| C3 AUTO with a USB host asked of a tester | **taken**: test 5 of the announcement | |
| C3 the trig view's line drawn by no scenario | **taken**: `rectext` | |
| C3 no word while it records | declined | the armed and ready screens say it first |
| C3 a MAIN tap before stock's mute | deferred to after 1.0 | a feature |
| C4 a bound for `drips_overlap` | **taken**: 1.7 (1.34 with the fix, 2.09 without) | |
| C4 FLUID MORPH 110 and FLUID TREMO near 10x | noted; testers judge | |
| C5 PARK's sum over every single change: none unseen | noted, with thanks | |
| C6 `LOADED` from `objects()` | **taken**; it adds `idle_load`, which the list had missed | |
| C7 the comments | **taken** | |

## Part 2 (4bef639d): JUNCTION's DSP half, on its model

| item | decision | why |
|---|---|---|
| J1 KICK, TOM and CLAP lose 15 to 30 dB up the keyboard | **deferred to after 1.0**, on the owner's list of sound choices; the cause is still to be read | not new in this release, and a make-up by pitch would change saved sounds. The reviewer's figures; not measured again here |
| J2 the default CYMBAL is shorter than the default HAT | the same list | a sound choice |
| J2 a network hit holds its voice at least 100 ms | deferred to after 1.0 | at most 79 ms of a quiet network a hit |
| F88 HAT and CYMBAL strikes refused on SAFE in a busy frame | stays deferred, as in `TAKEN-stability.md` | |

The auditor's report 101 is decided in `TAKEN-stability.md`.
