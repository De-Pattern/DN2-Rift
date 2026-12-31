# RIFT

**A second firmware for the Elektron Digitone II, built around new engines with no compromises.**

RIFT puts nine new synthesis, drum and effect machines beside the Digitone II's own, plus the Digitakt II's sample
machines, a recorder, Octatrack-style live buffers, parameter slides and microtuning. It is separate from the [DN2 mk2 mod](https://github.com/De-Pattern/dn2mk2-firmware), which has the
Machinedrum and the Monomachine instead. You run one or the other.

**Build it:** the [DN2 Mod Patcher](https://de-pattern.github.io/dn2mk2/patcher.html#rift), in your browser, from your own copies of
Elektron's OS files. **Manual:** [every page and control](https://de-pattern.github.io/dn2mk2/rift-manual.html) ·
[quick guide](https://de-pattern.github.io/dn2mk2/rift-quick.html)

> **Status: in development, released in small steps** (see [FIRMWARE.md](FIRMWARE.md) and the
> `builds` branch). Nothing is released until it has passed the full safety gate
> (`scripts/ship_gate.py` printing `CLEARED TO FLASH`).
>
> **Not made or supported by Elektron.** Unofficial firmware, built from your own copy of
> Elektron's OS; no Elektron firmware is in this repository. You flash it at your own risk.

## Everything it adds over stock

The stock machines, sequencer, projects and presets are all still there, except for the few changes at the end of this
list. It follows v0.61, the main release; *(TEST build)* marks what is only in the newest test build. How it compares
with DN2 mk2: [the patcher's Features section](https://de-pattern.github.io/dn2mk2/patcher.html#features).

**Machines**

| | machine | what it is |
|---|---|---|
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/fascia.png" width="46" height="32" alt=""> | **FASCIA** | Struck, bowed and blown bodies: skins, plates, bars, bells, glass, tubes and strings. The newest test build has it rewritten from scratch. |
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/organ.png" width="46" height="32" alt=""> | **ORGAN** | A pipe organ: five stops, seven drawbar ranks, wind, chiff, tremulant, a rotor, and breath you can play like a flute. |
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/silt.png" width="46" height="32" alt=""> | **SILT** | Four materials (fiber, silt, skin, fluid) played by ten gestures, from a bow stroke to a quake, by one player or an ensemble. |
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/junction.png" width="46" height="32" alt=""> | **JUNCTION** | Six drums, each a small electrical network struck by a pulse of charge. TYPE can be p-locked: a whole kit on one track. |
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/contour.png" width="46" height="32" alt=""> | **CONTOUR** | Wave terrain synthesis: an orbit over one of eight surfaces, and the height under it is the sound. |
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/spall.png" width="46" height="32" alt=""> | **SPALL** | Clicks, dust, tiny tones and digital chips on a random clock, rung through two resonators. |
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/strata.png" width="46" height="32" alt=""> | **STRATA** | Twelve partials of a material that push on each other, crumble, settle or fall apart. |
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/smear.png" width="46" height="32" alt=""> | **SMEAR** | A granular, time-stretching looper for samples and live takes, after the Qu-Bit Nebulae. |
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/chorus.png" width="46" height="32" alt=""> | **CHORUS** | An FX machine: the Monomachine's chorus, on the inputs or on any track. |
| <img src="https://de-pattern.github.io/dn2mk2/icons/machines/ligature.png" width="46" height="32" alt=""> | **LIGATURE** | A patchable synth of twelve blocks you wire on screen, 128 patches a project. In v0.61; out of the newest test builds for now. |

**Only in this firmware**

- **STRATA FIELD** *(TEST build)*: A second way to play STRATA, on its own row in MACHINE SEL: single tones wake up inside the sound and answer each other.
- **The FELT filter** *(TEST build)*: A warm lowpass for any track that gets darker the harder you drive it, on Lowpass 4's page. Its sounds open as Lowpass 4 on other firmware.
- **MSTR DRIVE TAPE**: The master overdrive knob drives a tape saturation and soft clipper instead of the stock overdrive. Chosen per project.
- **FLEX records a bus**: SRC BUS records the sum of any tracks you pick with the [TRIG] keys.
- **+Drive export**: Copy samples and whole folders from the +Drive back to your computer as WAV files.
- **RIFT SETTINGS**: A menu of its own: how strictly the DSP guard works, the master drive, and live DSP timing when you hold [FUNC].
- **PARK VOICES** *(TEST build)*: A stock FM TONE voice that has been silent for a second rests until its next note, which leaves more time for the other tracks. On or off in RIFT SETTINGS.
- **The metronome stays out of recordings** *(TEST build)*: You hear the click, but it is not recorded into a take and does not start a threshold recording.
- **USB MULTI/MIDI** *(TEST build)*: Every track, the main mix, the send effects and the inputs as 42 USB audio channels, with no driver and no Overbridge. Experimental, and off unless you choose it: turn your speakers down first.
- **Locked voices go last** *(TEST build)*: When a moment is too full for every note, the notes of tracks with locked voices are the last to give way.
- **The sample knob turns like a Digitakt II's** *(TEST build)*: A slow turn moves one sample at a time, with a small stop before the FLEX buffers.
- **Works beside DN2 mk2's samples** *(TEST build)*: RIFT finds the samples in DN2 mk2's banks B, C and D at power-on and never loads or records over them.

**Sampling**

- **The Digitakt II's sample machines**: ONESHOT, STRETCH, REPITCH, GRID and SLICE, with its own sample engine.
- **A +Drive sample library**: Up to 16,384 samples in folders, folders inside folders. Rename, move, preview and delete on the instrument.
- **400 MB of project RAM**: Each project has its own list of samples, loaded when you open it.
- **Your own samples over USB**: Send WAV, AIFF, FLAC, MP3 and more from the browser page or the Transmit app for Windows.
- **Project sample backup**: Save a project's samples to a .zip with their names, folders and slices, and put them back.
- **P-lock and LFO the sample**: SAMP and SLCE take p-locks and LFOs, so a track can step through your samples.

**Slicing**

- **Up to 64 slices**: From the WAV's cue points, a grid, or detected hits.
- **A slice editor**: Edits play live, with zero-crossing snap, split and zoom.
- **Slices on the keys**: The [TRIG] keys play slices in KEYBOARD mode.
- **ALLOCATE SLICE**: On a GRID track: locks slices onto its trigs, in order or at random.

**Recording**

- **A sample recorder**: Records the inputs, the main mix or any track, with a threshold, input monitoring, trim, name and assign. Each take is copied to the +Drive too. [FUNC] + [UNISON], the key that opens VOICE SETUP
- **FLEX live buffers**: Eight buffers, after the Octatrack. Recorder trigs on the sequencer record a track, the inputs or the mix while the pattern plays.
- **Takes in every sample machine**: Any sample machine can play a FLEX buffer: slice it, stretch it, reverse it.
- **MUTE SRC**: Takes the source track out of the mix while its take plays.

**Sequencer**

- **Parameter slides**: P-locks that glide to their value, for a set length or until the next trig. TRIG page 2
- **Direct Jump**: The pattern you cue takes over on the next step and carries on from the same position. Hold [PTN], then [YES]
- **The arpeggiator on MIDI tracks**: Its notes go out over MIDI.
- **Arp offsets in key**: Offsets count steps of the scale, not semitones.
- **In-key transpose**: Move a track by steps of its scale. [KEYBOARD] + [FUNC] + [+] / [-]

**Keys and tuning**

- **Microtuning**: 11 factory tunings and 8 of your own, on or off for each track.
- **Keyboard HOLD**: A sustain pedal for every track; held notes latch. [PTN] + [KEYBOARD]

**Sound and system**

- **A stereo plate reverb**: On the stock REVERB page, in place of the stock reverb.
- **A DSP guard**: When there is more to play than time to play it, a voice sits out for a moment instead of the audio breaking up.
- **Its own start-up animation**: So you always know which firmware you are on.
- **ERASE MOD DATA**: Clears everything the firmware keeps on the +Drive, before going back to stock.

**What changes from stock**

- Built on **OS 1.11**, so OS 1.12's main-output routing (Outbox 8) isn't there.
- The plate **replaces** the stock reverb: every project's reverb sounds different.
- **[PTN] + [KEYBOARD]** is HOLD and **[FUNC] + [UNISON]** opens the recorder, in place of what stock does with them.
- RIFT has no Machinedrum or Monomachine machines, no PERFORM and one sample bank instead of four. From DN2 mk2, those tracks open as FM Tone.

## More

- The plan and its state: [docs/rift.md](docs/rift.md)
- FASCIA, every control and what it does: [docs/fascia.md](docs/fascia.md)
- The DN2 mk2 mod's README, kept for its install, recovery and testing notes:
  [docs/DN2MK2-README.md](docs/DN2MK2-README.md)

## Credits

- **THOLET** (the piano, v0.15) is **Error Kit**'s concept. Its hammer transients are from the
  Versilian Community Sample Library's Kawai grand (CC0).
- MON, MICROTUNING, KEYBOARD HOLD, the SLICE editor and FLEX's levels come from the DN2 mk2 mod.
- The arpeggiator on MIDI tracks is **Angel Linares**'s (upstream, angellinares/dn2_firmware_explore);
  ARP OFS IN SCALE and in-key transpose are **w-winter**'s (upstream, the same repository), both
  applied as DN2 mk2 applies them (docs/midiarp.md, docs/inkey.md; AGPL-3.0, THIRD-PARTY.md).
- SMEAR's VOC is built on **heavylight**'s keyframe time stretching (Capicola, dt2-keyframer).

Licence: AGPL-3.0 (LICENSE); third-party notices in THIRD-PARTY.md.
