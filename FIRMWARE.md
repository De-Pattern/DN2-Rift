# RIFT firmware versions

Every RIFT build, newest first, with what it adds and what to test after flashing it.
Each build **contains everything before it**, so you only ever flash the newest one. All
builds are on stock Digitone II **OS 1.11**.

**Get it:** the **DN2 Mod Patcher**, its RIFT section, https://de-pattern.github.io/dn2mk2/patcher.html#rift (or this repository's own Pages site), builds the file in
your browser from your own Digitone II OS 1.11, Digitakt II OS 1.17 and Machinedrum UW OS 1.63 files (the
sample machines still read tables built from the Machinedrum's), and only lets
you save it when it is byte for byte the cleared file. The cleared files are also on the
**`builds`** branch, one folder per version (`vX.Y-NAME/`), each beside its gate record
(`.gate.json`). They are kept off `main` so the code branch never holds Elektron firmware.

**Only flash a file whose sha256 matches its gate record** (`CLEARED TO FLASH` from
`scripts/ship_gate.py`). The sha256 is listed below and in the `.gate.json` beside it. On
Windows: `certutil -hashfile FILE SHA256`.

Every flash, every version:

1. **Back up the +Drive** with Elektron Transfer.
2. **Low volume.** Flash over USB as usual; keep the proven DIN recovery cable at hand.
3. Run the **regression check** (about 10 minutes, `docs/SAFETY.md`): boots with no
   `EXCEPTION`; one track each of FM Tone, FM Drum, WaveTone, Swarmer and a MIDI track all
   play as before; chorus, delay, reverb, master overdrive and compressor; pattern change,
   song mode, a p-lock, an LFO on a stock machine; SAVE PROJECT, power-cycle, reload.
4. Then the version's own tests, below. If anything is off: recovery to stock 1.11, then
   say what you saw.

| version | date | adds | download | gated |
|---|---|---|---|---|
| v0.62-t24 | 2027-01-02 | LIGHT ORGAN (TEST build): ORGAN at about 40 % less of the DSP's time, the same sound; STRATA's LEV without steps; a take that could not be saved stays off the sample list | `builds/test/v0.62-t24-LIGHTORGAN/` | yes |
| v0.62-t23 | 2027-01-01 | SMOOTH KNOBS (TEST build): CONTOUR without clicks and STRATA and SPALL without steps when their knobs move; a saved FLEX take as loud as the take; two guards | `builds/test/v0.62-t23-SMOOTHKNOBS/` | yes |
| v0.62-t22 | 2027-01-01 | LOUDER TAKES (TEST build): FLEX takes play 12 dB louder at GAIN 0; FUNC + D steps R.LEN by 16; samples sliced on the Digitone at the right length | `builds/test/v0.62-t22-LOUDERTAKES/` | yes |
| v0.62-t21 | 2026-12-31 | STRATA FIELD (TEST build): a second way to play STRATA, on its own row in MACHINE SEL; long samples play on in a nearly full moment | `builds/test/v0.62-t21-STRATAFIELD/` | yes |
| v0.62-t20 | 2026-12-30 | LIGHTER SAMPLES (TEST build): a new filter, FELT; sample tracks take about a third of the time (in the emulator) and sound the same; SPALL's filters are rounder | `builds/test/v0.62-t20-LIGHTERSAMPLES/` | yes |
| v0.62-t19 | 2026-12-29 | LIGHTER SILT (TEST build): SILT takes about a fifth less time and sounds the same; takes show their waveform and keep their level; a take can't be replaced by a loading sample; a save that fails says so | `builds/test/v0.62-t19-LIGHTERSILT/` | yes |
| v0.62-t18 | 2026-12-28 | CLEAN SWITCH (TEST build): stock's own mixing takes less time and sounds the same; no click when a sounding RIFT or sample track changes machine; STRATA's EROD without its clicks; samples load in the order you ask | `builds/test/v0.62-t18-CLEANSWITCH/` | yes |
| v0.62-t17 | 2026-12-27 | ROLL CALL (TEST build): sample tracks play in busy projects; fewer notes lost when many tracks start together; STRATA about 20% lighter; DN2 mk2's sample banks left alone; the sample knob as a Digitakt II's | `builds/test/v0.62-t17-ROLLCALL/` | yes |
| v0.62-t16 | 2026-12-26 | FORTY-TWO (TEST build): USB MULTI/MIDI, every track on its own over USB (experimental); CONTROL ALL as on Elektron's OS; FM TONE's ERR repaired; locked voices kept longest; late moments no longer drop the next notes; FASCIA's new feedback; lighter engines | `builds/test/v0.62-t16-FORTYTWO/` | yes |
| v0.62-t15 | 2026-12-25 | ROOM TO PLAY (TEST build): FASCIA in full again; the stock send effects rest while silent; the metronome stays out of recordings; PARK VOICES; far fewer lost notes; lighter engines | `builds/test/v0.62-t15-ROOMTOPLAY/` | yes |
| v0.62-t13 | 2026-12-23 | NEW ENGINES (TEST build): FASCIA and JUNCTION's CYMBAL rewritten; lighter STRATA, KICK and TOM; fewer lost notes in a full project (12 of 48, 28 of 72 in our two test patterns); slice 64 can be picked; CONTACT removed | `builds/test/v0.62-t13-NEWENGINES/` | yes |
| v0.62-t10 | 2026-12-22 | TRUE TUNE (TEST build): TUNE on FASCIA, CONTOUR, STRATA, SPALL and JUNCTION turns as the stock machines' does, [FUNC] included; the +Drive loader leaves a take alone while it is saved; RIFT SETTINGS shows the version | `builds/test/v0.62-t10-TRUETUNE/` | yes |
| v0.62-t9 | 2026-12-22 | TRUE DASH (TEST build): the DSP identity check (UPDATE NOT FINISHED), LIGATURE removed for now, "--" only where a control does nothing, FASCIA's FORM recovery (F105) | `builds/test/v0.62-t9-TRUEDASH/` | yes |
| v0.62-t6 | 2026-12-20 | LEAN 6 (TEST build): STRATA and CONTOUR retrigger with a fade (no click); JUNCTION's unused controls show "--"; SILT's short notes heard; FASCIA's quick release and busy retrigger fixed; LIGATURE's code smaller (same sound) | `builds/test/v0.62-t6-LEAN6/` | yes |
| v0.62-t4 | 2026-12-20 | LEAN 4 (TEST build): R.STRT PLAY starts at the PLAY press; a held note may be stolen for a new one; a FASCIA strike cut on its first block plays whole a block later; READY cleared before the tables; STRATA/SPALL/CONTOUR lighter; SILT rings on after the note-off, TUNE as an LFO destination, GLISS centred | `builds/test/v0.62-t4-LEAN4/` | yes |
| v0.62-t1 | 2026-12-17 | LEAN (TEST build): FASCIA at about half the DSP cost a voice; a busy frame recovers sooner; a VOICES-1 line no longer goes silent at a retrigger | `builds/test/v0.62-t1-LEAN/` | yes |
| **v0.61** | 2026-12-17 | SEED: a JUNCTION drum the guard never measured starts again; a heavy FASCIA patch struck on every step keeps playing; FASCIA's bowed and blown sounds lighter | `builds/v0.61-SEED/` | yes |
| v0.60-t2 | 2026-12-16 | CAL (TEST build): v0.60 FIRM + the read-only timing link for the calibration page | `builds/test/v0.60-t2-CAL/` | yes |
| v0.60 | 2026-12-15 | FIRM: FASCIA notes after a cut heavy patch start again (a strike judged by its own cost); a patch that can never fit stays quiet instead of ticking | `builds/v0.60-FIRM/` | yes |
| v0.59 | 2026-12-14 | STEAL: +DRIVE sample export; a new note gets its place (released voices stolen); held FASCIA notes come back; hats and cymbals start; 4 KB of DSP room | `builds/v0.59-STEAL/` | yes |
| v0.58 | 2026-12-13 | CLEAR: CONTOUR's feedback fixed; FASCIA's deadline checked at every stretch; FASCIA's repeated and heavy notes kept on SAFE; FUNC line T held/now | `builds/v0.58-CLEAR/` | yes |
| v0.57 | 2026-12-12 | STEADY: a playing voice kept while the frame has room (much less ducking); ringing tails kept a second; the sanitizer on the sample machines and the plate; FUNC lines LO, DROP, WIPE, TAIL | `builds/v0.57-STEADY/` | yes |
| v0.56 | 2026-12-10 | MSTR DRIVE TAPE (airwindows Tape into ClipSoftly) in LONGHAND's place; the drive's glide off the recorder's stage; a rested voice tested against HARD; more DSP room | `builds/v0.56-TAPE/` | yes |
| v0.54 | 2026-12-09 | JUNCTION strikes expected at their own measured cost; MSTR DRIVE per project; start-up settings by bit | `builds/v0.54-STRIKE/` | yes |
| v0.53 | 2026-12-08 | no clicks under load; HAT at half rate, JUNCTION QUAL ECO by default; MSTR DRIVE LONGHAND on the overdrive knob; the pool asks the library; idle tracks lighter | `builds/v0.53-SMOOTH/` | yes |
| v0.52 | 2026-12-08 | MASTER SLICES (a soft clipper on the master); SLICE zoom 16x finer about the point moved last; cheaper repeated JUNCTION hits; late strikes kept, deadline fades resumed | `builds/v0.52-SLICES/` | yes |
| v0.51 | 2026-12-07 | MASTER CLIP (a soft clipper on the master); SLICE zoom 16x finer about the point moved last; cheaper repeated JUNCTION hits; late strikes kept, deadline fades resumed | `builds/v0.51-CLIP/` | yes |
| v0.50 | 2026-12-06 | the recorder area cleared per project (NO ROOM fixed); a hard deadline in JUNCTION, SILT and FASCIA: no CPU burst; JUNCTION retrigger fade | `builds/v0.50-DEADLINE/` | yes |
| v0.49 | 2026-12-06 | JUNCTION about a fifth lighter, bit for bit; the block after a hit no longer over-asked; sample voices lighter | `builds/v0.49-LEAN/` | yes |
| v0.48 | 2026-12-05 | JUNCTION HAT pages 2 and 3 reshape its metal; no more crushed hits under load; CHORUS chains | `builds/v0.48-METAL/` | yes |
| v0.47 | 2026-12-05 | JUNCTION SNARE noise, CLAP hands, CYMBAL plunk; kept takes leave the recording area; CHORUS SRC loop closed (with v0.46 HANDS) | `builds/v0.47-PLUNK/` | yes |
| v0.45 | 2026-12-04 | Five analog-modelled filter types (ANALOG 2's, from w0ts's dn2-wishes) | `builds/v0.45-FILTERS/` | yes |
| v0.44 | 2026-12-03 | Track routing (kittito's ROUTE AUDIO TO) into CONTACT and CHORUS; JUNCTION's HAT gains metal | `builds/v0.44-ROUTING/` | yes |
| v0.43 | 2026-12-03 | JUNCTION in DIGIDRUM's place (six drums from electrical networks); SPALL's resonators less sharp | `builds/v0.43-JUNCTION/` | yes |
| v0.42 | 2026-12-03 | the FUNC timing readout; big chords no longer lose notes; SILT on a shared voice on time; DN2 mk2 v0.79's fixes | `builds/v0.42-READOUT/` | yes |
| v0.41 | 2026-12-02 | STRATA (replaced by VESSEL in v0.42); the track strip on every page; FASCIA's crushed third voice fixed; GUARD OFF safe for new strikes | `builds/v0.41-STRATA/` | yes |
| v0.40 | 2026-12-01 | LIGHT: the speed pass: DIGIDRUM -20 %, FASCIA -13 %, ORGAN -12 % a block, SILT, CONTOUR, SPALL, LIGATURE less; the sound bit for bit | `builds/v0.40-LIGHT/` | yes |
| v0.39 | 2026-12-01 | HOLD: FASCIA's runaway loop held back (no cut-off) and faded at the note-off; refused list writes owed | `builds/v0.39-HOLD/` | yes |
| v0.38 | (not released) | TELL: gated, folded into v0.39 (built on it) | (none) | no |
| v0.35 | 2026-11-30 | KEEP: a sample that reads back wrong is kept (NOT LOADED, read again); the link loads again; the browser names a +Drive it cannot read | `builds/v0.35-KEEP/` | yes |
| v0.34 | 2026-11-30 | STEADY: CONTOUR's FDBK knob (0-6 exact, then a line); SMEAR keeps its notes; ASSIGN asks first; the combo's hold | `builds/v0.34-STEADY/` | yes |
| v0.33 | 2026-11-29 | CHORUS (kittito's Monomachine chorus); CONTOUR's feedback alive above B3; the [+]/[-] combo; a note kept a block; the recorder's scale, short takes and true SAVED | `builds/v0.33-CHORUS/` | yes |
| v0.32 | 2026-11-29 | The guard keeps notes (steals only after ~43 ms left out, not 1.3 ms); the CPU mark only for a sounding voice | `builds/v0.32-HOLD/` | yes |
| v0.30 | 2026-11-28 | RIFT SETTINGS: the GUARD (SAFE/LOOSE/OFF); DIGIDRUM's first notes; SLICE and GRID one voice a track; leaner ISR hooks and UI polls; keys first; FLEX takes on their step; FLEX buffer waveforms; SMEAR SPD even; TEMPO + YES stock | `builds/v0.30-LEAN/` | yes |
| v0.29 | 2026-11-28 | SMEAR plays one voice a track; SMEAR SIZE/STRT 0.00-120.00 (the 121-127 noise); DIGIDRUM dropped far less (the guard expects each type's real cost); the plate's short lines in faster memory | `builds/v0.29-MONO/` | yes |
| v0.28 | 2026-11-26 | Stability: RUBBER pulled; the sample machines and SMEAR hold up under load (SMEAR's 30-50 s cut-outs fixed); CONTOUR with FDBK raised mid-note; the plate a third cheaper, its tail shorter; DIGIDRUM's names by type | `builds/v0.28-STABLE/` | yes |
| v0.27 | 2026-11-26 | The time guard: no false CPU marker, several CONTOUR voices with FDBK; from DN2 mk2: live-record lag, FLEX level, the MIDI arp, arp in scale, in-key transpose | `builds/v0.27-FLOW/` | yes |
| v0.26 | 2026-11-25 | SMEAR's VOC back, on a keyframe time stretch after heavylight's (credited); CONTOUR's FDBK as it first was; RUBBER's silent track fixed | `builds/v0.26-VOC/` | yes |
| v0.25 | 2026-11-25 | SPALL, a new synth machine (tiny events rung through two resonators), its logo; the MIDI machine's DIN logo; Download PDF on the manual and the quick guide | `builds/v0.25-SPALL/` | yes |
| v0.24 | 2026-11-25 | RUBBER (an SH-101-style ladder) in GLASS's place, its curves as FLTR page 2 knobs; SMEAR: pitch and speed apart; clean knob icons | `builds/v0.24-APART/` | yes |
| v0.23 | 2026-11-24 | FASCIA's crackle (the guard's budget for RIFT's synths: x 1.25, the reserve kept); CPU on RIFT's machine pages when the DSP drops a voice; CONTOUR's crosshair logo; the quick guide | `builds/v0.23-STEADY/` | yes |
| v0.22 | 2026-11-24 | GLASS's overload fixed (the same sound at well under two thirds of the DSP time, inside the guard's budget); SMEAR: TUNE moves PLAY, FRZ (Freeze), page 2 redrawn; CONTOUR's own logo; the manual brought up to date | `builds/v0.22-FROST/` | yes |
| v0.21 | 2026-11-23 | The master reverb is a plate (Dattorro's tank in stereo behind the stock REVERB page); the new start-up logo (RIFT in block letters that drip and decompose); PLATEAU withdrawn for rework; FLEX levels from the DN2 mk2 mod's v0.71 | `builds/v0.21-PLATE/` | yes |
| v0.20 | 2026-11-23 | SLEN NXT (a slide lasts until the next trig, from the DN2 mk2 mod); CONTOUR: FDBK rescaled, FDBK and FM in key on high notes | `builds/v0.20-NXT/` | yes |
| v0.19 | 2026-11-22 | CONTOUR, a wave-terrain synth (8 surfaces, 2 pages); RIFT's machine pages at stock's size; SMEAR's page 2 shows the sample, its read point and a grain cloud | `builds/v0.19-CONTOUR/` | yes |
| v0.18 | 2026-11-22 | The silent-unit fix (SMEAR's VOC off, the guard expects a voice's peak, an output guard on every RIFT machine); PLATEAU no longer dropped beside other tracks; GLASS, a VCFQ-style filter on every machine; MACHINE SEL: PLATEAU's own section, SMEAR first of the samples, their logos | `builds/v0.18-GLASS/` | yes |
| v0.17 | 2026-11-21 | PLATEAU, RIFT's first FX machine: a Dattorro plate reverb on a track, fed by a BUS of chosen tracks (FUNC + VOICE picks them); BUS for FLEX (SRC BUS, REC BUS); THOLET removed; DIGIDRUM's new logo | `builds/v0.17-PLATEAU/` | yes |
| v0.16 | 2026-11-21 | SMEAR, a Nebulae-style looper (VOC, PLAY and GRN readers of one loop, BLND between them); LIGATURE's eight new blocks (TICK, ENV, VCA, CDIV, DUST, CHAOS, CRUSH, LISSA); MACHINE SEL logos for RIFT's machines | `builds/v0.16-SMEAR/` | yes |
| v0.15 | 2026-11-21 | THOLET, a piano leaning toward a Rhodes with a grain cloud (Error Kit's concept); KEYBOARD HOLD (PTN + KEYBOARD) from the DN2 mk2 mod | `builds/v0.15-THOLET/` | yes |
| v0.14 | 2026-11-21 | MONTUNE: FLEX takes of MAIN and IN +12 dB on playback, MON on the RECORDER, MICROTUNING (11 factory tunings, USER 1..8, per track, saved with the project) | `builds/v0.14-MONTUNE/` | yes |
| v0.13 | 2026-11-20 | PARITY with the DN2 mk2 mod: EDIT SLICE POINTS (live edits, played slice selected, zoom to 128 frames, zero-crossing snap), FUNC + E in CREATE SLICE GRID, ALLOCATE SLICE NO keeps RANDOM's locks, FLEX takes of a track +24 dB, a FLEX save never normalises | `builds/v0.13-PARITY/` | yes |
| v0.12 | 2026-11-20 | LIGATURE's PATCH screen: the wiring on page 1 as a grid with cables, EDIT on YES (block, type, inputs, amounts, output), the BLOCK view, knobs named by block; 128 wirings kept per project | `builds/v0.12-PATCHING/` | yes |
| v0.11 | 2026-11-19 | Held voices keep the DSP's time: a melody's or a re-struck note's tail is dropped before a held chord | `builds/v0.11-VOICEKEEP/` | yes |
| v0.10 | 2026-11-19 | DIGIDRUM, digital drums after the Syntakt's (BD Modern, SD Basic, SD Vintage, CP Vintage, CY Alloy, PC Carbon), TYPE p-lockable per trig, page 2 OVER / EQ / tremolo / base-width filter / LEV | `builds/v0.10-DIGIDRUM/` | yes |
| v0.9 | 2026-11-19 | LINE, the new screens on every RIFT machine (thin lines, a moving icon per control, values the Syntakt way, p-locks highlighted); LIGATURE in MACHINE SEL; RESONATOR removed; the manual (MANUAL on the patcher) | `builds/v0.9-LINE/` | yes |
| v0.8 | 2026-11-18 | RESONATOR returns (the DN2 mk2 mod's Rings-style modal resonator, as a RIFT machine: TUNE LEV STRC BRIT / DAMP POS EXCT HIT) | `builds/v0.8-RESONATOR/` | yes |
| v0.7 | 2026-11-18 | FLEX buffers B1..B8 in every sample machine's SAMP, MUTE SRC only while the FLEX track plays, the stock NAME screen for file names (from the DN2 mk2 mod's v0.54-v0.57); ORGAN: BLOM is the breath's attack; turned knobs show their value (a lock with its trig held) on RIFT's machines; the campfire start-up animation | `builds/v0.7-FLEXPOOL/` | yes |
| v0.6 | 2026-11-17 | SILT, RIFT's third machine (material synthesis: FIBER, SILT, SKIN, FLUID played by ten gestures, alone or as an ensemble); ORGAN: BLOM a slow swell (breath from EDGE), MTUN replaces PHRM, MCHR replaces VELO | `builds/v0.6-SILT/` | yes |
| v0.5 | 2026-11-17 | ORGAN pages 3 (ATTACK: PERC, PDEC, PHRM, KCLK, VELO, MIXT, ROTR, RSPD) and 4 (BREATH: BRTH, TURB, BREK, BDEP, PRES, BLOM, EDGE, PVEL), all off at 0; v0.4 organ sounds unchanged; CELESTE fades instead of switching | `builds/v0.5-BREATH/` | yes |
| v0.4 | 2026-11-16 | ORGAN, RIFT's second machine (Ravel's pipe organ: five stops, seven drawbar ranks, chiff, wind, tremulant, celeste); FASCIA starts as the demo vibraphone with CHAR 0; TRK + CLEAR keeps a machine's own defaults; FUNC + turn on GEOM and SHIFT snaps to 0 | `builds/v0.4-ORGAN/` | yes |
| v0.3 | 2026-11-14 | FLEX from the DN2 mk2 mod's v0.53 (MUTE SRC: the auto-mute; R.LEN at the pattern's scale; a voice plays its own locked BUF; R.LEN a bar a detent; PLAY two detents; INF trig length on a switch to FLEX); FASCIA starts at DAMP 28 and CHAR 127, and FUNC + turn moves its TUNE by octaves | `builds/v0.3-FLEX/` | yes |
| v0.1 | 2026-11-13 | FASCIA (pass 3: 32 controls on four pages); the Machinedrum and Monomachine engines removed (their tracks open as FM Tone); the sample machines, +Drive library, recorder, Direct Jump and slides kept from the DN2 mk2 mod; stock start-up screen | `builds/v0.1-FASCIA/` | yes |

## v0.62-t24 · LIGHT ORGAN (TEST build)

- **File:** `RIFT_v0.62-t24_LIGHTORGAN_OS1.11.syx` (`builds/test/v0.62-t24-LIGHTORGAN/`)
- **sha256:** `f31458c2f99d85aeb193881e243d30f77a830875ee16bf149d4f033bc735d44c`
- **Gate:** CLEARED TO FLASH, 2027-01-02 02:52 (the owner's laptop, bench run 53218575163)
- **Source:** `aeb0fd64` (wip/v0.62-t24), after 0.62-t23. The last source without ORGAN's change: `archive/before-organ-l2`

What it adds since 0.62-t23:
1. ORGAN reads its pipes' tables from the DSP's own memory once they are copied there, 163 ms after the tables have arrived; until then, and if the copy is not whole, from where it read them before (`organ.machines.PIPES_L2`, scene `orgl2`, `docs/organ-l2.md`). The sound is bit for bit the same. In the emulator, with memory priced from a unit's photos, a voice costs about 40 % less.
2. STRATA's LEV runs in a line over a block in which it moves (`strata.live.LEV_LINE`).
3. A take the +Drive refused stays off the saved sample list, so a power-off no longer brings back silence or an older take in its place (`link.c`, `pools.c`; scenarios `notcopied`, `pools`).

Known issues and tests: as the announcement (releases/v0.62-t24.md).

## v0.62-t23 · SMOOTH KNOBS (TEST build)

- **File:** `RIFT_v0.62-t23_SMOOTHKNOBS_OS1.11.syx` (`builds/test/v0.62-t23-SMOOTHKNOBS/`)
- **sha256:** `4612e6045fce288eb64448165706e489a82459b568d1c937e1ba9108cb762224`
- **Gate:** CLEARED TO FLASH, 2027-01-01 13:29 (the owner's laptop, bench run 53125401145)
- **Source:** `f1f9facd` (wip/v0.62-t23), after 0.62-t22

What it adds since 0.62-t22:
1. CONTOUR: a knob that moves runs in a line over each block instead of jumping at its edge (`contour.live.GLIDE`). With every knob standing it is bit for bit as before.
2. STRATA (STRATA FIELD too) and SPALL: most knobs keep the fraction an LFO or a slide leaves (`strata.live.FINE`, `spall.live.FINE`); whole values are as before.
3. A take saved from FLEX carries its level and plays as loud as the take on the sample machines (`link.c KEEP_LEVEL`, scene `mainmark`), and still goes into +DRIVE > RECORDED (scenario `recstore`).
4. Chorus, delay and reverb: a word that is no number, or far too large, is taken as 0 at their inputs (`fxrest.IN_GUARD`, scene `fxrest`).
5. A slice edit after a refused write of the sample list no longer leaves a header that does not fit the list (scenario `notcopied`).

Known issues and tests: as the announcement (releases/v0.62-t23.md).

## v0.62-t22 · LOUDER TAKES (TEST build)

- **File:** `RIFT_v0.62-t22_LOUDERTAKES_OS1.11.syx` (`builds/test/v0.62-t22-LOUDERTAKES/`)
- **sha256:** `6efefb3772cf39d769a061654d6e26aa7864d1ebbc25469ef8f0fd67b5946198`
- **Gate:** CLEARED TO FLASH, 2027-01-01 00:20 (the owner's laptop, bench run 53037421868)
- **Source:** `889fcde9` (wip/v0.62-t22), after 0.62-t21

What it adds since 0.62-t21:
1. FLEX takes play 12 dB louder at GAIN 0 (`sampler.machines.FLEX_PLAY_DB`), on playback: the take's frames, the meter, CLIP and the RECORDER are as they were; a MAIN or IN take has its
   4 dB on top, as before (gate: scene `mainmark`, a slot as its control).
2. FUNC + D on FLEX's R.LEN: 16, 32, 48 .. 128, MAX, one step a detent count (`flexcore`).
3. A slot sliced on the instrument is no longer read as a take: REPITCH and STRETCH fit it to its real length, and SAMP 44 to 86 lose 4 dB they should not have had.
4. SMEAR: a bad value kept in a voice's state is cleared, and its states are cleared at power-on (`smrnan`).

Known issues and tests: as the announcement (releases/v0.62-t22.md).

## v0.62-t21 · STRATA FIELD (TEST build)

- **File:** `RIFT_v0.62-t21_STRATAFIELD_OS1.11.syx` (`builds/test/v0.62-t21-STRATAFIELD/`)
- **sha256:** `1502bc7ab16abe8a1b7374d75024925b8b5c258a23501764d31db30731f9b651`
- **Gate:** CLEARED TO FLASH, 2026-12-31 12:40 (the owner's laptop, bench run 52949454041)
- **Source:** `02293458` (wip/strata-field), after 0.62-t20

What it adds since 0.62-t20:
1. STRATA FIELD (`dnfw.strata.field`, `docs/strata-field.md`): a row of its own in MACHINE SEL; the track stays type 29 with a mark in a word STRATA does not use, so a sound without
   the mark is STRATA as before, bit for bit, and older RIFT opens a FIELD sound as STRATA. In the emulator a voice with COHE 94 costs 16,200 cycles a block where STRATA's costs 29,100
   (gate: scene `stfield`, `machines`, `logos`).
2. The choice changed under a sounding note: each partial goes at most a quarter of the way to its new level a block.
3. The sample guard: a ringing sample is asked what its next block needs, not a strike's cost, so it plays on in a nearly full frame; GUARD OFF keeps SAFE's margin (`smpfull`).
4. The sample reader takes a negative rate sample by sample.

Known issues and tests: as the announcement (releases/v0.62-t21.md).

## v0.62-t20 · LIGHTER SAMPLES (TEST build)

- **File:** `RIFT_v0.62-t20_LIGHTERSAMPLES_OS1.11.syx` (`builds/test/v0.62-t20-LIGHTERSAMPLES/`)
- **sha256:** `af0d2353b12a13bff4cb039a9ff9287188b1d64ef4e29582b39a3ae8185588fa`
- **Gate:** CLEARED TO FLASH, 2026-12-30 18:04 ET (the owner's laptop, bench run 52768259619)
- **Source:** `07b72be3` (wip/t22), after 0.62-t19

What it adds since 0.62-t19:
1. FELT, a filter type after the stock ones in MACHINE SEL's FLTR column, on Lowpass 4's page (`dnfw.felt`, `docs/felt.md`): about 2,130 instructions a voice a block, within 80 of
   Lowpass 4. A saved sound is Lowpass 4 with a mark in a word it does not use, so stock 1.11, DN2 mk2 and older RIFT load it as Lowpass 4 at the same FREQ and RESO
   (gate: scene `felt`; `engine`, `machines`).
2. The sample reader takes a block at a time (`271faa37` and before): a sample voice about 20K -> 6.5 to 7K cycles in the emulator at the unit's estimated memory prices,
   STRETCH 13.9K -> 3.7K, the same samples out. Reverse play and SMEAR are as before.
3. SPALL: Q up to 90 and rounder; COUP held back where the two filters meet.
4. JUNCTION: INJ on SCATTER with BEHV on COLL, and TOPO on LAM with QUAL on ECO, sound at every setting.
5. The send effects' rest hears a tempo change, with a RIFT machine on track 1 too (`fxrest`).
6. A project change waits up to six seconds for takes still being copied into RECORDED; NO on TAKE NOT SAVED asks twice; FUNC + a knob touches that knob alone; a refused
   slot list no longer holds up the sound processor's copy.
7. A held SILT note comes back from rest only when it fits.

Also known: under a loud, bright note FELT's output stands off zero (the filter's own formula); whether it is heard at a note's start or end is in the test list.
Known issues and tests: as the announcement (releases/v0.62-t20.md).

## v0.62-t19 · LIGHTER SILT (TEST build)

- **File:** `RIFT_v0.62-t19_LIGHTERSILT_OS1.11.syx` (`builds/test/v0.62-t19-LIGHTERSILT/`)
- **sha256:** `7696c60e4dccdedc38cbb830e81a8279849e87f32ea530b12726ce55f4f950f1`
- **Gate:** CLEARED TO FLASH, 2026-12-29 23:32 (the owner's laptop, bench run 52628920784)
- **Source:** `9edcd783` (wip/t21), after 0.62-t18

What it adds since 0.62-t18:
1. SILT's tail runs through the DSP's fast memory (`TAIL_L1`): a held FIBER SOLO voice 23,083 -> 20,045 cycles in the emulator, the same samples.
2. SILT_RESTS: a SILT note left out on three crowded blocks rests 32 blocks and comes back (gate part `guardmark`).
3. FASCIA's lean copy, TREM and DUST; STRATA's EROD held to its slew during the swell too (`ERO_HOLD`); STRATA's DEST names.
4. The reload of a normalised take reaches the DSP again (it was dropped in 0.62-t16 to t18: NO WAVEFORM, the take at its recorded level; `link16`, `norm`).
5. The recorder and LOAD TO PROJECT never take one slot (`loadrace`).
6. A save or a copy into RECORDED that fails, stops or waits says so on the screen, whatever page is up; a refused slot list is written again; a RECORDER closed
   early still copies its take (gate step `recfail`; `link16`, `notsaved` and `notcopied`). A computer's stalled send gives way after 20 seconds.
7. TRK + CLEAR writes a RIFT machine's own defaults though a knob was just turned; PTN + KEYBOARD; YES after TEMPO + YES (`tempoyes`, `kbhold`).
8. The gate: `check_shapes.py` in `hwrules` refuses an instruction form that stock lacks and nobody reviewed (0.62-t17's STRATA stop); the reuse of earlier DSP passes
   counts the runner and the DSP code; the emulated panel holds a key as the unit does.

Lost notes, in the emulator (one run each, same harness for both builds): 8 busy tracks 0 of 48 (0.62-t18: 0), 12 tracks 10 of 72 (12), 8 with two sample tracks 3 of 48
(3). Those runs gave our part less time than a unit does (stock's share was counted twice, found 2026-12-29), so they compare the builds and are not a forecast for a unit;
at the same time SILT was cheaper there than on a unit. A unit has to say.
Also known: a delay that has gone quiet doesn't hear a tempo change; its next echo can slide once (fixed in the next build).
Known issues and tests: as the announcement (releases/v0.62-t19.md).

## v0.62-t18 · CLEAN SWITCH (TEST build)

- **File:** `RIFT_v0.62-t18_CLEANSWITCH_OS1.11.syx` (`builds/test/v0.62-t18-CLEANSWITCH/`)
- **sha256:** `1477e0296723bec357d5e24c42843dc95c1178ca0217f896f72c10ca33cf11b4`
- **Gate:** CLEARED TO FLASH, 2026-12-28 08:32 (the owner's laptop, bench run 52243967850)
- **Source:** `514714049b` (wip/t18), after 0.62-t17

What it adds since 0.62-t17:
1. `chrest.asm`: stock's loops over the tracks' overdrives, sends and one-pole filters redone in L2, bit for bit stock's output (gate part `chrest`); `guard.chain_expect` keeps time for the ones that wake in a frame.
2. A machine change: the old machine's last sample runs to 0 over one block under the new machine (`guard.change_take`, `change_line`; the sample tracks' `sample_keep`, `sample_hand`; gate part `mswitch`).
3. STRATA's EROD: a partial past its attack goes a quarter of the way to its level a block (`ERO_SLEW`).
4. SILT clears its lines faster while a note waits: 16 blocks, not 24 (`CLEAR_WAIT`).
5. The sample pool's loading order follows the kit during the load (`smp_order_live`; gate step `pools`, 7b).
6. A read the +Drive refuses while the pool loads is asked for again, eight times at most (`pools`, 7c); one of DN2 mk2's lists once more (16c). The reset register on RIFT SETTINGS ([FUNC] held).
7. JUNCTION: a held voice costs 1,136 cycles less a block, the same samples (`BACK_LEAN`, `COPY_TWO`).
8. STRATA stopped the DSP on 0.62-t17: a shift to the right beside a memory move was assembled without its count's sign, which the chip refuses. `fix_shift_imm` repairs that form too, the optimizer no longer makes it, and `check_widths.short_count` (gate step `hwrules`) holds every object to stock's encoding.
9. The RECORDER keeps its own SRC, CHAN, R.LEN and GAIN beside FLEX REC's, and its YES never waits for FLEX's Q.REC (gate step `flexcore`).

Lost notes, the emulator's forecast (stock's tail taken as 22,000 cycles less; one run each, before the sample tracks' part of 2, the last change to 3 and 4, and 7): 8 busy tracks 0 of 48 (0.62-t17: 7), 12 tracks 12 of 72 (29; counted again on the final source, 2026-12-28), 8 with two sample tracks 3 of 48 (6). A unit has to confirm it.
Known issues and tests: as the announcement (releases/v0.62-t18.md).

## v0.62-t17 · ROLL CALL (TEST build)

- **File:** `RIFT_v0.62-t17_ROLLCALL_OS1.11.syx` (`builds/test/v0.62-t17-ROLLCALL/`)
- **sha256:** `9a5daaf99c6657ff9dde564cac176d209fc931e88c9894fb6614ae03cb83a018`
- **Gate:** CLEARED TO FLASH, 2026-12-27 11:55 ET (the owner's laptop, bench run 52080457026)
- **Source:** `b25b5fe9` (wip/t17), after 0.62-t16

What it adds since 0.62-t16:
1. Sample voices: a struck sample is asked its own cost, against the voices' deadline, where it was asked for 64,000 free cycles (`SMP_FIT`, `SMP_TWICE`; gate parts `smpfull`, `smpcost`). SMEAR's strike on its own block.
2. `guard.AFTER_WAIT`: a note struck up to 8 blocks ago waits up to 6 blocks before it is given up; a lone held note is not given up for it (the auditor's F145, F146).
3. STRATA about 20% lighter (`INT_PHASE`).
4. DN2 mk2's banks B, C and D are found at power-on and kept from use (`PL_FOREIGN_BANKS`; gate step `pools`, scenarios 16 and 16b).
5. SAMP's knob as the Digitakt II's (`SAMP_KNOB_DT2`; gate steps `sampknob`, `flexpool`).
6. A recorder one-shot taken off in its last tick does not come back on its step.
7. The gate: a store over RIFT's own DSP code fails the memory map (`on_code`); none in this build's parts.

Lost notes (a note heard for fewer than 8 blocks; the counter corrected on 2026-12-26), all three send effects in use, one run of each in the emulator: 8 busy tracks 7 of 48 (0.62-t16: 10), 12 tracks 29 of 72 (31), 8 with two sample tracks 6 of 48 (15).
**Known issue, found 2026-12-27 after the release: STRATA can stop all sound on this build.** A note on a STRATA track can leave silence or a constant tone on every track until the unit is switched off and on. Don't play STRATA on 0.62-t17: use 0.62-t16, or keep STRATA off. The cause found in the code: one instruction in STRATA was assembled in a form the DSP refuses (a shift to the right beside a memory move, its count without its sign), which the emulator does not check. It is in no earlier build, no other machine has it, and it is fixed for 0.62-t18, where the gate checks every shift for it. The fix is not yet confirmed on a unit.

Known issues and tests: as the announcement (releases/v0.62-t17.md).

## v0.62-t16 · FORTY-TWO (TEST build)

- **File:** `RIFT_v0.62-t16_FORTYTWO_OS1.11.syx` (`builds/test/v0.62-t16-FORTYTWO/`)
- **sha256:** `48a5e2f86eb3ca4feca52a4f11cd84242718708d25ad424b74fa46397d89448f`
- **Gate:** CLEARED TO FLASH, 2026-12-26 17:47 (the owner's laptop, bench run 51987390263)
- **Source:** `9501124d` (wip/t16), after 0.62-t15

What it adds since 0.62-t15:
1. USB MULTI/MIDI (`docs/usb-multi.md`): 42 channels class-compliant, off unless chosen; gate: the second boot with it saved, `exsoak`'s run `multi` (USB CONFIG changed while streaming and exporting).
2. CONTROL ALL as stock: each track's own machine's setting under the knob. Gate step `ctrlwide` compares every turn with untouched stock.
3. `heal`: FM TONE's ALGO and RATIO settings outside their lists return to their defaults after a load (gate step `heal`); nothing else in the project is written. The playing kit's also in stock's running copy, and again when a kit is reloaded.
4. The voice budget's stage 2, first part: `guard.LOCK_ORDER`, who gives way (gate part `flock`).
4b. `guard.TICK_LEFT` (the auditor's F138): the frame's length is the time left to the next tick, for a block up to half a frame late (F139, F140; gate parts `latevoice`, `lateguard`, `lights`).
5. FASCIA's feedback: a tube tone after the body, three pickups. SMEAR has its deadline check. CHORUS clears its line once on the first note.
5b. FASCIA's MORPH follows its knob and its modulation during a note (Q-R-43); bit for bit with the model.
5c. `guard.STRIKE_TO_HARD`, `STRIKE_ROOM_OWN`: a new note is asked its own cost against the deadline. `guard.NEWEST_KEPT` (the auditor's F141): a note just struck and still held is never the one that gives way.
6. The DSP code's optimizer: about 9% fewer instructions, bit-exact. The DSP image is packed, leaving room for January's machines.
7. Naming in a box for folders and samples; a take recorded while an old sample loads is kept.

**Correction, 2026-12-26: the lost-note figures in the next paragraph are too low (our counter took a stopped note as still playing). Counted again: with all three send effects in use 10 of 48 and 31 of 72 (0.62-t15: 14 and 40); with the effects at rest 0 of 48 and 10 of 72 (0.62-t15: 0 and 17).**

Lost notes (`docs/stability/SCOREBOARD.md`) with all three send effects in use: 8 RIFT tracks 3 of 48 (0.62-t15: 2), 12 tracks 13 of 72 (0.62-t15: 15, 5 of them silent; none silent here). With the effects at rest: 0 of 48 (0) and 3 of 72 (8). One run of each.
Known issues and tests: as the announcement (releases/v0.62-t16.md).

## v0.62-t15 · ROOM TO PLAY (TEST build)

- **File:** `RIFT_v0.62-t15_ROOMTOPLAY_OS1.11.syx` (`builds/test/v0.62-t15-ROOMTOPLAY/`)
- **sha256:** `25a41da7b45dd7e4ea4747dfcf6da33c4282aa307b314cbba2cf623626b77fd0`
- **Gate:** CLEARED TO FLASH, 2026-12-25 17:14 ET (the owner's laptop, bench run 51844385696)
- **Source:** `1f3bfcb4` (wip/t15), after 0.62-t13. 0.62-t14 did not pass its gate and never came out; its work is in here.

What it adds since 0.62-t13:
1. FASCIA 2 plays in full when there is room: on 0.62-t13 every note was LIGHT (the voices' end was marked twice). `guard.if_crowded` decides per note, counting the frame's own notes; gate part `lights`.
2. The stock chorus, delay and reverb rest once silent for longer than their longest line, and wake in the same block (`waverider.fxrest`, gate part `fxrest`).
3. The metronome leaves the main mix at stock's player and returns after the MAIN tap: in no take, no THRES start, no meter movement (gate part `metro`). It no longer passes the master overdrive.
4. The guard's reserve P/32 (P/16 before), with a deadline check in every sounding engine (`dlall`, `gcut`); a cut block is a line to 0, no click, also where a note is struck over a ringing one.
5. PARK VOICES: an idle stock FM TONE voice rests until its next trigger or until one of its settings moves (`park`). Every other stock machine is never parked.
6. Lighter JUNCTION, SILT, STRATA, CONTOUR and SPALL; the guard's table for CLAP and SNARE brought down to what they cost (`jstrike`).
7. CONTROL ALL from a RIFT page reaches only tracks with the same machine (`ctrlall`); stock moves the same knob on every track, which the next build does too.
8. JUNCTION KICK and TOM on PICK BUS; FASCIA's WATR; the settings page's row counter.
9. The sample link answers in its own task with a bounded send; RENAME (41, 42), PROTO 14.

**Correction, 2026-12-26: the figures in the next paragraph are too low. Counted again: effects at rest 0 of 48 and 17 of 72; all three in use 14 of 48 and 40 of 72.**

Lost notes (`docs/stability/SCOREBOARD.md`), send effects at rest: 8 RIFT tracks 0 of 48, 12 tracks 8 of 72 (cut short, none silent; the corrected harness of 2026-12-25, so not to be set beside 0.62-t13's 12 and 28); with all three in use: 2 of 48, 15 of 72 (5 of them silent).
Known issues and tests: as the announcement (releases/v0.62-t15.md).

## v0.62-t13 · NEW ENGINES (TEST build)

- **File:** `RIFT_v0.62-t13_NEWENGINES_OS1.11.syx` (`builds/test/v0.62-t13-NEWENGINES/`)
- **sha256:** `5da04fc700ade1f0d911fb74520fe5251b44dc9a86fb4e0e4773b7ea0294e96b`
- **Gate:** CLEARED TO FLASH, 2026-12-23 14:40 ET (the owner's laptop, bench run 51352360436)
- **Source:** `52fb739b` (wip/t13 -> perf/engines), after 0.62-t10. 0.62-t11 and 0.62-t12 were never gated; their contents are here.

What it adds since 0.62-t10:
1. FASCIA 2 in FASCIA's place (`fascia.machines.FASCIA_V1` False; True: the old engine).
2. JUNCTION's CYMBAL 2 (`CYMBAL_V1` False), KICK and TOM at half rate where no partial passes 1,000 Hz (`junction.live.HALF_LOW`; False: as before), its wrapper in registers (`program.WRAP_FAST`).
3. STRATA slim, bit for bit the same sound (`strata.program.BY_PARTIAL`), and its own deadline on the COHE, RING, BED path (`DEADLINE`): the gate's f23 found a block 8,325 cycles past the frame's line without it.
4. CONTACT out of the build (`contact.machines.ON_DSP` False). SILT stays SILT 1 (`silt.machines.SILT_V1` True): with SILT 2 the busy patterns lost more notes.
5. SLCE reaches slice 64.

**Correction, 2026-12-26: the figures in the next paragraph are too low, by how much is not known (the runs were not kept).**

Lost notes (`docs/stability/SCOREBOARD.md`), in the runner at the unit's clock: 8 RIFT tracks 12 of 48 (0.62-t9's engines 29), 12 tracks 28 of 72 (46). On 12 tracks one block of 1,000 ends past the line (the first).

Known issues: kicks and other JUNCTION drums can still drop in a very full project; KICK and TOM are silent with INJ OPPOS or SCATTER and PICK BUS (every build so far); the metronome's click is recorded into takes and can start a THRES recording; FM Tone's RATIO B can read ERR on untouched tracks (choose FM Tone again); SILT 1's clicks on FLUID and MORPH, its quiet TREMO on FIBER and a first note about 15 ms late; after flashing, power off and on once; a restart while saving a long take loses the take.
Tests: as the announcement (releases/v0.62-t13.md).

## v0.62-t10 · TRUE TUNE (TEST build)

- **File:** `RIFT_v0.62-t10_TRUETUNE_OS1.11.syx` (`builds/test/v0.62-t10-TRUETUNE/`)
- **sha256:** `1cb71f2c9b98433b8bc86527ec79e7108fee8e2a4ad30f882a209dedda4cdd2c` (check against the gate record)
- **Gate:** CLEARED TO FLASH, 2026-12-22 22:18 (the owner's laptop, bench run 51126267215)
- **Source:** `1f4c0063` (wip/t10 -> perf/engines), after 0.62-t9.

What it adds since 0.62-t9:
1. TUNE on stock's TUNE record (238, frame slot 25: -60..+60 semitones, 1/256 fine) on FASCIA, CONTOUR, STRATA, SPALL and JUNCTION (`*.machines.STOCK_TUNE`; False: as before). The DSP reads the whole word (clamped, less 0x4000, x 1/256); the ColdFire leaves the record's value type, formatter and FUNC jump stock's (fmt.c). `test_stock_tune` (every semitone exact, every 1/256 step); gate step `tuneknob`: each machine's TUNE turned plain, fast, down, pushed and with [FUNC] against a stock WaveTone track's (every knob step whose inputs a stock step had makes the same change). A project saved before plays TUNE at 0.
2. The +Drive loader skips the slot whose take is being saved (link.c LINK_SAVE_SKIP); link16 scenes `savemax` (a 64 Ki-frame take at the end of the area; the full 66 s take passed by hand) and `saverace` (a save during the boot's loading).
3. RIFT SETTINGS' label carries the version.

Known issues: the metronome's click is recorded into takes and can start a THRES recording (switch it off before recording); a project saved before plays TUNE at 0 on these five machines; after flashing, power off and on once; a restart while saving a long take loses the take (cause not found); a very heavy FASCIA sound can go silent while edited; JUNCTION drums held back on SAFE under twelve or more busy stock tracks.
Tests: as the announcement (releases/v0.62-t10.md).

## v0.62-t9 · TRUE DASH (TEST build)

- **File:** `RIFT_v0.62-t9_TRUEDASH_OS1.11.syx` (`builds/test/v0.62-t9-TRUEDASH/`)
- **sha256:** `2ff3e2cbd38057e408be62bbb71a826fc4ee8f8a14c04ecf67235de6a304c020` (check against the gate record)
- **Gate:** CLEARED TO FLASH, 2026-12-22 12:39 ET (the owner's laptop, bench run 51041721049)
- **Source:** `96f2eaf7` (wip/t9 -> perf/engines), after 0.62-t6. 0.62-t7 and 0.62-t8 were gated but never published (their gates stopped in the R.STRT PLAY and RIFT SETTINGS scenes, harness faults); their contents are here.

What it adds since 0.62-t6:
- LIGATURE out of the build (`ligature.machines.ON_DSP = False`; `archive/ligature-2026-12-20` has it in): the DSP image 1,046,536 -> 1,021,162 of 1,048,575 bytes. A saved LIGATURE track loads and is silent; a stored LIGATURE sound loads as FM Tone.
- The DSP's build identity (`dsp.DSP_ID`): UPDATE NOT FINISHED / POWER OFF AND ON when the DSP still runs the firmware from before the update; DSP ID on RIFT SETTINGS' FUNC lines.
- SILT's QUAL reads "--" on MAT SILT in MODE SOLO (`silt.machines.INERT`, `test_silt_inert`).
- FASCIA: a strike refused while FORM was high is admitted again once FORM comes back (F105, `fascia.program.FP_FORM`).
- In 0.62-t6 already, not announced then: the recorder's default name counts up, the sample pool shows more of a name.

And:
1. SILT: POS on FLUID BOW unmarked (the Stability Auditor's F107, report 53). `test_silt_inert` draws knobs from (0, top, anywhere) and names the DENS/ROUGH 127 panel; `test_fluid_bow_pos_is_live`.
2. JUNCTION: "--" only on CYMBAL's POL (F108, widened: `test_junction_inert` found BEHV live with PROBE 127). Q-R-34's marks kept as `junction.machines.INERT_Q34`. `test_junction_inert` in the gate's unit list; the JUNCTION ColdFire step checks every HAT and CYMBAL page with SYN held: "--" exactly on the marks.
3. RIFT SETTINGS' gate scene sets the DSP identity to this build's (2), as a unit's link leaves it, and checks 3 draws DSP ID in the D/W/T line's place (0.62-t8's gate stopped there).

Known issues: after flashing, power off and on once (FASCIA can be silent until then); a very heavy FASCIA sound can go silent while edited (its first block no longer fits); POS on a held FASCIA note takes effect on the next note; JUNCTION drums held back on SAFE under twelve or more busy stock tracks.

Tests: as the announcement (releases/v0.62-t9.md).

## v0.62-t6 · LEAN 6 (TEST build)

- **File:** `RIFT_v0.62-t6_LEAN6_OS1.11.syx` (`builds/test/v0.62-t6-LEAN6/`)
- **sha256:** `71760f287f9703a37a55adbc53d668f060cac81002c300dc6485fd83cf9b0bf9` (check against the gate record)
- **Gate:** CLEARED TO FLASH, 2026-12-20 21:48 ET (the owner's laptop, bench run 50659223143)
- **Source:** `946dac1e` (wip/hostile -> perf/engines), after 0.62-t4 (`52d57336`); holds 0.62-t5 (never gated). Back to v0.61 SEED if anything is off.

What it adds since 0.62-t4 (`docs/qa/TAKEN-stability.md`, bench `feedback/TAKEN-2026-12-20.md`):
1. The auditor's F98 (trial M): `silt.live.SEED_LVL`; runner `silt` scene "a 10.7 ms note on SILT, BOW".
2. The auditor's F94 and F95 (trial L): `fascia.live.OFF_AT_NOTE_ON`, `fascia.program.ZL_AT_STRIKE`.
3. F96 (the owner's "Do the fade"): `strata.live.RETRIG_FADE`, `contour.live.RETRIG_FADE`; runner `strata`, `contour` controls.
4. Q-R-34 (the owner's "mark them unused"): `junction.machines.SHOW_INERT`; gate step `junction`'s three new facts.
5. HEADROOM 1-D: `ligature.program.SAMPLES_LEAF` (774 bytes, bit-exact); 1-B's replay hooks in lsoak (inactive in the gate).
6. `ship_gate.py --sharc-jobs` (the SHARC parts in parallel).

Known issues: After flashing, power the Digitone off and on once before playing: FASCIA can be silent until then (the update's restart seems to leave the DSP running the firmware before, reproduced on a unit 2026-12-20; 0.62-t7 checks for it). A very heavy FASCIA sound (two bodies, many effects) can go silent while being edited when its first block no longer fits the DSP's time: re-select its machine (MACHINE SEL) or lighten it (being measured, a unit report on 0.62-t4).

Tests: as the announcement (releases/v0.62-t6.md). Known issues: as there.

## v0.62-t4 · LEAN 4 (TEST build)

- **File:** `RIFT_v0.62-t4_LEAN4_OS1.11.syx` (`builds/test/v0.62-t4-LEAN4/`)
- **sha256:** `428dd294986b0de796f022e014cf2476854458062332706beacb0b1e5cf34d48` (check against the gate record)
- **Gate:** CLEARED TO FLASH, 2026-12-20 12:01 (the owner's laptop, bench run 50605845325)
- **Source:** `52d57336` (perf/engines = wip/f3), after 0.62-t1; it holds 0.62-t3 (`731a9dd5`, never published: its gate run hit GitHub's time limit with nothing failed). Back to v0.61 SEED if anything is off.

What it adds since 0.62-t3 (`docs/qa/TAKEN-stability.md`, the bench's `feedback/TAKEN-2026-12-19.md`):
1. Q-R-29 (the owner, 2026-12-19): `rec.c` `REC_PLAY_PRESS` sends `CMD_GO` on PLAY's press while a take is armed on R.STRT PLAY; `sampler.program.PLAY_GO` starts it. Gate step `rstrtplay` (coupled).
2. D1 (the owner, 2026-12-19, yes): `guard.STEAL_HELD` on, narrowed by `STEAL_HELD_OTHER` (only for another slot's strike; `LASTBITS`).
3. The Stability Auditor's F93 (`fascia.program.STRIKE_AGAIN`, `STRIKE_LATE`, `guard.CUT_STRIKE_NEAR`; runner `fcut`), F91 (`link.c` `LINK_UNREADY`, `fascia.program.READY_CLEARS`; runner `l2unready`), F92 (`L2_KW_CLAMP`, inactive with L2_TABLES off).
4. The fresh-eyes session's engine items, bit-exact: `strata.program.TICK_L1`, `STRATA_FLOOR_L1` (61,000), `SKIP_SILENT`; `VMIRROR` (SPALL, CONTOUR), `OSC_REG` (SPALL). FASCIA's own new switches stay off. fascia.asm 161,460 of 162,560.
5. SILT (the owner, 2026-12-19: core, not features; handoff HANDOFF-owner-to-rift-silt-decay-and-tune): `silt.live.LONG_TAIL` (the fixed 52 ms release gone: the body rings under a 1.5 s fade, the voice rests on its own output under -80 dBFS), `TUNE_MOD` + `silt.machines.TUNE_DEST` (WaveTone's TUNE, record 238 / frame slot 25, named TUNE in SILT's LFO list), `GLISS_CENTRE`. Runner: `silt` gains TUNE moving every block (bit-exact, both clamp ends, a negative control); `koff`'s control looks at 170..200. docs/silt-dsp.md.
6. Test tools: `lsoak` excuses only counted by-construction blocks; `guardmark` GM_PROBE; `fsingle` FS_MACH=STRATA.

Tests: as in releases/v0.62-t4.md (1 boot screen; 2 R.STRT PLAY; 3 held chord vs drums; 4 vibraphone + snare; 5 STRATA/SPALL/CONTOUR; 6 FASCIA after flashing and a power cycle; 7 SILT's ring; 8 SILT's TUNE LFO, GLISS).

Known issues:
- **After flashing, power the Digitone off and on once before playing.** FASCIA can be silent until then: the update's own restart seems to leave the DSP running the firmware before (reproduced on a unit, 2026-12-20; 0.62-t7 checks for it).
- SILT: a very short note on the SILT material (under about a tenth of a second) can be silent with the new long ring (the auditor's F98; fixed in the next test build).
- POS on a held FASCIA note acts from the next note.
- On SAFE with about twelve or more busy stock tracks, JUNCTION drums can still be held back where OFF plays them (the auditor's F88, deferred).

## v0.62-t1 · LEAN (TEST build)

- **File:** `RIFT_v0.62-t1_LEAN_OS1.11.syx` (`builds/test/v0.62-t1-LEAN/`)
- **sha256:** `26de1ede14287971ee4b6a01a7315d51767dc822ed7c95cfb2a4a7bc43d706f1`
- **Gate:** CLEARED TO FLASH, 2026-12-17 22:19 (the owner's laptop)
- **Source:** `1745031c0` (perf/fascia-lean-f79), built on v0.61 SEED. Back to v0.61 SEED if anything is off.

What it adds (notes of every step in `docs/stability/fascia-lean.md`):
1. FASCIA lean (`live.LEAN`, `program.LEAN`): each mode's frequency every block; drift and decay a quarter of the modes a block; full blocks on a strike, a retune, MORPH, a driven exciter. Vibraphone ring about 40,000 -> 25,300 cycles, strike 72,100 -> 55,200. Likeness to v0.61: 0.8-1.6 dB log-spectral, under two seeds of v0.61 (3.7-7.9 dB).
2. Bit-exact speed-ups: QUIET_STRIKE, FAST_GLUE, L2_TABLES (FASCIA's tables and the walk's sine copied to L2), FAST_STRIKE, INC_ONE.
3. The deadline's tail: DEAD_SKIP, LATE_FAST, FSC_FIRST (fstress at K 3 0.845 -> 0.795).
4. The Stability Auditor's F79 and F83: a FASCIA strike recorded on the block it struck and asked against HARD; no floor raise for FASCIA except on OFF.
5. Runner: fretrig (new, in the gate), fsingle's pair allows a pause per strike, gchord's control, fkeep's K steps; the memmap footprint for the lean tree.

Tests:
1. The boot screen reads RIFT 0.62-T1.
2. FASCIA's default vibraphone: play, hold and retrigger; it sounds as on v0.61.
3. A busy project: more FASCIA voices hold than on v0.61 (FUNC line on RIFT SETTINGS).
4. A VOICES-1 FASCIA line with stock tracks coming in: every note keeps playing.
5. TUNE moved on a held note follows as before.

Known issues:
- POS moved on a held note acts from the next note (F81).
- At a very full frame a held FASCIA note can pause one block (faded) when a heavy strike takes its room.
- fascia.asm is at its span's limit: the next change must free room first.

## v0.61 · SEED

- File: `builds/v0.61-SEED/RIFT_v0.61_SEED_OS1.11.syx`
- sha256: `5acd66b896dcac86a7c9f3c847243352a93b2ff6a52b5eada7f16dd31fe5c60b`
- Gate: CLEARED TO FLASH, 2026-12-17 14:58 (the owner's laptop, full gate run 2)
- Source: `35898c9c8` (stab/v0.61 = rc/v0.61)

What it adds (on v0.60 FIRM):
1. JUNCTION: a strike the guard never measured gets a way down (JSEED_DOWN, JSEED_STRUCK): Q-R-26, the runner's `jlumbre`.
2. FASCIA: WHOLE_SLEW (a block's cost taken into WHOLE at most a quarter over the last), F74's fix (a marked patch's strike tested as its sounding voice).
3. Sample voices: STRUCK forgiven every 64 blocks (DN2 mk2's F33).
4. FASCIA's driven body: DRIVEN_PAR (the og-0 mode loop in multifunction form); DRIVEN_PIPE kept, off.
5. Runner: F72 (the memory clock leaves the model-compare hooks out), F66 (stress keeps every block's end), `jlumbre` and fsingle's pair row in the gate.

Tests:
1. A busy project with two JUNCTION tracks: select an FM Tone track; the SNARE keeps playing (GUARD SAFE).
2. FASCIA snare wires on every step at a busy entry: every note starts, no two-block ticks.
3. FASCIA bowed and blown patches sound as on v0.60.
4. Everything in v0.60's list.

Known issues:
- As v0.60.
- A VOICES-1 FASCIA line on a busy project can fall silent at a retrigger (the auditor's F79/F83; fixed in 0.62-t1).

## v0.60-t2 · CAL (TEST build)

- **File:** `RIFT_v0.60-t2_CAL_OS1.11.syx` (`builds/test/v0.60-t2-CAL/`)
- **sha256:** `c1306da2361aa8724b51efbd9ce1d594c82340587710a9b06190293cd4216cf7`
- **Gated:** 2026-12-16 07:05, `CLEARED TO FLASH` (the laptop's runner)
- **Source:** `d4c45f6c` (branch `cal/timing`, on v0.60 FIRM's `926f103`)

A test build for measuring a unit against the emulators (`docs/calibration.md` on `cal/timing`). v0.60 FIRM plus
sample link 13: TIMING (link cmd 40), read only. It returns the DSP's own timing words, a running record of each
slot's largest cost, skips, LIMIT, entry, headroom and tail, and each slot's sound-block byte. The DSP is
v0.60's, unchanged. The page is de-pattern.github.io/dn2mk2/calibrate.html. Back to v0.60 FIRM after testing.

**Tests**
1. The boot label reads RIFT 0.60-T2; the sample browser reads RIFT v0.60-t2.
2. The calibration page's pre-checks all show ticks.
3. The sample page still sends, lists and exports samples, as on v0.60.

**Known issues**: as v0.60 FIRM. The page turns FASCIA's knobs on T1 in its last part: don't save that project.

## v0.60 · FIRM

- **File:** `RIFT_v0.60_FIRM_OS1.11.syx` (`builds/v0.60-FIRM/`)
- **sha256:** `e6f7d7d160d95468c1f5efe53d8876bf45d8699b3a6a464af37995eb6536de7b`
- **Gated:** 2026-12-15 22:22, `CLEARED TO FLASH` (the laptop's runner, run 2)
- **Source:** `926f1039a` (this repository; frozen as `rc/v0.60`)

One fix, on top of v0.59 STEAL (docs/qa/TAKEN-v0.60.md; the Stability Auditor's F61, F65; the release review's G-B1).

**Changes**

*FASCIA's strike record* (`guard.FSTRIKE_OWN`): a FASCIA strike is expected at its own record, not at the cut voice
before it on the slot. On v0.59 a heavy patch cut by the deadline (snare wires) could leave a lighter patch's notes
refused on a moderately busy project (0 of 7 at ENTRY 118,700 in the emulator).

*The same patch* (`guard.FSTRIKE_SAME`): a fingerprint of the panel (TYPA, TYPB, BODA, BODB, CTYP, XMOD as options;
DUST, TZFM, CLIK, FDBK, BUZZ, WATR on or off), taken on a strike block only (`SFP`) and kept per slot when a voice is
cut (`CUTFP`). A strike of the patch last cut is asked v0.59's figure (it stays silent, no tick); another patch its
own record. LFOs, slides and p-locks on other knobs do not change it.

*Gate*: `fsingle` rows at ENTRY 118,700 and 125,000 (every, lfo, lock, pair); the fingerprint's words in the memory map.

**Tests after flashing (5 minutes)**
1. A busy project, GUARD SAFE: a FASCIA track on snare wires on every step, then switch the track to the vibraphone: its notes start.
2. Snare wires on every step on a project too busy for it: no tick on each note (silent, as v0.59), and a held note on another track stays smooth.

**Known issues**
- Everything listed for v0.59.
- A patch with every control moving every block (no player does this) still starts and is cut (F65's rest, for the budget).

## v0.59 · STEAL

- **File:** `RIFT_v0.59_STEAL_OS1.11.syx` (`builds/v0.59-STEAL/`)
- **sha256:** `62ee0f136b0a16707420ad4061b68393b59fe1149fa8411074a24a91de00504e`
- **Gated:** 2026-12-14 16:17, `CLEARED TO FLASH`
- **Source:** `3ea878b31` (this repository; frozen as `rc/v0.59`)

The stability month, continued, and one requested tool (the owner, 2026-12-13: sample export). Stability items are the
Stability Auditor's (docs/qa/TAKEN-stability.md).

**Changes**

*Sample export (link 12)*: link commands 38 READ (a library entry's bytes, 128 at a time) and 39 ENTRY; 34/35 TAILS and
36 PEEK taken up from DN2 mk2's link 11. `tools/dn2samples.py lib-get`; the patcher's "Export selected…" (folders or
samples, WAV, into a chosen folder or a zip).

*DSP image*: stock's master reverb core (sw 0xb82d1a) and its three helpers dropped (`dsp.DEAD_REVERB`): entries are
traps, the rest zero, the stock bytes pinned by sha256; 4 KB freed. Gate: `sharc_memmap.py` asserts none of it runs;
step `deadinit` runs the DSP's init on the build's stream.

*Budget stage 2, first part*: `FKEPT_HALF` (a refused FASCIA strike tried at half when kept), `STEAL_RELEASED` (a
released voice left out two blocks in a row while notes are struck is stolen with CLICKLESS's fade).

*Words that must fall* (F45): `WHOLE_FALLS` (1/256 a tested block), `WHOLE_BUMP`, `PROBE_SILENT` (a cut try is silent),
`RETURN_MARGIN` (a voice back from a gap asks WHOLE x 1.5).

*JUNCTION* (F46): a kept strike at half its table was tried and is OFF (`junction.KEPT_HALF`): it ducked the owner's chord pattern at K 2. *SILT* (F47, F48): a cut block's run floors its kept cost;
a kept strike at half; TRIG_ROOM 30,000. *+DRIVE* (F52): LOAD TO TRK assigns SAMP after delivery.

*Removed*: the unshipped switches (POST_AHEAD, POSTC, POST_T0, POST_FIRST, POST_CAP, EDGE_FASCIA, FASCIA_FLOOR_EDGE).

*Gate*: new runner steps `fwhole`, `fsteal`, `deadinit`, `silt4`, `drel` (`jkept` in the runner, not the gate, while F46 is off).

**Tests after flashing (5 minutes)**
1. Patcher page, connected: open the +DRIVE library, tick two samples and a folder, Export selected…: WAVs in the folder you chose, playable.
2. Two FASCIA tracks on a busy project, GUARD SAFE: hold a note on track 1, release it, play a note on track 2: the new note plays.
3. Load a sample to a track from +DRIVE and play it at once: it sounds from the first trig after the load ends.

**Known issues**
- JUNCTION hats/cymbals on very busy units (F46: deferred).
- GUARD OFF has no budget (F50: it can play fewer voices than SAFE).
- Four SILT tracks struck together on a busy unit: the last can miss one note (F48, open).
- Still open: Q-R-10, Q-R-14, the click when switching machines (F11), Q-R-19's crackle candidate.

## v0.58 · CLEAR

- **File:** `RIFT_v0.58_CLEAR_OS1.11.syx` (`builds/v0.58-CLEAR/`)
- **sha256:** `ba5569e3e39840bb0daa68d6a5b9da18a3d6be9ca0f5e463ae161b75e472a7e0`
- **Gated:** 2026-12-13 17:57, `CLEARED TO FLASH`
- **Source:** `ffe310b36` (this repository; frozen as `rc/v0.58`)

The stability month, continued. No new features. Every item below is a Stability Auditor finding (docs/qa/TAKEN-stability.md).

**Changes**

*CONTOUR*
- `contour.live.RESCUE_RANGE`: a voice is rescued when z's whole range since the count began stays under 2^-10, so a
  period-2 cycle 5.7e-5 wide (FDBK > 2) no longer delays or silences the note. `RESCUE_PERIOD` (F38): the stillness must
  also last one period of the slower phase, so slow sounding orbits at RATIO 0 are left as v0.30/v0.56 played them.

*FASCIA's deadline checked at every long stretch* (F30, F35, F36, F40)
- `DEAD_GATES`: checks after the exciters, before body B, every sample of the driven body (bow, breath), before the post
  stage, SHIFT and FOLD, and every sample of WATR; a met block skips the rest. The post stage is no longer tested
  ahead (`POST_AHEAD` off: it held a slot silent once refused).
- `fascia.asm` starts 2 KB lower in L2 (0x200BB800, right after mverb's lines) for the room.

*FASCIA admission* (F43, F44)
- A kept FASCIA strike is expected as measured (`FSTRIKE_GROW` off) and never above the floor (`FSTRIKE_CAP`, REVIEW-v0.58 G-B1); a strike block's cost is eased by a quarter for the
  next block (`FSTRIKE_EASE`); a sounding FASCIA voice is tested at its WHOLE (`FASCIA_WHOLE`). `DEAD_RAN`: a FASCIA
  block cut by its deadline keeps max(stored cost, what it ran), so a voice whose cost rose is left out, not cut every
  block. The deadline's kill count counts a voice once.

*Sound after a cut block* (F41, F42): the driven body keeps its last peak; WATR's level match is left alone.

*FUNC line*: `D n W n T held/nowK` (guard.TAIL_RAW: the stock tail's last reading, idle packet unit 45).

*SMEAR page 2*: the bottom row mirrors page 1's STRT, SIZE, DENS on E-G and FRZ on H (the owner's request, 2026-12-12).

*Gate*: `fsingle` (FASCIA's notes at the unit's K 1.3 and tail 328,000, and after a heavy strike) is a gate step.

**Tests after flashing (5 minutes)**
1. CONTOUR alone, C3, FM a little, FDBK 2, 3, 5, 6: each note starts at once and sounds.
2. A FASCIA snare wires or tubular bell track playing a note every step with a few FM tracks, GUARD SAFE: every note
   plays, not only the first.
3. Hold [FUNC] on RIFT SETTINGS while a busy project plays: the last line shows `D n W n T held/nowK`.

**Known issues**
- A FASCIA track's first note can be refused on SAFE/LOOSE on a very busy unit (FASCIA_FLOOR 108,000 at the first
  strike); GUARD OFF plays it. The tester's v0.57 FUNC photo decides the fix.
- Still open: Q-R-10, Q-R-14, the JUNCTION hats/cymbals glitch, the click when switching machines.

## v0.57 · STEADY

- **File:** `RIFT_v0.57_STEADY_OS1.11.syx` (`builds/v0.57-STEADY/`)
- **sha256:** `85dc52c3ee18eec35234776e2b7e66a2bd7a31d516aeef5b9eac74d9bd73b989`
- **Gated:** 2026-12-12 19:46, `CLEARED TO FLASH`
- **Source:** `e1ac765f9` (this repository; frozen as `rc/v0.57`)

The first release of the stability month (the owner's feature freeze, 2026-12-10). No new features.

**Changes**

*The guard keeps a playing voice playing* (the voice budget, stage 1; the owner's 2026-12-11 pattern: six JUNCTION
tracks and a 4-note ORGAN chord ducking in the drums' rhythm)
- With `guard.BUDGET` (on), a voice already sounding is tested only against the hard deadline (HARD), at its last whole
  block's cost plus a quarter (the Stability Auditor's F23; LOOSE without the quarter). It is no longer thinned while
  the frame still has room. v0.56's rest cadence stays for a real overload. A strike is tested as before.
- The runner's `jorgan` (the owner's pattern) keeps the chord whole at K 2, where v0.56 took it out for 32 blocks.
  `f23` (SPALL, CONTOUR, STRATA and ORGAN whose cost jumps mid-note) ends our part before P - TAIL on every block.

*Ringing tails* (the auditor's F21, F26)
- A released voice is ended for silence only after it has been quiet for about a second (QUIET_N 1,500 blocks), not
  43 ms. The count falls when the walk is short of time.

*Safety* (the auditor's F9, F10; REVIEW-v0.57 W-B1)
- The sanitizer covers the sample machines (ONESHOT, STRETCH, REPITCH, GRID, SLICE, FLEX) and the plate reverb: a
  non-finite or runaway block is cleared, and the plate's tank clears itself (no reboot needed).
- A SILT voice wiped by the sanitizer clears its delay lines on its next note.
- Every wipe is counted (WIPE on the FUNC line).

*RIFT SETTINGS, [FUNC] held*
- `TRK  LIM  LO`, `ENT  WST  DRP` and `DEAD  WIPE  TAIL`: LO is the lowest LIMIT since FUNC was pressed, DRP the
  notes that could not start, TAIL the stock's measured work after ours. A photo of these lines on a project that
  fades or drops notes tells us why.

*Memory* (`scripts/sharc_memmap.py`, `docs/memmap.json`, `docs/memmap-footprint.json`; a gate step)
- Every SHARC runner part runs under the memory checker. A word written by two parts of the code that is not on the
  reviewed list fails the gate. It finds LONGHAND's v0.55 bug both ways it happened.

**Tests after flashing (5 minutes)**

1. The owner's pattern: six JUNCTION tracks on a beat and a 4-note ORGAN chord, GUARD SAFE. The chord should hold
   steady through the drums, with no tremolo.
2. A long STRATA or ORGAN release: it should ring out whole, even with the track's level turned down for a moment.
3. Hold [FUNC] on RIFT SETTINGS while a busy project plays: three lines (TRK/LIM/LO, ENT/WST/DRP, DEAD/WIPE/TAIL).

**Known issues**

- **FASCIA on a busy unit:** on some units one FASCIA track starts no notes on SAFE or LOOSE (it plays on OFF). This is
  reproduced in the runner: the stock leaves RIFT little DSP time there. Use GUARD OFF for FASCIA until v0.58. A
  photo of the FUNC lines (TAIL) from such a unit settles the fix.
- **CONTOUR**, below B3 with FDBK 3-5 on some patches: a burst, then silence (a rescue that never comes). Fixed in
  v0.58. Until then: a note at C4 or above, or FDBK 2 or 6+.
- Still open: Q-R-10 (MAIN records nothing with USB attached), Q-R-14 (VOLUME before/after the drive), the JUNCTION
  hats/cymbals glitch, the click when switching machines.

## v0.56 · TAPE

- **File:** `RIFT_v0.56_TAPE_OS1.11.syx` (`builds/v0.56-TAPE/`)
- **sha256:** `6741dac5f7b11536a20b0b3cc07132305349d66b706cf7215fcd611fb19925d5`
- **Gated:** 2026-12-10 18:26, `CLEARED TO FLASH`
- **Source:** `79babb68c` (this repository; frozen as `rc/v0.56`)

**Changes**

*MSTR DRIVE TAPE* (the owner, 2026-12-09: "it sounds amazing"; a tester's idea, one knob for both)
- RIFT SETTINGS' MSTR DRIVE is STOCK / TAPE. On TAPE the master overdrive knob drives airwindows' Tape into
  airwindows' ClipSoftly (Chris Johnson, MIT; THIRD-PARTY.md): Tape's Slam 0..+6 dB and the clip's input 0..+3 dB
  (the owner's range: his render's half). Bump 0.5.
- It takes LONGHAND's place: both do not fit the DSP's 1 MiB image. `sampler.program.LONGHAND` puts it back; a saved
  LONGHAND (and v0.51's MASTER CLIP ON) opens as TAPE.
- `sampler/tape.py`: the float64 reference, within -150 dB of airwindows' own C on the owner's jungle sample (sin's
  argument held to +-pi/2, no ClipSoftly latency, no dither); the DSP (`program.mtape`) within -108 dB (knob 0) and
  -113 dB (127) of it (`scripts/tape_likeness.py`). The runner's `pvmix`: TAPE over four blocks with its state
  carried, bit for bit as the model, every register as stock's.
- Its samples never pass full scale; between samples the peaks can reach about +3.5 dB at the top of the knob.

*A fix* (found building TAPE; the owner heard it on v0.54 on 2026-12-10: a buzz on everything with LONGHAND on, even at knob 0)
- v0.53..v0.55 kept MSTR DRIVE's glide words past the end of the sample scratch, on the recorder's staged block:
  with audio on the inputs, LONGHAND's glide began from that audio every block. The words are now in their own
  place (`SM.MDRV`); `pvmix` checks a block with the stage full of audio is the same as with it empty.

*The guard after a rest* (REVIEW-v0.55 K-B1, the full fix)
- A voice back from its rest is expected at its last whole block's cost against the hard deadline, for every machine
  (`guard.KEEP_TESTED`; `WHOLE`, 16 words). It comes back as the owner chose where it fits and stays out where it
  cannot end in time. `grest` at K 2.5: the deadline ends nothing.

*Room in the DSP image* (bit for bit, after kittito's v0.649 speed-ups and DN2 mk2 v0.95's first)
- Loops count down with `Rn = Rn - 1`; no PASS after an ALU op that set the flags; `Rn = Rn + 1` where the constant's
  register is written before it is read (`perc.dsl.STEP_DOWN`). Every engine, every runner step bit-exact.

*From v0.55 (never released on its own): the guard's rest* (the owner, 2026-12-09, render D; QA's guard-cadence note)
- A walk voice left out again within 8 blocks (about 5 ms) of coming back rests for 32 blocks (about 21 ms), then is kept for 64 (about 43 ms). No rest starts within 8 blocks of a strike on any track (`STRIKE_QUIET`): a strike's load is a burst, and the step `qwrap` (Q-R-12's pattern wrap) keeps the held pad heard through it.
  While kept, FASCIA is expected at nothing (its own deadline stops it at HARD); the other machines are tested as ever,
  so none can run the frame late (REVIEW-v0.55 K-B1). One fade out, one fade in.
  - Before (v0.53..v0.54), an overload left a voice out one block in three: a 500 Hz chop, heard as a buzz.
  - A single left-out block is still a single block (a 0.7 ms dip).
  - Not SILT or JUNCTION, whose voices stop after STEAL_SHORT blocks left out in a row.
  - `perc/guard.py` `REST_HOLD`, `REST_KEEP`, `REST_ARM`; `REST_HOLD = 0` gives v0.54's behaviour back.
  - The new words live in the walk's former return-word room (`fascia.program.Layout.keep`, `.recent`).
- Step `grest`, on QA's 2026-12-08 scene:
  - K 2: no track changes state more than twice in any 64 blocks; the pad is out 32 and back 64; 0 kills.
  - K 1.5: every track sounds every block.
  - Control: v0.54's row fails the check.
- Step `mixcut` runs 96 blocks and asks each voice never out longer than a rest; `qwrap` and `qr12` keep held notes
  heard through a pattern's bursts.

*From v0.55: STRATA* (the owner, 2026-12-09; REVIEW-v0.54 P-B1, Q-R-13)
- MACHINE SEL starts STRATA at DETH 127, so its first note holds. Before, it was DETH 70, which rang out in about 2 s.
- FASCIA keeps the vibraphone; the quick guide says it rings out.

*From v0.55: room in the DSP image* (bit for bit)
- LIGATURE's kernel dispatch is one chain: the return address set once, three instructions a type. 528 bytes.
  `ligature.program.DISPATCH_ONE`.

*From v0.55: the runner*
- Each block is called on the first block's stack top. Before, the stack walked down 288 bytes a block, and near
  block 350 a return was overwritten. That was the emulator's harness, not a unit (QA's reply).

**Tests**
1. RIFT SETTINGS -> MSTR DRIVE -> TAPE. Turn the master overdrive up from 0: colour, then glue, then a clear squash, never harsh.
2. Back to STOCK: Elektron's overdrive exactly, at once.
3. TAPE in one project, STOCK in another: each keeps its own after LOAD.
4. Record MAIN with TAPE on: the take sounds as heard.
5. With something on the inputs and TAPE on, the drive stays steady (the glide fix).
6. A heavy pattern with a held FASCIA pad: where v0.54 buzzed, the pad drops out for a moment (about 20 ms) and comes back whole.
7. A pattern's first step with many hits over a held pad: the pad is heard straight through (at most a tiny dip).
8. MACHINE SEL -> STRATA, hold a key: the note holds. Turn DETH down: it rings out.

**Known issues**
- Q-R-13 (a cut at low load; FASCIA, STRATA, reported also on SILT and SPALL) open: the stabilization work's first case.
- Q-R-14 (master VOLUME against the clip): one recording on a unit settles it.
- Q-R-10 (SRC MAIN with USB connected) unexplained.
- v0.55 was gated but never released (the owner, 2026-12-10: straight to v0.56).

## v0.54 · STRIKE

- **File:** `RIFT_v0.54_STRIKE_OS1.11.syx` (`builds/v0.54-STRIKE/`)
- **sha256:** `98bef2d00287e53f9a3f7ae80f418871c0d7a9e09ef0861a812b6a1152e7249d`
- **Gated:** 2026-12-09 06:15, `CLEARED TO FLASH`
- **Source:** `83884eff1` (this repository; frozen as `rc/v0.54`)

**Changes**

*The guard*
- `STRIKE_EXPECT` (REVIEW-v0.53-3 3E-B1): a JUNCTION slot's strike is expected at its last measured strike of the same TYPE record x 1.25, between half the type's table and the table; the first strike of a record, the table.
  - gafters keeps the strike (`STRIKE`, 16 words, zeros at load) unless the deadline met it.
  - At the ECO default the runner measures CYMBAL 53,509 (table 113,000), CLAP 45,128 (91,000), SNARE 40,028 (76,000), HAT 39,082 (70,000).
  - Never over the table: dcrush at K 2 found the walk's first slots, measured at a slower unit's cost, crowding out its last CYMBAL.
  - Step `dstrike`, with controls (STRIKE cleared, another record) and the cap's case.
- 3E-C1 measured: rprof's heaviest NORM strike is under every type's table (KICK by 1%).

*MSTR DRIVE* (the owner, 2026-12-08)
- Per project: kept in the project's tuning record after its routes ('D' 'R'). A project without its own takes the unit's last choice. tunerec's fact 8b.

*Start-up*
- The settings merge by setting bit (2S-C1): `jmp_dirty` is a mask (1 DIRECT JUMP, 2 GUARD, 4 MSTR DRIVE).

*Room in the DSP image* (bit for bit)
- A leaf's return address straight into I12: one instruction a call, 476 bytes back.

*The gate*
- HEAPTRAP in every emulator step, and its negative control `heaptrap` (a bad free fails its process, exit 98).
- The symbols check folds whitespace and sees typedefs, nested arguments and any address name (2Y-C1).
- `dkept` (3G-C1): a strike the deadline meets keeps its cost word; `dtail` asserts kills on SAFE and LOOSE and silence after a fade (2T-C1).

**Tests:** NUMBERED

**Known issues**
- Q-R-13's fade "shortly after selection" is not reproduced on the DSP; the ColdFire side of a selection is next.
- Q-R-14 (master VOLUME against the clip): one recording on a unit settles it.
- Q-R-10 (SRC MAIN with USB connected) unexplained.

## v0.53 · SMOOTH

- **File:** `RIFT_v0.53_SMOOTH_OS1.11.syx` (`builds/v0.53-SMOOTH/`)
- **sha256:** `bdbcd6602fa2ac78dad32a0751a7f6d12c25b015f88397365d43c78e3bd19cc5`
- **Gated:** 2026-12-08 19:17, `CLEARED TO FLASH`
- **Source:** `abee7dbd1` (this repository; frozen as `rc/v0.53`)

**Changes**

*Clicks under load* (YT-1, the JUNCTION video comment)
- `guard.CLICKLESS`: every shared-walk machine fades out from LASTS when it is left out, and fades in over the block it comes back on (if its note is not struck then).
- `junction.program.DEAD_TAIL`: a voice its deadline meets decays at 0.97 a sample over the next blocks. It ends silent if the walk left it out since the cut (REVIEW-v0.53 T-B1).
- Runner dtail: with a control, on OFF, SAFE and LOOSE.

*The guard*
- `DEAD_COST` (D-B1): a voice its deadline met keeps its last whole-block cost, held to COST_CAP and not eased (G-B1, 2G-B1).
  - v0.53's first rule stored COST_MASK, which held the voice out for good.
  - fdead's new cases: "busy after it" (it plays again) and its no-room control.
- `IDLE_SKIP`: idle JUNCTION, STRATA, SPALL and CONTOUR slots read no knobs.
  - Run-mode steps of an idle slot: JUNCTION 1,214 -> 185, STRATA 1,185 -> 171, SPALL 922 -> 171, CONTOUR 848 -> 171.
  - Bit for bit against each model.
  - LIGATURE and SILT keep reading.
- `keep_triggers`: a note wins over a kept note-off on the same block (K-B1; runner koff).
- JUNCTION's EXPECT for HAT: 99,000 -> 70,000, its half-rate strike (2E-B1).

*JUNCTION* (the owner, 2026-12-08)
- `live.HALF`: HAT's network runs on every other sample.
  - Rotation at twice the step, losses squared, junction transfer 1 - (1 - tr)^2, injection doubled.
  - A four-point half-band between steps, one step late.
  - HAT is measured unchanged from 187 Hz up after its first 5 ms; its first milliseconds and sub-60 Hz differ, most on extreme SLEW, PROBE or PNCH (REVIEW-v0.53-3 3D-B1; v0.54 takes the fix).
  - Run-mode steps, ringing / strike: 35.8k -> 20.4k / 54k -> 35k at the default panel.
  - CYMBAL stays at full rate: QA measured its high edges folding at half rate, +6 dB an octave up (2H-B1).
- QUAL ECO when the machine loads, every type; NORM by hand.
- Room in the 1 MiB DSP upload, with no sound changed:
  - net emitted once;
  - the type index kept for the layers' tests;
  - the guard's cost-word address computed once;
  - CLICKLESS's loops at two a pass.

*MSTR DRIVE* (the owner, 2026-12-07/08)
- RIFT SETTINGS' second row is STOCK or LONGHAND. The v0.51 sector bit is kept, so a saved MASTER CLIP ON opens as LONGHAND.
- LONGHAND: `ms_frame` reads and zeroes the master overdrive's mirror cell (block 16 slot 68). The knob goes to the DSP in the SETS word.
- `mclip`: at 0, v0.51's clip. From 1 to 127, Airwindows Longhand's sin(x g) fades in over 16 steps, g 1.00..1.93, held to +-pi/2.
  - The sine is a degree-9 fit that never passes 1.0.
  - g and w glide over each block (M-B2).
- Step `movd` (M-B1): the knob is set where the panel sets it, and stock's ISR runs with its smoother.
  - It found that the first version's frame write was copied over by the builder.

*Samples*
- The pool's give-back asks the library (P-A1, P-A2): only a sample whose copy the library holds now gives its room. This lifts v0.52's warning.

*Settings*
- The settings sector is read whatever was changed at start-up. A changed setting keeps the player's value (S-B1).

*The gate*
- `symbols`: no stock routine may be declared as returning a pointer (DN2 mk2's dc01bed). `dn2_memset` and `dn2_memcpy` return void.
- New runner cases: qwrap, dtail, and fdead's busy cases.
- The settings step calls the frame hook itself.

**Tests** (numbered for the owner)
1. A busy pattern (several JUNCTION, FASCIA and STRATA tracks): no clicks when voices drop out; HAT hits keep up.
2. RIFT SETTINGS, MSTR DRIVE LONGHAND, the master overdrive from 0 up: warm saturation, never past 0 dB. STOCK: Elektron's overdrive.
3. LONGHAND with the overdrive at 64, hands off for ten seconds: the drive stays. Then STOCK: the stock overdrive is back at once.
4. LONGHAND with the USB cable in and out: does the drive keep working with the cable in? (C-B1.3)
5. A new JUNCTION track: QUAL reads ECO.
6. Delete a sample from +DRIVE that another project uses, then fill the pool: that project's sample still comes back.

**Known issues**
- At real overload the walk favours earlier slots: a later long note can stay out while the load lasts.
- Q-R-13: the FASCIA and STRATA fade "shortly after selection" is not explained; the reporter's details are asked for.
- Q-R-10: SRC MAIN records nothing with a USB cable connected; not explained.
- The DSP image has 77 bytes free; v0.54 must make room before it adds DSP code.

## v0.52 · SLICES

- **File:** `RIFT_v0.52_SLICES_OS1.11.syx` (`builds/v0.52-SLICES/`)
- **sha256:** `aef7cc5c91c3220e346cffa067e172bcf3c9ce02bb89eb534e0b0ab6d46cb3ca`
- **Gated:** 2026-12-08 02:29, `CLEARED TO FLASH`
- **Source:** `71237df9c` (this repository; frozen as `rc/v0.52`)

**Changes**

*The slice keys* (the owner, 2026-12-06: "map to trig keys sequentially (and across pages) when keyboard mode is folded in" C chromatic)
- `slice.c` `slc_keynotes`: a SLICE or GRID track at SLCE NOTE, the keyboard FOLDED (stock 0x4003bc16 == 1), CHROMATIC (0x4003bdb2 == -1) and root C (0x4003bce2 % 12 == 0), read through stock's getters on the pattern's settings (the track's own where it keeps them): TRIG k plays slice k, each octave above the middle 16 more (TRIG 9's stock note 60 at the middle); past the last slice, or below the middle octave, nothing. The note is 24 + slice. `smp_slice_n` (link.c) reads a slot's count from its entry. Otherwise stock's notes. No stock menu patched (stock 1.11's own hidden SLICES trig mode stays hidden: docs/slices-trigmode.md).
- slicefine facts 8, 8b, 8c: 4, 5, 7, 8, 16, 40 slices over three octaves; GRID at 16; stock's notes key for key unfolded, Ionian, root D, SLCE fixed, an FM track.

*Voices under load* (Discord Q-R-12, a second report of Q-R-11; the v0.52 review's N-B1)
- `guard.STEAL_AT` 64 -> never: a held walk voice left out keeps its note and returns when the frame has room (SHORT_STAMPS keep STEAL_SHORT).
- FASCIA on a block the deadline cut short: not ended by its fault test, its IDLE rule or DEAD_RUN (`on` was cleared by the fault test: the pad silent for its note).
- `guard.KEPT_OFF` (0x2DE164): a note-off on a left-out block is delivered the next block.
- Runner qr12: SILT tapped under load rests; held notes heard at K 1; fresh notes heard at every K and mode.

- FASCIA's `dead` cleared at the top of `run_block` (QA's Finding A): it was cleared only at a note-on, so one deadline-cut block silenced a held note for good. Runner fdead, with a control.

*POOL IS FULL in a new project* (the owner, 2026-12-07; DN2 mk2's Discord report, the same pools code)
- `pools.c` `smp_pl_soft`: when `pool_room` finds no room, a second look in which another project's library samples (LIBID set, below the recordings' slots, no inline slice table, not in the recordings' area) hold none. LOAD TO PROJECT and a sample coming back may use it; a preview and a take's move never do.
- `link.c` `ar_sample`: a slot whose frames fail their sum twice comes back from the library by its LIBID into the pool's own room (as v0.50's takes), SAMPLES COMING BACK meanwhile; silent until then, never wrong. `smp_pl_reload` 0 is the control.
- emu_pools 15a, 15b; section 9 the control with the give-back off.

*JUNCTION*
- TOM's LAYER: the nodes' swing (pv), x 1 at 0 (bit for bit) to x 4 at 127 (`tables.MODS_V052_TOM`; the v0.49 review's 2K-B1).

*The gate*
- A step's own scripts (every .py/.json its commands name) are inputs of its reuse record: the SHARC runner's `sharc_waverider_m5.py` was never traced, so a new check in it could be "reused" unrun.
- code-fresh runs every DSP generator and fails on a stale object (v0.50's mverb.asm).
- dcrush: a 0.5 P tail; KILLS 0 at K2 SAFE; HARD read back against its two formulas. sstress at 0.70 P. pools fact 13's negative control. RETRIG_FADE and FAST_COEFFS against their off positions. qr12 (Discord Q-R-12): FASCIA and STRATA held under two other tracks, then fresh notes.
- The RECORDER's NO ROOM: TAKES BACK while `smp_ar_pending()`.

**Tests** (numbered for the owner)
1. A SLICE track (SLCE NOTE), KB SETUP FOLDED, CHROMATIC, root C: TRIG 1..16 play slices 1..16; [KEYBOARD] + [UP]: 17..32.
2. Unfold the keyboard (or another scale or root): the keys play as in v0.51.
3. JUNCTION TOM: LAYER 0 sounds as v0.51; turning it up, fuller and longer.
4. A FASCIA pad and a STRATA drone while other tracks play: if one goes silent, does its next note sound?
5. Make several projects each with a few library samples (LOAD TO PROJECT), then a NEW project: LOAD TO PROJECT works (no POOL IS FULL). Load an older project again: its samples return (SAMPLES COMING BACK), each in its slot.

**Known issues**
- At real overload the walk favours earlier slots: a later long note can stay out while the load lasts (fairness: QA).
- **The second review pass (P-A1, P-A2, K-B1), published as is at the owner's word (2026-12-08), fixed in v0.53:** the give-back trusts a slot's LIBID without asking the library (a sample or a moved-out take deleted from +DRIVE since cannot come back); a slot whose list holds no sum can give its room (a narrow window); a kept note-off can shut a SILT or LIGATURE note struck on the next block.
- Q-R-10: SRC MAIN records nothing with a USB cable connected; not explained.

## v0.51 · CLIP

- **File:** `RIFT_v0.51_CLIP_OS1.11.syx` (`builds/v0.51-CLIP/`)
- **sha256:** `08fe2a6d3d166342547c88f776be82125be0b124100b1aecd1752aac80271a95`
- **Gated:** 2026-12-07 04:24, `CLEARED TO FLASH`
- **Source:** `e473efa65` (this repository; frozen as `rc/v0.51`)

**Changes**

*MASTER CLIP* (the owner, 2026-12-06: "like the ableton saturator ... pleasant and soft and musically useful")
- `sampler/program.py` `mclip`, first in `pvmix` (before the master-mix FIX call): untouched under |x| = 0.5 (-6 dBFS); above it 0.5 + 0.5 sin(pi (|x| - 0.5) / (2 (CLIP_TOP - 0.5))) along a polynomial quarter sine, never past 1.0. RIFT SETTINGS row 2 (`jump.c` settings bit 4, `link.c` `sets_words[2]`); OFF is the stock master bit for bit (runner pvmix cases, ASTATX's multiplier flags tolerated only for clip on).

*SLICE zoom* (a tester, relayed; kittito's slice_zoom, ported by hand)
- `slice.c`: ZOOM_STEPS 16 detents an octave, `view_n`, `slc_focus` the point moved last; the zoom about it with a rounded rel (the review's Z-B1). slicefine 3b: a detent at a time, within 2 % of the view.

*JUNCTION*
- HIT_CACHE: the strike's coefficients reused when the knobs, note and velocity are the same (key compare and copy as loops).
- Late strikes kept: on a trigger block the guard's `gbefore` test is TRIG_ROOM sooner, so a strike too late for this block is kept for the next (TRIG_KEPT); the trigger drop runs only with TRIG_KEPT off.

*FASCIA, SILT*
- DEAD_RESUME: a voice the deadline meets fades and plays on next block; after DEAD_RUN = 4 blocks in a row it ends (`dz`).

*Diagnostics and loads*
- DEADLINE n on RIFT SETTINGS with FUNC held (TX unit 43, `guard.KILLS`). TAKES COMING BACK in +DRIVE's title (`smp_ar_pending`). `res_build`'s bound (H5). The link gets its 3 retries back after every confirmed chunk (L-B1).
- MVERB's object regenerated (HALF_LEAF reaches its `half()`), as v0.50's gate built it.

**Tests** (numbered for the owner)
1. RIFT SETTINGS: MSTR CLIP ON, push the master overdrive: it rounds off, never harsh digital clipping. OFF: exactly as v0.50.
2. Record MAIN with MSTR CLIP ON: the take has the clip.
3. The SLICE editor: zoom in on START, then on END: each zooms about the point you moved, much finer than before.
4. Seven JUNCTION tracks on one step: no burst; hits may land a block late, not vanish.
5. A FASCIA pad under many drums: it fades briefly at worst, and carries on.
6. FUNC on RIFT SETTINGS: DEADLINE n shows.

**Known issues**
- Q-R-10 / RIFT-B-021: SRC MAIN records nothing with a USB cable connected; not explained.
- RIFT's machines don't follow MASTER TUNE.

## v0.50 · DEADLINE

- **File:** `RIFT_v0.50_DEADLINE_OS1.11.syx` (`builds/v0.50-DEADLINE/`)
- **sha256:** `b6cbc0c7ec7b619480fad6db78ef636eaffd9864c30674a65340f7aa0d072978`
- **Gated:** 2026-12-06 20:41, `CLEARED TO FLASH`
- **Source:** `eb4d803cb` (this repository; frozen as `rc/v0.50`)

**Changes** (the owner, 2026-12-05: never the CPU burst; Discord Q-R-1; 2026-12-06: the recorder said NO ROOM in an empty project)

*The recorder's area*
- `smp_rec_place` leaves other projects' lists out: the recordings' area (96 MB .. the tables) is the open project's alone (v0.38..v0.49 reserved every list's takes, deleted projects' too).
- A loaded list's takes in the area stay named: `apply` holds each to its list's sum (one with no sum held silent and kept); `smp_area_leave` brings back those with a +DRIVE > RECORDED copy (matched by LIBID) into the pool's room, the entry as it was but for the address (the v0.50 review's 2K-A1, 2K-A2, 2K-B1). Pools facts 13 and 14.
- NO FREE SLOT only when no slot is empty now; NO ROOM's second line says what holds the area (FLEX BUFS).

*The deadline*
- `guard.HARD` (0x2DE15C), set each frame by `tail_limit`. With a tail measured it is P - TAIL - P/16 (half LIMIT's P/8 margin), and never under LIMIT. With none it is P - P/4.
- JUNCTION (`deadline`, every 4 samples), SILT (`deadline`, after 8, 16 and 24 samples) and FASCIA (`deadline_f`, every fourth mode of coeffs' passes and run_body) compare EMUCLK - MARK0 with max(HARD, LIMIT). Past it, the voice's last sample decays x 0.5 a sample (-48 dB in the last check's 8; the review's T-B2) and the voice ends. A JUNCTION trig within TRIG_ROOM (40,000) of the deadline is dropped and counted. JUNCTION ends `on`; SILT rests (fade_blk's way); FASCIA's remaining modes are left, and the block fades from `zl` and `ended` is set. Every kill is counted in `guard.KILLS` (0x2DE160).
- Before a voice starts (the walk's `gbefore` leaf, and `around`), past max(HARD, LIMIT) the voice is left out by the guard's own path in every GUARD mode: a faded block, counted, back next frame (the v0.50 review's D-B3).
- The deadline is emitted only, so the model's clock never moves and every machine is bit for bit its model as before. `DEADLINE = False` (each program) keeps v0.49's behaviour.
- Runner `dcrush`: each run's latest end of our voices against the deadline + P/16 (41,666), at K2 SAFE, K3 SAFE, K3 LOOSE, K3 OFF and K3 OFF with a tail of 0.29 P poked (HARD's unit branch); K3 OFF must show kills.

*JUNCTION's retrigger*
- On KICK, SNARE, CLAP and TOM a trig that cuts a sounding voice fades the step (the last sample out `xl` less the new hit's first) under the new hit's first block in 32 equal steps, held to ±OUT_CEIL (`RETRIG_FADE`, `FADE_TYPES`; the v0.49 review's 2P-B1, the v0.50 review's R-B1 and R-B2). KICK 125 ms apart: the step at the cut 0.133 -> 0.004; TOM DEC 127 0.322 -> 0.010. A lone hit is bit for bit as before.

*FASCIA*
- coeffs' first pass runs in registers (`pass1_fast`), bit for bit: the tubular bell's ringing block drops 50,339 -> 48,299 run-mode steps.

**Tests** (numbered for the owner)
1. Seven or more JUNCTION tracks struck on one step, and a SILT chord on LOOSE: you may hear voices end early, never the high-pitched burst.
2. A FASCIA pad under many drums: the same.
3. KICK or TOM on 16ths with a long DEC: no clicks between hits.
4. Each machine at normal load: sounds exactly as in v0.49.
5. A new, empty project: the RECORDER says RECORD (not NO ROOM) and records.
6. An older project with takes: LOAD it; its takes play (some may come back a moment later); nothing is deleted.

- Room: `perc.program.half` as one leaf in fascia.asm (`HALF_LEAF`): fascia.asm 157,870 bytes, 1,618 bytes of its L2 span free.

**Known issues**
- Q-R-10 / RIFT-B-021: SRC MAIN records nothing with a USB cable connected; not explained.
- Takes coming back from RECORDED after a load show nothing on the screen (the review's 2K-B3).
- A voice stopped by the deadline doesn't come back for that note.
- A CLAP that misses with nothing else playing is not explained yet (the v0.49 review's 2Q-B1).
- RIFT's machines don't follow MASTER TUNE.

## v0.49 · LEAN

- **File:** `RIFT_v0.49_LEAN_OS1.11.syx` (`builds/v0.49-LEAN/`)
- **sha256:** `bc1686cd383d69a6161ff469b451874786f97b365f383a6db695fd6615df8fe3`
- **Gated:** 2026-12-06 00:34, `CLEARED TO FLASH`
- **Source:** `86091816f` (this repository; frozen as `rc/v0.49`)

**Changes** (Discord Q-R-1 and Q-R-2: two JUNCTION tracks steal, glitch and crackle; a CLAP that does not always sound)

*JUNCTION in registers, bit for bit*
- The network (`edge_fast`), its probes (`probe_fast`), METAL's oscillators, the voice's copy in and out of L1 (`vcopy`, `loop_par`), the knobs (`read_knobs`) and the modulation rows (`rows`) hold their values in registers instead of FASCIA's scratch words: the same float operations in the same order, so every type is bit for bit `live.Voice` (the run mode against it on random panels; the runner's junction step). `FAST_EDGE` keeps the old code.
- `rprof` NOHOOK, the heavy panel, strike v0.48 -> v0.49: KICK 52,453 -> 43,689, SNARE 76,958 -> 63,305, HAT 99,424 -> 80,463, CLAP 85,085 -> 71,540, CYMBAL 115,068 -> 93,622, TOM 61,182 -> 49,599; ringing about a quarter less; a slot with no note 4,993 -> 4,403.
- The guard's per-type `EXPECT` from these strikes and each type's worst-panel ratio counted again (60 random panels a type) and a seventh over: KICK 53,000, SNARE 76,000, HAT 99,000, CLAP 91,000, CYMBAL 113,000, TOM 61,000; `JUNCTION_FLOOR` 53,000. The old table kept as `EXPECT_V048`.

*The block after a strike*
- `gafters`: a JUNCTION voice's strike cost is kept as 3/4 of it (`STRIKE_EASE`, `EASE_STAMP` 5), so the next block asks 15/16 of the strike, not 1.25 x it (REVIEW-v0.48 G-B3: CLAP and TOM let in for a block and put out).

*The sample voices*
- The DT2 reader's coefficients (6,164 B) are copied once from their link copy in DDR into L2 (`SMP_TABLES_L2`, the Monomachine scratch's free head; a flag word after them, cleared whenever the link's tables are out) and read from there: the same words, so bit for bit. A ringing ONESHOT: DDR accesses 865 -> 224 a block, cost 20,834 -> 17,188 (DN2 mk2 v0.86 LEAN, ported).

*JUNCTION's knobs*
- LAYER, SLEW and POL get stronger rows on KICK, SNARE, CLAP and TOM (`MODS_V050`); HAT and CYMBAL keep theirs. TOM's LAYER still has no target on its circuit.

*The gate*
- `smpcost` (a ringing sample voice's DDR accesses at most 300 and cost at most 17,000; the L2 table equal to the link's word for word); `dcrush` adds a hit's least length (4 blocks), the first hit's first run, two JUNCTION tracks alone (CYMBAL plunk, HAT open: nothing left out) and one CLAP alone for 24 hits (nothing left out); `gmode`'s struck case at 200,000.
- `gate_sharc.parts` fails on a step named in GROUPS and not in the runner's list: it found `dhold` (in v0.48's GROUPS) and `a2f` (since v0.45) never run by a gate. Both run from v0.49.
- FASCIA's Prog refuses a post-modify through I0, I3 or I5.

**Tests** (numbered for the owner)
1. Seven JUNCTION tracks struck together (KICK, SNARE, HAT, CLAP, CYMBAL, TOM, CYMBAL): more of them play whole than in v0.48, and none flickers.
2. Two JUNCTION tracks (CYMBAL with RING over 96, HAT open) on the same steps: no crackle, no drop.
3. One CLAP track alone, 16ths: every hit.
4. A CLAP and a TOM inside a busy pattern: each plays its whole hit.
5. Each JUNCTION type at its defaults sounds as in v0.48.
6. KICK, SNARE, CLAP: LAYER, SLEW, POL each audible at 127; at 0 as before.
7. ONESHOT, GRID, STRETCH, REPITCH: as before; several at once with less load.

**Known issues**
- A CLAP that misses with nothing else playing has no cause found yet (2Q-B1).
- A KICK or TOM struck again while it rings can click (v0.50: a fade, 2P-B1).
- RIFT's machines don't follow MASTER TUNE (v0.50).

## v0.48 · METAL

- **File:** `RIFT_v0.48_METAL_OS1.11.syx` (`builds/v0.48-METAL/`)
- **sha256:** `ab784d4e7234959656deec1f1276536428995e5f52531057d7b8f24d1ef4de6f`
- **Gated:** 2026-12-05 16:46, `CLEARED TO FLASH`
- **Source:** `f94aadf` (this repository; frozen as `rc/v0.48`)

**Changes** (v0.49's work merged in at the owner's word, 2026-12-05)

*JUNCTION HAT's pages, CHORUS chains, the link's tables*
- JUNCTION HAT (owner, 2026-12-05): pages 2 and 3 reshape METAL (`live.Hit`, `program.hat_pages`, `metal_sample`, `render`'s MORPH). Each word changes only when its knob leaves its default, so a default HAT is bit for bit v0.48's:
  - **AVAL:** the layer's rate held 2..40 samples (`crush`).
  - **CAP:** the band-pass 10.5 kHz x 2^((k-64)/16), at most 18 kHz.
  - **IND:** its Q 0.25..16.
  - **BIAS:** both high-passes down 6 octaves.
  - **RES:** the band's level 0.5 x 2^((k-64)/12).
  - **CHAOS:** the oscillators' product (ring) blended in (`rmx`).
  - **LEAK:** the decay x (0.04 + 0.96 q^2).
  - **PROBE:** the network's share x 2^((k-100)/5).
  - **QNTY:** under 64, 1..5 oscillators as loud as six (`qa`, `qg`); over 64, the ratios stretched r(1 + 3c(r-1)).
  - **POL:** a burst at the start (16q, 4 ms).
  - **PULS:** three repeats, a roll over 64 (60 ms apart down to 6 ms) or an echo under it (80 to 250 ms).
  - **SLEW:** a one-pole low-pass, 18 kHz down to 200 Hz.
  - **MORPH:** the increments x 2^(0.04c) a block.
  - **LAYER:** the lower three oscillators down to two octaves, and the unfiltered layer in at 1.5q (`dw`).
  - **MEM:** three draws of METAL's noise, for the pitch (up to an octave), the tone and noise balance, and the accent.
  - **DIFF:** the layer's gain x 2^(5q).
- Tests: each of the 16 knobs at 0 and 127, and random panels with every page moved, bit for bit against the DSP program.
- The release review (TAKEN-v0.49.md): the ten words cleared at every trig, whatever the type (H-B1: a HAT's crush or sweep carried into the next SNARE, CLAP or CYMBAL on the DSP); a layer waits for its due bursts before it rests (H-B2: PULS's repeats on a short hat); CONTACT under the loop rule (R-B1); the closure only when a CS is set (O1). fascia.asm 370 bytes under its L2 span.
- CHORUS (the v0.47 review's F-B5): SRC is refused only for a loop. `route.deps` (in `wr_rz`, once a block) builds UP[t], every track t's block depends on: the tracks routed to it and the one its CHORUS read (CS), closed transitively, for tracks whose FX ran. CHORUS on t reads nothing from s when t is in UP[s]; chains are read. With no FX run, UP is zeroed. Route words: 79 at 0x200b46c0 (route.asm 1,530 B). Runner: a chain read on every block, a loop silent from its second block, bit for bit.
- FASCIA's, CONTOUR's, SPALL's and CONTACT's tables go over the link (`link_tables`, +0x14940..+0x15200). Each of the four waits for READY's magic like the other RIFT machines. DSP image 1,047,766 B unpacked.

*The guard: no more crushed hits*
- The guard (perc/guard.py), for the short-hit machines (SILT stamp 3, JUNCTION stamp 5, `SHORT_STAMPS`): a skipped block no longer clears the slot's strikes, so a hit that waits keeps its place; such a slot is stolen after `STEAL_SHORT` 3 skipped blocks, not let in and out block by block.
- A stolen or skipped short slot fades from its last sample over 32 samples (`LASTS`, 0x2E4F00: kept after every block the slot runs; a NaN or |x| >= 2 reads as 0) instead of a step to zero.
- The release review's G-B1 and G-B4: a SHORT slot's strikes are cleared after `FORGIVE` 64 blocks run in a row (`RUN`, `AT` = the block it last ran, beside `LASTS`), so a held SILT note survives three bad blocks far apart; a left-out block fades only when the slot ran the block before (else silence: no fade from an earlier note's sample). `skipped(short=True)` (G-C2); one stamp test in `gafters` (O1).
- `mnm_ages`: a KEPT_NOW strike on a JUNCTION or SILT slot keeps its age, so hits struck together keep the order they started in.
- `GUARD_LASTS_DM` (sixteen words below JUNCTION_METAL_L1) a zero span in the image; DSP image 1,045,562 B unpacked.
- Runner steps in the gate: `dcrush` (seven JUNCTION tracks, K2 and K3 SAFE, K3 LOOSE: no hit let in and out, at most one gap a hit; every fade starts at 31/32 of the last sample and ends at 0) and `dhold` (a held SILT note left out three times far apart plays on; three in a row, the control, stops it).

**Tests after flashing**
1. A HAT at its defaults: as v0.47.
2. Each HAT page 2 and 3 control turned through its travel: a big change each, the default the old hat.
3. HAT with PULS over 64 (a roll) and under 64 (an echo); MEM 127 on a 16th pattern: each hit different.
4. HAT with AVAL, SLEW and MORPH moved, then TYPE to CYMBAL RING 127, SNARE WIRE 127, CLAP REBD 127: each as its own (nothing of the hat's). HAT PULS 0 with OPEN 0: the echo heard.
5. CHORUS on T2 reading T1 (a synth), CHORUS on T3 reading T2: both heard (a chain). T2 and T3 set to each other: no runaway, silent.
6. Power on with a FASCIA pattern playing: FASCIA sounds once the link is up.
7. Seven or eight JUNCTION tracks with busy patterns (rolls, short DEC) on GUARD SAFE: when the DSP is short of time, hits drop whole or fade, none sounds crushed or crunchy.
8. The same with four SILT tracks playing chords.
9. One held SILT note under a busy pattern that overloads the DSP now and then: the note plays on.
10. GUARD OFF: as before (nothing held back).

**Known issues**
- A saved HAT with page 2 or 3 controls away from their defaults sounds different.
- Right after power-on, RIFT's machines (FASCIA, CONTOUR and SPALL now too) stay silent until their tables arrive.
- REC trigs (FLEX) shorten a take to the room left without a sign.
- SELECT UNUSED does not read Sound Pool sounds; a FLEX take on PLAY's first step starts about 4 ms late.

## v0.47 · PLUNK

- **File:** `RIFT_v0.47_PLUNK_OS1.11.syx` (`builds/v0.47-PLUNK/`)
- **sha256:** `5e7f7133c7d5173faa3faa2f79e249abfc3f632008fc2fcf575dac430a58e56e`
- **Gated:** 2026-12-05 03:32, `CLEARED TO FLASH`
- **Source:** `99fcca7` (this repository; frozen as `rc/v0.47`)

**Changes**
- JUNCTION CYMBAL, RING 97..127: the plunk (live.Hit's layer: six oscillators at TUNE's pitch and a 5.4x partial, a Q 6 band-pass at the pitch, one tick burst, decaying with DEC); `j_plunk` on the DSP, bit for bit in the tests and the runner. DSP image 1,043,910 B unpacked.
- Kept takes: once whole in RECORDED, a take moves from its library copy into `pool_room` (same slot; only its address and LIBID change) unless ASSIGN was answered NO (`smp_rec_fate` 2): then it is discarded from the pool (+Drive only, the box ON +DRIVE); undecided while TRIM..ASSIGN run; anything changed meanwhile stays (`smp_rl_kept`); a project switch stops a move. link16 recstore covers both (review F-B1, F-B2, F-C1, F-C2).
- The plunk follows the note (review F-B4): its pitch 330 Hz x 2^((TUNE-64)/24 + note semitones/12).
- CHORUS: SRC on a track in the route's SINK | PREV (an FX machine that ran this block or the one before) reads nothing (x 0); model, program and a runner case.
- JUNCTION's guard expectation by the layer's knob (the v0.46 review's F-B3): SNARE 91,000 / 97,000 over WIRE 96; CLAP 102,000 / 109,000 over REBD 64; CYMBAL 138,000 / 149,000 over RING 96.
- Emulator steps: `until:VA:N:HEX:MAXM`; `DNFW_EMU_EXACT=1` as a diagnostic.

*From v0.46 HANDS (gated, failed on a test-only fault, not released on its own)*
- JUNCTION SNARE, WIRE 97..127: a held-noise layer (HP 1.8 kHz, BP 5.2 kHz Q 0.9) with its own decay from DEC, in MET; bit-exact to `junction.live` in the runner.
- JUNCTION CLAP, REBD 65..127: up to four bursts (gains 0.75/0.9/0.8/1.0, spacing from CLMP), BP at 1150 Hz·2^((TUNE−64)/40), then the tail; bit-exact in the runner.
- JUNCTION's edge coefficients skipped once fixed (`fixc`), reset at each trig.
- MACHINE SEL: JUNCTION in its own group (6) after STRATA; one voice on pick (`_one_synth_mask` without it).
- SCATTER glyph: per-pixel thresholds and drift; recorder's `CUT n.nS` when the set length passes the free room; `rec_room` found again when a take ends (review F-B2).
- FASCIA's sanitizer back to v0.44's test of filter 6 alone and no a2f tag write (review F-C3); the gate's filter round trip 6..11 (F-C2).
- Out: ANALOG 2's filters (`glass.coldfire.ON` False: saved 6..10 load as Multi-Mode; no CALL from FASCIA's walk; their L1 room not loaded, DSP 1,042,784 B unpacked) and CONTACT (`LISTED` False).

**Tests after flashing**
1. JUNCTION CYMBAL: RING from 90 to 127 on a held pattern; the plunk past 96; TUNE moves its pitch, DEC its length.
2. Sample recording: record and keep a take, assign it to a track; it plays, and RECORDED on the +Drive holds it. Record and keep another, answer NO at ASSIGN: ON +DRIVE, and it is not in PROJECT RAM. A third: leave ASSIGN with [TRK]: it stays in the project. The recorder's free time stays the same after each kept take.
3. Two CHORUS tracks with each other as SRC: no runaway (each hears nothing from the other).
4. A busy JUNCTION pattern with plain snares and claps: no more drop-outs than v0.45.
5. Save, power off and on: the moved takes still play.
6. JUNCTION SNARE WIRE 97..127 and CLAP REBD 65..127 with CLMP: the noise and the hands; at 96 and 64 each sounds as on v0.45.

**Known issues**
- Saved CYMBAL RING over 96 gains the plunk; a CHORUS with another CHORUS as SRC is silent (route them instead).
- REC trigs (FLEX) shorten a take to the room left without a sign.
- Under a real overload the guard can still break up JUNCTION or SILT hits.
- Right after power-on, the sample machines, ORGAN, LIGATURE, STRATA, SILT, CHORUS and JUNCTION stay silent until their tables arrive.
- SELECT UNUSED does not read Sound Pool sounds; a FLEX take on PLAY's first step starts about 4 ms late.

## v0.45 · FILTERS

- **File:** `RIFT_v0.45_FILTERS_OS1.11.syx` (`builds/v0.45-FILTERS/`)
- **sha256:** `5352435a773827d00f505ccc66030e2e9cb27bdd314423f8ced0cb286036276f`
- **Gated:** 2026-12-04 05:30, `CLEARED TO FLASH`
- **Source:** `a9ea699` (this repository; frozen as `rc/v0.45`)

**Changes**
- **Five filter types** (6..10: A2 SVF, A2 Ladder, A2 OTA, A2 Diode, A2 MS-20): ANALOG 2's filters from w0ts's dn2-wishes (AGPL-3.0), the models from Optimist (GPL-3.0).
  - Two filters of the model in series over each voice slot, with an attack-decay envelope and key tracking on both cutoffs; Multi-Mode's pages with MODE, FRQ2, RES2 and MOD2 renamed.
  - The pass (a2f.asm) in L1 at 0x2E1000, its state at 0x2E4000, CALLed from FASCIA's walk's tail; bit-exact to its model in the runner.
  - Each slot admitted against LIMIT + P/8 by its model's bound (SVF 11k, LADR 9.5k, OTA 10k, DIOD 12k, MS20 11k cycles); a refused slot is silent for the block and marked for the CPU sign, its trig kept.
  - Changing a sound's filter onto 6..10 opens FRQ2 and zeroes RES2 (`glass_fset`).
  - Old saved types: RUBBER's 6 opens on A2 SVF, SHFT's 7 and GRAN's 8 on A2 Ladder and A2 OTA.
- The runner's sample machines' READY case (their tables cleared: silent, then sound once in).

**Tests after flashing**
1. A WaveTone track: FLTR to each of the five types; sweep FREQ and MODE; FRQ2 and RES2.
2. ENV up with short ATK and DEC: the envelope's sweep on each trig; KEY.T on a played line.
3. RES and RES2 high at a low level (loud: about +18 dB before the amp); send what it sounds like.
4. Sixteen tracks on A2 filters with a busy pattern: WORST in RIFT SETTINGS (FUNC held) stays above 0, or tracks drop out briefly.
5. A project with a sound saved on RUBBER (v0.24-v0.27): it opens on A2 SVF and sounds.
6. Save, power off and on: the filter types are kept; on stock they load as Multi-Mode.

**Known issues**
- Both resonances at 127 are about +18 dB before the amp.
- The FLTR page's picture is Multi-Mode's curve; MODE and MOD2 show numbers, not the bands' names.
- Every unit runs the pass's check every block even with no track on a filter (about 950 steps).
- Right after power-on, the sample machines, ORGAN, LIGATURE, STRATA, SILT, CHORUS and JUNCTION stay silent until their tables arrive.
- SELECT UNUSED does not read Sound Pool sounds; a FLEX take on PLAY's first step starts about 4 ms late.

## v0.44 · ROUTING

- **File:** `RIFT_v0.44_ROUTING_OS1.11.syx` (`builds/v0.44-ROUTING/`)
- **sha256:** `2945734048884d151622bb4cf406df501d6881d4fc3a9d33d3b8c9730c17a762`
- **Gated:** 2026-12-03 21:25, `CLEARED TO FLASH`
- **Source:** `41d27fc` (this repository; frozen as `rc/v0.44`)

**Changes**
- **Track routing** (kittito's ROUTE AUDIO TO, from his MnM FX and Routing fork, AGPL-3.0): SETUP (FUNC + FLTR), TRACK, ROUTE AUDIO TO...
  - A track feeds up to five others; a loop is refused (LOOP), a route the screen can't draw too (FULL).
  - A track routed to an FX machine's track (CONTACT, CHORUS) is added to that effect's source before its GAIN and goes silent on its own; its sends stay at its own levels.
  - A route to a track with no FX machine is kept and the screen says NO FX for a second.
  - The routes are saved with the project (one set), written to the +Drive about 2 s after a change.
- **JUNCTION HAT metal:** six square oscillators and white noise beside the network. METL (level), WOSH (noise), DISS (in CHIK's place: harmonic, the 808's metal, wide), OPEN and DEC (the ring).
  - Its words at a fixed L1 place (0x2E5000); the network rests on its own once its peak is under the floor, the metal rings on.
  - Each oscillator's increment held under 0.499 at the hit. EXPECT HAT 120,000.
  - Bit-exact to its model in the runner, a KICK unchanged.
- The sample machines' tables come over the link at power-on (behind READY), making room in the DSP image for the metal.
- `link_tables` refuses tables that reach the WIRE area.

**Tests after flashing**
1. ROUTE AUDIO TO: route a WaveTone track to a CONTACT track (with a note); hear it through CONTACT; route it back off.
2. Route to a track with no FX machine: NO FX shows; nothing changes in the sound.
3. Save the project, power off and on: the routes are kept.
4. JUNCTION HAT: METL and WOSH up; DISS through its range; OPEN from closed to open.
5. A HAT saved on v0.43: it plays with the metal; its CHIK value now sets DISS.
6. A sample machine track right after power-on: it sounds once the tables are in.

**Known issues**
- SRC on a routed FX track can close a loop the LOOP check cannot see; keep the gains low.
- A routed track's own per-track Overbridge stream still carries it.
- Right after power-on, the sample machines, ORGAN, LIGATURE, STRATA, SILT, CHORUS and JUNCTION stay silent until their tables arrive.
- On a busy pattern the guard leaves voices out.
- SELECT UNUSED does not read Sound Pool sounds; a FLEX take on PLAY's first step starts about 4 ms late.

## v0.43 · JUNCTION

- **File:** `RIFT_v0.43_JUNCTION_OS1.11.syx` (`builds/v0.43-JUNCTION/`)
- **sha256:** `169126ce7228ca7a8eeccf523e1bd9471955fdade3c5d211a552969026b8c595`
- **Gated:** 2026-12-03 12:14, `CLEARED TO FLASH`
- **Source:** `cb5c160` (this repository; frozen as `rc/v0.43`)

**Changes**
- **JUNCTION** (type 22) in DIGIDRUM's place: six drums (KICK, SNARE, HAT, CLAP, CYMBAL, TOM), each a charge network of 4 to 8 nodes and 5 to 12 junctions (a rotation per branch, a breakdown with hysteresis), struck by a raised-cosine pulse of charge.
  - Four pages: DRUM (TYPE TUNE PNCH DEC O1..O4), CIRCUIT (E1..E8, named by the type), CHARGE (QNTY POL PULS SLEW MORPH LAYER MEM DIFF), NETWORK (TOPO INJ JUNC PICK PITCH RAIL QUAL BEHV, latched at the trig).
  - On DIGIDRUM's records: an old DIGIDRUM track opens on the nearest type (its TYPE record), pages 1 and 2 as saved. SYN2 is ordered so DIGIDRUM's page-2 defaults are good JUNCTION settings.
  - Its tables (the knobs' records and the six networks) come over the link at power-on, as ORGAN's.
  - 45 animated control icons (charge, grow, scatter, degrade); MACHINE SEL's logo a transistor.
  - The voice is worked on in L1 for the block (copied from and back to its L2 home only while struck or sounding).
  - Bit-exact to its model in the runner (every type, random panels, two at once, a machine switch, a negative control).
  - The guard's floor 56,000 (KICK) and each type's own strike (rprof: KICK 48,872 .. CYMBAL 102,148, each a seventh over).
- **SPALL:** resonators A and B held under Q 700 (the pole radius no nearer 1 than pi w / 700): high, long rings shorter; dense particles no longer drive the soft clip (the owner's ask: "not so brittle and squealy and crunchy"). Bit-exact to its model.

**Tests after flashing**
1. JUNCTION: pick it; play each TYPE on its defaults; p-lock TYPE across a pattern (KICK, SNARE, HAT); turn each type's O1..O4 and page 2.
2. Page 4: TOPO, JUNC and PICK through their choices on a held pattern (they change at the next trig); QUAL ECO on a hat.
3. A DIGIDRUM project from v0.42: the track opens as JUNCTION on the nearest type.
4. A busy kit (four JUNCTION tracks, hats and cymbal) with RIFT SETTINGS' FUNC held: WORST stays above 0; send a photo if not.
5. SPALL: IMP with RING full and FRQA high (rings, not a squeal); DUST with a long RING and COUP up (no crunch).
6. Power-on with a JUNCTION track: it sounds once the tables are in.

**Known issues**
- A JUNCTION voice costs more than DIGIDRUM's did: a KICK about half a FASCIA voice, a CYMBAL about one. On a busy pattern the guard leaves voices out; QUAL ECO is lighter.
- Right after power-on, ORGAN, LIGATURE, STRATA, SILT, CHORUS and JUNCTION stay silent until their tables arrive (about a tenth of a second once the link runs).
- SELECT UNUSED does not read Sound Pool sounds; a FLEX take on PLAY's first step starts about 4 ms late.

## v0.42 · READOUT

- **File:** `RIFT_v0.42_READOUT_OS1.11.syx` (`builds/v0.42-READOUT/`)
- **sha256:** `1482f0a7531061d9c941febb6a0dba216e89c8ebb339ca718f7c91cdf57d8cbf`
- **Gated:** 2026-12-03 02:05, `CLEARED TO FLASH`
- **Source:** `59dc8eb` (this repository; frozen as `rc/v0.42`)

**Changes**
- **The DSP's timing on screen:** hold FUNC on RIFT SETTINGS: TRK (the track's heaviest voice) and LIMIT, ENTRY and WORST. Peaks are held while FUNC is held; a WORST below 0 is a frame's overrun.
- **Big chords no longer lose notes (G-B1):** a note the guard holds back is kept up to six blocks instead of one.
- **SILT (S-B1):** a note given a voice another machine used plays at once. A cleared-since-power-on bit a slot keeps the lines; before, the note waited 16 ms every time.
- **MOVE FOLDER and a new folder (C5):** the record is put back when the +Drive refuses the write.
- **From DN2 mk2 v0.79:** lighter idle frames; nothing of RIFT's over stock dialogs (SAVING and its message included); the SMP tag dropped; link 8's MOVE and MOVE FOLDER.
- **SILT's and CHORUS's tables** now arrive over the link.
- **CONTACT:** one voice a track, the newest note wins.
- **STRATA:** a note ends only once every partial has passed its attack.

**Tests after flashing**
1. A STRATA project from v0.41: it opens and sounds as before; a long SPRD note's late partials are not cut.
2. FASCIA at VOICES 6: a six-note chord on one step comes in whole (a note or two late at most).
3. A SILT track and a FASCIA track sharing voices: SILT notes start on time.
4. RIFT SETTINGS, hold FUNC while playing: the two lines move, WORST stays above 0 on an ordinary pattern. Send a photo if it doesn't.
5. SAVE PROJECT with the recorder open: the SAVING bar and its message are clean.

**Known issues**
- Right after power-on, ORGAN, LIGATURE, STRATA, SILT and CHORUS stay silent until their tables arrive (measured on the coupled emulator: under a tenth of a second once the link runs).
- Past what a frame holds, the guard still leaves voices out: some notes of a big heavy chord can go quiet after they start.
- The DSP program is nearly full (399 bytes free).
- SELECT UNUSED does not read Sound Pool sounds; a FLEX take on PLAY's first step starts about 4 ms late.

## v0.41 · STRATA

- **File:** `RIFT_v0.41_STRATA_OS1.11.syx` (`builds/v0.41-STRATA/`)
- **sha256:** `76c2ee388234d188fe2d067c3bb7cc04c71c718e3faeec47fb90dd5b11e9809d`
- **Gated:** 2026-12-02 15:30, `CLEARED TO FLASH`
- **Source:** `771fcbc` (this repository; frozen as `rc/v0.41`)

**Changes**
- **STRATA**, a synth machine (type 29, after SPALL): twelve partials that act on each other, on three pages (MATTER, SPECTRAL, TIME). It starts at one voice when picked. **Replaced by VESSEL in v0.42**: STRATA tracks open as FM Tone there.
- **The track strip on every page** of RIFT's synths (pattern, SYN and the track's number, the LEV bar); CONTACT and CHORUS read FX. The pages use the sample machines' grid.
- **FASCIA's crushed sound at three voices fixed:** a newly struck note is counted at its measured cost (FASCIA_FLOOR), LOOSE eases only notes already sounding; CONTOUR, SPALL and STRATA the same.
- **GUARD OFF can no longer run the frame over:** a newly struck FASCIA or STRATA note waits a block when its first block does not fit.
- **CONTACT and CHORUS walked first** under load.
- **The guard's other first-note costs measured again** (ORGAN, SILT, CONTOUR, SPALL, light DIGIDRUM drums 30k; SD VINTAGE, CP, CY 38k; LIGATURE 44k).
- **The CPU marker removed.**
- **ORGAN's BRTH** smooth inside each block and never gating to silence; ORGAN's output softly bounded.
- **ORGAN, CONTOUR, SPALL and STRATA voices end** about 43 ms after a released note falls silent.
- **LIGATURE waits for its tables** at power-on.

**Tests after flashing**
1. FASCIA on a track with VOICES 3, GUARD LOOSE: a three-note chord sounds clean (no crushed block).
2. GUARD OFF, the same chord: no dropout.
3. STRATA: pick it (starts at VOICES 1), turn SCAN and SETL; play a note and release it.
4. Each RIFT synth's pages: the strip at the left (pattern, SYN and track number, LEV) and the eight cells beside it.
5. ORGAN with BRTH and MIXT at full: no clipping, no gating.
6. Power-cycle with a LIGATURE track: its first note sounds right.

**Known issues**
- SELECT UNUSED does not read Sound Pool sounds.
- A FLEX take on PLAY's own first step starts about 4 ms late.
- STRATA costs about as much as FASCIA: two or three voices at once.
- A big chord of heavy machines past what a block holds can lose its last notes (fixed in v0.42: kept up to six blocks).

## v0.40 · LIGHT

- **File:** `RIFT_v0.40_LIGHT_OS1.11.syx` (`builds/v0.40-LIGHT/`)
- **sha256:** `a57abd39d56423bd5eecdbac905ae0227d4c82fe8a864d50e86fae19b78f1a42`
- **Gated:** 2026-12-01 12:35, `CLEARED TO FLASH`
- **Source:** `3898958` (this repository; frozen as `rc/v0.40`)

**Changes** (the speed pass, owner 2026-11-30: "it should break nothing and improve things significantly"). Every change is bit-exact: the machine's `test_*_program` against live.py, and the runner's parts, the DSP against that model.

- **FASCIA's mode loop in multifunction instructions**:
  - `dsl.par`: a multiply, an ALU op and a DM transfer in one instruction, reads before writes, with the PRM's operand classes asserted.
  - `dsl.loop_par`: the loop's 1 set once, a store in the decrement's own instruction.
  - `run_body`: 27 instructions a sample pair become 14 with input, 12 without.
  - Every form is one stock 1.11 itself uses.
- **L1 copies while a machine renders**, the voice words its sample loops read every sample:
  - DIGIDRUM's 121 words;
  - ORGAN's 64 words, with the ranks' I0 pointing at the copy;
  - FASCIA's two generators (80 words, in the coefficients' scratch `T`, before coeffs writes it).
- **The routines' return words** move to L1, at the free end of FASCIA's scratch span. Before, every routine call stored and reloaded one in L2.
- **ORGAN's wavetable loop**: its constants out of the loop, and the store in the count's instruction.
- **SILT's 132-word copies**: two words a turn.
- **LIGATURE's wiring kept as decoded** (`wc`, `wc_k`, `wc_ok`): rows are decoded again only when the slot or a word changed. New test: one word edited mid-note, then a slot change and back.
- **The sample machines' packed 16-bit read**: 3 words, not 4, on even frames.
- **FASCIA's STRIKE contact** draws no noise once its envelope is 0.
- **`rprof`, a probe and not a gate step** (QA, 2026-11-30):
  - `RPROF_NOHOOK` leaves the runner's own hooks' memory reads out. They were about 972 L2 a block each at FASCIA's entry and at the tail, counted as the DSP's until now.
  - `RPROF_HIST`, `RPROF_PCS` and `RPROF_DUMP` show L2 and DDR by routine and by PC.
  - rcost counts as before, which is conservative.

**Cost a block, ringing** (the unit's cost model, the runner's hooks left out; v0.39 → v0.40):

| Machine | v0.39 | v0.40 | |
|---|---|---|---|
| DIGIDRUM | 24,413 | 19,564 | -19.9 % |
| FASCIA | 75,259 | 65,070 | -13.5 % (strike 104,552 -> 94,210) |
| ORGAN | 21,325 | 18,801 | -11.8 % |
| SILT | 31,594 | 30,891 | -2.2 % |
| CONTOUR | 24,582 | 24,088 | -2.0 % |
| SPALL | 25,405 | 24,911 | -1.9 % |
| LIGATURE (a factory patch) | 32,019 | 31,738 | -0.9 % (a saved wiring: about -2 % more) |

(measured before the review's V-C4 and the I4 change, which add 2 instructions a sample pair to FASCIA with input and take LG's copy away without one)

**Known issues**
- FASCIA with three or more voices on GUARD LOOSE can glitch (a crushed sound): the guard expects a new FASCIA note at 45,000 cycles and it costs 95,000-113,000. Fixed in v0.41 (the floor after LOOSE's easing, FASCIA_FLOOR 108,000). Until then lock its track to 1-2 voices in VOICE SETUP.
- SELECT UNUSED does not read Sound Pool sounds (the v0.34 review's B6).
- A FLEX take on PLAY's own first step starts 3.7 to 4.3 ms late (K-B7).
- CONTOUR: N-B1 and N-B2 (the v0.38 review) are waiting for the owner's ear; N-B3 (a voice with no end).
- FASCIA: two LFO-sweep click checks (BEND on bow, FORM on bell) are marked known (v0.39). They are about the sound, waiting for the owner's ear.
- The guard's first-block floors still date from before the pass; FASCIA's (the default 60,000) is below its real strike, the cause of the crushed sound above. Re-measured in v0.41.

## v0.39 · HOLD

- **File:** `RIFT_v0.39_HOLD_OS1.11.syx` (`builds/v0.39-HOLD/`)
- **sha256:** `7c167f1885c3018c5e62c2a18667857056c945853f97b6d81999be5941e77e28`
- **Gated:** 2026-12-01 03:19, `CLEARED TO FLASH`
- **Source:** `c340094` (this repository; frozen as `rc/v0.39`)

**Changes**

- **FASCIA's loop bounded** (the v0.37 review's F-B1; the owner, 2026-11-30): at a block's end a body state past `SAT` (1e3) scales both bodies' y and d back to it (`live.py`, `program.py`), so a runaway loop never reaches `GUARD` and its cut. A voice so bounded fades at its track's note-off (the frame's mask 36: `OFF_WORD`), -60 dB in 0.3 s a sample at a time, ending at -80 dB. A voice never past `SAT` is bit for bit as before (the audition patches but the two that used to fault). `test_fascia_program`: the runaway bounded and faded to its end, and the init patch's note-off changing nothing, bit-exact; the runner's `fascia` part: the bound and the fade on the assembled code.
- **A refused list write owed** (the QA chat on the independent review's RIFT-007): power-on's case 6 and the fill no longer drop a refused write: `owe()` marks it dirty, counted, with its word, and the poll's back-off writes it; with a debt the power-on switches nothing and adopts nothing (the v0.39 review's H-A1). `pools` 10j, 10k.
- **One walk** (H-B2): the bound and the fault test share one walk of the modes (the largest |y| or |d| as bits), not two.

- **Hoists, bit-exact** (the deep review's OPT-01, 04, 06, 07, 08, 09): CONTOUR's surface by a tree of three tests (was eight), the feedback's product once, no drift sine at DRFT 0 (`live.py`: `dr` 0.0 there); LIGATURE's DUST rate coefficients and CDIV's 1 / -n once a block; SILT's pulse 1 / n and scale once a block. The runner's `contour`, `ligature`, `silt` parts and the unit tests, bit for bit.
- **The start-up animation out** (owner, 2026-11-30): `BOOTANIM False`; the image +392 to +31,096 bytes under the 2 MiB USB limit.

**Also in this release** (v0.38 TELL, built under this one and never released on its own; it held v0.36 ROOM and v0.37 SAY)

- **The lists' word** (the v0.37 review's Y-B3, Y-B2; the v0.38 review's T-B2, T-B3): `pools.c` `smp_pl_word()` and `smp_pl_say()`: PROJECT LIST NOT SAVED, NOT SWITCHED: RELOAD, LIST UNREAD: RESTART, shown two seconds in the browser's title when they change and when it opens. `pools` 10c, 10d, 10i read them.
- **No switch over a refusal** (the v0.38 review's T-A1, T-B1; the independent review's RIFT-007): a refused superblock write before the pool moved, or the old project's list refused at a LOAD, holds the switch as a refused read does: no adoption, the old pool and owner kept, the old list retried. `pools` 10f, 10h (with its control).
- **A refused list write backs off** (the v0.36 review's R-B4 ceiling): 2 s after the first refusal, doubling to 64 s; `pl_wr_held` counts refusals in a row. `pools` 10g to the eighth refusal.
- **VOICES between the one-voice synths** (the v0.36 review's M-C1): FASCIA, LIGATURE and DIGIDRUM keep the player's count from one to another (`WR_ONE_SYNTH`); the FX machines always start at one. `machines`: LIGATURE to DIGIDRUM keeps a 2, and a fact that it ran.
- **TRK + CLEAR on FLEX** (M-B1, T-C3): `fsc_cleared` calls `flex_fresh` (BUF 01, FLEX REC's settings) and `len_fresh` (LEN 120.00 on the fine sample machines). `flexcore` checks BUF, its own control BUF 04 before.
- The quick guide's VOICE SETUP line (M-C2).

*v0.38 TELL's own:*

(and v0.36 ROOM and v0.37 SAY, gated into v0.38:)

*v0.37 SAY:*

- **The browser's words** (the v0.36 review's R-B4, the v0.34 review's C8): `smp_page.c` shows PROJECT LIST NOT SAVED while `smp_pl_unsaved()`, and SELECT UNUSED's answer (NOTHING UNUSED, CAN'T TELL WHAT'S USED) for two seconds; redrawn when either comes or goes (`pools.c` `held()`, `rec_poll`; the v0.37 review's Y-B1); cleared at a project change (Y-B2).
- **A refused newer copy** (Y-A1): `list_read` answers -2 when the header or the newer copy's body is refused, never falling back to the older copy. `pools` 10e with its control.
- **Cases** 9c (a sector wrong once, right the next read), 10d (a refused list write: counted, held two seconds, then written; the clock moved in two steps), 10f (the word not carried across a LOAD).
- **SELECT UNUSED** keeps the player's ticks when nothing is found (Y-C6); LOADING's percent held at its highest (Y-C1).
- **Testers' handles** out of the public tree (Y-P1).

*v0.36 ROOM:*

- **A second read** (the v0.35 KEEP review's K-B6): a slot whose frames fail their sum is read once more in the same load (`link.c` `next_range`, `smp_pl_again`); `pools` case 9: two reads, two mismatches, still silent, still kept.
- **LOADING before the first load** (K-C5): `smp_page.c` `waveform` while `smp_booted` is not 2.
- **A list write that fails** (K-P1) is tried again every two seconds (3,000 frames), counted in `smp_pl_wr_fails`, not on every pass.
- **A list the device refuses** (the v0.35 review's K-A1): `copy_read`/`list_read` answer -2 for a refused read and leave the list as it was; `apply` does not switch, the pool and its owner stay, the OS's slot does not adopt the pool; at power-on the pools are off for the session. `pools` 10c (the harness can refuse a read).
- **The list's sums** (R-B1): `snapshot()` keeps the list's sum for any slot with none of its own this load. A give-up inside a whole load reloads the pool (R-B2). LOADING while a switch runs or a retry is owed (R-C1).
- **The generated tables defined once** (`coldfire.one_copy`, `page.c` defines `WR_GEN_TABLES`): the C chunk 217,488 to 201,584 bytes; the image +796 to +1,200 under the 2 MiB USB limit.

- **The harness** (gate only): `emu_waverider_menu.py`'s refused-read set no longer clashes with `slicebusy`'s own count (v0.36's laptop gate failed at SLICE on it).

**Known issues**

- SELECT UNUSED does not read Sound Pool sounds (the v0.34 review's B6).
- A FLEX take on PLAY's own first step starts 3.7 to 4.3 ms late (K-B7).
- CONTOUR: N-B1, N-B2 (the v0.38 review), waiting for the owner's ear; N-B3 (a voice with no end).

## v0.35 · KEEP

- **File:** `RIFT_v0.35_KEEP_OS1.11.syx` (`builds/v0.35-KEEP/`)
- **sha256:** `fae31f5ebc1cf6b7e17c7100a45a7a8806c1226e310d0b7286e69cb21017e83c`
- **Gated:** 2026-11-30 07:19, `CLEARED TO FLASH`
- **Source:** `065ba3a` (this repository; frozen as `rc/v0.35`)

**Changes**

- **A slot whose frames fail their sum is kept** (the v0.34 STEADY review's S-B7): `pools.c` no longer calls `smp_pl_bad_fix`; the slot stays out of the DSP's directory this load (silent, never wrong), its page says NOT LOADED, and the next load reads it again. `pools` case 9 and 10b.
- **NOT LOADED for a named slot without its frames** (S-B6's screen half), `smp_page.c` `waveform`.
- **The load tried again** (S-B6; the KEEP review's K-B4, K-B5): seven failed tries stop the link; ten seconds on (15,000 periods), with no take recording and no project switch running, the push that failed is sent again (settings, wiring, a slice table) or, inside a whole load, the whole load; at most three times a power-on. `link16-dead`: nothing before ten seconds, one load again.
- **A marked slot keeps its list's sum** (K-B2): the list written again does not lose it, so frames that changed play silent, never as a wrong sample; and the power-on load checks the sums against the owner's list as a switch's load does (`pools` 9b).
- **CONTOUR's rescue, tighter** (K-B1): z within 2^-20 for 512 samples (it took slow moving orbits at RATIO 0 with 2^-12 / 256).
- **The browser's +Drive state** (the v0.34 review's C7): NOT READABLE (the device refused), NOT READ YET, EMPTY.
- **Gate:** `bootpoison` (boot from reset with 0x46000000..0x48000000 full of seeded random bytes, stock the same way), from DN2 mk2 v0.77; the flexlag harness presses PLAY period by period; CONTOUR's bend across B3 held to the model (S-C3).
- Tester handles out of comments and docs.

**Known issues**

- A FLEX take on PLAY's own first step starts 3.7 to 4.3 ms after the step's note (DN2 mk2's `flexlag0` measures it; not yet a gate step here).
- The USB image has under 1 KB (796 bytes) of the 2 MiB left.

## v0.34 · STEADY

- **File:** `RIFT_v0.34_STEADY_OS1.11.syx` (`builds/v0.34-STEADY/`)
- **sha256:** `1960d1407c9dc84aeebe239433c0a08d3d1d66628ba648080edbef5df1999c66`
- **Gated:** 2026-11-30 00:20, `CLEARED TO FLASH`
- **Source:** `ac7ad33` (this repository; frozen as `rc/v0.34`)

**Changes**

- **CONTOUR's rescue** (the review's S-B1): at or below B3 a voice whose z stands still (within 2^-12 for 256 samples) takes the centred feedback for the rest of its note; a moving orbit is v0.30's sample for sample (the owner's reference patch identical, test); the DSP equals the model through a rescue.
- **CONTOUR's FDBK knob** (`contour.live.fdbk_value`, the DSP alike): knob 0..6 are v0.33's value exactly, 7..127 a straight line to v0.33's 64. Tests: 0..6 sample-exact on the owner's reference patch, the line rising to 64.
- **SMEAR keeps a struck note** (the v0.33 re-cut review's R-B3): `smear/stage.py`'s own leave-out sets KEPT, never for a note struck again already (KEPT_NOW). Runner `guardmark`: SMEAR KEPT.
- **ASSIGN asks first** (R-B7): a track whose machine is not a sample machine is replaced (ONESHOT) only on a second press of the same [TRIG]; the first shows REPLACE TRK n'S MACHINE?. `recflow` presses it twice.
- **The [+]/[-] combo's hold** (R-B5): the first key held 120 ms (180 frames); the settings step's quick-roll control.
- **The review's items** (`docs/qa/TAKEN-v0.34.md`): [YES] confirms ASSIGN's question, its two lines 23 characters at most; the combo also decided in the poll (both keys down 120 ms); recflow checks the first press only asks; settings' controls move the frame counter (60+60 and 179 shut, 180 and 300 open); tester handles out of comments and docs.
- **From DN2 mk2 v0.77 LIGHTER:** the slide smoother returns at once with no slide running; MUTE SRC's idle skip (RIFT v0.31) keeps each track's LEVEL for the RECORDER's TRK takes (`flexcore`: LEVEL 50, then 90).
- **Gate:** mixcut's K3 LOOSE check for v0.35's rule (two of three heard in 14 of the last 16 blocks); `test_fair_turns`' control with turns switched on.

**Known issues**

- CONTOUR: at C2 with FDBK 80 to 127 four surfaces can still go quiet after a rescue.
- CONTOUR: a sound saved with FDBK above 6 plays with less feedback than before (the knob's new line).
- An EDGE patch at its defaults can still stall with FDBK below B3 (the feedback math there is kept exactly).
- The DSP program has about 4.5 KB of its 1 MiB left, and the USB image about 1.1 KB.

## v0.33 · CHORUS

- **File:** `RIFT_v0.33_CHORUS_OS1.11.syx` (`builds/v0.33-CHORUS/`)
- **sha256:** `9102596d07795180dcd0f56ef2e154bade9191c6e71f345b68d4a7ff426b9ad3`
- **Gated:** 2026-11-29 17:42, `CLEARED TO FLASH`
- **Source:** `5b04135` (this repository; frozen as `rc/v0.33`)

**Changes**

- **CONTOUR's feedback, centred above B3** (2026-11-29, render D of four). `contour.live.CENTRED`: at or below IXREF (B3) every sample is v0.30's; above it the orbit's phases are pushed by FDBK × (z − zm), zm a one-pole mean of z whose coefficient is ix/8 (about eight cycles, so it transposes), one step a sample, the feedback scaled by ix/IXREF. The v0.20..v0.32 model (2 or 4 steps above B3) stays behind `CENTRED = False`. Tests: no surface silent above B3 at FDBK 4 and 127 (negative control: the kept model on EDGE); the reference patch (EDGE, FDBK 4, RATIO 95, FM 89, SIZX 53, SIZY 47, ROT 126, DRFT 18, MORPH 78, WARP 119, FOLD 58) sample for sample v0.30's at C2..B3. The guard's CONTOUR expectation (CTR_MID/CTR_PEAK) goes with the extra steps.
- **The note kept a block** (the v0.32 review's B2). `guard.KEPT` (0x2DE140): a slot left out on its struck block has its bit kept; `keep_triggers` ORs it into the frame's note-on word at the next entry. Runner `guardmark`'s KEPT case (the same sound one block late) and its control.
- **The recorder** (the v0.35 review's B4..B6). A recorder trig's take and its planned room at the pattern's scale (`frames_a_scaled_step`); R.LEN's floor 1,536 frames with its own refusal word (5, TOO SHORT); the RECORDER's line the take's own store's answer (`smp_rs_for`, SAVING until it ends; the queue full answered NOT SAVED). `rectext` draws the two new states.
- **CHORUS TRIG owed** (the v0.35 review's B3): a note on a track's silent slot owes the restart to the next render (room word 15). The two-slot test expects it; a TRIG OFF control.
- **Room**: LIGATURE's noise, source and TRIG rows by loops (471 instructions); the DSP upload has 5,013 bytes to spare.
- **[+] and [−] together** (owner, 2026-11-29). Holding one transpose key and pressing the other opens the +Drive menu with SETTINGS selected (YES: RIFT SETTINGS). The settings step presses them as one wire chord and checks it, with [+] alone as the control.
- **Once a block a track** (the v0.33/v0.34 reviews' B1). CHORUS keeps the block it last rendered (`block_count.asm`'s counter, `0x2DE118`) in its track room's word 14; CONTACT keeps its in `CONTACT_RB_DDR` (16 words). A second slot of the track on the same block (the old slot walked first on a new note's block) is silent. The new note's TRIG restart is lost on that one block. Unit tests: two slots, one chorus a block.
- **The line cleared after a gap** (v0.33's B3). When CHORUS renders again after one or more blocks unrendered, its line is cleared first (the state kept). `live.clear_line` matches. Unit test: a gap of 5 blocks. After the v0.35 review's B1, only on a note's block: a voice the guard left out for one block keeps its line (unit test).
- **DELETE/UNLOAD's question** (v0.34's B5). When ticks decide, it reads "<verb> n" / "SELECTED?". The screen was checked on the multisel step.
- **No turns** (owner: the clean stop). `perc.guard.FAIR_TURNS = False`: v0.34's turns (never released) are kept behind the switch. Under overload the last voice in the order waits and is stolen after `STEAL_AT` blocks in a row; the rest play whole. v0.34's runner `guardmark` step (CPU mark exact; the steal in a row and its control) and `test_fair_turns` hold this.
- **Room** (v0.33's C5). Kittito's chorus skips its WID block in mono: 254 B of DSP upload back. His GOLD and mono-equals-stereo-left still hold.
- **rcost** adds a heavy CHORUS case.
- **The block counter** is one word everywhere (`dsp.BLOCKS_DM`, a test; the v0.35 review's C3).
- **CHORUS** (type 28, kind 24; MACHINE SEL's FX section after CONTACT, its own logo with FX). It is kittito's port of the Monomachine's CHORUS (`dnfw.mfx2.chorus`, from his DN2mod line v0.646, used with his permission), run in FASCIA's walk.
  - Source and GAIN are CONTACT's. Kittito's cells are DEL, DEP, SPD, MIX, FB, WID 127 (mono), LP, INP 64. Then × LEV.
  - Each track's room (`CHORUS_DDR + 0x4400 t`, the Machinedrum's former room) holds 16 state words and the 4100-word line. All of it is zeroed on the track's first block: a NaN left in that DDR would reach the feedback's lowpass and stay.
  - Kittito's start-up fade is kept: the wet is muted for 128 MnM blocks, about 43 ms.
  - TRIG ON restarts the sweep on each note.
  - One change to his code: the voices' LFO pointer moved from I3 to I4. FASCIA's walk never post-modifies I0, I3 or I5, because their L may be circular on the unit. The arithmetic is unchanged, and his GOLD sha256s still reproduce.
  - About 12,000 instructions a block for one sounding voice.
  - From the release review: CONTACT and CHORUS start at VOICES 1 when picked, so a retrigger takes the track's one voice and two slots never run one chorus in a block (B1). The room is set up afresh when the feedback low pass goes non-finite or past 2, so a NaN no longer leaves the track silent until power-off (B2).
  - At × 0 (GAIN OFF, its own track) the source is not read: +0 goes into the chorus, as in CONTACT (a NaN × 0 is NaN).
- **Room.**
  - LIGATURE's six modes' coefficients are now one routine, called twelve times.
  - SILT's players are copied by runs in a loop, through I1. The first version of this used I3, and `test_the_program_emits` caught it.
  - Both are bit-exact. The DSP program is 1,047,218 of 1,048,575 bytes.
  - The pages' `wr_count` branch became `.w`.
- **Gate:**
  - The runner's `chorus` step: bit-exact to the model and to `live.Voice` on every source and gain, SRC T2 beside FASCIA, every knob moving, TRIG ON and OFF, its own track, the start-up fade as it is (70 blocks), NaN/inf/1e30 input, and beside fifteen FASCIA voices.
  - The ColdFire `chorus` step and the logos step's CHORUS.
  - `test_chorus_program` (22 cases, kittito's GOLD hashes among them).

**Tests**

1. CHORUS, SRC T1, a pad on track 1, a held note on the CHORUS track: the chorus beside the dry pad.
2. DEP and SPD up: a wide wobble. FB up: a metallic edge. LP down: a darker feedback.
3. TRIG ON: every note's sweep starts alike. OFF: it runs free.
4. SRC IN with an external synth.

**Known issues**

- Mono: spread it with the track's PAN and the stock FX sends.
- The DSP program has about 5 KB of its 1 MiB left, and the USB image about 1.6 KB.
- CONTOUR: above B3 a sound made with FDBK up before v0.33 sounds different (the feedback model changed on purpose); at or below B3, or with FDBK 0, it is unchanged. An EDGE patch at its defaults can still stall with FDBK below B3.

## v0.32 · HOLD

- **File:** `RIFT_v0.32_HOLD_OS1.11.syx` (`builds/v0.32-HOLD/`)
- **sha256:** `fc32c376458e3dcc0241f503e5d7fd0270ccc96c524aad0e909713494ab07a13`
- **Gated:** 2026-11-29 10:49, `CLEARED TO FLASH`
- **Source:** `7f09d08` (this repository; frozen as `rc/v0.32`)

**Changes**

- **The guard keeps notes.** A voice left out is stolen (silent until its next note) only after `STEAL_AT` = 64 blocks left out in one note (about 43 ms), not the second (`steal_at=2` in every FASCIA-walk machine since v0.27). That was the cause of the owner's two reports: one FASCIA hit cut a SILT line out for the rest of its note, and CONTOUR with FDBK past 2 cut out every RIFT voice. With FDBK on, CONTOUR's expected cost (`CTR_PEAK`) left the walk's other voices out for two blocks, and that was enough to steal them. This was not a DSP crash. The runner's new `mixcut` reproduces it: at three times the instructions on SAFE, CONTOUR went silent from FASCIA's strike to the end. Now the voices take turns and come back.
- **Its cost easing is bounded.** A left-out voice's expected cost is eased by a quarter for its first `EASE_AT` = 2 strikes in a note only. Without the bound, a voice left out again and again was expected to cost almost nothing, was let in on that guess, and ran the frame to 0.96 of its length (the runner's fstress B). Now it is 0.56.
- **The CPU mark** lights only for a left-out slot whose last cost was `AUDIBLE_COST` = 8,000 cycles or more, that is, a voice with sound to make. Before, idle slots lit it, so it showed constantly even on LOOSE.
- **From the release review** (`docs/qa/TAKEN-v0.32.md`):
  - **The sanitizer covers CONTACT** (B1). FASCIA's walk zeroes a block that holds a non-finite sample or one past 64 (and resets the voice) on types 18 up to the walk's last, now `max(dsp.FASCIA_TYPES)`. CONTACT's 27 was outside it, so an FX track's runaway or NaN reached the stock filter, sends and master.
  - **The CPU mark for a new note left out** (B2). It also lights when the slot's trigger bit is set that block. Such a note is lost whole, so this is the drop a player hears most.
  - **VOICES back to DYN** (B3) when MACHINE SEL leaves FASCIA, LIGATURE or DIGIDRUM for another machine, if VOICES is still 1. A count the player set stays.
  - **CONTACT's source at × 0 is not read.** With GAIN OFF, LEV 0 or its own track, the source is not read and the output is +0. A NaN × 0 is NaN, and with the sanitizer now over CONTACT, a NaN in its own track's block made the gate's model and the DSP disagree. It is now silent, as intended.
  - **Strikes in a row** (B4). A block the voice runs clears its strikes, so the 64 are 43 ms left out in a row, not 64 scattered blocks over a long note.
- **Gate:** flexcore's Monomachine TUNE checks run only while MACHINE SEL offers a Monomachine machine; in RIFT, record 240's text is checked stock's on every kind (v0.31's laptop gate failed there). The runner's `mixcut` step (SILT on t0, FASCIA struck on t1, CONTOUR on t2 with FDBK stepped 0, 2, 3, 5, 10, 40; K1 and K3, SAFE and LOOSE). Each block returns finite. At K1 nothing is left out. At K3 on SAFE, every machine is heard again in the last 16 blocks.

**Tests**

1. The owner's pattern: SILT playing single notes over 4 bars, then a FASCIA sound played on top. SILT keeps playing.
2. CONTOUR with FDBK at 3, 10 and 40 beside other RIFT tracks: all of them keep sounding.
3. Pick FASCIA, then FM TONE on the same track: VOICE SETUP shows DYN again.
4. With nothing left out, the CPU mark stays dark. A heavy patch stack lights it only while a sounding voice is being left out.

**Known issues**

- Under a load far past the DSP's capacity (the runner's K3 on LOOSE), the voice last in the order can stay left out until the load drops. It is no longer stolen, but it is not heard either. Fair turns for it are planned (v0.34).
- The DSP program has about 1.5 KB of its 1 MiB left.

## v0.30 · LEAN

- **File:** `RIFT_v0.30_LEAN_OS1.11.syx` (`builds/v0.30-LEAN/`)
- **sha256:** `0aab3b435fc5eb6057eb0abce6f9f633efc368163cc4aca3966864a3948bad86`
- **Gated:** 2026-11-28 12:17, `CLEARED TO FLASH`
- **Source:** `01e7a03` (this repository; frozen as `rc/v0.30`)

**Changes**

- **RIFT SETTINGS: the GUARD** (owner, 2026-11-28: "i want an option to lessen or remove it for users"). +DRIVE, [RIGHT], SETTINGS: SAFE / LOOSE / OFF, kept in the settings sector beside DIRECT JUMP (flags bits 1..2). link.c's K_SETS sends `SETS_MAGIC` and the mode to the WIRE area's end (`SETS_AREA`) at power-on, a project's load and each change; `guard.mode_read` takes them once a frame (no magic, or a mode not 1 or 2: SAFE) and `mode()` scales each voice's expected cost (LOOSE x 3/4, OFF 0; the limit itself kept). Gate steps settings (24 checks) and gmode (SAFE bit for bit with no words, a wrong magic or a 3; LOOSE and OFF leave out fewer voices struck together; OFF ends inside the frame).
- **DIGIDRUM's first notes** (a tester: drops right after loading it). The walk's seven machines share each slot's cost word, so a slot switched from a heavy FASCIA patch was expected to cost FASCIA's last cost. Each cost word now carries its machine's stamp above bit 24; another machine's (or garbage) reads as none. gmode: a cost DIGIDRUM measured leaves out more voices than FASCIA's or garbage, which act alike.
- TRK_ROUTE's emitter in `smear/route.py`, numpy-free (the ColdFire emulator's venv: the first laptop gate of v0.30 stopped at the slides step).
- **Leaner ISR hooks** (a tester: the interrupt's work "even when not enabled"). MUTE SRC finds the FLEX tracks in one pass and returns with none; `smp_mod_apply`'s three passes visit only the frame's sample and FLEX voices. emu_cf_profile, 60 periods stopped: our code 2,850 -> 1,747 instructions a period; the ISR 20,550 -> 19,513 units (stock 18,793).
- **Cheaper UI polls.** `smp_skipped_any` reads the newest skip's stamp (589 -> 11 instructions a period); `smp_status` reuses its period's verdict.
- **Keys first.** A UI pass that received a key or knob item skips RIFT's polls and redraw requests (at most 8 passes running), so a burst of keys drains first, as on stock. Gate step keystream.
- **FLEX takes on their step**, from DN2 mk2 v0.76: a recorder trig starts its take a tick less 2 ms after the step changes, at once on PLAY's first step. Gate step flexlag.
- **FLEX buffer waveform** on a sample machine's page 2 (SAMP B1..B8), filled while the take records.
- **SMEAR mono as a rule on state** (QA B1): a chord's notes on one block keep one voice.
- **SLICE and GRID, one voice a track**, as the DT2's (the owner: SLICE lagging "a step behind", a slice not making its sound). Measured (emu_coupled_slicelag): each slice-locked trig reached the DSP on its own block, but on a fresh voice, with the previous slice ringing under it. A SLICE or GRID note now stamps its track (`OWNER`, `RELATCH` word 3); every other SLICE/GRID voice of that track with an older stamp from an earlier block fades out over its next block (the retrigger's fade) and ends. Notes on one block (a chord) all sound. Runner case `_slice_one_voice` (one track, and two tracks as the control); `SMP_L2_SPAN` 0x7000.
- **SMEAR SPD -4.00..+4.00 even**, every half reached (`smear/live.py _speed`, `fmt.c f_spd`).
- **TEMPO + YES** on a SLICE or GRID track is stock's (gate step tempoyes).
- DIGIDRUM's heavy records 41..100 (QA C4).

**Tests**

1. RIFT SETTINGS: +DRIVE, RIGHT, SETTINGS: GUARD LOOSE on a heavy FASCIA patch: fewer drop-outs; OFF: the most voices, crackle when full. A power cycle keeps it.
2. DIGIDRUM loaded on a track that played FASCIA: its first notes sound.
3. Live recording (REC + PLAY) with many trig keys at once: time kept, every key lands.
4. FLEX: a recorder trig's take plays on the step.
5. SAMP B1 after a take: page 2 shows the waveform.
6. SMEAR: a chord trig plays one voice; SPD reaches exactly 2.00 and -4.00.
7. SLICE with a different slice locked on every step, long AMP decay: only that step's slice plays; a keyboard chord of slices still sounds whole.

**Known issues**

- One report (v0.27) of FASCIA silent until its patch was cleared, the CPU marker showing with one note. Not reproduced in the model.
- CONTOUR above B4 with FDBK costs about 82,000 cycles a voice.

## v0.29 · MONO

- **File:** `RIFT_v0.29_MONO_OS1.11.syx` (`builds/v0.29-MONO/`)
- **sha256:** `7ce19eb6a5a8cd3ca2103bd22f5ca4e04d292a9375f9dda6404dc146778416bf`
- **Gated:** 2026-11-28 00:45, `CLEARED TO FLASH`
- **Source:** `073a80f` (this repository; frozen as `rc/v0.29`)

**Changes**

- **SMEAR mono** (owner, 2026-11-26: "we should limit smear to one voice ... elegantly"). `smear/stage.py` `MONO`: at a note on a track, every other SMEAR voice on the same track (TRK_ROUTE) fades out over the block (31/32 down to 0 in 1/32 steps) and its sampler voice is freed. The runner's smear step: two voices on one track (the first silent after the second note, the second sounding) and its control (two tracks, both sounding).
- **SMEAR STRT and SIZE fine, 0.00..120.00** (a tester: 121..127 gave odd loop lengths). SIZE rides LEN's record and is read against 120, but SMEAR kept WaveTone's coarse 0..127: 121..127 scaled to 128..134 and read past SMEAR's 128-entry SQ table. `fmt.c smp_fine_mask` gives the WERP kind STRT and LEN; the DSP caps both at 127 (`sampler/program.py`), so a project saved above 120 plays the whole loop. fineswap's type 9 now fine.
- **DIGIDRUM's guard by drum type** (a tester: a default kick beside SPALL dropped out most of the time). Measured (rprof, heaviest block): BD 27,977, SD BASIC 25,046, SD VINTAGE 48,798, CP 39,751, CY 39,711, PC 23,132; v0.28 reserved 60,000 for every hit. Now LIGHT_FLOOR (36,000), and 62,000 on a trigger block of SD VINTAGE, CP or CY (`digidrum/program.py guard_expect`).
- **The plate's short lines in L2** (`mverb L2_LINES`, SMEAR's unused VOC lane): bit-exact, 26,575 cycles a block.
- RUBBER's page code compiled out (505 bytes back); the ship gate's digidrum step checks O1..O4's names on CP VINTAGE too; the runner's gstress (16 ONESHOT voices retriggered together).
- pvmix's room 744 bytes (smp.asm keeps 86 spare; 88 bytes of NOPs after pvmix's last jump for the branch rule).

**Tests**

1. SMEAR: two overlapping notes on one track: the first fades, the second takes over; no pile-up, no click.
2. SMEAR SIZE: 120.00 is the whole loop and the top.
3. DIGIDRUM kick next to SPALL / ORGAN / CONTOUR: fewer drop-outs.
4. The plate: unchanged sound.

**Known issues**

- One report (v0.27) of FASCIA silent until its patch was cleared, the CPU marker showing with one note: a heavy patch near the DSP's free time on the unit. Not reproduced in the model.
- CONTOUR above B4 with FDBK costs about 82,000 cycles a voice.

## v0.28 · STABLE

- **File:** `RIFT_v0.28_STABLE_OS1.11.syx` (`builds/v0.28-STABLE/`)
- **sha256:** `9572904e77e176be3afdf2d177ce633821ece199c0eeac80693f8aca6a53c5e6`
- **Gated:** 2026-11-26 20:42, `CLEARED TO FLASH`
- **Source:** `9b5e2c3` (this repository; frozen as `rc/v0.28`)

**Changes**

- **RUBBER pulled** (owner, 2026-11-26, from the Discord reports: voices going quiet, crackle on FM Tone, drop-outs in an empty project). `glass/coldfire.py` `ON = False`: no GLASS chunk, no guard, no walk slot; a saved RUBBER sound loads as Multi-Mode. Unit test `test_rubber_pulled`; the runner's glass step checks FASCIA's output with RUBBER gone. Its code is kept for a slimmed return.
- **The sample machines' time guard as RIFT's machines'** (two testers' reports: sample voices dropping out with time free). Expected cost = last block's x 1.25; `SMP_FLOOR` 64,000 only on the block that triggers the voice (a retrigger renders twice). Measured: ONESHOT/REPITCH/SLICE about 30,000, STRETCH 12,000.
- **SMEAR** (a tester: cut-outs after 30 to 50 s): its sampler glue (`SMEAR_GLUE` 6,000) is never stopped by the left-out-twice rule, the render guard's floor is `SMR_FLOOR` 74,000 on a trigger block (GRN measured at 70,438), and a skip sets SKIPMASK (QA `qa/v0.27-smear-guard`, ported by hand; `docs/qa/TAKEN-v0.28.md`).
- **CONTOUR**: its expectation by pitch (`CTR_PEAK` 88,000, `CTR_MID` 48,000) on every block while FDBK is up, so FDBK raised mid-note is covered (QA).
- **The master plate**: `mverb.program.FAST` (registers for the write index, `sample_fast`), bit-exact with the kept loop (`FAST = False`, `test_the_kept_loop_still_matches`): 43,263 -> 28,581 cycles a block. Tail shortened (owner: `GDEC_SPAN` 0.87, `GDEC_MAX` 0.97; DEC 127 about 42 s -> 32 s).
- **DIGIDRUM**: O1..O4 and the LFO destination names follow TYPE (`dgd_own_long`); gate step `digidrum` checks them on CP VINTAGE.
- **Pages**: a choice's word scrolls in (`ln_anim`), `rclear` clears by words.
- **Manual and quick guide**: FLEX REC / the recorder is [FUNC] + [UNISON].
- RIFT's `perc_limit` skips the RESERVE walk (no RESERVE machines in RIFT).
- The runner: rprof cases for every sample machine, SMEAR's three modes, CONTOUR's steps, the plate; `gstress` (16 ONESHOT tracks retriggered every fourth block on a K=3 clock: every block returns, our end under 0.8 of the frame, at least six heard); flexlevel's ratio check as DN2 mk2's (dac720c).

**Tests**

1. A busy project with sample tracks and SMEAR: fewer drop-outs, the CPU marker rarer; SMEAR held for a minute keeps sounding.
2. CONTOUR: raise FDBK while a note is held.
3. The plate: the same character, a shorter tail at high DEC.
4. DIGIDRUM: O1..O4 on each TYPE, named in the header.
5. A project that used RUBBER: those tracks Multi-Mode.

**Known issues**

- SMEAR is still polyphonic: many held notes on one track can still pile up (v0.29: one voice per track).
- A sample machine on a FLEX buffer (B1..B8) shows the buffer's name on page 2, not its waveform (v0.30).
- CONTOUR above B4 with FDBK costs about 82,000 cycles a voice.

## v0.27 · FLOW

- **File:** `RIFT_v0.27_FLOW_OS1.11.syx` (`builds/v0.27-FLOW/`)
- **sha256:** `3b987e6ceadef1ccd3e82578c846b58211c475becafc061d1fe956d48c6ae4c1`
- **Gated:** 2026-11-26, `CLEARED TO FLASH`
- **Source:** `3118908` (this repository)

**Changes**

- **The time guard's floor only on a trigger block** (owner, 2026-11-25: CPU shown most of the time on SPALL, a static CPU on ORGAN, nothing heard). `perc.guard.around` expected every slot of FASCIA's walk to cost at least 60,000 cycles on every block. A slot with no note costs about 900 to 2,600 instructions and an ORGAN or SPALL voice under 30,000, so the walk's last slots were left out (silent already) and flagged with time free, and sounding voices were struck and stolen early. Now: last cost x 1.25, at least 12,000; on a block that triggers the slot at least 60,000 (ORGAN, CONTOUR, SPALL: 36,000, from their heaviest measured blocks). Emit only; the runner's fkeep (the clock made to move): 93 voices left out where 244 were on the melody, 13 where 151 on REUSE.
- **CONTOUR's reserve by the note, on the trigger block only** (owner, 2026-11-25: "contour is having a very hard time playing more than 1 voice"). Every voice with FDBK up was expected to cost CTR_PEAK (110,000) on every block. Measured: 25,400 at 1 step, 44,600 at 2 (B3 to B4), 82,000 at 4 (above B4). Now CTR_PEAK or CTR_MID (64,000) only on the block that triggers the voice, by the frame's note and TUNE (never under the voice's own pitch); otherwise its last cost x 1.25.
- **FASCIA's walk shares the guard's code**: the test before a voice, the cost after it and the left-out path are one copy each for the seven machines. The DSP program 2 KB smaller (1,046,624 of 1,048,575 bytes unpacked).
- **From DN2 mk2:** the live-record lag fix (v0.74, 8a00762), FLEX takes following the source track's LEVEL (v0.75, a3cd8d2, merged with RIFT's BUS source), the arp on MIDI tracks (v0.67, upstream Angel Linares), ARP OFS IN SCALE and in-key transpose (v0.70, upstream w-winter, AGPL-3.0, THIRD-PARTY.md), the coupled thres harness's wait (941aaed, b02a0b3). Gate steps `midiarp` and `inkey`.
- The master plate's hot state in L1 for the block.
- The runner's `rprof` probe (not a gate step): each machine's cost with no note, struck and ringing.
- No machine's sound, UI or saved data changed.

**Tests**

1. SPALL alone, ORGAN alone: no CPU marker.
2. Two or three CONTOUR tracks, FDBK up, notes below B3, B3 to B4, above B4.
3. A project that showed CPU before: fewer drop-outs; FUNC held shows the load.
4. Live recording: no lag (DN2 mk2 v0.74's test).
5. FLEX: a take with the source track's LEVEL lowered follows it.
6. The arp on a MIDI track.
7. ARP OFS IN SCALE on (SETTINGS > PERSONALIZE): offsets in scale degrees. [KEYBOARD] + [FUNC] + [+]/[-]: transpose in key.

**Known issues**

- CONTOUR above B4 with FDBK costs about 82,000 cycles a voice (four steps a sample): three such voices beside a busy project can still run out of time.
- PERFORM and the extra project RAM banks from DN2 mk2 are not in: the image has about 800 bytes spare.

## v0.26 · VOC

- **File:** `RIFT_v0.26_VOC_OS1.11.syx` (`builds/v0.26-VOC/`)
- **sha256:** `b83513d37aed76ff973a43942853a6ef23cad65fa66ce4531927ea0e89ef65df`
- **Gated:** 2026-11-25, `CLEARED TO FLASH`
- **Source:** `0ae025b` (this repository); the patcher's bundle is from the commit after it (an import moved so the browser's build needs no numpy), which rebuilds this file byte for byte

**Changes**

- **CONTOUR's FDBK back to its original range, exactly** (owner, 2026-11-25: "the feedback on Contour is where the magic is ... put it back to the way it was before"): fb = 0.25 x the knob again, in live and the DSP program; v0.20's curve (u (0.0175 + 0.0525 u)) taken out. The in-key behaviour above B3 (v0.20) stays.
- **SMEAR's VOC back, on a keyframe time stretch** (owner, 2026-11-24: the vocoder back "on heavylight's keyframe stretch, with credit"). After heavylight's Capicola and dt2-keyframer (heavylight-industries; the DAFx26 paper *Keyframe Time Stretching via Extrema Sampling*), written again in RIFT's DSP language for SMEAR, its rules cut down (Claude's): the keyframes are the sample's extrema (a turn of the slope at least 0.01 from the last keyframe's value), found by each head as it moves; the reference is PLAY's read point (SPD); the play head reads at the pitch (TUNE, the note); when more than 64 keyframes or 3,072 samples lie between them, the play head splices at one of its peaks (troughs) onto the reference's last peak (trough), the old place faded out linearly over at most 960 samples (heavylight's 20 ms), half the grain if shorter. Silence: onto the read point after 6,144 samples. About 5,000 cycles a voice a block on the unit's cost model (the FFT vocoder needed 200,000 to 270,000, and was switched off in v0.18). Bit-exact to its model (a 700-block int16 test with splices up and down, frozen, reversed).
- BLND: VOC at 0 again, PLAY at the middle, GRN at 127 (since v0.18 BLND's VOC end played PLAY).
- **RUBBER's silent track** (fiddly_digits, 2026-11-25: "My track goes silent when I put RUBBER on it"): RUBBER's state in DDR was never cleared at power-on, so leftover memory (NaN) stayed in its stages and the safety check zeroed the slot every block. Its state now carries a magic word and starts clean without it; a block the safety check zeroes clears that slot's magic too. `test_v026_garbage_state_starts_afresh`.
- Room for it: the stretch's reads, steps, keyframe finder, splice and reset are leaf subroutines; without the FFT vocoder, no VOC lanes, lane clears, quarter-sine or swap-pair tables (the image 8.6 KB lighter).
- The manual's SMEAR section and the quick guide.

**Tests**

0. CONTOUR: FDBK with FM and the ratios, as on v0.19/v0.20 before the curve.
1. SMEAR at BLND 0, SPD 80 (1x): plays as the sample. TUNE up and down: pitch moves, time does not.
2. SPD slower (72, 0.5x) and faster: time stretches, pitch stays.
3. SPD 64, or FRZ on: a held moment, looping a short grain.
4. Drums and speech at extreme stretches: do the splices click?
5. BLND from 0 to 127: VOC, PLAY, grains.

**Known issues**

- The grain length (64 keyframes, 3,072 samples at most) is fixed for now; it may get a knob.

## v0.25 · SPALL

- **File:** `RIFT_v0.25_SPALL_OS1.11.syx` (`builds/v0.25-SPALL/`)
- **sha256:** `fb10496c9132c51dd0d294fd846b21099ba6fc4d9db90daf3b5f0624045e83ab`
- **Gated:** 2026-11-25T13:53, `CLEARED TO FLASH`
- **Source:** `13c29ef` (this repository)

**Changes**

- **SPALL**, a new synth machine (type 26, owner 2026-11-24: "i am in love with these spall sounds"): sound from tiny events on a stochastic clock (TYPE: IMP clicks, DUST, TONE grains, CHIP), DENS, GAP, EDGE, CLMP (clumps), MEM (how much the clock remembers), SIZE, rung through two resonators (FRQA, FRQB, RING) with ALG SUM / RING / SCAN, COUP, SPRD, TUNE and MIX. Two LINE pages with its own glyphs (SIZE GAP CLMP MEM PEAK), formatters, slides, LFO names, its logo (chips off a struck surface). In FASCIA's walk under the guard (x 1.25), MACHINE SEL after CONTOUR. Bit-exact to its model (23 unit tests; the runner's spall part: every type with every algorithm, knobs moving, extremes, two voices, a FASCIA track switched to SPALL).
- **SPALL's logo** is the owner's drawing (chips and crosses scattered), 40 x 24 in the 46 x 32 frame.
- **The manual and the quick guide** have a Download PDF button (top right).
- **Fixed on the way to the gate:** SPALL's DSP routines had SILT's names (fascia.asm had the label twice: SILT would have jumped into SPALL's code); perc.asm's type range reaches 26. A unit test now fails any label twice.
- **The MIDI machine's logo**: a 5-pin DIN socket, its label MIDI (was SYN).
- The manual's SPALL section; the quick guide's SPALL page.

**Tests**

1. MACHINE SEL: SPALL after CONTOUR, its logo; MIDI's DIN logo and label.
2. A SPALL note at the defaults (TONE), then each TYPE; DENS and GAP for busy and sparse; CLMP up for bursts.
3. FRQA / FRQB and RING: the resonators; ALG RING and SCAN.
4. Both LINE pages: the icons, the values while turning.

**Known issues**

- RUBBER can stay silent on a track after a power-on (its state was never cleared): fixed in v0.26.

## v0.24 · APART

- **File:** `RIFT_v0.24_APART_OS1.11.syx` (`builds/v0.24-APART/`)
- **sha256:** `8debdc360d978560ae7004d6aba232cb683ce9c9c88491ea9822136a28dffafc`
- **Gated:** 2026-11-25T02:23, `CLEARED TO FLASH`
- **Source:** `61248f5` (this repository)

**Changes**

- **RUBBER in GLASS's place** (owner, 2026-11-24: "replace glass with a RUBBER roland sh-101 style filter ... mono basslines sound liquid and rubbery"): the FLTR type 6. A four-pole low-pass after the SH-101's IR3109: four one-pole TPT stages solved with zero-delay feedback, Pade's tanh (DIGIDRUM's `sat`) at the input and in the resonance loop, part of the resonance's bass loss made up at the input, the stages' coefficient ramped across each block. RES to self-oscillation (K_MAX 4.4); TYPE's record is DRIVE (1..4); ATK/DEC and their bends as GLASS's; no LPG. `glass.program.samples_fast`: the 32 samples in registers, bit-exact to `sample()` and to `live.Voice` (about 3,200 cycles a slot a block on the unit's model; GLASS's was 4,200).
- **RUBBER's FLTR pages** (owner: the curves "should be knobs on the second page ... make it so they don't move sustain and release"): while the active track's filter is RUBBER, `rubber_cells` (page.c) blanks SUS and REL on page 1 (Multi-Mode's descriptor row, which filter 6 reads) and puts them on page 2's two empty places (ABND, DBND), Env. Delay's place blank; the stock rows come back on any other filter. The two are drawn as knobs (`rub_knob`). The flexcore gate step checks the rows both ways.
- **SMEAR: pitch and speed apart** (owner: "the point of nebulae is that it decouples pitch from speed"): PLAY's read point moves at SPD x the sample's rate; TUNE and the note set the pitch only, through two read heads at the pitch ratio crossfaded with triangles half a cycle apart (HEAD_LEN 2048). With no transposition at speed 1 PLAY is v0.21's plain read, bit for bit.
- **Knob icons** (owner: the ring "meant to resemble more skeuomorphic shadows ... make it much cleaner"): LG_ARC drawn at the page's size, one pixel wide (the 17 x 12 design scaled up had doubled dots).
- The manual and the quick guide: RUBBER, SMEAR's TUNE and SPD.

**Tests**

1. A mono bassline on RUBBER: short DEC, ENV up, RES 60-90: snappy, squelchy; DRIV up thickens it; RES at the top self-oscillates (KEY.T up plays it in tune).
2. FLTR page 2 on RUBBER: ABND and DBND as knobs; page 1 SUS/REL blank and the envelope picture still while turning them. Another filter: stock pages.
3. SMEAR at BLND 0: TUNE and the keyboard change the pitch only; SPD changes the speed only. TUNE 64 at SPD 1: as before.
4. RIFT machine pages: clean knob rings.

**Known issues**

- Sounds saved with GLASS open with RUBBER (the same filter type).

## v0.23 · STEADY

- **File:** `RIFT_v0.23_STEADY_OS1.11.syx` (`builds/v0.23-STEADY/`)
- **sha256:** `ac090a3cd3db877ad781cb3f63e62a12ea64161f4a7d1182301bc8439fd9465a`
- **Gated:** 2026-11-24, `CLEARED TO FLASH`
- **Source:** `5839eea` (this repository)

**Changes**

- **FASCIA's crackle** (owner, 2026-11-24, v0.21: "crackling in fascia ... it does crackle with one note"; a tester: "crackling and noise in some synths"). FASCIA's sound code is the same as v0.19's, and the master plate's scratch words were ruled out (FASCIA scrambled at those words between blocks renders bit for bit the same). The likely cause is the DSP's time guard: it expected a voice to cost 1.5 x its last block and kept 1/8 of the frame in reserve; FASCIA's voice is RIFT's costliest (about 113k cycles at its peak on the unit's model), and v0.21's plate lengthened the stock's tail by a few thousand cycles, so a lone voice was left out on some blocks: clicks. `perc.guard.around` gains `grow`: FASCIA's dispatch (FASCIA, ORGAN, SILT, LIGATURE, DIGIDRUM, CONTOUR) expects x 1.25 (GROW 2). The reserve is unchanged.
- **CPU on RIFT's machine pages** (owner: "i dont see any cpu indicators"): while the DSP has left a voice out for time in the last half second (`smp_skipped_any`, the idle packets' SKIPMASK), "CPU" stands in the strip between the D/H column and the page dots (columns 121..123); the page is redrawn as it comes and goes.
- **CONTOUR's MACHINE SEL logo:** the owner's pick (a ridge over a grid, its orbit, a crosshair, the moon).
- **The quick guide** (`site/rift-quick.html`), linked from the manual and beside MANUAL on the patcher.

**Tests**

1. FASCIA, one note, then busy patterns: no clicks. If a click comes, look for CPU on the page: CPU showing means time; no CPU means something else (report it).
2. Heavy patterns (FASCIA chords, CONTOUR FDBK high notes): CPU shows when a tail is dropped, and goes away.
3. MACHINE SEL: CONTOUR's new logo.

**Known issues**

- Unverified on hardware: whether x 1.25 removes every click on the unit (the reserve keeps the frame safe either way).

## v0.22 · FROST

- **File:** `RIFT_v0.22_FROST_OS1.11.syx` (`builds/v0.22-FROST/`)
- **sha256:** `9b6d4c0d4f8cca2f9b0b43e3de3f55dbe0feb9c79ed5c1ca2fee36a5e1e7e0ac`
- **Gated:** 2026-11-24, `CLEARED TO FLASH`
- **Source:** `49e85dd` (this repository)

**Changes**

- **GLASS's overload** (owner, 2026-11-23: "a weird cpu issue ... weirdly bitcrushed like the monomachine overload sound"). Measured on the unit's cost model (rcost): GLASS took about 7,200 cycles a slot a block, as sample() loaded and stored every intermediate; fifteen WaveTone tracks on GLASS were 279k cycles over an idle frame's 415k, past the 667k frame. And GLASS ran after our voices' end mark, so the guard's limit (guard.tail_limit) never counted it: voices filled the frame to the limit and GLASS ran past it. Now:
  - `glass.program.samples_fast`: the filter's state, coefficients and level in registers, the same operations on the same operands in the same order (bit-exact to v0.18's sample() and to live.Voice): about 4,200 cycles a slot (`FAST`, False: the old loop).
  - The voices' end mark (`G.end_mark`) before GLASS and the sanitizer, so their time is measured with the stock's tail and the voices' limit leaves room for it.
- **SMEAR TUNE** (owner: "get TUNE working"): PLAY read at SPD x RATE, so TUNE and the note moved only the grains: at BLND 0 nothing. PLAY now reads at SPD x tr (tape).
- **SMEAR FRZ** (owner: "a FREEZE param"): page 2's E on OFS1 (record 246; WaveTone's default 50 reads OFF, so earlier tracks open unfrozen), OFF / ON. ON holds the read point (SPD kept) and gives PLAY's share of BLND to the grains. smp.asm grew past its L2 room; pvmix.asm moved to the span's last 768 bytes.
- **SMEAR page 2** (owner: "crammed in with the top row knobs ... closer to what WERP or slice does"): ONESHOT's page-2 layout; OVLP, SPRY, PRND and WIN as small pictures of what they do; the strip at the waveform's place; FRZ's label with a bar while on.
- **CONTOUR's MACHINE SEL logo** (owner: "a terrain synthesis logo"): two hills' contour lines.
- **The manual** (owner: "still mentions tholet and doesnt have every new feature"): THOLET gone from every section and entry; KEYBOARD HOLD back in Performance (it showed only with THOLET); the FLEX levels as v0.21 has them (4 dB, not 12); SMEAR's VOC said off; FRZ, TUNE and page 2; GLASS's CPU note.
- Gate: rcost's GLASS case (a slot within 5,000 cycles: v0.21's is 7,200), the runner's `smear` case "v0.22 FRZ", unit tests `test_v022_*` (GLASS fast = v0.18 path = live in the knee's three regions and both morph halves; SMEAR TUNE on PLAY, FRZ), test_sampler's FRZ detents.

**Known issues**

- SMEAR's VOC is still off (v0.18).

**Tests**

0. GLASS on six or more busy tracks (high RES, ENV, LPG) beside FASCIA or SMEAR: no crushed sound; GLASS sounds as in v0.21.
1. SMEAR at BLND 0: TUNE and notes transpose PLAY.
2. SMEAR FRZ ON / OFF, and p-locked on trigs.
3. SMEAR page 2: the four pictures move with OVLP, SPRY, PRND, WIN; the sample view clear; FRZ's bar.
4. MACHINE SEL: CONTOUR's logo.

## v0.21 · PLATE

- **File:** `RIFT_v0.21_PLATE_OS1.11.syx` (`builds/v0.21-PLATE/`)
- **sha256:** `fb49af0aad953c1b778e67c7f29ac0652e6c6fc1508b892f675a651ae773c7bc`
- **Gated:** 2026-11-23, `CLEARED TO FLASH`
- **Source:** `72382c7` (this repository)

**Changes**

- **The master reverb is a plate** (owner, 2026-11-23: "replace the stock master reverb with Plateau", the UI left as it is): Dattorro's tank (PLATEAU's, `dnfw.mverb`) in stereo (Table 2's first seven taps the left, the last seven the right) in the stock reverb core's place. The stock FX function's call of the core (sw 0xb8370c, `CALL 0xb82d1a (DB)`) becomes `JUMP wr_mv` (mverb.asm, in L2 after smear.asm); wr_mv reads the stock input stage's 32 samples (after the sends, HPF and LPF) and writes the 64 the stock mix stage takes (MIX VOL, routing), then resumes past the call. Its controls are the frame's reverb words (the FX slot at 2554: PRE 2586, DEC 2588, FREQ 2590, GAIN 2592): PRE the pre-delay (0..0.3 s), DEC the tank's decay, FREQ and GAIN a high shelf in the tank's loop. Its state and lines in DDR (0x82690000, 270 KB), cleared by itself after power-on (17 silent blocks).

- **A new start-up logo** (owner, 2026-11-23, after the GRAINS block-letter reference): the smoke gathers into RIFT in block letters (solid blocks, a one-pixel seam, a thin shadow line), then over the last 0.7 s the letters drip (one-pixel trickles from their lower edges) and decompose (the top first, in clumps, a little grit falling). 80 frames as before; the logo forms 3 % sooner. `tools/anim/rift_anim3d.py --json` writes `bootanim_rift.json`.
- **Rounder skeletons and real drums** (owner): a rounded cranium with brow, cheekbones, muzzle, teeth and a tapering jaw; round joints; djembe goblets; a steel pan's dish on a tripod. Pre-rendered: no run-time cost (6 bytes more).
- **PLATEAU withdrawn** (owner: "plateau is awful ... pull it, save it for later work"): out of MACHINE SEL (`plateau.machines.LISTED`) and its DSP program out of the build (`ON_DSP`: its 9 KB of the DSP's 1 MiB upload are the master reverb's room); a saved PLATEAU track opens as FM Tone. The source stays for its rework.

- **FLEX levels from the DN2 mk2 mod's v0.71** (owner: "the one we need finally"; NiKo's measurements on the mod's v0.67, a slate tone at -24 dBFS over USB): a take of a track `TRK_HW_DB` 6 (was 24), MAIN and IN takes played `MAIN_PLAY_DB` 4 louder (was 12). Takes recorded on earlier versions keep their level (a track's take 18 dB hot: GAIN -18 brings one back).

- Gate: runner part `mverb` (the stock FX path, bit-exact to `live.Verb` with noise in, the controls moving, the longest pre-delay; silence in, silence out; a negative control); rcost's master-reverb case; unit tests `test_mverb_program`.

**Known issues**

- As v0.20: CONTOUR has no MACHINE SEL logo; the page icons are the old ones scaled up; SMEAR's VOC is off.
- GLASS on several busy tracks can run the DSP past its frame (a crushed, crackly sound): fixed in v0.22. SMEAR's TUNE does nothing at BLND 0: fixed in v0.22.

**Tests**

0. The master reverb: a track's reverb send up, DEC, PRE, FREQ and GAIN round their ranges: a plate; sends at 0: nothing from the reverb. MIX VOL, HPF and LPF as before.
1. Power on: the campfire, the camera to the sky, the smoke forming RIFT in block letters, then dripping and crumbling; "RIFT 0.21" bottom right.
2. MACHINE SEL: no PLATEAU, no empty FX section; SMEAR first of the sample machines.
3. A project saved with a PLATEAU track: that track opens as FM Tone.
4. FLEX: record a track at GAIN 0: the take plays at the track's own level. Record MAIN and IN: their takes play at their sources' level.

## v0.20 · NXT

- **File:** `RIFT_v0.20_NXT_OS1.11.syx` (`builds/v0.20-NXT/`)
- **sha256:** `201ad11135fcc2b5ad56303449d6768152b31a0ebff92c8a6ce4e8aedfa3f4f8`
- **Gated:** 2026-11-23, `CLEARED TO FLASH`
- **Source:** `0a3ed43` (this repository)

**Adds**

- **SLEN NXT** (owner, 2026-11-22: "the slide trig update from dn2mk2 fw"; the DN2 mk2 mod's v0.66, ad2e1c5 + 1b0fd3e, the Analog Four's rule: "the slide is completed when the next trig is reached"): a slide lasts until the track's next trig (a note or a lock trig), round the track's own length; with no other trig, the whole length (up to 128 steps). NXT is SLEN's first choice and what a slide trig with no SLEN lock does (v0.19 and before: 1 step); the fixed lengths 1/8 .. 64 are unchanged. Stored as lock value 15 when locked explicitly (older firmware plays it as 1 step).
- **CONTOUR FDBK rescaled** (owner, 2026-11-23: "too extreme beyond about 38 ... amazing before that, especially in the first 5 or so value steps"): fb = u (0.0175 + 0.0525 u), 0.07 at 127 (was 0.25 u): the old usable 0..36 over the whole knob, the old first 5 steps over about the first 36.
- **CONTOUR in key on high notes** (owner: FDBK and FM "not in key" from about C4; "if it's between the two, keep the exact effect feedback has now"): FDBK pushes the orbit by a fixed amount in Hz, so above about B3 it pulls or locks the pitch off the note. At or below B3 (247.5 Hz), or with FDBK 0, every sample is as v0.19's (a unit test holds it). Above it, the feedback follows the pitch (a fixed share of the note) and the orbit takes 2 steps a sample (to about B4) or 4 (above): each note B3's behaviour transposed, in key. The guard expects CONTOUR's 4-step peak (CTR_PEAK, 110k cycles; rcost holds the worst block to it) whenever a slot's FDBK is up, so a jump to a high note never overruns the frame.
- Gate: runner contour part (feedback on high notes, 2 and 4 steps, notes moving: bit-exact), rcost (CONTOUR 4 steps within CTR_PEAK); unit tests (high notes bit-exact; nothing changes at or below B3 or without feedback).
- Gate: emu_slides' NXT checks (stock's track objects for all 16 tracks, stock's own step test, 8 cases exact per frame against the model: the next trig, round the length, no other trig, the next step, past 16 steps, an explicit SLEN, an explicit NXT, per-track length), run last, after FASCIA's, so every earlier slide check is frame for frame as before.

**Known issues**

- As v0.19: CONTOUR has no MACHINE SEL logo; the page icons are the old ones scaled up; SMEAR's VOC is off; PLATEAU's voice can be taken on a busy pattern.
- A slide trig in a project saved on v0.19 or earlier with no SLEN lock now lasts until the next trig, not 1 step: lock SLEN 1 to keep the old timing.

**Tests**

1. A FREQ (or any RIFT machine control) p-lock with SLD on, no SLEN lock, trigs on steps 1 and 5: the glide takes the four steps to step 5.
2. Only one trig on the track: the slide takes the whole pattern length.
3. SLEN set to 1: one step, as before. SLEN's first choice reads NXT.
4. A track with its own length (per-track mode): NXT wraps round that length.
5. Save, power-cycle, load: SLEN locks and NXT kept.
6. CONTOUR: FDBK from 0 up: a fine low end, usable all the way to 127.
7. CONTOUR with FDBK and FM up: play from C2 to C6: every note in key; up to B3 exactly as v0.19.
8. Four CONTOUR tracks with FDBK up playing high notes beside FASCIA: no dropouts.

## v0.19 · CONTOUR

- **File:** `RIFT_v0.19_CONTOUR_OS1.11.syx` (`builds/v0.19-CONTOUR/`)
- **sha256:** `7fa1dcfdd279f88449ca88ed3bb73762c9e6a1294173070f1db20e88512d3aa3`
- **Gated:** 2026-11-22, `CLEARED TO FLASH`
- **Source:** `8782096` (this repository)

**Adds**

- **CONTOUR** (type 25, `dnfw.contour`): a wave-terrain synth (owner, 2026-11-22: "option b", our own engine after TERRAIN for the Digitone II; none of its code is used).
  - An orbit (X, Y phases, RATIO from a table of 16; SIZX, SIZY, CNTX, CNTY, ROT; DRFT a slow wander of the centre) reads one of eight surfaces (SINE, FOLD, CHEB, FM, RING, EDGE, CHAOS, BITS), MORPH into the next; WARP, FOLD, FM (into the orbit's speed), FDBK, GRIT, LEV. Two pages (SYN1 ORBIT, SYN2 LAND), 16 controls.
  - DSP: in FASCIA's walk, stealable by the frame guard; its records ride ORGAN's; tables in DDR (0x8122B000); bit-exact to `contour.live.Voice` (25 unit tests, a negative control). About 24k cycles a block on the unit's cost model (rcost).
  - ColdFire: MACHINE SEL after DIGIDRUM in the synths, two LINE pages, formatters, slides; the output guard covers it (18..25); the DSP's age walk counts it as ours.
- **Machine pages at stock's size**: RIFT's 17x12 icons drawn at 22x16, the labels in stock's font, the rows at stock's positions (owner: the pages left a gap at the bottom).
- **SMEAR's page 2 display**: the sample's waveform, STRT/SIZE loop markers, the DSP's read point (SMEAR now writes it to the sampler voice's position, so the idle packet's playhead is SMEAR's own), and a grain cloud drawn from DENS, SPRY and OVLP.
- SMEAR's VOC code is no longer emitted while VOC is off (smear.asm 998 instructions); DSP image 1,042,588 of 1,048,575 bytes.
- Gate: runner part `contour` (every surface with every land control, two at once, FASCIA -> CONTOUR, a negative control); `rcost` includes CONTOUR's heaviest settings; emulator step `contour`.

**Known issues**

- CONTOUR has no MACHINE SEL logo yet.
- The page icons are the old ones scaled up until the redrawn set.
- SMEAR's grain cloud is drawn from its knobs, not from the DSP's grains.
- SMEAR's VOC is still off.
- PLATEAU's voice can be taken by the voice allocator on a busy pattern (reserve one).

**Tests**

1. MACHINE SEL: Contour after Digidrum. Notes from the keys; SURF through its eight surfaces; MORPH.
2. SIZX and SIZY small to large; CNTX, CNTY off centre; ROT; RATIO through its range; DRFT on a held note.
3. FM, FDBK, FOLD and GRIT up together: stable, nothing else goes silent.
4. Four or five CONTOUR tracks with FASCIA and ORGAN playing: no dropouts.
5. Every RIFT machine's pages: bigger icons, stock's font, nothing overlapping, no gap at the bottom.
6. SMEAR with a sample, page 2: the waveform, the read point moving, the cloud following DENS, SPRY and OVLP.
7. Save a project with a CONTOUR track, power-cycle, load: still Contour, same sound.

## v0.18 · GLASS

- **File:** `RIFT_v0.18_GLASS_OS1.11.syx` (`builds/v0.18-GLASS/`)
- **sha256:** `8e86233d9c16accfcaf22cae501a2809fc711e3aacc295fde0f0b2abc60e6f9a`
- **Gated:** 2026-11-22, `CLEARED TO FLASH`
- **Source:** `6f547dc` (this repository)

**Fixes**

- **The silent unit** (the owner and a tester, 2026-11-22: a SMEAR note gave a burst, then the whole unit silent until a reboot). SMEAR's VOC jobs cost 200..260k cycles a block on the unit's cost model (instructions + 0.95 x (4 L2 + 10 DDR accesses), fitted to the idle frame's measured 416k of 667k); the guard expected a voice's last block's cost, which VOC's light blocks kept low, so a heavy job ran the DSP past the frame. **VOC is off** (BLND's VOC share played by PLAY; `smear.live.VOC_ON`); the guard expects VOC's peak (`smear.stage.VOC_PEAK`) whenever it runs; and **an output guard**: fascia.asm's last pass zeroes any slot's block holding a sample not finite or not under 64 and starts its voice afresh (`fascia.program.sanitize`).
- **PLATEAU silent beside other tracks**: the guard stole it (left out twice in a note); now it is only left out of a block that has no room, and tried again the next.
- Gate: runner parts `rcost` (each machine's worst block on the unit's cost model against the frame; VOC within VOC_PEAK) and `sanitize` (NaN, +-inf, 100 and -64 blocks zeroed and their voices marked; 1.0 and -63.9 kept: negative controls).

**Adds**

- **GLASS** (filter type 6, `dnfw.glass`): a filter after the Serge VCFQ, on every machine (the owner, 2026-11-21: "high resonance without sounding clippy ... a more rounded, glassy sound ... not lose much low end with high resonance").
  - A zero-delay-feedback state-variable filter at twice the rate; a quadratic knee inside the loop (exactly linear below it, bounded at twice it); RES as ring time (4 ms .. 4 s, the same at every pitch); the input eased and the lows given back as RES rises; TYPE the LP/BP/HP morph.
  - Its own envelope: attack then decay from each trig, each segment bent (ABND on SUS, DBND on REL: exponential .. straight .. logarithmic); ENV on the cutoff; KEY.T.
  - LPG (on ENV DELAY, from 64): a vactrol-like gate on the level and the cutoff (DEC sets its fall).
  - DSP: at FASCIA's walk's end, on every slot whose filter is 6 (the stock unpack gives it DSP filter 0, so the chain skips its filter stage); its settings are Multi-Mode's fields in the track record; its state in DDR. fascia.asm moved 6 KB lower in L2 (perc.asm is 9 KB of its 16) to make room.
  - ColdFire: the DN2 mk2 mod's PING P2 edits, as GLASS (the FLTR list's Glass, the names, LOAD keeps 6, Multi-Mode's records, descriptor and curve); GLASS's names on the FLTR page while a track's filter is it.
- MACHINE SEL (owner): PLATEAU a section of its own (the FX machines, group 5: `group_fn`), with its own logo and FX under it; SMEAR first of the sample machines, with its own logo. Gate: the logos step checks both.
- Gate: runner part `glass` (bit-exact on two WaveTone tracks and a FASCIA track, the walk's models exact, Multi-Mode tracks untouched, a negative control); engine step (filter 6 kept by SAVE/LOAD, 7 and 8 load as Multi-Mode); flexcore (GLASS's names on and off); unit tests `test_glass_program` (15, a negative control), `test_glass_coldfire`.

**Known issues**

- SMEAR's VOC is off until it is redesigned to fit the unit.

- GLASS's layout is the interim one: ATTACK and DECAY BEND sit on SUS and REL (page 1), so GLASS's envelope has no sustain or release; LPG is a knob (ON from 64), not a switch.
- A sound saved with GLASS loads as Multi-Mode on stock firmware or the DN2 mk2 mod.
- PLATEAU's voice can be taken by the voice allocator on a busy pattern (reserve one).

**Tests**

0. SMEAR with a sample in SAMP: notes from the [TRIG] keys for a while, BLND across its range: it keeps sounding and nothing else goes silent. PLATEAU with two other tracks playing: the reverb stays.
1. FLTR: Glass after Equalizer, on a stock machine and on a RIFT machine. RES up: short hits ring as clean tones, never harsh.
2. TYPE through LP, BP, HP; FREQ and RES together.
3. KEY.T up, RES high: play a melody: the ring follows the notes.
4. ENV up; ABND and DBND fully left, then fully right: the sweep's shape changes.
5. LPG (ENV DELAY page 2) above 64: bongo-like pings; DEC sets their length.
6. Save the project with a GLASS track, power-cycle, load: still Glass.

## v0.17 · PLATEAU

- **File:** `RIFT_v0.17_PLATEAU_OS1.11.syx` (`builds/v0.17-PLATEAU/`)
- **sha256:** `3adfd4eb8044ced0842b83bd7af850eefc1b8c75b77634affe254aea498ef501`
- **Gated:** 2026-11-21, `CLEARED TO FLASH`
- **Source:** `01cbc1c` (this repository)

**Adds**

- **PLATEAU** (type 24, `dnfw.plateau`, `docs/fx-machines.md`): RIFT's first FX machine, a plate reverb after Dattorro's 1997 design (the network Valley's Plateau is built on; Plateau's code is not used).
  - It is a track: its input is the **BUS**, the chosen tracks' blocks (what TRK1..16 record), summed; its output is the track's voice, mono, through the track's own filter, amp, pan, sends and LEVEL. The sources keep their dry output.
  - Pages: FX1 PLATE: PRED SIZE DCAY DIFF / DAMP BAND LCUT LEV; FX2 TANK: TLOW MSPD MDEP HOLD / TUND IGN DRV ERLY.
  - **The BUS page:** FUNC + VOICE on a PLATEAU track (not the RECORDER): sixteen cells, [TRIG n] in or out, the LEDs lit, YES or NO back. The mask rides three of its records (six, six and four bits as knob values), set through the knob's path. A new PLATEAU track starts with every track but FX and FLEX tracks; its own track never.
  - One instance: its lines (336 KB) in THOLET's former DDR ring; the newest voice to start owns them, an older one goes quiet; a fresh one clears them (21 blocks of silence).
  - The bus is guarded: a sample not finite or not under 64 is taken as 0.
- **BUS for FLEX:** SRC BUS records the sum of chosen tracks; REC BUS, FLEX REC's third page (RIGHT from REC SETUP), picks them. MUTE SRC mutes every bus track. The mask rides CHAN's and R.LEN's low bytes; a take's source word carries it (bits 16..31). fascia.asm makes the sum, the recorder reads it the next block.
- **THOLET removed** completely (type 23 is a gone type: a saved THOLET track loads as FM Tone). Room: the image 12.6 KB, the DSP 8.2 KB; PLATEAU uses 7.8 KB of the DSP's.
- **DIGIDRUM's logo** is the owner's drum hit.
- Gate:
  - runner parts `plateau` (bit-exact in the assembled walk on the bus it read; its own track never summed; the lines' clearing; TUNED, HOLD with DRV; a second track taking the one instance; a negative control) and `pstress` (beside fifteen FASCIA voices under the guard: 0.36 of the frame); `rec` run 3b (BUS);
  - emulator: `flexcore` (BUS on FLEX; PLATEAU's defaults and mask, its BUS page through the firmware's keys, LEDs, its own track refused, NO and a track change close it), `rectext` (REC BUS and PLATEAU's BUS page pixel for pixel);
  - unit tests `test_plateau_program` (17, a negative control).

**Known issues**

- PLATEAU's voice is an ordinary voice: on a busy pattern the dynamic allocator can take it. Reserve one for its track in the voice allocation menu.
- A bus of many loud tracks can clip PLATEAU's input or a FLEX BUS take: turn IGN (or FLEX's GAIN) down.
- A MAIN or IN FLEX buffer saved to a sample slot plays 12 dB quieter than the buffer did.
- ERASE MOD DATA does not clear the tunings yet.

**Tests**

1. MACHINE SEL: Plateau after DIGIDRUM. On a free track, an INF trig; two other tracks playing.
2. FUNC + VOICE on it: the BUS page; every track but its own (struck) and any FLEX track lit. [TRIG] a playing track out and in: the reverb follows.
3. SIZE, DCAY, DIFF, DAMP; HOLD ON (the tail freezes), OFF (it fades).
4. TUND ON: play notes on the PLATEAU track: the plate rings at each note.
5. A second PLATEAU track triggered: it takes over, the first goes quiet.
6. FLEX: REC SETUP, RIGHT to REC BUS; pick two tracks; SRC BUS; record a take: both tracks in it.
7. A project with a THOLET track (v0.15/v0.16): it opens as FM Tone.
8. MACHINE SEL: DIGIDRUM shows the drum hit (DRUM).

## v0.16 · SMEAR

- **File:** `RIFT_v0.16_SMEAR_OS1.11.syx` (`builds/v0.16-SMEAR/`)
- **sha256:** `27e78d5763c42c49cff63f7831d50b88b6ce8073a0a04bfa800685202c2afdc4`
- **Gated:** 2026-11-21, `CLEARED TO FLASH`
- **Source:** `7f917f1` (this repository)

**Adds**

- **SMEAR** (type 9, in WERP's place; `dnfw.smear`, `docs/smear.md`): a Nebulae-style looper.
  - Three readers of one loop:
    - VOC, a phase vocoder on two lanes shared by the instrument (L2 and DDR);
    - PLAY, a tape read;
    - GRN, eight grains (seven windows).
  - BLND moves between them.
  - Its own chain stage, `smear.asm`, runs between `smp.asm` and `fascia.asm`. It has a mailbox written by the sample machines' glue, its own cost guard, and L0/L3/L5 kept around it.
  - Pages:
    - page 1: TUNE SPD BLND SAMP / STRT SIZE DENS LEV;
    - page 2: OVLP SPRY PRND WIN (four detents a window).
  - MACHINE SEL and TRK + CLEAR give it its own start (`smr_default`). SIZE reads LEN's 0..120 record.
- **The tables over the sample link:**
  - ORGAN's, THOLET's and SMEAR's tables (48 KB) are sent by the ColdFire at power-on (`K_TABLES`, `TABLE_LOAD`, a READY magic).
  - Each machine is silent until READY.
  - This keeps the DSP's upload under 1 MiB (1,043,650 of 1,048,575 unpacked).
- **LIGATURE: eight new blocks**, ports of WEFT's (`rv_weft.c`): TICK, ENV, VCA, CDIV, DUST, CHAOS, CRUSH, LISSA.
- **MACHINE SEL logos** (owner, 2026-11-21):
  - The logos: FASCIA, ORGAN, SILT, LIGATURE, DIGIDRUM (label DRUM), FLEX (REC) and the DT2 sample machines (SAMP).
  - How it is drawn: `csrc/waverider/page.c` `lg_draw` draws over stock's picture in the SRC column, after stock has drawn the screen. It finds MACHINE SEL by its view's vtable, and the machine by stock's own type-under-cursor (`0x4005b162`).
  - The logo data: `scripts/gen_logos.py`, from `src/dnfw/waverider/logos/*.png`, 46 × 32.
- **Room for it:**
  - In RIFT, the Monomachine page code (`md_page.c`) is stubbed. The image has 998 bytes left.
- Gate:
  - emulator steps `smear`, `logos` (each machine's picture pixel for pixel; THOLET, a stock machine and the FLTR column stock's) and `ligature`;
  - runner parts `smear`, `mstress`, the v0.17 blocks in `ligature`;
  - unit tests `test_smear_*`, `test_logos`, the lig tests;
  - the decode check now follows smp → smear → fascia.

**Known issues**

- SMEAR's second VOC lane runs from DDR: its speed on the unit is unmeasured (the guard keeps the frame either way).
- A MAIN or IN FLEX buffer saved to a sample slot plays 12 dB quieter than the buffer did.
- ERASE MOD DATA does not clear the tunings yet.

**Tests**

1. MACHINE SEL: Smear in WERP's place. Load a sample; BLND 0: the sample stretched.
2. SPD to FRZ: the sound held; STRT scans.
3. BLND 127; DENS, OVLP, SPRY; WIN through its seven.
4. Three SMEAR tracks: all sound; the oldest's VOC gives way.
5. Power-cycle with ORGAN or THOLET on a track: they sound within a second of the start.
6. LIGATURE: TICK -> ENV -> VCA on a WAVE: gated in time; DUST, CHAOS, LISSA as modulators.
7. MACHINE SEL: each logo under the cursor (DRUM, REC, SAMP labels); FM TONE and the FLTR column stock.

## v0.15 · THOLET

- **File:** `RIFT_v0.15_THOLET_OS1.11.syx` (`builds/v0.15-THOLET/`)
- **sha256:** `55650a6772453f5e77af099336ca4a0ab49dfef6881c1d3210e80d9393097583`
- **Gated:** 2026-11-21, `CLEARED TO FLASH`
- **Source:** `2f6874e` (this repository)

**Adds**

- **THOLET** (type 23, kind 19; the concept is Error Kit's; `dnfw.tholet`, `docs/tholet.md`):
  - It renders in FASCIA's walk; MACHINE SEL lists it after DIGIDRUM; it has two LINE pages
    (SYN1 PIANO: TUNE HAMR TONE FELT / DEC EP STRK LEV; SYN2 CLOUD: GRAN GDEN GSIZ GFM / GSPR REL VSNS BRTH).
  - Its sound:
    - a strike: one of six Kawai grand transients (VCSL, CC0), 50 ms at 24 kHz in μ-law;
    - 2 × 12 string partials as two-pole resonators; FELT adds a felt layer; EP morphs toward a Rhodes tine and adds the pickup's bark;
    - a grain cloud in a DDR ring (8 expodec grains), swelling into the tail;
    - REL is the damper at the note-off.
  - A retune keeps each ringing partial's amplitude and phase. Before this, a TUNE jump of 4 octaves mid-note rang 10× too loud.
  - Bit-exact: `live.Voice` = the program's run mode (`test_tholet_program`, 24 tests) = the assembled code (runner part `tholet`). Runner part `tstress` runs sixteen voices under the guard.
  - Its tables are in DDR (`THOLET_TABLES_DDR`, `THOLET_RING_DDR`).
- **perc.asm moved 16 KB lower** (0x200bc000), so fascia.asm has 140 KB of room (134.7 KB used).
- **KEYBOARD HOLD**, from the DN2 mk2 mod's v0.64 (dn2mk2-firmware 13a1d0b, 59fdcb4, 1541dab):
  - PTN + KEYBOARD switches stock's sustain (MIDI CC 64's) on all 16 tracks.
  - Notes already held stay latched; MIDI notes in and the arp's keys are held too; HOLD off releases them all.
  - The PTN view shows KB HOLD ON or OFF.
  - Gate step: `kbhold`.
- Includes v0.14.
- Gate: ColdFire step 6f6 `tholet` (MACHINE SEL, pages, p-locks, LFO names, TRK + CLEAR); `kbhold`; runner parts `tholet`, `tstress`; unit tests `test_tholet_program`.

**Known issues**

- A MAIN or IN FLEX buffer saved to a sample slot plays 12 dB quieter than the buffer did.
- ERASE MOD DATA does not clear the tunings yet.
- The DSP image has 1.3 KB of its 1 MiB upload left (v0.16 moves tables to the ColdFire).

**Tests**

1. MACHINE SEL: THOLET after DIGIDRUM; a note: a piano's strike and strings; HAMR through its six.
2. FELT, EP, STRK; DEC; page 2: GRAN up, a held note breaks into grains; short trigs: REL damps.
3. Turn TUNE quickly while a note rings: no jump in level.
4. PTN + KEYBOARD: KB HOLD ON; a chord played and let go keeps sounding; MIDI notes held too; again: all released.

## v0.14 · MONTUNE

- **File:** `RIFT_v0.14_MONTUNE_OS1.11.syx` (`builds/v0.14-MONTUNE/`)
- **sha256:** `d3b5728922eca19b7f39dd055e235dac0cef9bed2bb913a048ca04347bcb5d3a`
- **Gated:** 2026-11-21, `CLEARED TO FLASH`
- **Source:** `153423e` (this repository)

**Adds**

- **FLEX takes of MAIN and IN, +12 dB on playback** (the owner and Error Kit, 2026-11-20): the
  recorder marks a FLEX take's buffer half when its source is MAIN or IN (`MAIN_MARK`, bit 15 of
  the buffer directory's steps word); a voice on a marked half plays it `MAIN_PLAY_DB` (12) louder.
  The take is stored as recorded, never boosted into the clamp. TRK takes unchanged (TRK_HW_DB 24).
- **MON on the RECORDER** (the DN2 mk2 mod's v0.59, from dn2mk2-firmware 9682441, aee05a8):
  knob C; with SRC IN the input is heard while armed or recording (`rec.c`; pvmix and smp
  regenerated here).
- **MICROTUNING** (the mod's v0.61, a7fee88, 796f5d6, 8812fba): `tune.c` as is; KB SETUP's H is
  TUNE; TUNING and EDIT; a record per project at 0x6E0400..0x6E04FF (memory map updated).
  RIFT's machines read the frame's note word as note + fine / 256, so all of them are retuned;
  SLICE and GRID never.
- Gate: runner part `mainmark` (the mark for MAIN and IN only, a track's none; the frames the same
  either way; playback +12 dB sample for sample; a 0 dB negative control); `recorder`, `rectext`
  (MON), the runner's `pvmix` (MON's mix); `tune`, `tunerec`; unit tests `test_mon`, `test_tunings`.

**Known issues**

- A MAIN or IN FLEX buffer saved to a sample slot plays 12 dB quieter than the buffer did.
- ERASE MOD DATA does not clear the tunings yet (as in the mod).

**Tests**

1. FLEX from MAIN at GAIN 0: about the level heard, no distortion; from IN with the input up: the same.
2. FLEX from a track: unchanged.
3. RECORDER, SRC IN, C = MON ON: the input heard while armed and recording; MON in the corner.
4. KB SETUP's H: a tuning on the track; push: TUNING (ROOT, TRK, ALL); a USER tuning's EDIT.
5. SAVE, LOAD another, LOAD back, power-cycle: the tuning kept.

## v0.13 · PARITY

- **File:** `RIFT_v0.13_PARITY_OS1.11.syx` (`builds/v0.13-PARITY/`)
- **sha256:** `195fe44faa3c4abaeb26160a7ae6f844d0fd81abc1f559b9ec409774766fe092`
- **Gated:** 2026-11-20, `CLEARED TO FLASH`
- **Source:** `341cfc1` (this repository)

**Adds** (the DN2 mk2 mod's updates, ported as is from dn2mk2-firmware ff1ffe5, 6e8baa6,
e354e03, 40c2a91, 2a37c41, cd0779d, 754b31c, 53374d2, 1fd9d24; the generated SHARC and ColdFire
code regenerated here)

- **EDIT SLICE POINTS** (the mod's v0.62, impbox): edits play 0.2 s after the knobs rest (no YES);
  a played slice is selected; ZOOM to a 128-frame view drawn from the sample's own frames (read
  from the +Drive); FUNC + START / END snaps to the nearest zero crossing (`slice.c`, `link.c`).
- **CREATE SLICE GRID:** FUNC + E jumps SLICES 2 / 4 / 8 / 16 / 32 / 64 (`slc_grid_jumps`).
- **GRID's ALLOCATE SLICE:** NO exits keeping RANDOM's locks, as the DT2 (the mod's v0.60, impbox).
- **FLEX level** (the mod's v0.63): a take of a track 24 dB louder (`TRK_HW_DB`, the owner's number:
  GAIN +24 made a take match its source by ear); GAIN 0 is what was +24.
- **FLEX save:** a FLEX buffer saved to a slot keeps its take as it lies, never normalised
  (`smp_save_keep`; `rec.c` `bn_save`).
- The page renderer's span grows to 0x3C000 (the MD graphics move to 0x46afc000).
- Gate: `slicefine` (new: live edits, zero crossings, deep zoom, a played slice, FUNC + E);
  `alloc` (NO keeps RANDOM's locks); `sharc:flexlevel` (GAIN -24 at the runner's unity, GAIN 0 the
  same take x 15.85 where unclipped, a 0 dB negative control); `link16` norm's fifth take (a FLEX
  save kept as it lies).

**Known issues**

- Playing the same note again on the same voice doesn't re-select its slice (a different note does).
- MAIN and IN FLEX takes unchanged (still quiet).

**Tests**

1. EDIT SLICE POINTS: move START, stop, play the key: the change is heard without YES.
2. Play the track: the editor selects the slice that plays.
3. ZOOM fully in: single cycles; FUNC + E / FUNC + H land on zero crossings.
4. CREATE SLICE GRID: FUNC + E steps 2 / 4 / 8 / 16 / 32 / 64; E alone one.
5. ALLOCATE SLICE, RANDOM, NO: RANDOM's locks stay.
6. FLEX of a track, GAIN 0: about the track's level. A boosted FLEX track: 24 dB hotter, GAIN 0 brings it back.
7. Save the FLEX buffer while it plays: no jump; the saved sample loads at the same level.

## v0.12 · PATCHING

- **File:** `RIFT_v0.12_PATCHING_OS1.11.syx` (`builds/v0.12-PATCHING/`)
- **sha256:** `aac214284b76d3568f1e14a38e24325aeac8a891841a22d2a3f8c0e11f569c5b`
- **Gated:** 2026-11-20, `CLEARED TO FLASH`
- **Source:** `2b0e9ec` (this repository)

**Adds**

- **LIGATURE's PATCH screen** (owner, 2026-11-19: "just fix the ligature ui so its usable ... we dont
  need presets"; `csrc/sampler/lig.c`, `smp_page.c`):
  - page 1: the wiring as WEFT's grid (tiles 1-9, A, B, C; cables in the gutters, a back-cord dotted)
    and the page's eight controls below in their knobs' places;
  - EDIT (YES): A BLK, B TYP, C INA, D AMA / E INB, F AMB, G MOV, H OUT; the arrows; FUNC + NO
    empties a block; YES the BLOCK view; NO leaves;
  - pages 2-4: each knob named by its block's type (`TYPE_SETS`).
- **The wirings, per project**: 128 (`dnfw.ligature.live` WSLOTS, 25 words each), PATCH 0..127
  picks one (shown 1..128). Kept in each project's list after the slice area (`pools.c` F_WIRE,
  L_WIRE; read on LOAD and at power-on; a NEW project's are the factory patches), sent by the
  sample link into the pool's WIRE area (`link.c` K_WIRE, the magic last; a slot as it is edited).
  Seeded with the factory patches, slot k the one PATCH k played before: a saved sound sounds the
  same.
- **The DSP** decodes the slot's wiring into the voice every block (`live.decode`, the contract:
  any word reads as a safe wiring); with no table there, the factory patch as before.
- Includes v0.11 (held voices keep the DSP's time).
- Gate: `ligedit` (new: EDIT, BLOCK, the edits in the table, the list asked for, the screens);
  `ligature` (page 1 the PATCH screen, its p-locks on page 2); `pools` W1..W6 (the wirings in the
  lists, the DSP, LOAD, NEW, a power cycle, power cuts); the runner's `ligature` part (the seeded
  table, random wirings and garbage, bit-exact on the assembled code); unit tests.

**Known issues**

- No MOVE (FUNC + BLK) yet: a block is rebuilt where you want it.
- The BLOCK view shows a block's settings as the wiring holds them, not with page 2-4's offsets.
- Not yet seen on hardware: the screens' legibility on the unit's display.

**Tests**

1. A LIGATURE track, page 1: the grid; PATCH changes it.
2. YES: B, C-F and H edit the block; the sound follows at once.
3. YES on a block: BLOCK; YES back; FUNC + NO empties it; NO leaves.
4. SAVE, LOAD another project, LOAD back, power-cycle: the wiring is kept.
5. A NEW project: the factory patches.
6. Pages 2-4: names follow the blocks.

## v0.11 · VOICEKEEP

- **File:** `RIFT_v0.11_VOICEKEEP_OS1.11.syx` (`builds/v0.11-VOICEKEEP/`)
- **sha256:** `e0e477dcd82356a01681de3485b15a61a04cd1e70663b94822bbe27c3e206165`
- **Gated:** 2026-11-19, `CLEARED TO FLASH`
- **Source:** `5807099` (this repository)

**Adds**

- **Held voices keep the DSP's time** (a tester's report, 2026-11-19). The frame guard
  renders our voices in ORDER and leaves out, then steals, the ones that do not fit. ORDER was
  newest first (v0.29), so a melody over a held chord, or a REUSE re-strike, took the time and the
  held notes were stolen. Now each slot's note-off (the frame's mask 36) marks it released until its
  next note, and ORDER puts every released voice after every held one, newest first within each
  (`src/dnfw/perc/program.py`: RELS_OFF, SORTS_OFF, RELEASED_BIAS).
- SHARC runner part `fkeep` (gate group `sharc:fkeep`): two held FASCIA notes under a melody, the
  clock made to move so about three voices fit: the held notes sound to the end (on v0.10 both die
  within four blocks); three held with one re-struck over and over.

**Known issues**

- More notes held at once than the DSP can run: the newest still win.
- The REUSE report itself was not reproduced at the emulator's CPU level; its case is in `fkeep`.

**Tests**

1. A busy FASCIA or SILT track: hold a two-note chord, play a melody over it: the chord keeps sounding.
2. Hold a chord, re-strike one of its notes several times (REUSE): the others keep sounding.
3. Every RIFT machine plays as before.

## v0.10 · DIGIDRUM

- **File:** `RIFT_v0.10_DIGIDRUM_OS1.11.syx` (`builds/v0.10-DIGIDRUM/`)
- **sha256:** `783eafd2c4ea8f89cdbca9aa4a54316d84513ce31b369ef100f23160632dba52`
- **Gated:** 2026-11-19, `CLEARED TO FLASH`
- **Source:** `c81ef3a` (this repository)

**Adds**

- **DIGIDRUM** (type 22, where RESONATOR was), in MACHINE SEL after LIGATURE: six digital drum
  voices after the Syntakt's, BD Modern, SD Basic, SD Vintage, CP Vintage, CY Alloy, PC Carbon
  (`src/dnfw/digidrum/`: `model.py` the design, `live.py` the float32 contract, `program.py` the
  DSP program in FASCIA's walk, bit-exact to `live.Voice` for all six types).
  - Page 1 DRUM: TYPE (a choice, p-lockable per trig), TUNE, PNCH, DEC, and O1..O4, named and
    used by the TYPE (`dgd_own`, `smp_page.c` relabels them as TYPE turns).
  - Page 2 TONE: OVER, EQF, EQG (a peaking EQ), AMD, AMF (a tremolo), FLTF, FLTW (a base/width
    filter), LEV.
  - On the LINE pages, its formatters in `fmt.c`, its slides, its DDR records.
- `scripts/ship_gate.py`: the unit step runs `test/test_digidrum_program.py`; step `digidrum`
  (MACHINE SEL, the page, p-locks, LFO names, TRK + CLEAR on the ColdFire); the SHARC runner's
  `digidrum` (bit-exact to the live model) and `dstress` (every slot on DIGIDRUM at once).

**Known issues**

- A v0.8 RESONATOR track never re-saved in v0.9 opens as DIGIDRUM, with its old values read as
  DIGIDRUM's.
- The voices are matched to the Syntakt by ear, not yet by measurement against recordings.
- The CPU-limit voice drop (newest first) can take held notes on a busy track: see the
  tester's report in the work queue; not changed in this version.

**Tests**

1. MACHINE SEL: DIGIDRUM after LIGATURE; each TYPE plays.
2. P-lock TYPE on several trigs: each trig plays its own voice.
3. Turn TYPE: page 1's last four labels follow it.
4. Page 2: OVER, EQ, tremolo, filter and LEV each act.
5. With other tracks running: no new clicks or dropouts.
6. The other machines: unchanged from v0.9 (the gate's SHARC parts hold them bit for bit).

## v0.9 · LINE

- **File:** `RIFT_v0.9_LINE_OS1.11.syx` (`builds/v0.9-LINE/`)
- **sha256:** `7dd50b8d21cbf187e44a975d44fcaaab2f4740559e2a434ddf74acf0c7be9e1d`
- **Gated:** 2026-11-19, `CLEARED TO FLASH`
- **Source:** `9005794` (this repository)

**Adds**

- **LIGATURE listed** in MACHINE SEL (`LISTED = True`, `src/dnfw/ligature/machines.py`).
- **RESONATOR removed** (owner, 2026-11-18; 75210b9 and 3d4e6b1 reverted). A v0.8 RESONATOR track loads as FM Tone, as any type RIFT lacks.
- **The manual:** `rift-manual.html`, behind the MANUAL button on the patcher's RIFT version row.

- **LINE**, the new page style for RIFT's machines: FASCIA, ORGAN, SILT and LIGATURE. It is drawn by `fsc_page_draw` in
  `csrc/sampler/smp_page.c`; the glyphs are listed in `pages.py` (`LINE_GLYPHS`, each machine's
  `lglyph`).
  - Two rows of four cells in the knobs' layout. Each cell is a 17 x 12 glyph that moves with
    its value, and its label under it.
  - Choices are drawn as boxes with the word inside, scrolling when the choice changes.
  - No side panel, and the stock SYN box is not drawn under it. The page dots stay.
  - Values show the Syntakt way: while a knob turns, while SYN is held, or while a trig is
    held. A p-locked cell is drawn inverted while its trig is held, with its locked value.
- `scripts/ship_gate.py`: the five machine UI steps read the new cells.

**Known issues**

- Not yet seen on hardware: the new screens' timing and legibility on the unit's display.

**Tests**

1. Every RIFT machine's pages: nothing overlaps, nothing is clipped, the track number is clean.
2. Turn each knob: its glyph moves and its value shows, then hides.
3. Hold SYN: every value shows.
4. P-lock controls, then hold that trig: the locked cells are inverted, with their values.
5. A choice control (FASCIA's modes, SILT's): the box scrolls to the new word.
6. LIGATURE from MACHINE SEL: plays, its pages draw, its p-locks hold.
7. Sound: unchanged from v0.8 (the gate's SHARC parts hold every engine bit for bit).

## v0.8 · RESONATOR

- **File:** `RIFT_v0.8_RESONATOR_OS1.11.syx` (`builds/v0.8-RESONATOR/`)
- **sha256:** `9965a3533162719d2e78f9592919efe582d053d926496c171286e5cebfc7e420`
- **Gated:** 2026-11-18, `CLEARED TO FLASH`
- **Source:** `4ea8dfd` (this repository)

**Adds**

- **RESONATOR** (MACHINE SEL: "Resonator" / "RES", type 22): the Rings-style modal resonator from
  the DN2 mk2 mod's early versions (v0.6-v0.25, `docs/rings.md` there), rebuilt as a RIFT machine
  in FASCIA's walk. 24 two-pole modes a voice, struck by a mallet blended with a noise burst.
  - One page: **TUNE** (semitones, -64..+63), **LEV**, **STRC** (0 a string's harmonic series,
    the middle a free bar, the top a plate or bell), **BRIT** (the mallet's width and how fast
    high modes die), **DAMP** (0.1 to 12 s), **POS** (where it is struck), **EXCT** (mallet to
    noise), **HIT** (how hard).
  - Every control p-locks, slides and is an LFO destination; turning a knob shows its value.
  - Each note latches its pitch at the trig; the modes keep ringing through a retrigger. A voice
    that has rung out costs nothing. When time runs short, the newest notes are kept.
- `src/dnfw/reson`: live.py (the sound), program.py (the DSP, bit for bit to live), machines.py.

**Known issues**

- Its screen is the standard RIFT page for now; the new LINE screen style comes later.
- Not yet tested on hardware: RESONATOR's sound and DSP load on the unit.

**Tests**

1. MACHINE SEL: Resonator after Silt. A note rings at its pitch; TUNE moves it in semitones.
2. STRC from 0 to 127: string, then marimba bar, then bell.
3. DAMP short and long; BRIT dark and bright; EXCT to noise.
4. Chords of four on one track; several RESONATOR tracks at once: listen for dropouts.
5. P-lock STRC and DAMP on single trigs; an LFO on POS; a slide on TUNE.
6. SAVE PROJECT, power-cycle, reload with RESONATOR tracks.

## v0.7 · FLEXPOOL

- **File:** `RIFT_v0.7_FLEXPOOL_OS1.11.syx` (`builds/v0.7-FLEXPOOL/`)
- **sha256:** `320a8cce74f91135b2bc7c02828593ee1d6e636d0f1ec63b87a92ebf0ed83143`
- **Gated:** 2026-11-18, `CLEARED TO FLASH`
- **Source:** `23cbc87` (this repository)

**Adds**

- **FLEX from the DN2 mk2 mod** (dn2mk2-firmware `3f314b4`..`5414008`, its v0.54 to v0.57; not
  DDRW, the Monomachine's):
  - the eight FLEX buffers in every sample machine's SAMP, past 127 as B1..B8: knob, list and
    p-locks; a track on Bn plays that buffer's playing take (`docs/flex-pool.md`);
  - MUTE SRC mutes the source only while the FLEX track plays; the REC 1/REC 2 names are gone;
    the F bank letter for buffers;
  - FILE NAME, RENAME and CREATE FOLDER on the Digitone's own NAME screen (`docs/name-screen.md`).
- **Values on RIFT's machines** (owner, 2026-11-17): FASCIA's, ORGAN's, SILT's (and LIGATURE's)
  pages show a just-turned knob's value in its label's place for a second, its lock with a trig
  held, as stock and the sample machines do (v0.48's rule; before, only with SYN held).
- **ORGAN:** BLOM is the breath's attack (Error Kit): it scales the breath and its edge noise,
  not the voice.
- **Start-up:** the campfire animation (80 frames; robots drumming, the camera to the sky, the
  smoke spells RIFT), the RIFT version over its last frame.
- **LIGATURE** (type 21) is in the build, engine and gate steps, but held from MACHINE SEL until
  its block-and-cable screens exist (owner, 2026-11-17).

**Known issues**

- Not yet tested on hardware: the FLEX buffer rows and the NAME screen on RIFT, the new
  start-up animation's timing on the unit.

**Tests**

1. Record a FLEX take; a ONESHOT track's SAMP past 127 to B1 plays it; the list shows FLEX BUF 1.
2. An empty buffer (FLEX EMPTY n) plays nothing.
3. SAMP p-locked to B2 on one trig.
4. MUTE SRC: the source is muted only while the FLEX track plays.
5. Sample RENAME and CREATE FOLDER open the stock NAME screen; YES keeps, NO aborts.
6. ORGAN, BLOM up: the breath swells in, the tone is not delayed.
7. A p-locked trig held on FASCIA, ORGAN and SILT, a knob turned: its cell shows the lock.
8. Power on: the campfire animation, then RIFT 0.7 on the last frame; boot completes.
9. MACHINE SEL lists Fascia, Organ, Silt (no Ligature).

## v0.6 · SILT

- **File:** `RIFT_v0.6_SILT_OS1.11.syx` (`builds/v0.6-SILT/`)
- **sha256:** `597242a434ea3c1d36719cecfe9b74a9f980e321735cce5614ff9230f4a2e531`
- **Gated:** 2026-11-17, `CLEARED TO FLASH`
- **Source:** `883af79` (this repository)

**Adds**

- **SILT**, RIFT's third machine (MACHINE SEL: "Silt" / "SLT", after ORGAN): material
  synthesis. A material (FIBER, SILT, SKIN, FLUID) played by a gesture (BOW, SCRAPE, STACC,
  TREMO, SPICC, LEGNO, GLISS, FRACT, SWELL, QUAKE), alone or as an ensemble (SOLO, MASS,
  MASS-8, SWARM). Four pages: MATTER, CONTACT, STRUCTURE and CONFIG.
  - Velocity strikes harder and bows faster; in MASS it also sets how many players join. The
    gate length is how long the gesture is held. LOOP re-starts it while the gate is open.
  - Page 4 (CONFIG) is chosen per trig and can be p-locked. Every page 1 to 3 control
    p-locks, slides and is an LFO destination; SHAPE, TUNE and QUAL are not LFO destinations.
  - SILT is the heaviest engine. QUAL sets its DSP cost (ECO, NORMAL, DEEP). When time runs
    short, the newest notes are kept and older voices are left out, as on FASCIA and ORGAN.
- **ORGAN** (Error Kit's requests on Discord):
  - **BLOM** opens the pipe slowly into the note (30 ms to 3 s); the breath you hear as it
    opens is EDGE's, so EDGE at 0 gives a clean swell for drones.
  - **MTUN** (Mixture Tune) replaces PHRM: it tunes the mixture down, 0 to 36 semitones.
    PERC stays on the 2nd harmonic.
  - **MCHR** (Mixture Character) replaces VELO: the mixture's pipe morphs toward a trumpet
    (toward a flute when the stop is TRUMPET), from glassy to buzzy. The organ plays at one
    level; PVEL still puts velocity on the pressure.

**Known issues**

- v0.5 ORGAN sounds with MIXT up sound different: their old PHRM value reads as MTUN (2ND as
  about 9 semitones down, 3RD as about 27) and VELO as MCHR. Set MTUN and MCHR to 0 to get
  the plain mixture back. v0.5 sounds that used BLOM have less breath unless EDGE is up.
- SILT's materials are not yet level-matched: FIBER plays about twice as loud as the others.
- Not yet tested on hardware: SILT's sound and DSP load on the unit, 16 SILT voices at once.

**Tests**

1. MACHINE SEL: Silt after Organ. The init sound: a bowed string, in tune; hold notes of
   different lengths (the gate is the bow).
2. MAT through FIBER, SILT, SKIN, FLUID; GEST through all ten; MODE SOLO, MASS, MASS-8, SWARM.
3. Velocity soft and hard in MASS (fewer and more players).
4. LOOP 16TH and FREE on a long gate; p-lock MAT and GEST on single trigs.
5. An LFO on PRESS and on MORPH; a slide on GLISS.
6. 8 SILT tracks at QUAL DEEP playing chords: listen for dropouts and watch the CPU flag;
   then ECO.
7. ORGAN: BLOM high, EDGE 0 on a long note (a clean swell); EDGE up (breath as it opens).
8. ORGAN: MIXT up, then MTUN through its range and MCHR from 0 to 127.
9. A v0.5 ORGAN project: it loads; sounds without MIXT sound as before.
10. SAVE PROJECT, power-cycle, reload with SILT tracks: they come back.

## v0.5 · BREATH

- **File:** `RIFT_v0.5_BREATH_OS1.11.syx` (`builds/v0.5-BREATH/`)
- **sha256:** `5798c52ff588e3f557c9c99e89a625b8a4784e7304f8401f92107b6d528e26ea`
- **Gated:** 2026-11-17, `CLEARED TO FLASH`
- **Source:** `41ca2ab` (this repository)

**Adds**

- **ORGAN: two new pages.** Everything on them starts at 0, and at 0 the organ is v0.4's,
  sample for sample (the owner: "do not change the core sounds").
  - **SYN3 ATTACK:** PERC (a Hammond-style percussion: a clean sine ping at each note), PDEC
    (its decay, a tick to a bell), PHRM (the ping on the 2ND or 3RD harmonic), KCLK (key click:
    a short contact click), VELO (velocity sensitivity: harder notes louder, with a stronger
    ping and click), MIXT (a mixture: high pipes above the stop, shimmer), ROTR and RSPD (a
    rotor: the level and tone swirl and the pipes waver, the speed easing between settings).
  - **SYN4 BREATH** (from the owner's flute clip): BRTH (the air's turbulence inside the tone:
    level, pitch and brightness flutter from within), TURB (how fast: a slow waver to a 50 Hz
    rasp), BREK and BDEP (a voice-like break: the tone cracks down into a rough half-pitch
    growl and recovers), PRES (blowing pressure: sharper, likelier to break), BLOM (each note
    blooms from breath into tone, up to 3 s), EDGE (breath heard through the pipe), PVEL
    (velocity on the pressure).
  - Every new control is p-lockable and slides; all but BLOM, EDGE and PVEL are LFO
    destinations (their records take no modulation).
  - **Organ sounds made in v0.4 sound exactly as before.** Their pages 3 and 4 show leftover
    numbers (64s) and stay off; the first turn of any knob on those pages sets both pages to
    their defaults (all off) and moves the turned knob from there.
- **CELESTE** fades its rank in and out instead of switching it (a tester: a click turning CELST
  from 0 to 2 and back).
- **The tremulant's sine** is now computed exactly as the model: past three quarters of each
  cycle v0.4's DSP was off by up to 0.01 % (inaudible; found by a longer test).

**Tests**

1. An ORGAN sound from v0.4: it sounds as before. SYN3 and SYN4 show numbers; turn PERC: the
   ping starts from the bottom and every other page 3 and 4 control reads its default.
2. A new ORGAN track: SYN3 and SYN4 at their defaults (PERC, KCLK, MIXT, ROTR, BRTH, BREK,
   PRES, BLOM, EDGE at 0): the organ as in v0.4.
3. PERC up on fast notes: the ping; PDEC short to long; PHRM 2ND and 3RD.
4. KCLK on fast notes; VELO up and play soft and hard.
5. MIXT up; ROTR up, RSPD slow then fast (the speed eases over).
6. BRTH up, TURB slow to fast; BREK and BDEP up (the breaks), PRES up (more of them).
7. BLOM up on long notes (breath into tone); EDGE up.
8. CELST from 0 to 2 and back on a held note: no click.
9. SAVE PROJECT, power-cycle, reload with pages 3 and 4 set: they come back.
10. v0.4's tests, if v0.4 was never flashed.

**Known issues**

- ORGAN's presets are still not shipped as sounds (docs/organ.md).

## v0.4 · ORGAN

- **File:** `RIFT_v0.4_ORGAN_OS1.11.syx` (`builds/v0.4-ORGAN/`)
- **sha256:** `eaf9b205dc629cde303ae8a3c155e5a3b3e43995addfc9f9e1590221b3b1376a`
- **Gated:** 2026-11-16, `CLEARED TO FLASH`
- **Source:** `f6bb341` (this repository)

**Adds**

- **ORGAN** (MACHINE SEL, after FASCIA), RIFT's second original machine: the pipe organ of the
  owner's Ravel firmware for the M-VAVE FM-1, the same engine at 48 kHz (its samples equal Ravel's
  own C to within the SHARC's divide, far below hearing). Five stops (FLUTE, NACHTHORN, PRINCIPAL,
  GAMBA, TRUMPET), each a set of pipe tables that change with pitch as real ranks do; seven
  drawbar ranks; the pipes' speech, chiff, wind and air; a tremulant and a celeste.
  - **SYN1 RANKS:** STOP; 16FT, 8FT, 4FT, NAZ (the Nazard, 2 2/3 ft), 2FT, TIER (the Tierce,
    1 3/5 ft), 1FT: each rank's level.
  - **SYN2 PIPES:** CHIFF (the pipe's breathy onset), SPCH (speech: how slowly the pipes speak,
    the lower ranks slower), SPRD (spread: the ranks speak one after another), AIR (wind noise
    in the pipes), WIND (an unsteady wind: pitch and level), TREM and RATE (the tremulant),
    CELST (a celeste rank beside the 8', detuned up).
  - It starts at Ravel's own sound: NACHTHORN, 8FT 110, 4FT 70, 2FT 40, CHIFF 40, SPCH 50,
    SPRD 40, AIR 25, WIND 30, RATE 60.
  - Every control is p-lockable, an LFO destination and slides (STOP steps, as a choice).
  - An organ plays until the next note on its track, as the Monomachine's machines did: the
    DN2's AMP envelope shapes what is heard (set a release).
  - ORGAN runs in FASCIA's program, under the same DSP-time guard; it costs much less than a
    FASCIA voice.
- **FASCIA fixes** (owner, 2026-11-15):
  - A new FASCIA track starts as the demo vibraphone (STRIKE into a VIBE bar over a TUBE) with
    CHAR 0 again: CHAR 127 drove every sound hard into its saturator.
  - **TRK + CLEAR** on a FASCIA or ORGAN track now restores that machine's own defaults (it used
    to reload stock's record defaults: HARD 100, DUST 64, TUNE +36, DAMP 127 and so on).
  - **FUNC + turn on GEOM and SHIFT** (centre-zero knobs): toward the middle lands on 0, from 0
    on the end that way.

**Tests**

1. MACHINE SEL -> ORGAN on an empty track (after FASCIA in the list): SYN1 shows STOP NACH and
   the ranks; a held note sounds an organ at once.
2. Each STOP (FUNC + turn: one a click); each rank alone; the 16FT rank on a low note.
3. SYN2: CHIFF and SPCH on fast notes; SPRD high (the ranks enter one by one); TREM with RATE;
   CELST against the 8FT.
4. A chord over four tracks or a fast arpeggio (the steal: no click on a retrigger).
5. P-locks and an LFO on 8FT and on CELST; a slide.
6. Switch a sounding track between FASCIA and ORGAN: each starts clean at its next note.
7. SAVE PROJECT, power-cycle, reload: the organ track comes back the same.
8. FASCIA from MACHINE SEL: the vibraphone, CHAR 0. Turn a few knobs, then TRK + CLEAR: the
   vibraphone's values come back (not HARD 100 / DUST 64 / TUNE +36).
9. FUNC + turn on GEOM and on SHIFT from either side: it stops at 0; again from 0: the end.
10. v0.3's tests, if v0.3 was never flashed.

**Known issues**

- As v0.3. FASCIA with BEND up and DAMP near 0 can sustain on some hits and decay short on
  others, and now and then a voice cuts out (the owner's report, 2026-11-15): BEND's glide can
  feed a long-ringing body. Lower BEND (10 or less) or raise DAMP until the fix lands.
- ORGAN's presets (Ravel's INFINITE, PLENUM, VOX CELESTE, FLUTE 4', TROMPETTE) are
  not shipped as sounds yet: their settings are in docs/organ.md.

## v0.3 · FLEX

- **File:** `RIFT_v0.3_FLEX_OS1.11.syx` (`builds/v0.3-FLEX/`)
- **sha256:** `187972b3ea31849ac9eacb68674d7cad2e579589eb0898501d55c32f8f110a6c`
- **Gated:** 2026-11-14, `CLEARED TO FLASH`
- **Source:** `f366203` (this repository)

(v0.2, FASCIA's DAMP alone, was folded into this one before it was published.)

**Adds**

- **FLEX as the DN2 mk2 mod's v0.53 has it** (RIFT v0.1 had v0.51's):
  - **MUTE SRC** (REC SETUP): the SRC track leaves the mix while FLEX REC records it (its
    LEVEL and FX sends faded to 0 in the frame), and comes back when MUTE SRC is off.
  - The **RECORDER's R.LEN** counts steps at the pattern's scale (R.LEN 64 stops after 64).
  - A **FLEX voice plays the buffer its own BUF names**, the step's lock applied (a BUF lock on
    a playback trig was ignored); FLEX REC still records into the track's BUF.
  - FUNC + turn moves FLEX REC's **R.LEN a bar** (16 steps) a detent.
  - **PLAY**: two detents a choice (was four).
  - A switch to FLEX sets the track's **trig length to INF** (hear the whole take).
  - FLEX's **BUF** knob holds one value a buffer (four detents a buffer); a locked BUF keeps its
    number in the label's place while highlighted.
  - FLEX REC lights the page LEDs from its own page.
- **FASCIA's DAMP** starts at **28** when FASCIA is chosen on a track (was 60): the bodies ring
  about four times longer (T60 about 3.2 s against 0.7 s). Saved sounds keep their own DAMP.
- **FASCIA's CHAR** starts at **127** (was 0: hardly heard otherwise). Only the panel's start:
  the audition patches sound as before.
- **FASCIA's TUNE with FUNC + turn jumps by octaves**, as fw1's tunes do: 0, 32, 64, 96, 127
  (-2, -1, 0, +1, +2 octaves), to the next one the knob's way. Without FUNC it moves as before.

**Tests**

1. FLEX REC with MUTE SRC on: the source track is silent in the mix but recorded; MUTE SRC off,
   it is back.
2. RECORDER, R.LEN 64 at a 2x pattern scale: it stops after 64 steps.
3. FLEX: lock BUF on a playback trig to another buffer: that trig plays the locked buffer.
4. FUNC + R.LEN: a bar a detent. PLAY: two detents a choice.
5. Switch a track to FLEX: its trig length reads INF.
6. MACHINE SEL -> FASCIA on an empty track: SYN2's DAMP reads 28, SYN3's CHAR 127, and a hit
   rings long.
7. FASCIA's TUNE (SYN2), FUNC held: each click lands on the next octave (0, 32, 64, 96, 127);
   without FUNC it turns smoothly.
8. v0.1's tests, if v0.1 was never flashed.

**Known issues**

- As v0.1. FLEX's v0.53 behaviour is the mod's, gated here on RIFT's build; the mod's own
  known issues for v0.53 apply.

## v0.1 · FASCIA

- **File:** `RIFT_v0.1_FASCIA_OS1.11.syx` (`builds/v0.1-FASCIA/`)
- **sha256:** `dc2b9f7c64c01d214df30dd600a99bc787a4ce16d4e54c40534cd346e2b05462`
- **Gated:** 2026-11-13, `CLEARED TO FLASH`
- **Source:** `eeb191d` (this repository)

**Adds**

- **FASCIA** (MACHINE SEL), the physical and spectral percussion and tuned-body engine of
  the approved pass-3 tour: two exciters into two coupled modal bodies, thru-zero FM, ring
  and frequency shift, a spectral morph, formants, water, folding, drive and a low-pass gate.
  Pages SYN1 EXCITERS, SYN2 RESONATORS, SYN3 SPECTRAL, SYN4 ONSET/INTERACT.
- Every control p-lockable and slid; all but ATK, FDBK and VARY are LFO destinations.
- The Machinedrum (PERC) and Monomachine engines are gone. A DN2 mk2 sound or project with
  one of them opens that track as FM Tone, as stock opens any machine it lacks.
- Kept from the DN2 mk2 mod (v0.51): ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE, FLEX;
  the +Drive library and per-project pools; the recorder and FLEX REC; Direct Jump;
  parameter slides; ERASE MOD DATA.
- Stock start-up screen; "RIFT v0.1" at the top of the +Drive browser.

**Tests**

1. MACHINE SEL → FASCIA on a track: four pages, every knob, the choice boxes (TYPA, TYPB,
   BODA, BODB, CTYP, XMOD).
2. Play the audition patches' kinds of sound: glass, bells, bars, drums, bowed and blown,
   water. Listen for clicks at note starts and ends.
3. P-locks and slides on FASCIA's controls; an LFO on several of them (ATK, FDBK and VARY
   are not offered).
4. Chords and fast rolls on one FASCIA track: how many notes hold before one drops, and
   whether the drop is clean. Watch the DSP LOAD meter (FUNC held).
5. FASCIA beside sample tracks playing: the samples must never crackle.
6. SAVE PROJECT with FASCIA tracks, power-cycle, reload; a preset and a sound lock.
7. Load a DN2 mk2 project with a PERC or Monomachine track: the track is FM Tone, nothing
   else changes.
8. The sample machines and the recorder as on DN2 mk2 v0.51.

**Known issues**

- FASCIA is heavy on the DSP. On the emulator's memory clock about 3 voices of the heaviest
  patches (water, snare wires) fit at once, about 6 of a typical one and 8 of the lightest
  (kalimba). Past that the guard drops a FASCIA voice for that moment; sample voices get
  their time first. The unit's DSP LOAD meter gives the real numbers.
- OS 1.11 only.
