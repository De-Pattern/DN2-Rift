#!/usr/bin/env python3
"""Writes site/rift-manual.html: RIFT's manual (the patcher's MANUAL button and its "What's new").

The control tables come from each machine's own module (names, pages, choices, start values), so
they can never disagree with the firmware; the prose is here. A machine whose module this tree
does not have (THOLET before v0.15) is left out, and so is its version entry.

    python3 scripts/gen_rift_manual.py [--out site/rift-manual.html]

Owner, 2026-11-20: "update the manual for every new feature and go in depth with the machines,
especially each control and especially ligature and what each block does/how to use it".
"""
from __future__ import annotations

import argparse
import html
import importlib
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def E(s: str) -> str:
    return html.escape(s, quote=False)


def have(mod: str) -> bool:
    try:
        importlib.import_module(mod)
        return True
    except ImportError:
        return False


HAS_THOLET = False                      # v0.22 (owner: "it still mentions tholet"): THOLET (v0.15..v0.16) is gone from the manual
HAS_PLATEAU = have("dnfw.plateau.machines")      # RIFT v0.17: the first FX machine
def _glass_on() -> bool:
    try:
        from dnfw.glass import program as _gp      # RIFT v0.45: RUBBER's DSP pass (glass.coldfire.ON offers ANALOG 2's filters)
        return bool(_gp.RUBBER)
    except ImportError:
        return False


HAS_GLASS = _glass_on()                          # RIFT v0.18: the FLTR type GLASS (v0.24 RUBBER; v0.28: pulled)
def _a2f_on() -> bool:
    try:
        from dnfw.glass import coldfire as _gc     # RIFT v0.46: the filters out (glass.coldfire.ON False)
        return bool(_gc.ON) and have("dnfw.a2filters.program")
    except ImportError:
        return False


HAS_A2F = _a2f_on()                              # RIFT v0.45: ANALOG 2's filters (w0ts), FLTR types 6..10 (v0.46: out)
HAS_CONTOUR = have("dnfw.contour.machines")      # RIFT v0.19: wave terrain
HAS_SPALL = have("dnfw.spall.machines")          # RIFT v0.25: particles
HAS_STRATA = have("dnfw.strata.machines")        # RIFT v0.41: the matter
def _contact_listed() -> bool:
    try:
        from dnfw.contact import machines as _cm   # RIFT v0.46: pulled from MACHINE SEL (the owner)
        return bool(_cm.LISTED)
    except ImportError:
        return False


HAS_CONTACT = _contact_listed()                  # RIFT v0.31: the FX machine (v0.46: out of MACHINE SEL)
FASCIA_1 = importlib.import_module("dnfw.fascia.machines").FASCIA_V1
HAS_CHORUS = have("dnfw.chorus.machines")        # RIFT v0.33: kittito's Monomachine chorus, an FX machine


def has_smear() -> bool:
    try:
        from dnfw.sampler import machines as SM
        return hasattr(SM, "SMEAR_RECORDS")
    except ImportError:
        return False


HAS_SMEAR = has_smear()

# --------------------------------------------------------------------------------------------
# What each control does. Keys are the panel's names; text is plain (escaped) except <b>/<i>
# written here on purpose (kept as markup: R() marks a string as raw).
# --------------------------------------------------------------------------------------------


class R(str):
    """raw markup"""


# FASCIA 2 (0.62-t11; fascia.machines.FASCIA_V1 False)
FASCIA2 = {
    "EXCT": "Exciter: what sets the body moving. MALLET a single push, soft or hard. HAMMER a mallet with the felt's rebound. PLUCK a short burst of noise, as a pick. BOW friction, sounding for as long as the note is held. BLOW breath through a reed, held the same way. DUST no strike at all: only the grains DUST scatters. Controls an exciter does not hear show --.",
    "HARD": "Hardness: how long the mallet or hammer touches the body, from 4 ms of felt (0) to 0.15 ms of metal (127): short contact is brighter. On PLUCK, a short bright pick against a long dull one.",
    "VEL": "Velocity to hardness: how much a harder hit also hardens the MALLET or HAMMER. At 0 velocity changes only the level.",
    "PRES": "Pressure: the bow's weight on the body, from slipping and airy to gripping; on BLOW, the breath's pressure.",
    "SPED": "Bow speed: how fast the bow moves. Faster is louder.",
    "AIR": "Air: breath noise in BLOW.",
    "DUST": "Dust: random small impacts for as long as the note is held, on top of any exciter; sparse low down, a rain at the top. With EXCT on DUST it is the whole sound.",
    "CLIK": "Click: 2 ms of noise at the strike, straight to the output, following velocity.",
    "BODY": "Body: what rings. MODAL a skin, plate, bell, chime or glass (MATL picks). TINE an electric piano's tine and tonebar through its pickup. BAR a tuned bar, marimba to vibraphone to free bar (GEOM). COUPLED two MODAL bodies joined by COUP. TUBE a closed pipe, odd harmonics. STRING a string. COUPLED costs the DSP the most, STRING and TUBE the least. Controls a body does not have show --.",
    "TUNE": "Tune: in semitones, as the stock machines' (64 is the note); FUNC + turn jumps by octaves.",
    "GEOM": "Geometry. BAR: a marimba's tuned bar at 0, a vibraphone's in the middle, a free bar (glassier, less in tune with itself) at 127. TINE: how loud the bell-like overtones are. STRING and TUBE: stiffness, from pure to piano-wire.",
    "MATL": "Material, for MODAL and COUPLED: MEMB a drum skin, PLATE metal, BELL, CHIME a tubular bell, GLASS.",
    "MORPH": "Morph: from the material MATL picks toward the next one in the list (GLASS goes toward MEMB).",
    "POS": "Position: where the body is struck, plucked or bowed, from the edge to the middle; it changes which overtones speak. On TINE it is the pickup's offset: up is the bark.",
    "DAMP": "Damping of the highs. Low: the upper partials die quickly, dull and woody. High: they ring nearly as long as the note, bright. The length itself is DEC.",
    "DEC": "Decay: how long the body rings, from a tenth of a second to about 12.",
    "COUP": "Coupling. COUPLED: how strongly the two bodies drive each other. STRING: how much a second, sympathetic string joins in (0 is off, and lighter on the DSP).",
    "FDBK": "Feedback: the output back into the body. A little sustains; a lot squeals and screams. It backs off by itself as the sound gets loud.",
    "BUZZ": "Buzz: a loose part rattling against the body on one side of its swing.",
    "BEND": "Bend: the pitch starts a little high and drops into the note in the first 40 ms or so. BAR, TINE, MODAL and COUPLED.",
    "TREM": "Tremolo: the vibraphone's motor, about 5.5 turns a second. BAR only.",
    "WATR": "Water: the pitch wanders slowly while the body rings, as a gong lowered into water. BAR, TINE, MODAL and COUPLED.",
    "SPRD": "Spread. COUPLED: the second body's pitch against the first, 12 semitones down to 12 up (64 is the same). STRING: the sympathetic string's interval: fifth, octave, octave and a fifth, two octaves, fourth, major third, minor third.",
    "VARY": "Variation: each hit's partials land a little differently. BAR, MODAL and COUPLED.",
    "FOLD": "Fold: a sine wavefolder on the output. Gentle at first, then rich and buzzy.",
    "LPG": "Low-pass gate: the sound darkens and quietens as it dies away, as a plucked or bongo-like envelope.",
    "CHAR": "Character: soft saturation, warm and then thick. 0 is clean.",
    "ATK": "Attack: a fade-in up to a quarter of a second; 0 is instant.",
    "REL": "Release: how long the note takes to die once it is let go, up to about 4 seconds.",
    "LEV": "Level.",
}
FASCIA2_INTRO = (
    "Physical percussion and tuned bodies, <b>rewritten from scratch in 0.62-t11</b>: one exciter (page 1) strikes, plucks, bows, blows or scatters dust on one body (page 2). Page 3 couples it, feeds it back and moves its pitch; page 4 colours the output. It costs the DSP far less than the first FASCIA, so more voices fit and fewer are left out.",
    "<b>How to approach it:</b> pick BODY first, then EXCT. Set the length with DEC and the brightness with DAMP and HARD. Then POS for the overtones. A control that does nothing on the exciter or body you have chosen shows --.",
    "<b>What moves while a note rings:</b> PRES, SPED, AIR, DUST, COUP, FDBK, BUZZ, BEND, WATR, TREM and LPG. Turn them, lock them on a slide trig or put an LFO on them and you hear it at once (BEND only in the first 40 ms or so). Every other setting, TUNE, MORPH and LEV among them, is read when the note starts, so an LFO on it changes the next note.",
    "<b>Old FASCIA tracks</b> open on the new engine with their knobs where they were. They play the same kind of instrument, <b>not the same sound</b>: plan to touch them up, DEC first. The second body and exciter, the formant, ring mod, frequency shift and thru-zero FM are gone.",
    "<b>Recipes:</b> Marimba: MALLET on BAR, GEOM 0, HARD 45, DEC 42. Vibraphone: MALLET on BAR, GEOM 64, HARD 55, DEC 86, TREM 45. Electric piano: HAMMER on TINE, HARD 50, POS 35, DEC 80; POS 95 for the bark. Plucked string: PLUCK on STRING, HARD 80, POS 20, DEC 69; COUP 90 for sympathetic strings. Bell: MALLET on MODAL, MATL BELL, HARD 105, DEC 111. Bowed bar: BOW on BAR, GEOM 64, PRES 80, SPED 75, DEC 105. Squeals: BOW on MODAL, MATL GLASS, PRES 110, SPED 100, FDBK 95. Dust chimes: DUST on MODAL, MATL CHIME, DUST 110, DEC 86.",
)

FASCIA = {
    "TYPA": "Exciter A: what sets the bodies moving. STRIKE is a mallet (a short pulse; HARD makes it narrower and brighter). BLOW is a reed driven by breath against the body (HARD brightens the turbulence). BOW is a friction bow computed every sample (HARD is bow pressure, airy to scraping; DEC keeps the bow on). DUST is sparse random impulses (their density is DUST). PULSE is a sine burst with a pitch drop set by BEND. TZFM is through-zero FM (SIDE sets the modulator ratio).",
    "TYPB": "Exciter B: a second exciter of the same six types, mixed with A by MIX. Use two different types for hybrids: STRIKE + BOW for a bowed vibe with a mallet attack, BLOW + DUST for a breathy rattle.",
    "HARD": "Hardness: mallet hardness for STRIKE (soft felt at 0, a hard tip at 127), bow pressure for BOW, turbulence brightness for BLOW. Velocity scales it too. Also sets how loud CLIK's transient is.",
    "DUST": "Dust: contact noise and grit. Random micro-impacts on STRIKE, rosin grit (random catches) on BOW, and the impulse density of the DUST exciter.",
    "TZFM": "Thru-zero FM: on the TZFM exciter, the FM index (the phase can run backwards: metallic, then clangorous). On any other exciter, a short TZFM burst at the attack, for a bright metallic edge on a strike.",
    "BEND": "Bend: a pitch glide that follows the body's own level, up to 7 semitones at full: the tension glide of a struck drum skin. Hard hits also add a 4 ms contact chirp. On PULSE it is the burst's pitch drop.",
    "MIX": "Exciter mix: A only at 0, B only at 127, both between.",
    "DEC": "Exciter decay: how long the exciter keeps exciting. Short for a strike, long for a bow or breath that keeps the body singing.",
    "BODA": "Body A, the main resonator (16 modes). MEMB a drum skin (Bessel ratios), PLATE a metal plate, BAR a free bar (marimba-like), VIBE a tuned vibraphone bar, CHIME a tubular chime (struck note in tune), BELL measured bell ratios, GLASS a wine glass, TUBE odd harmonics (closed pipe, clarinet-like), STRING plain harmonics.",
    "BODB": "Body B, a second resonator of the same types, or OFF. Its pitch is fixed by its type against Body A (TUBE and STRING 1:1, MEMB and CHIME 3:2, GLASS 4:3, PLATE, VIBE and BELL 2:1, BAR 2.756), so pairs are always in a musical relation. How B hears A is XMOD and COUP.",
    "TUNE": "Tune: the bodies' pitch around the note, in semitones (bipolar; 64 is the note). FUNC + turn jumps by octaves (0, 32, 64, 96, 127).",
    "GEOM": "Geometry: stretches or squeezes the mode ratios (ratio to the power 0.6 .. 1.4): left is more harmonic and woody, right more inharmonic and metallic. 64 is the body as measured. FUNC + turn snaps to the centre.",
    "MATL": "Material: how fast the high modes die against the low ones. Low: wood or skin, the highs fade fast. High: metal and glass, the highs ring as long as the fundamental.",
    "POS": "Position: where the body is struck, edge to middle. Each mode is weighted by how much it moves there, so POS sweeps the overtone balance (a hollow centre hit to a bright edge hit).",
    "COUP": "Coupling: how much of Body A goes into Body B, in the way XMOD chooses.",
    "DAMP": "Damping: how long the bodies ring (the T60 of every mode). Low rings long (FASCIA starts at 28, about 3 s), high is a dead, short thud.",
    "MORPH": "Morph: moves each mode's level up the spectrum as the note rings, keeping the total level, so the timbre brightens or darkens over the tail without moving the pitch.",
    "FORM": "Formant: two vowel formants across a e i o u, after the bodies. Sweep it slowly or with an LFO for talking bells.",
    "SHIFT": "Frequency shift: a single-sideband shift of up to +-2000 Hz, bipolar around 64 (0 Hz). Small amounts give slow phasing beats; large amounts make any body inharmonic and alien. FUNC + turn snaps to 0.",
    "RING": "Ring mod: Body A times Body B, or times a sine at 1.414 x the note when Body B is OFF.",
    "SIDE": "Sideband: the TZFM modulator's ratio (0.5 to 7): sets which sidebands TZFM makes.",
    "FOLD": "Fold: a sine wavefolder on the output. Gentle at first, then rich and buzzy.",
    "LPG": "Low-pass gate: a contour that closes as the note dies, both darkening (it damps the high modes) and quietening it, the classic plucked/bongo decay.",
    "CHAR": "Character: an asymmetric saturation (warmth, then grit). FASCIA starts at 127.",
    "ATK": "Attack: the onset. On strikes it smears the hit over a rising window (a swell); on BOW and BLOW it is the rise time of the pressure. 0 is instant.",
    "CLIK": "Click: a transient straight to the output, of the type CTYP picks, scaled by HARD. Adds stick, tick or thump definition without changing the body.",
    "CTYP": "Click type: SNAP a band-limited crack, TICK a 1 ms high blip, NOISE a short bright burst, THUMP a 40 Hz knock with a falling pitch.",
    "XMOD": "Cross mod: how Body A acts on Body B. EXCITE: B is also struck by A's sound (COUP of it). BEND: A's level bends B's pitch, up to an octave. CHOKE: A ringing shortens B. TRADE: energy flows both ways (B back into A, A damped by what it gives).",
    "FDBK": "Feedback: Body B back into Body A, softly limited. Low amounts thicken and sustain; high amounts self-oscillate into howls.",
    "BUZZ": "Buzz: a contact gap on Body A. Where A swings past it, it buzzes (snare wires, a sitar's jawari, a rattle); the buzz also shakes Body B.",
    "WATR": "Water: the sound vocodes itself above the note: its upper partials heard through narrow detuned bands, gurgling like a water drum or a waterphone. The fundamental stays clean.",
    "VARY": "Variation: per-hit randomness (a little mode tuning and level each strike) and a slow drift of the modes while they ring. Brings repeated hits to life.",
}

ORGAN = {
    "STOP": "Stop: the pipe family, which sets every rank's tone. FLUTE (pure, hooty), NACHTHN (Nachthorn: a soft wide flute), PRINCPL (Principal: the classic church organ), GAMBA (a thin, string-like stop), TRUMPET (a reed, bright and brassy).",
    "R16": "The 16' rank: an octave below the note. Each R control is a drawbar: its level in the mix.",
    "R8": "The 8' rank: the note itself.",
    "R4": "The 4' rank: an octave above.",
    "R223": "Nazard (2 2/3'): the 12th, an octave and a fifth up. With 8' and 4', the hollow 'quint' colour.",
    "R2": "The 2' rank: two octaves up.",
    "R135": "Tierce (1 3/5'): the 17th, two octaves and a third up. With the Nazard, the reedy Cornet colour.",
    "R1": "The 1' rank: three octaves up. Sparkle on top.",
    "CHIFF": "Chiff: the breathy 'puff' at the start of each pipe's speech. 0 is a clean onset.",
    "SPEECH": "Speech: how slowly each pipe comes up to pitch and level. Low is immediate; high lets each note bloom.",
    "SPREAD": "Spread: detunes the ranks slightly against each other, a large organ's natural chorus.",
    "AIR": "Air: the noise of wind in the pipes, under the tone.",
    "WIND": "Wind: the wind supply's instability, a slight unsteady wobble of pitch and level, as a real bellows.",
    "TREM": "Tremulant: depth of the organ's tremulant (a pulsing of the wind).",
    "TRATE": "Tremulant rate.",
    "CELESTE": "Celeste: adds a slightly sharp extra rank (the Voix Celeste) that beats against the rest, a slow shimmering chorus. Fades in and out smoothly.",
    "PERC": "Percussion: a Hammond-style sine ping on the 2nd harmonic at each strike. 0 is off.",
    "PDEC": "Percussion decay: 40 ms to 1.5 s.",
    "MTUN": "Mixture tune: tunes the mixture's two pipes down 0..36 semitones (they sit at 6 and 16 times the note at 0).",
    "KCLK": "Key click: a 12 ms contact click at the strike.",
    "MCHR": "Mixture character: morphs the mixture's pipes toward the TRUMPET's tone (toward the FLUTE's on a TRUMPET stop).",
    "MIXT": "Mixture: the level of the mixture (high pipes at 6 and 16 times the note): a bright, glittering crown.",
    "ROTR": "Rotor: a rotating speaker's depth: level and tone swirl, plus Doppler on the pipes.",
    "RSPD": "Rotor speed, with a 0.7 s lag when it changes (the horn spinning up and down).",
    "BRTH": "Breath: the jet's turbulence inside the tone: level, pitch flutter and a darkening. Turns the organ into a played flute.",
    "TURB": "Turbulence: the breath's rate, 1.5 to 59 Hz.",
    "BREK": "Break: a downward voice-break, every other cycle changed, a component at half the pitch (overblown/underblown flute).",
    "BDEP": "Break depth: how strong the break is (up to 7 dB under the note).",
    "PRES": "Pressure: the blowing pressure: sharper, and more likely to break.",
    "BLOM": "Bloom: the pipe opens slowly from breath into tone (30 ms .. 3 s). With EDGE at 0 it is a pure swell.",
    "EDGE": "Edge: breath through the pipe, noise on a band-pass at the note. What you hear as BLOM opens.",
    "PVEL": "Pressure velocity: velocity on the pressure (harder notes blow harder).",
}

SILT = {
    "PART": "Partials: stiffness. FIBER: gut to wire (above 42 stiffer). SILT: grain size. SKIN: rubber to wood to wire. FLUID: stiffness, and which harmonics the drips fall on.",
    "TENS": "Tension. FIBER: brightness of the string's loop. SILT: the resonances' ratios. SKIN: elasticity, the size of the 'boing'. FLUID: surface tension, how far the pitch slumps as it melts.",
    "MASS": "Mass: body size (violin to bass on FIBER), heavier grains on SILT, slower settling on SKIN, a bigger ringing body on FLUID.",
    "COHE": "Cohesion: about 70 is natural; lower, the players come apart; higher, they lock together. On SILT, avalanches; on SKIN, the strands' coupling; on FLUID, drips falling in runs.",
    "VISC": "Viscosity: damping. Low on SKIN is a sharp pluck. On FLUID: water to honey (melt speed, drip size, darkness).",
    "GRAIN": "Grain: above 55 coarser grit and longer strokes (FIBER); grain duration (SILT); stroke and flutter length (SKIN); drip length (FLUID).",
    "DENS": "Density: above 32 crackle in SOLO, a cloud of extra players in MASS; the grain rate on SILT; flutter and re-strikes on SKIN; the drip rate on FLUID.",
    "BODY": "Body: the resonating body's amount on every material.",
    "PRESS": "Pressure: always 'how hard': bow force, a grain's weight, how far the rubber is pushed, how hard a drip falls. Feeds STRESS (see below).",
    "SPEED": "Speed: bow speed and rates; also sets GLISS, SWELL and melt time, TREMO's rate and LOOP FREE's rate.",
    "POS": "Position: edge to middle: the bow point, the strike point, the resonances' weights, the drips' harmonics.",
    "ROSIN": "Rosin: grip. On SILT, stickier grains avalanche more.",
    "SCRAP": "Scrape: irregular friction (compressed above its middle, so it stays musical).",
    "SNAP": "Snap: transient hardness; the overshoot on SKIN.",
    "AIR": "Air: breath noise, the air in the dust or the water.",
    "INST": "Instability: feeds STRESS, how near the matter is to failing.",
    "SPREAD": "Spread: the cluster's width; tunes the sympathetic strands in SOLO; detunes the resonances on SILT.",
    "VOICES": "Voices: how many players in MASS; sympathetic strands in SOLO; resonances on SILT.",
    "DRIFT": "Drift: each player's slow detuning.",
    "VIBR": "Vibrato, with an onset; COHE locks the players' phases.",
    "GLISS": "Glissando, centre zero. In the GLISS gesture, where the mass travels (+-12 semitones); in the others, a scoop into the note.",
    "FORM": "Formant: a band-pass that rises with the energy. Keep it low on FLUID (sweeping it there sounds like a phaser).",
    "ROUGH": "Roughness: collective friction; scatters the ensemble's strikes.",
    "MORPH": "Morph: tonal to particulate (pitch strength from full to about 14 %). Struck gestures splinter, bowed ones fragment.",
    "MAT": "Material: FIBER (strings), SILT (grains, sand, gravel), SKIN (rubber, membranes), FLUID (a molten body that drips and melts).",
    "GEST": "Gesture, what you do to the matter: BOW, SCRAPE, STACC (staccato), TREMO (tremolo), SPICC (spiccato, bounced), LEGNO (col legno, wood), GLISS (the mass travels, GLISS sets where), FRACT (fracture), SWELL (the players enter one by one), QUAKE (instability grows over the note).",
    "MODE": "Mode: SOLO (one player with sympathetic strands), MASS (an ensemble in pitch), MASS-8 (the ensemble an octave below, darker), SWARM (the material inside a particle cloud). In MASS modes velocity also decides how many players join (about 40 % softest, all at the hardest).",
    "DIST": "Distribution: the cluster's layout and how GLISS moves it. NARROW tight, together; WIDE in parallel at different speeds; BIMODAL two groups shearing apart; ASYM lopsided (GLISS right: a unison blooms into a cluster; left: a cluster collapses to a unison).",
    "LOOP": "Loop: restarts the gesture while the gate is open: OFF, every 16th, 8th or 4th, or FREE (SPEED sets the rate, SCRAP and ROUGH make it uneven).",
    "SHAPE": "Shape of the gesture's curves: SOFT, LINEAR, EXP (an accent: slow start, accelerating), CHAOTIC.",
    "TUNE": "Tuning of the players and strands: FREE, SCALE, MICRO, HARM (harmonic).",
    "QUAL": "Quality: ECO, NORMAL, DEEP (2, 4 or 8 filaments). DEEP costs the most DSP time; use it on one or two tracks.",
}

# SILT 2 (0.62-t12; silt.machines.SILT_V1 False): what each control does on it, read off silt2/model.py
if not importlib.import_module("dnfw.silt.machines").SILT_V1:
    SILT.update({
        "PART": "Partials: stiffness. FIBER: gut to wire (above 42 stiffer). SILT: how far apart the resonances stand. SKIN: rubber to wood to wire. FLUID: stiffness, and how high the drips' harmonics reach.",
        "TENS": "Tension. FIBER: brightness of the string. SILT: the resonances' ratios. SKIN: up is brighter and steadier, down bends more with each push. FLUID: surface tension; the lower, the further the pitch sinks as it melts (about a semitone and a half at 0).",
        "MASS": "Mass: a bigger, lower body. FIBER also gets darker; SILT, SKIN and FLUID ring longer.",
        "COHE": "Cohesion: about 70 is natural; lower, the players come apart; higher, they lock together. In SOLO, how strongly the strands ring along. On SILT, avalanches; on FLUID, drips falling in runs.",
        "VISC": "Viscosity: damping. Low rings long and bright, high is short and dull. On FLUID, water to honey: up melts slower and darker.",
        "GRAIN": "Grain: the length of STACC's and SPICC's strokes and of FRACT's breaking. FIBER: above 55 also coarser grit. SILT: noisier grains, longer avalanches. SKIN: how long it flutters. FLUID: longer drips.",
        "DENS": "Density: the grain rate on SILT, the drip rate on FLUID; above 32, crackle on FIBER and flutter on SKIN. In MASS and MASS-8, above 32 adds a cloud of particles; in SWARM it sets how thick the cloud is.",
        "SNAP": "Snap: how hard the attack is. Up: the bow bites sooner and strikes are shorter and brighter; on every material but SKIN the pitch also starts a little high and drops into the note.",
        "INST": "Instability: feeds STRESS, how near the matter is to failing, and quickens the vibrato.",
        "SPREAD": "Spread: how far the players, SOLO's strands or SILT's resonances lie from the note. TUNE says which steps they fall on.",
        "VOICES": "Voices: how many of QUAL's players join in MASS, MASS-8 and SWARM; SOLO's sympathetic strands on FIBER and SKIN; two to four resonances on SILT.",
        "MORPH": "Morph: tonal to particulate. Struck gestures splinter, bowed ones break into bursts and lose their pitch.",
        "MODE": "Mode: SOLO (one player; FIBER and SKIN with sympathetic strands), MASS (an ensemble in pitch, up to four players), MASS-8 (the ensemble an octave below), SWARM (the material inside a particle cloud). Outside SOLO, velocity also decides how many players join (about 40 % softest, all at the hardest).",
        "TUNE": "Tuning of the players and strands: FREE; SCALE, semitones (with SPREAD above about 70); MICRO, quarter tones; HARM, harmonics (SPREAD at 0 keeps them near the note).",
        "QUAL": "Quality: the most players outside SOLO: ECO 1, NORMAL 2, DEEP 4. In SOLO, DEEP allows a second strand. DEEP costs the most DSP time; use it on one or two tracks.",
    })

JUNCTION = {
    "TYPE": "Drum type: KICK, SNARE, HAT, CLAP, CYMBAL, TOM. Each is its own small electrical network (nodes joined by junctions that conduct, break down and recover) struck by a pulse of charge. Each type names its own four controls in O1..O4 and its own eight on page 2. TYPE is p-lockable: one track can play a whole kit.",
    "TUNE": "Tune, in semitones (bipolar, 64 the type's own pitch). PITCH on page 4 decides whether the note follows the keyboard too.",
    "PNCH": "Punch: a harder, shorter strike: more charge in less time.",
    "DEC": "Decay: how long the network keeps ringing (its losses and leakage together).",
    "O1": "Type control 1: named on the screen by the TYPE (see the table below).",
    "O2": "Type control 2 (see below).",
    "O3": "Type control 3 (see below).",
    "O4": "Type control 4 (see below).",
    **{f"E{i + 1}": "Circuit control: the TYPE names it (see the table below). Pages 1 and 2 start where DIGIDRUM's did, so the defaults are a good sound." for i in range(8)},
    "QNTY": "Charge quantity: how much charge each strike puts in.",
    "POL": "Polarity: turns half the injection points the other way: from one push to a push-pull strike.",
    "PULS": "Pulse length: a longer, softer strike.",
    "SLEW": "Slew: softens the network's limits: rounder, less bite.",
    "MORPH": "Morph: pulls alternate branches' rates apart: the tone's partials spread.",
    "LAYER": "Layer: adds the network's flux and breakdown noise to the sound (on TOM, a fuller, longer, brighter body).",
    "MEM": "Memory: a share of the last hit's charge is kept into the next: rolls and fast hits build up.",
    "DIFF": "Diffusion: less loss and leakage everywhere: longer, more diffuse ringing.",
    "TOPO": "Topology: how the nodes are wired. AUTO is the type's own; CHAIN, RING, LATT (lattice), BRCH (branches), BRDG (bridge), LAM (two laminated chains). Latched at the trig.",
    "INJ": "Injection: where the strike enters. AUTO the type's own; SINGLE, DUAL, OPPOS (opposite ends), SCATTER.",
    "JUNC": "Junction: what the joints are. AUTO the type's own; DIODE (one way), TRANS (transistor-like), SCHMITT (snap on, snap off), MIXED.",
    "PICK": "Pickup: where the sound is listened to. AUTO the type's own; VOLT (a node), CURR (a current), DIFF (between two nodes), FLUX, EDGE (the last junction), BUS (all nodes).",
    "PITCH": "Pitch mode: TRACK (TUNE and the note), FIXED (TUNE only), HARM (the branches snapped to whole multiples), INHARM (stretched apart).",
    "RAIL": "Rail: the supply. PASSIVE, LIMITED (a harder limit), REACT (the supply sags with the load).",
    "QUAL": "Quality: ECO (the default from v0.53: fewer junctions, lighter on the DSP), or NORM (the full network: a richer tone, more DSP time).",
    "BEHV": "Behaviour: AUTO the type's own; DISCH (discharge: softer), AVAL (avalanche: wilder), COLL (colliding charges), LTCH (latching junctions).",
}
CHORUS = {
    "SRC": "What CHORUS plays: IN (both inputs, averaged), IN L, IN R, or another track T1..T16 (that track's sound after its own filter, amp and pan). Its own track is never its source (silence).",
    "GAIN": "The source's level going in: OFF, then -36.8 to +12 dB. 0.0 (the default) is the source as it is.",
    "DEL": "Delay: the voices' centre delay, about 0 to 22 ms (the Monomachine's).",
    "DEP": "Depth: how far the three voices sweep around the delay.",
    "SPD": "Speed: the sweep's rate, slow to fast.",
    "MIX": "Dry to wet. At 127 (the default) only the chorus: the source keeps its own dry sound on its track, so the two mix as a send.",
    "FB": "Feedback: the voices fed back into the line (through LP), for a metallic, flanged edge.",
    "LEV": "CHORUS's output level, before the track's own amp.",
    "LP": "Lowpass in the feedback path: down darkens each pass of FB (the dry and first pass stay bright).",
    "TRIG": "Trig Restart: ON (the default) restarts the sweep on each note, so every note sweeps alike; OFF lets it run free.",
    **{f"U{j}": "Unused." for j in range(3, 9)},
}
CONTACT = {
    "SRC": "What CONTACT plays: IN (both inputs, averaged), IN L, IN R, or another track T1..T16 (that track's sound after its own filter, amp and pan). Its own track is never its source (silence).",
    "GAIN": "The source's level going in: OFF, then -36.8 to +12 dB. 0.0 (the default) is the source as it is.",
    "LEV": "CONTACT's output level, before the track's own amp.",
    "SENS": "(next stage) How readily a hit in the source rings the body. Reads -- for now.",
    "EXC": "(next stage) The exciter: THRU, the source as it is, for now.",
    "CLST": "(next stage) Reads -- for now.", "TONE": "(next stage) Reads -- for now.", "MIX": "(next stage) Reads -- for now.",
    "BODY": "(next stage) The resonant body: NONE for now.",
    "TUNE": "(next stage) Reads -- for now.", "DCAY": "(next stage) Reads -- for now.", "DAMP": "(next stage) Reads -- for now.",
    "SPRD": "(next stage) Reads -- for now.", "SIZE": "(next stage) Reads -- for now.", "BRIT": "(next stage) Reads -- for now.",
    "WATR": "(next stage) Reads -- for now.",
}
STRATA = {
    "SCAN": "The material: HARM, STRING, GLASS, BAR, PLATE, BELL, ODD, CLUSTER, and every blend between neighbours.",
    "SIZE": "How far the partials spread above the first: squeezed together, the material's own, or stretched wide.",
    "DENS": "How many of the twelve partials sound: one, up to all twelve.",
    "MASS": "Dark (the high partials quiet) to bright. VELS lets velocity move it.",
    "COHE": "Coupling: each partial pushes a partner's phase. Up from 0: clang, sidebands, a body that holds together.",
    "TURB": "The partials' pitches wander, each its own way. SETL decides whether that settles or grows.",
    "EROD": "Partials drop out in short seeded bursts: the sound crumbles into fragments. The first partial is never taken.",
    "LEV": "Output level.",
    "MRPH": "Where in the material's four seeded states the partials sit.",
    "BLUR": "Four all-pass filters smear the attack in time (a chirp, a spring) without dulling it.",
    "TUNE": "Pitch, +/- 24 semitones.",
    "SHFT": "Shifts every partial above the first by the same number of Hz: inharmonic, bell-like or metallic (centre: none).",
    "FORM": "A formant: left of centre lifts the partials below the note's octaves, right above (centre: off).",
    "WARP": "Left: the partials pulled onto the harmonic series (in tune). Right: pushed off it, by the seed.",
    "BED": "A noise floor under the low partials.",
    "RING": "Each partial ring-modulated by its neighbour.",
    "BRTH": "Attack: 2 ms to 3 s.",
    "DETH": "How long the partials ring: 0.08 s to 24 s, the high ones sooner; 127 holds (then the AMP envelope ends the note).",
    "SPRD": "The partials enter one by one, over up to 3 s (the first always at once).",
    "FLOW": "MRPH moves by itself, slow to fast.",
    "SETL": "Left of centre: each note starts as chaos and settles into a tone. Right: it starts clean and falls apart.",
    "SEED": "The hidden structure (partials' offsets, the morph's states, who couples to whom, the erosion): same knobs, another seed, another matter. Read at each trig: p-lock it.",
    "DRV": "Drive: a soft saturation.",
    "VELS": "How much velocity brightens (right) or darkens (left) the sound.",
}

SPALL = {
    "TYPE": "The particle: IMP (one sharp impulse: a click), DUST (a burst of noise), TONE (a tiny grain of the six oscillators), CHIP (a hard, digital pulse: one oscillator's sign times the next's).",
    "SIZE": "How long each particle lasts, from 0.05 ms (a tick) to about 200 ms (a short tone).",
    "DENS": "How often particles are offered, from one every four seconds to about 500 a second. At 0 a trig makes one particle and nothing more.",
    "GAP": "The silence between: the chance an offered particle is skipped. Up, the texture gets sparser and more broken.",
    "EDGE": "Hard or soft: fully up each particle is a sharp edge; down it is rounded and soft, like contact noise.",
    "CLMP": "Clump: each particle that sounds is followed by up to seven more, fast, so particles land in little clusters with space around them.",
    "MEM": "Memory: at 0 every particle is new; up, after that many clock ticks the pattern starts again from where the note began, so a phrase of particles repeats exactly.",
    "LEV": "Level.",
    "TUNE": "Tune, in semitones (bipolar, 64 the note's own pitch): the oscillators' pitch.",
    "SPRD": "Spread: the six oscillators' tuning. At 0 a harmonic series; up, stretched and inharmonic, metallic.",
    "ALG": "How the oscillators make a TONE particle: SUM (all six together), RING (one times the next: ring modulation), SCAN (one oscillator a particle, the next particle the next).",
    "FRQA": "Resonator A's pitch, 30 Hz to 15 kHz. Every particle pings it.",
    "FRQB": "Resonator B's pitch.",
    "RING": "How long the resonators ring, from 5 ms to about 5 seconds. Since v0.43 a high resonator rings shorter: at its top (15 kHz) about a tenth of a second at most, at 3.4 kHz half a second, below about 500 Hz the whole 5 seconds.",
    "COUP": "Coupling: how much of A's ring feeds B, so the two ring as one stranger surface.",
    "MIX": "From the dry particles (0) to the resonators' rings (127).",
}
CONTOUR = {
    "TUNE": "Tune, in semitones (bipolar, 64 the note's own pitch).",
    "RATIO": "Y ratio: the speed of the orbit's Y motion against X, from a table of 16 (1:1 a circle or ellipse, others trace Lissajous figures; the uneven ratios never close and sound rougher).",
    "SIZX": "Size X: how wide the orbit is across the surface: from a near-sine at 0 to the whole terrain.",
    "SIZY": "Size Y: how tall the orbit is.",
    "CNTX": "Centre X: where on the surface the orbit sits, left to right (bipolar).",
    "CNTY": "Centre Y: where it sits, bottom to top (bipolar).",
    "ROT": "Rotation: turns the orbit on the surface.",
    "DRFT": "Drift: the orbit's centre wanders slowly over the surface, so the tone keeps changing on a held note.",
    "SURF": "Surface: the terrain the orbit reads: SINE, FOLD, CHEB (Chebyshev), FM, RING, EDGE, CHAOS, BITS.",
    "MORPH": "Morph: bends the surface's shape (each surface its own way).",
    "WARP": "Warp: distorts the orbit's coordinates before the surface is read.",
    "FOLD": "Fold: a wavefolder after the surface.",
    "FM": "FM: the output modulates the orbit's speed (through-zero-ish growl at the top).",
    "FDBK": "Feedback: the output pushes the orbit's position: a growl that thickens as it rises. Its original range (v0.26: v0.20's curve taken out); high settings turn wild on some surfaces and sizes, part of its character. Above B3 it follows the pitch, so high notes keep the low notes' character and stay in key.",
    "GRIT": "Grit: sample-and-bit crush.",
    "LEV": "Level.",
}
JUNCTION_OWN = {
    "THMP": "Thump: a heavier strike into the body.", "DROP": "Drop: how far the pitch falls as the charge drains.",
    "COMP": "Compress: the network pushed into its limits: denser, squashed.", "BODY": "Body: more of the low branch: weight and length.",
    "SNAP": "Snap: a sharper, shorter strike on the head.", "WOOD": "Wood: a duller, damped shell.",
    "METL": "Metal: brighter, more metallic branches (on HAT, also the level of its metal: six square oscillators).", "WIRE": "Wires: the snare wires' breakdown noise. From 97 up, white noise fades in under the body (high and bright, decaying with DEC); toward 127 it is crushed (held for a few samples): at the top it is mostly noise.",
    "OPEN": "Open: from closed to open hat (its network and its metal).", "WOSH": "Whoosh: more breakdown noise in the hat, and its metal's white noise. The noise is most of what you hear in a long hat's tail, so at WOSH 8 and under the tail is quieter and seems shorter (it is not cut: the voice rests only once the sound is 60 dB down).",
    "DISS": "Dissonance: the metal's six oscillators from harmonic (bell-like) through the 808's metal (the middle) to wide and detuned (beating, abrasive).", "CLMP": "Clump: the claps' hands nearer together. With REBD over 64 it also spaces the hand claps: from one tight impact (0) to four claps about 16 ms apart (127).",
    "REBD": "Rebound: the claps bounce back. From 65 up, four quick hand claps (band-passed noise, TUNE moves their pitch) fade in, then a short tail (TAIL and DEC set its length): CLMP spaces them.", "TAIL": "Tail: the clap's room tail.",
    "TIN": "Tin: a thinner, brighter metal.", "SHIM": "Shimmer: a sizzling, noisy edge.",
    "SPAN": "Span: the partials spread wider.", "RING": "Ring: a longer ring. On CYMBAL, from 97 up a thumb piano's plunk comes in under the cymbal at TUNE's pitch (DEC sets its length), stronger toward 127; at 96 and below CYMBAL sounds as before.",
    "PAD": "Padding: a softer mallet.", "ROOM": "Room: the shell's resonance around it.",
    "SAT": "Saturation: the junctions clip sooner.", "CAP": "Capacitance: higher is slower charge: lower pitch.",
    "IND": "Inductance: lower and more resonant.", "RAIL": "Rail: the supply's sag and push.",
    "RES": "Resistance: less loss: the network rings more.", "SAG": "Sag: the pitch falls more under load.",
    "LEAK": "Leakage: 127 is the type's own; lower drains the charge sooner.", "PROBE": "Probe: where the pickup sits (100 the type's own).",
    "AVAL": "Avalanche: the junctions break down sooner and less evenly.", "HYST": "Hysteresis: junctions stick on longer.",
    "DIOD": "Diode: the junctions conduct at a lower voltage.", "COUP": "Coupling: the far branches pulled along.",
    "BIAS": "Bias: a standing charge before the strike.", "CHAOS": "Chaos: uneven breakdown: noise and grit.",
    "WARP": "Warp: alternate branches pulled apart.",
}

HAT_PAGES = {   # RIFT v0.48 (v0.49's work, shipped in v0.48) (dnfw.junction.live.Hit, HAT)
    "AVAL": "crushes the metal: its rate held down, to a fortieth at 127 (0: off).",
    "CAP": "moves the metal's band up or down, four octaves either way (64: as it was).",
    "IND": "the band's resonance, from wide to whistling (64: as it was).",
    "BIAS": "opens the metal's high-pass down six octaves: thick and trashy (0: off).",
    "RES": "the band's level, from almost none to a loud ring (64: as it was).",
    "CHAOS": "ring-modulates the oscillators, the 808 cymbal's metal (0: off).",
    "LEAK": "shortens the metal, to a tight choke at 0 (127: as it was).",
    "PROBE": "the network under the metal, from none to forty times louder (100: as it was).",
    "QNTY": "under 64 fewer oscillators (one at 0: a pure buzz), over 64 their partials stretched apart (64: as it was).",
    "POL": "a stick's tick at the start of each hit (0: none).",
    "PULS": "over 64 a roll (three repeats, from 60 ms apart down to 6 ms), under 64 an echo (80 to 250 ms apart), heard even on a closed, short hat (64: none).",
    "SLEW": "a low-pass on the metal, from 18 kHz down to 200 Hz (0: off).",
    "MORPH": "sweeps the metal's pitch, down under 64 and up over it: near the ends it leaves hearing within a tenth of a second, the circuit and the noise left (64: none).",
    "LAYER": "the lower oscillators dropped up to two octaves and heard unfiltered: a clang under the hat (0: off).",
    "MEM": "each hit different: its pitch (up to an octave), tone and accent (0: all alike).",
    "DIFF": "drives the metal into the output's saturation (0: off).",
}

PLATEAU = {
    "PRED": "Pre-delay: the time before the reverb starts, up to half a second.",
    "SIZE": "Size of the plate: from a small, metallic space to a huge one.",
    "DCAY": "Decay: how long the tail lasts. HOLD on page 2 makes it endless.",
    "DIFF": "Diffusion: how smeared the reflections are. Low: you hear the echoes; high: a smooth wash.",
    "DAMP": "Damping: how fast the highs die in the tail (darker as it rises).",
    "BAND": "Input high cut: the brightness of what goes in.",
    "LCUT": "Input low cut: takes the low end out of what goes in.",
    "LEV": "Level of the reverb (the track's own LEVEL and AMP still apply).",
    "TLOW": "Tank low cut: takes the low end out of the tail itself (a lighter, less boomy decay).",
    "MSPD": "Modulation speed: how fast the tail's delays drift (chorus-like movement).",
    "MDEP": "Modulation depth: how far they drift.",
    "HOLD": "HOLD (OFF/ON): freezes the tail; the input closes and the decay is endless. Turn it off to let it fade.",
    "TUND": "TUNED (OFF/ON): the tank's loop length follows the note you play: the reverb becomes a resonator, ringing at the note's pitch.",
    "IGN": "Input gain: how hard the BUS drives the reverb (64 about unity).",
    "DRV": "Drive: a soft saturation inside the tank: warmer, and it keeps a HOLD or a loud BUS from building up.",
    "ERLY": "Early: mixes the diffused input (the first reflections) into the output.",
}

THOLET = {
    "TUNE": "Tune, in semitones (bipolar, 64 the note).",
    "HAMR": "Hammer: one of six Kawai grand hammer transients (DEEP, BRITE, SOFT, HIGH, MID, DARK), read at the note's pitch. The 'thock' that starts the note; BRTH sets how loud it is against the strings.",
    "TONE": "Tone: the strings' brightness (how strongly the upper partials are struck).",
    "FELT": "Felt: a felt layer between hammer and string (after Nils Frahm's felt piano): darker, softer, with a felt thud. 0 is no felt.",
    "DEC": "Decay: how long the strings ring while the note is held.",
    "EP": "Electric piano: morphs the strings toward a Rhodes tine (the bell-like first partials) and adds the pickup's bark. 0 is the grand, 127 a Rhodes.",
    "STRK": "String detune: two strings per note detuned against each other: 0 is pure, higher is the warm beating of a real (or old) piano.",
    "LEV": "Level.",
    "GRAN": "Grain amount: the grain cloud's level. The cloud swells in as the strings fade, so the note breaks up into grains in its tail. 0 is off.",
    "GDEN": "Grain density: grains a second.",
    "GSIZ": "Grain size: each grain's length.",
    "GFM": "Grain FM: a wobble of each grain's pitch, from still to warbling.",
    "GSPR": "Grain spread: how far back in the last third of a second the grains start: near the present (smeared) to far back (echoing fragments).",
    "REL": "Release: the damper. How fast the note dies after its key is let go (the note-off).",
    "VSNS": "Velocity sense: how much velocity changes level and brightness.",
    "BRTH": "Strike level: the hammer transient's level against the strings.",
}

SMEAR = [
    ("TUNE", "Tune", "Tune, in semitones (as every sample machine's). The note and TUNE set the pitch of every reader and never the speed, as on the Nebulae: PLAY and the grains both transpose while the read point keeps moving at SPD (v0.24; v0.22 and v0.23 played PLAY as tape)."),
    ("SPD", "Speed", "How fast the read point moves through the loop: -4.00 to +4.00 (64 is FRZ: the read point stops; +1.00 and -1.00 have wide detents). Negative reads backwards. Speed only: PLAY and the grains keep their pitch whatever the speed (v0.24)."),
    ("BLND", "Blend", "Crossfades the readers at constant power: VOC (the keyframe stretch, v0.26) at 0, PLAY (the read heads) in the middle, GRN (the grains) at 127."),
    ("SAMP", "Sample Slot", "The sample (or FLEX buffer B1..B8) SMEAR plays, as on every sample machine. Taken at the note."),
    ("STRT", "Start", "Where the loop starts in the sample: 0.00 to 120.00, as ONESHOT's STRT (v0.29)."),
    ("SIZE", "Loop Size", "How long the loop is, from STRT toward the sample's end: 0.00 to 120.00, where 120.00 is all of it (squared, as on the Nebulae: fine control at small sizes). Before v0.29 the knob went on to 127, and 121 to 127 read garbage loop sizes."),
    ("DENS", "Grain Density", "Grains a second, 0.12 to 2,500 (up to 10 at once)."),
    ("LEV", "Sample Level", "Level."),
    ("OVLP", "Grain Overlap", "Each grain's length against the density: short separate grains to long overlapping ones."),
    ("SPRY", "Grain Spray", "Scatters where each grain starts around the read point."),
    ("PRND", "Pitch Random", "Detunes each grain at random, up to +-120 cents."),
    ("WIN", "Grain Window", "The grains' envelope: GAUS (soft), BHAR (Blackman-Harris), EXPO (percussive), TRI, RAMP (reverse swell), SINC, RECT (hard-edged). Four detents a window, as every choice."),
    ("FRZ", "Freeze", "(v0.22) OFF / ON. ON holds the read point where it is, whatever SPD says, and hands PLAY's share of BLND to the grains, so the moment you froze keeps sounding as a grain cloud (DENS, OVLP, SPRY, PRND and WIN shape it). OFF: the read point moves on from there at SPD. p-lock it, or put it on an LFO, for stutters."),
]

# LIGATURE: the blocks (WEFT's), what they do, their two settings, what A and B do
BLOCKS = [
    ("PHASE", "PHAS", "Phase", "A ramp oscillator (a saw from -1 to +1) at the note's pitch times a ratio: the raw phase most voices start from. Feed it to WAVE to make a tone, or use it to drive another block.",
     "RATI: the ratio to the note (0.25, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 7, 8, 9, 11, 13, 16).", "TUNE: fine detune, +-1 semitone around 64.",
     "A: exponential FM on the rate (PHASE into PHASE: classic FM).", "B: hard sync: a rising edge on B resets the phase (sync leads)."),
    ("WAVE", "WAVE", "Wave", "A waveshaper oscillator. Free-running at the note, or, with A connected, a shaper that reads A as its phase. The shape morphs sine -> triangle -> saw -> square.",
     "SHAP: the shape (morphs between the four).", "WARP: bends the phase (pulse-width-like) around the middle.",
     "A: replaces the internal phase (connect a PHASE here for FM/PM and sync patches).", "B: phase modulation added to the phase (PM)."),
    ("SLOPE", "SLOP", "Slope", "An attack/decay envelope. Triggers on each note (or on a rising A), rises to the top at RISE, holds while the gate is held, then falls at FALL. The usual amp or filter envelope.",
     "RISE: the attack time (0.5 ms to about 8 s).", "FALL: the decay/release time.",
     "A: its own gate/trigger instead of the note (connect a CYCLE for a looping envelope).", "B: scales both times (positive = faster)."),
    ("CYCLE", "CYCL", "Cycle", "An LFO / slow oscillator, a triangle that can lean into a saw or a ramp.",
     "RATE: 0.02 Hz to audio rate.", "SKEW: the shape, ramp up <-> triangle <-> ramp down.",
     "A: exponential rate modulation.", "B: reset on a rising edge (sync it to the note's TRIG)."),
    ("SLEW", "SLEW", "Slew", "A lag (portamento) processor: follows A smoothly, with its own speed going up and going down. Smooth a stepped HOLD, make a GATE into a soft envelope, or glide pitch.",
     "RISE: time going up.", "FALL: time going down.",
     "A: the signal to follow.", "B: scales both times."),
    ("LP", "LP", "Low pass", "A resonant 12 dB state-variable low-pass filter.",
     "CUT: cutoff, 20 Hz to 18 kHz.", "RES: resonance, up to self-oscillation.",
     "A: the audio in.", "B: cutoff modulation (5 octaves): connect a SLOPE here for a filter envelope."),
    ("BP", "BP", "Band pass", "The same filter's band-pass output. Vowel-ish and nasal; with high RES, a ringing resonator you can strike with IMPULSE or noise.",
     "CUT: centre frequency.", "RES: resonance.",
     "A: the audio in.", "B: centre modulation."),
    ("HP", "HP", "High pass", "The filter's high-pass output: thins, removes rumble, or with RES, a peaky top.",
     "CUT: cutoff.", "RES: resonance.",
     "A: the audio in.", "B: cutoff modulation."),
    ("ADD", "ADD", "Add", "A + B, plus an offset, times a gain. A mixer that can also shift a control signal.",
     "OFFS: an offset, -1..+1 (64 none).", "GAIN: output gain (0 to 2; 64 = 1).",
     "A: first input.", "B: second input."),
    ("MULT", "MULT", "Multiply", "A x (B + offset), times a gain. The VCA: audio into A, an envelope into B. Also ring modulation (audio into both).",
     "OFFS: added to B (lets some of A through when B is 0).", "GAIN: output gain.",
     "A: the signal.", "B: the controller (unconnected: A times the offset alone)."),
    ("MIX", "MIX", "Mix", "A crossfade from A to B.",
     "MIX: A at 0, B at 127.", "GAIN: output gain.",
     "A: first input.", "B: second input."),
    ("FOLD", "FOLD", "Fold", "A sine wavefolder: drive a smooth wave into it for rich, west-coast overtones.",
     "DRIV: how hard it is folded (1x to 16x).", "OFFS: a bias that makes the folding asymmetric.",
     "A: the audio in.", "B: modulates the drive (an envelope here makes the tone bloom with the note)."),
    ("COMP", "COMP", "Compare", "A comparator: outputs +LEVL when A is above B + THRS, -LEVL otherwise. Makes gates and pulse waves from smooth signals.",
     "LEVL: the output's height.", "THRS: the threshold offset.",
     "A: the signal.", "B: what it is compared with (0 when unconnected)."),
    ("XOR", "XOR", "XOR", "Logic: high when exactly one of A and B is above the threshold. Two pulse waves into XOR: a ring-mod-like square.",
     "LEVL: the output's height.", "THRS: the threshold.",
     "A: first input.", "B: second input."),
    ("FLIP", "FLIP", "Flip", "A flip-flop: each rising edge on A toggles the output; a rising edge on B resets it. Divides a clock or a pitch by 2 (an octave down).",
     "LEVL: the output's height.", "THRS: the edge threshold.",
     "A: the clock.", "B: reset."),
    ("HOLD", "HOLD", "Sample & hold", "Samples A on each trigger and holds it, optionally quantised into steps and glided. Random melodies: NOISE into A.",
     "STEP: quantise into steps (0 = smooth).", "GLID: glide between held values.",
     "A: what is sampled.", "B: the clock (unconnected: each note's TRIG)."),
    ("SKIN", "SKIN", "Skin", "A modal resonator tuned like a drum skin (six circular-membrane modes) at the note. Strike it with SLOPE, IMPULSE or noise: toms, hand drums.",
     "TUNE: the ring time (2 ms to 8 s).", "BRIT: brightness (how long and loud the upper modes are).",
     "A: the exciter (what strikes it).", "B: pitch modulation (a VEL here makes harder hits higher)."),
    ("BAR", "BAR", "Bar", "A modal resonator tuned like a free bar (marimba/glockenspiel modes).",
     "TUNE: the ring time.", "BRIT: brightness.",
     "A: the exciter.", "B: pitch modulation."),
    ("SAT", "SAT", "Saturate", "A soft saturator: warmth and density, with an offset for even harmonics.",
     "DRIV: the drive (1x to 16x).", "OFFS: bias (asymmetry).",
     "A: the audio in.", "B: modulates the drive."),
    ("RUNG", "RUNG", "Rungler", "Rob Hordijk's Rungler (the Benjolin's heart): a shift register clocked by A, fed back on itself or with new bits from B. Outputs a stepped 8-level pattern, chaotic but looping.",
     "LOOP: how likely each step keeps the old bit (high = a locked loop, low = always changing).", "LEN: the register's length (3 to 8 bits).",
     "A: the clock (a CYCLE or a PHASE).", "B: the data bit (unconnected: random)."),
    ("IMPLS", "IMPL", "Impulse", "An impulse train or a single tick: a short rise-fall pulse at the note's rate (or on A's rising edges). Strikes resonators; on its own, a buzzy pulse wave.",
     "RATE: the pulse's width (longer = softer).", "DCAY: the rise/fall balance.",
     "A: clock (fires on rising edges instead of at the note).", "B: shortens or lengthens the pulse."),
    ("CREAS", "CRES", "Crease", "A + B + offset, then the two halves of the wave pushed apart by GAIN: a fold at zero that adds a hard, buzzy edge.",
     "GAIN: how far the halves are pushed apart.", "OFFS: the offset.",
     "A: first input.", "B: second input."),
]
# RIFT v0.16: WEFT's clocks, particles and modular basics (shown when the tree has them)
BLOCKS_17 = [
    ("TICK", "TICK", "Tick", "A clock locked to the Digitone's tempo, like a metro: a one-sample click every DIV, which sounds with CHANCE's probability. Clock a SLOPE, ENV, HOLD, CDIV or RUNG with it for tempo-synced patterns.",
     "RATE: the division of the tempo, 4 bars to a 64th (4 BAR, 2 BAR, 1 BAR, 1/2, 1/4, 1/6, 1/8, 1/12, 1/16, 1/24, 1/32, 1/64).", "CHNC: the chance a tick sounds (127: every one).",
     "A: a gate on it (ticks only while A is up).", "B: swing/humanise: each tick up to half a division late, at random by B's amount."),
    ("ENV", "ENV", "Envelope", "A plain attack/release envelope that follows a gate: rises at ATK while the gate is up, falls at REL after. (SLOPE is attack/decay from a trigger; ENV holds as long as the gate.)",
     "ATK: the attack time.", "REL: the release time.",
     "A: the gate (unconnected: the note's).", "B: scales both times."),
    ("VCA", "VCA", "VCA", "A voltage-controlled amplifier: A times a gain of LEVL plus B, with CURV from linear to a cube (an audio taper). With nothing in A it outputs the gain itself (a control source).",
     "LEVL: the base gain.", "CURV: the response, linear to cubic.",
     "A: the signal.", "B: added to the gain (an envelope here)."),
    ("CDIV", "CDIV", "Clock divider", "Divides or multiplies a clock: a pulse on A's first rise of every RATI rises (/2, /3 ... /64), or RATI evenly spaced pulses between A's rises (x2, x3, x4).",
     "RATI: the ratio (x4, x3, x2, 1, /2, /3, /4, /5, /6, /7, /8, /12, /16, /24, /32, /64).", "WIDT: each pulse's length, a fraction of the divided period.",
     "A: the clock (a TICK, a CYCLE through COMP).", "B: a rise resets the count (back to the first)."),
    ("DUST", "DUST", "Dust", "Random particles in clumps: sparse impulses whose rate is DENS, and each one makes the next more likely for a while (CLMP), so they come in bursts. Strike a SKIN, BAR or BP with it for rain, Geiger clicks, crackle.",
     "DENS: the average rate.", "CLMP: how strongly particles bunch together.",
     "A: modulates the density.", "B: a rise triggers a burst (unconnected: each note)."),
    ("CHAOS", "CHAO", "Chaos", "The logistic map: a value stepped through x = r x (1 - x) at RATE (or at each rise of A). Low R settles into cycles of 2, 4, 8; high R is chaos. A stepped, not-quite-random control source.",
     "R: the map's r, 3.4 to 4.0 (period-doubling into chaos).", "RATE: steps a second (0.1 Hz to audio rate).",
     "A: steps on its rises (instead of RATE).", "B: moves R."),
    ("CRUSH", "CRSH", "Crush", "A bitcrusher and sample-rate reducer: A held for RATE samples at a time, rounded to BITS' levels.",
     "BITS: the resolution (16 bits down to 1).", "RATE: samples each value is held (1 to 64).",
     "A: the audio in.", "B: modulates the hold rate."),
    ("LISSA", "LISA", "Lissajous LFO", "Two sines at a RATI of one RATE (the X and Y of a Lissajous figure); the block outputs X: a complex, slowly repeating LFO shape.",
     "RATE: 0.02 Hz to audio rate.", "RATI: the ratio between them (1:1, 1:2, 2:3, 3:4 ...).",
     "A: modulates the rate.", "B: (unused)."),
]
SOURCES = [("----", "nothing (the input is unused)"),
           ("B1..BC", "another block's output (1-9, then A, B, C for 10-12). An earlier block is heard at once; the block itself or a later one is heard one 32-sample block late (0.67 ms): that is how feedback patches work"),
           ("PTCH", "the note's pitch, as a control signal (0 at middle C, +-1 at four octaves)"),
           ("GATE", "1 while the note is held, 0 after"),
           ("TRIG", "a single pulse at each new note"),
           ("VEL", "the note's velocity, 0..1"),
           ("NOIS", "white noise"),
           ("LFO1", "a sine at page 1's LFO1 rate"),
           ("LFO2", "a sine at page 1's LFO2 rate")]
FACTORY = [
    ("INIT", "A WAVE through a low-pass, with a SLOPE as amp and filter envelope: a plain subtractive voice to start from."),
    ("SYNC LD", "Two PHASEs, the second hard-synced to the first, through WAVE and a filter with an envelope; a CYCLE slowly moves the sync: a sync lead."),
    ("DX BELL", "Two FM pairs (PHASE into WAVE) at bell ratios, each with its own decay: a DX-style bell/electric piano."),
    ("PH DIST", "Phase distortion: an envelope bends a WAVE's phase (CZ-style), with an amp envelope."),
    ("DRONE", "Two detuned oscillators added, through a band-pass swept by a CYCLE, with a slow SLEW on the gate: an evolving drone."),
    ("TANGLE", "A feedback knot: WAVE, FOLD and BP feeding back into each other, slewed by a CYCLE."),
    ("SH BLIP", "A CYCLE clocks a HOLD of noise, which sets a PHASE's pitch: random blips, gated."),
    ("TOMSKIN", "A SLOPE on TRIG strikes a SKIN (velocity bends its pitch), then SAT: a tuned tom."),
    ("PLONK", "A noise burst under a SLOPE strikes a BAR, then SAT: a plucked wooden bar."),
    ("MANGRVE", "An IMPULSE train folded by FOLD with an envelope: a Mangrove-style formant oscillator."),
    ("SPLIT", "MANGRVE's sound with LFO1 moving the impulses' width: a pulse that splits and breathes."),
    ("CREASE", "PHASE through CREASE, moved by a CYCLE, then a low-pass and an envelope: a creased, buzzy tone."),
    ("BENJOLN", "Two CYCLEs cross-modulating, a RUNGLER and a COMP from them, through a low-pass driven by the rungler: a Benjolin."),
]


def table(mod, text, extra=None) -> str:
    out = []
    for page, cs in mod.PAGES.items():
        out.append(f"<h3>{E(page)}</h3><table class=\"ctl\">")
        for c in cs:
            lab = getattr(mod, "LABELS", {}).get(c, c)
            long = mod.LONG_NAMES.get(c, c)
            ch = getattr(mod, "CHOICES", {}).get(c)
            d = text.get(c, "")
            start = ""
            kd = getattr(mod, "KNOB_DEFAULTS", {})
            od = getattr(mod, "OPT_DEFAULTS", {})
            if c in od and ch:
                start = ch[od[c]]
            elif c in kd:
                v = kd[c]
                start = str(v - 64) if c in getattr(mod, "BIPOLAR", ()) else str(v)
            opts = f"<div class=\"dim\">{E(', '.join(ch))}</div>" if ch else ""
            st = f"<div class=\"dim\">starts at {E(start)}</div>" if start != "" else ""
            out.append(f"<tr><th><b>{E(lab)}</b><br><span class=\"dim\">{E(long)}</span></th><td>{E(d)}{opts}{st}</td></tr>")
        out.append("</table>")
    return "\n".join(out)


def nolfo(m) -> str:
    n = [getattr(m, "LABELS", {}).get(c, c) for c in getattr(m, "NO_LFO", ())]
    return f" Not LFO destinations: {', '.join(n)}." if n else " Every control is an LFO destination."


def p(*xs) -> str:
    return "".join(f"<p>{x}</p>" for x in xs)


def ul(*xs) -> str:
    return "<ul>" + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"


def build() -> str:
    from dnfw.fascia import machines as FM
    from dnfw.organ import machines as OM
    from dnfw.silt import machines as SM
    from dnfw.ligature import machines as LM
    from dnfw.junction import machines as DM
    TM = importlib.import_module("dnfw.tholet.machines") if HAS_THOLET else None
    PM = importlib.import_module("dnfw.plateau.machines") if HAS_PLATEAU else None
    if PM is not None and not getattr(PM, "LISTED", True):   # v0.21: PLATEAU withdrawn from MACHINE SEL
        PM = None
    CM = importlib.import_module("dnfw.contour.machines") if HAS_CONTOUR else None
    SPM = importlib.import_module("dnfw.spall.machines") if HAS_SPALL else None
    STM = importlib.import_module("dnfw.strata.machines") if HAS_STRATA else None

    nav = [("start", "Start here"), ("install", "Install &amp; recovery"), ("ui", "Using RIFT's machines"),
           ("fascia", "FASCIA"), ("organ", "ORGAN"), ("silt", "SILT"), ("ligature", "LIGATURE"),
           ("junction", "JUNCTION")]
    if CM:
        nav.append(("contour", "CONTOUR"))
    if SPM:
        nav.append(("spall", "SPALL"))
    if STM:
        nav.append(("strata", "STRATA"))
    CNM = importlib.import_module("dnfw.contact.machines") if HAS_CONTACT else None
    if CNM:
        nav.append(("contact", "CONTACT (FX)"))
    CHM = importlib.import_module("dnfw.chorus.machines") if HAS_CHORUS else None
    if CHM:
        nav.append(("chorus", "CHORUS (FX)"))
    nav.append(("routing", "Track routing"))
    if TM:
        nav.append(("tholet", "THOLET"))
    if PM:
        nav.append(("plateau", "PLATEAU"))
    if HAS_SMEAR:
        nav.append(("smear", "SMEAR"))
    if HAS_GLASS:
        nav.append(("glass", "RUBBER filter"))
    if HAS_A2F:
        nav.append(("a2f", "ANALOG 2 filters"))
    if have("dnfw.mverb.live"):
        nav.append(("mverb", "Master reverb"))
    nav += [("samples", "Sample machines"), ("flex", "FLEX"), ("recorder", "Recorder"),
            ("tuning", "Microtuning"), ("perf", "Performance")]
    nav += [("versions", "Versions")]
    s = []
    newest = next(v for v, _t, _i in VERSIONS if (v != "0.16" or HAS_SMEAR)
                  and (v != "0.17" or HAS_PLATEAU) and (v != "0.18" or HAS_GLASS) and (v != "0.19" or CM))
    s.append(f"<h1>RIFT</h1><p class=\"dim\">The manual · covers v{E(newest)}</p>")
    s.append("<nav>" + "".join(f"<a href=\"#{a}\">{b}</a>" for a, b in nav) + "</nav>")

    s.append("<h2 id=\"start\">Start here</h2>")
    # v0.23 (owner, 2026-11-24): the quick guide, for a first look before the manual
    s.append('<div class="box"><b>New to RIFT?</b> The <a href="rift-quick.html">quick guide</a> lays out every machine\'s controls as the Digitone\'s pages, with FLEX and SMEAR walk-throughs and tips, on one page.</div>')
    s.append(p("<b>RIFT</b> is a second firmware for the Elektron Digitone II (OS 1.11), separate from the DN2 mk2 mod. "
               "It drops the Machinedrum and Monomachine engines and puts new synthesis machines in their place: "
               "<b>FASCIA</b> (physical percussion and tuned bodies), <b>ORGAN</b> (a pipe organ), <b>SILT</b> (material synthesis), "
               + ("<b>LIGATURE</b> (a patchable block synth), " if getattr(LM, "ON_DSP", True) else
                  "<b>LIGATURE</b> (a patchable block synth; removed for now, see its section), ")
               + "<b>JUNCTION</b> (drums from electrical networks)"
               + (", <b>CONTOUR</b> (wave terrain synthesis)" if HAS_CONTOUR else "")
               + (", <b>THOLET</b> (a felt/electric piano with a grain cloud)" if TM else "")
               + (", and <b>PLATEAU</b>, an FX machine (a plate reverb on its own track, fed by a BUS of the tracks you choose)" if PM else "") +
               ". Among the sample machines it adds " + ("<b>SMEAR</b> (a granular looper), " if HAS_SMEAR else "")
               + ("and a filter type, <b>RUBBER</b>, on every machine's FLTR page. " if HAS_GLASS else "")
               + ("and five filter types, <b>ANALOG 2's filters</b> (SVF, ladder, OTA, diode, MS-20), on every machine's FLTR page. " if HAS_A2F else "")
               + "It keeps the Digitakt II sample machines, FLEX, the +Drive library, the recorder, Direct Jump and parameter slides from the mod. "
               "Unofficial: not made or supported by Elektron."))
    s.append(p("Everything below works like the stock Digitone II unless it says otherwise: p-locks, LFOs, slides, kits and sounds, copy/paste, "
               "MIDI. Every RIFT machine control can be p-locked and slid; most are LFO destinations (the few that are not are said)."))

    s.append("<h2 id=\"install\">Install &amp; recovery</h2>")
    s.append(ul("<b>Back up first</b>, every time: the +Drive and your projects with Elektron Transfer.",
                "Build the file in the DN2 Mod Patcher's RIFT section from your own stock files (Digitone II OS 1.11, Digitakt II OS 1.17, Machinedrum UW OS 1.63). It only lets you save a file that is byte for byte the cleared build. Flash it over USB like any OS update.",
                "Keep the stock OS 1.11 file and a DIN MIDI cable for recovery (the patcher's Flash section). The start-up code and the updater are Elektron's own, untouched.",
                "<b>From the DN2 mk2 mod:</b> Perc and Monomachine tracks open as FM Tone, except STAT, PAR and DYN, whose numbers are RIFT's FASCIA, ORGAN and SILT: they open as those. WERP opens as SMEAR. <b>Saving the project in RIFT keeps the change</b>: the mod does not get its own machine back, so work on a copy. Keep RIFT projects apart from the mod's and stock's: RIFT's machines do not sound on either.",
                "OS 1.11 only. On 1.12 or later, flashing is a downgrade (see the patcher)."))

    s.append("<h2 id=\"ui\">Using RIFT's machines</h2>")
    s.append(ul("<b>MACHINE SEL</b> ([FUNC] + [SYN]): RIFT's machines come after Swarmer, then the sample machines.",
                "<b>Pages:</b> [SYN] steps through a machine's pages (SYN1, SYN2 ...). Each page shows eight controls in two rows of four, laid out like the knobs A-D (top) and E-H (bottom). Each control has a small icon that moves as you turn it; a choice shows its word in a box.",
                "<b>Values</b> show while you turn a knob, while you hold [SYN], or while you hold a trig: the trig's p-locked controls are highlighted, with their locked values.",
                "<b>Choices</b> (word controls) step four detents a choice, never glide, and stay choices under LFOs and slides.",
                "<b>Shortcuts:</b> [FUNC] + turn moves FASCIA's TUNE by octaves" + (" and snaps GEOM and SHIFT to 0" if FASCIA_1 else "") + ". [TRK] + CLEAR ([FUNC] + [PLAY]) puts a machine back to its own start values.",
                "<b>Start values:</b> each machine starts at a playable sound when chosen in MACHINE SEL (the tables below say where each control starts; bipolar controls are shown around 0).",
                "<b>Voices and CPU:</b> RIFT's machines share the DSP with the stock ones. When it gets busy, the oldest notes' tails give way first, never the newest note or a held chord. Nothing on the screen says when the DSP has had to leave a voice out (the CPU sign of v0.23 was removed in v0.41). If a held note stops or a hit is missing on a busy step, try fewer voices or RIFT SETTINGS' GUARD. Since v0.50 a JUNCTION, SILT or FASCIA voice that would run the DSP past its time fades out and stops for that note, whatever GUARD is set to: you hear a voice end early, not a burst. When too many JUNCTION or SILT hits land on one step, the lower-numbered tracks play first: put the hits that matter most (the kick) on low tracks."))

    s.append("<h2 id=\"fascia\">FASCIA</h2>")
    if not FM.FASCIA_V1:
        F2M = importlib.import_module("dnfw.fascia2.machines")
        s.append(p(*FASCIA2_INTRO))
        s.append(p(f"<span class=\"credit\">Concept: De-Pattern.{nolfo(F2M)}</span>"))
        s.append(table(F2M, FASCIA2))
    else:
        s.append(p("Physical and spectral percussion and tuned bodies. Two exciters (page 1) strike, blow, bow or scatter dust into one or two resonant bodies (page 2): membranes, plates, bars, bells, glass, tubes, strings. Then a spectral stage (page 3) shapes what rings, and page 4 shapes the onset and how the two bodies interact.",
                   "<b>How to approach it:</b> pick the body first (BODA), set its pitch (TUNE) and ring (DAMP); then the exciter (TYPA, HARD); then colour (MATL, POS, GEOM). Body B adds a second, related body: start with XMOD EXCITE and raise COUP. Pages 3 and 4 are for character: a little CHAR, CLIK for definition, VARY so repeated hits differ.",
                   "<b>Recipes:</b> marimba: BAR, STRIKE, HARD 50, MATL low, DAMP 40. Tubular bell: CHIME, HARD 90, DAMP 20. Bowed glass: GLASS, BOW, DEC high, HARD 40. Snare: MEMB + BUZZ high, CLIK SNAP. Steel drum: PLATE + WATR. Gong: BELL + BODB PLATE, XMOD TRADE, FDBK a little."))
        s.append(p(f"<span class=\"credit\">Concept: De-Pattern.{nolfo(FM)}</span>"))
        s.append(table(FM, FASCIA))

    s.append("<h2 id=\"organ\">ORGAN</h2>")
    s.append(p("A pipe organ from Ravel (the FM-1 firmware): five stops and seven drawbar ranks, with the pipes' chiff and speech, wind, tremulant and celeste (page 2), a percussive attack, mixture and rotor (page 3), and breath you can play like a flute (page 4). Every page 3 and 4 control at 0 is the plain organ.",
               "<b>How to approach it:</b> page 1 is registration: choose a STOP, then pull drawbars. 8' alone is the plainest sound; add 4' and 2' for a principal chorus, 2 2/3' and 1 3/5' for the Cornet, 16' for weight. Page 2 makes it a real instrument: CHIFF and SPEECH for the attack, WIND and AIR for life, CELESTE for shimmer. The church is the Digitone's reverb: send it there.",
               "<b>Recipes:</b> Plenum: PRINCPL, 16' 8' 4' 2' up, MIXT up. Vox celeste: GAMBA, 8' only, CELESTE up. Flute 4': FLUTE, 4' only, CHIFF 60. Played flute: FLUTE, BRTH 60, BLOM 50, EDGE 40, PVEL up. Drawbar organ: PERC 80, KCLK 50, ROTR 70."))
    s.append(p(f"<span class=\"credit\">Concept: De-Pattern (Ravel's organ).{nolfo(OM)}</span>"))
    s.append(table(OM, ORGAN))

    s.append("<h2 id=\"silt\">SILT</h2>")
    s.append(p("Material synthesis: four materials (FIBER, SILT, SKIN, FLUID) played by ten gestures, from a bow to a quake, by one player or an ensemble. You play it in three layers:",
               "<b>1. Choose</b> on page 4 (per trig, p-lockable): what the matter is (MAT), what you do to it (GEST), how many players (MODE), how they are laid out and move (DIST).",
               "<b>2. Shape</b> on pages 1-3: MATTER, CONTACT, STRUCTURE. Each knob is one physical idea that every material reads in its own way (PRESS is always 'how hard').",
               "<b>3. Play:</b> velocity strikes harder and bows faster (and in MASS sets how many players join); the trig's length is how long the gesture is held; LOOP restarts it while held.",
               "<b>STRESS</b> is a hidden macro, how near the matter is to failing, made from PRESS, ROSIN, INST, ROUGH and SCRAP. FIBER scratches and quivers, SKIN stiffens, SILT avalanches, FLUID drips faster. It has a soft ceiling so it stays musical.",
               "<b>Pairs to explore:</b> PRESS x ROSIN (stable to squeal); PRESS x SPEED (flautando to crushed); SPREAD x DRIFT x COHE (the cluster); SNAP x VISC on SKIN (pluck to thud); VISC x TENS x SPEED on FLUID (water to honey); GLISS x DIST x SHAPE (the glissando family); MODE MASS against MASS-8.",
               "The start sound is a gently bowed FIBER string, in tune. Page 4 is p-lockable per trig.",
               "<b>Timing:</b> changing MAT between notes costs about 14 ms: a note on another material than the one still ringing starts that much later. Lock MAT on a step only where that doesn't matter. The start sound is bowed, so it swells in over about a tenth of a second; for short notes pick a struck gesture, SPICC or LEGNO.",
               "<b>FLUID sinks in pitch as it melts</b>, more the lower TENS is and the higher the note. Turn TENS up to keep it in tune.",
               "<b>Since 0.62-t25:</b> FLUID and MORPH no longer click. TREMO on FIBER is much louder than it was, in saved sounds too: turn LEV down on those tracks."))
    s.append(p(f"<span class=\"credit\">Concept: De-Pattern.{nolfo(SM)}</span>"))
    s.append(table(SM, SILT))

    # LIGATURE
    s.append("<h2 id=\"ligature\">LIGATURE</h2>")
    if not getattr(LM, "ON_DSP", True):         # 2026-12-20 (the owner): out of the build for its room; may return
        s.append('<div class="box"><b>Removed for now (from 0.62-t7).</b> LIGATURE is out of the firmware, to give the DSP '
                 'room for the stability work; it may come back. MACHINE SEL no longer offers it. A project saved with a '
                 'LIGATURE track still loads, but that track is silent: pick another machine for it. The rest of this '
                 'section is kept for when it returns.</div>')
    s.append(p("A patchable synth voice built from twelve small blocks, after WEFT (the Ravel FM-1's block voice). Each block does one thing (an oscillator, an envelope, a filter, a VCA, logic, a resonator) to its two inputs, A and B, using two settings. You wire blocks into each other and choose which block is the output. The same voice plays every note of the track.",
               "<b>Each project keeps 128 wirings.</b> PATCH (page 1, 1..128) picks which one the track plays, and is p-lockable (a different patch per trig). A new project's wirings start as the 13 factory patches (slots 1-13), then empty INITs."))
    s.append("<h3>Page 1: the PATCH screen</h3>")
    s.append(p("The top of page 1 shows the wiring as a grid of twelve tiles, in WEFT's order: 1-9, then A, B, C (blocks 10-12). Each tile names its block's type. Cables in the gutters show what feeds what; a cable back to an earlier block (feedback) is dotted. The output block is marked. Below the grid are page 1's eight controls in their knobs' places."))
    s.append(ul("<b>[YES]</b> opens <b>EDIT</b> on the selected block:",
                "<b>A BLK</b> picks the block (or use the arrows to move between tiles).",
                "<b>B TYP</b> its type (the 22 blocks below, or empty).",
                "<b>C INA</b> what feeds input A; <b>D AMA</b> how much (-100..+100 %; negative inverts).",
                "<b>E INB</b> what feeds input B; <b>F AMB</b> how much.",
                "<b>G MOV</b> (B MOVES): instead of feeding the block's B input, B moves the block's <i>second setting</i> (once a block, 667 times a second): use it to modulate a setting the block has no input for.",
                "<b>H OUT</b>: which block the voice plays (the output).",
                "<b>[FUNC] + [NO]</b> empties the block. <b>[YES]</b> again shows the <b>BLOCK view</b>: its inputs, its two settings and where it goes. <b>[NO]</b> leaves EDIT.",
                "Every change is heard at once and kept in the project (saved with it)."))
    s.append("<h3>Pages 2-4: the settings</h3>")
    s.append(p("Each block has two settings; pages 2-4 hold them: page 2 blocks 1-4, page 3 blocks 5-8, page 4 blocks 9-12, two knobs a block. Each knob is named for its block and setting (for example <code>1RISE</code>, <code>3CUT</code>). They are <b>offsets</b> from the wiring's own setting: 0 is the patch as wired, so you can p-lock, slide and LFO them around it, and a PATCH change still sounds as designed. A knob whose block is empty does nothing."))
    s.append("<h3>Page 1's controls</h3>")
    s.append(table(type("P1", (), {"PAGES": {"SYN1 PATCH": LM.PAGES["SYN1 PATCH"]}, "LABELS": LM.LABELS, "LONG_NAMES": LM.LONG_NAMES,
                                   "CHOICES": {}, "KNOB_DEFAULTS": LM.KNOB_DEFAULTS, "BIPOLAR": LM.BIPOLAR}),
                   {"PATCH": "Which of the project's 128 wirings the track plays (1..128). P-lockable.",
                    "TUNE": "Tune, +-24 semitones.",
                    "FINE": "Fine tune, +-50 cents.",
                    "LFO1": "The rate of the LFO1 source (0.05 to 25 Hz), a sine any block input can use.",
                    "LFO2": "The rate of the LFO2 source.",
                    "VSNS": "Velocity sense: how much velocity changes the level.",
                    "DRIV": "Drive into a soft clip on the output (up to 8x).",
                    "LEVL": "Level."}))
    s.append("<h3>Sources an input can take</h3><table class=\"ctl\">" +
             "".join(f"<tr><th><b>{E(a)}</b></th><td>{E(b)}</td></tr>" for a, b in SOURCES) + "</table>")
    s.append("<h3>The blocks</h3>")
    s.append(p("Signals are roughly -1..+1 (audio) or 0..1 (envelopes, gates). Any output can feed any input, audio or control: that is the fun of it."
               + (" Since v0.16, TICK, ENV, VCA, CDIV, DUST, CHAOS, CRUSH and LISSA too (the last eight below)." if "TICK" in getattr(LM, "TYPE_SETS", {}) else "")))
    s.append("<table class=\"blk\"><tr><th>Block</th><th>What it does</th><th>Settings (knobs)</th><th>Inputs</th></tr>")
    blocks = list(BLOCKS)
    if "TICK" in getattr(LM, "TYPE_SETS", {}):
        blocks += BLOCKS_17
    for name, short, long_, what, s1, s2, ia, ib in blocks:
        s.append(f"<tr><td><b>{E(short)}</b><br><span class=\"dim\">{E(long_)}</span></td><td>{E(what)}</td>"
                 f"<td>{E(s1)}<br>{E(s2)}</td><td>{E(ia)}<br>{E(ib)}</td></tr>")
    s.append("</table>")
    s.append("<h3>Factory patches</h3><table class=\"ctl\">" +
             "".join(f"<tr><th><b>{i + 1} {E(n)}</b></th><td>{E(d)}</td></tr>" for i, (n, d) in enumerate(FACTORY)) + "</table>")
    s.append("<h3>Patching: worked examples</h3>")
    s.append(ul("<b>A basic voice</b> (INIT): 1 WAVE (free-running), 2 SLOPE (envelope), 3 LP (A from 1, B from 2: the envelope opens the filter), 4 MULT (A from 3, B from 2: the VCA). OUT = 4.",
                "<b>FM:</b> 1 PHASE (RATI 2), 2 WAVE (A from 1: a sine at 2x), 3 PHASE (A from 2, AMA 30 %: 2 modulates its rate), 4 WAVE (A from 3), 5 SLOPE, 6 MULT (A 4, B 5). OUT = 6. Raise AMA on block 3 for more brightness; put a SLOPE into it for a decaying FM index.",
                "<b>A plucked drum</b> (TOMSKIN): 1 SLOPE with A = TRIG (a fast hit), 2 SKIN (A from 1; B from VEL so harder hits are higher), 3 SAT. Change 2 to BAR for a marimba.",
                "<b>Slope pinging a skin, looping:</b> 1 CYCLE (RATE to taste) feeds 2 SLOPE's A (it retriggers at each cycle), 2 into 3 SKIN's A. OUT = 3: a self-playing hand drum. Put LFO1 into the SKIN's B for a pitch wobble.",
                "<b>Random melodies:</b> 1 CYCLE (the clock), 2 HOLD (A = NOIS, B from 1, STEP up to quantise), 3 PHASE (A from 2: the held value moves its pitch), 4 WAVE (A from 3), 5 MULT (A 4, B = GATE). OUT = 5.",
                "<b>Feedback:</b> wire a later block into an earlier block's input (e.g. 4 into 1's A). The return is one block (0.67 ms) late; small amounts thicken, large ones scream. Keep a SAT or a filter in the loop.",
                "<b>Use G MOV</b> when a block's second setting has no input: e.g. on a FOLD, MOV with B = LFO1 sweeps OFFS; on a RUNG, MOV moves LEN."))
    s.append(p(f"<span class=\"credit\">Concept: De-Pattern (WEFT, from Ravel).{nolfo(LM)}</span>"))
    s.append("<h3>Pages 2-4</h3>")
    s.append(table(type("P2", (), {"PAGES": {k: v for k, v in LM.PAGES.items() if k != "SYN1 PATCH"}, "LABELS": LM.LABELS,
                                   "LONG_NAMES": LM.LONG_NAMES, "CHOICES": {}, "KNOB_DEFAULTS": LM.KNOB_DEFAULTS,
                                   "BIPOLAR": LM.BIPOLAR}),
                   {c: "Offset from this block's first setting (named on screen by the block's type)." if c.endswith("A") else
                    "Offset from this block's second setting." for c in LM.CONTROLS if c.startswith("S")}))

    s.append("<h2 id=\"junction\">JUNCTION</h2>")
    s.append(p("Drums from circuits: each TYPE is a small electrical network (nodes of charge joined by junctions that conduct, break down and recover), struck by a pulse of charge, and the sound is what a probe hears in it. Six types picked by TYPE, which a trig can p-lock, so one track can play a whole kit. Page 1 is the drum: TYPE, TUNE, PNCH, DEC and the type's own four. Page 2 is the type's own eight circuit controls. Page 3 shapes the charge, page 4 rewires the network (latched at each trig, never modulated). Every control is read at the trig: turning a knob while a drum rings changes the next hit. JUNCTION took DIGIDRUM's place in v0.43: an old DIGIDRUM track opens as JUNCTION on the nearest type (BD to KICK, SD to SNARE and HAT, CP to CLAP, CY to CYMBAL, PC to TOM), not as it sounded, and its pages 3 and 4 hold whatever those records held: pick another machine and JUNCTION again to start from JUNCTION's defaults.",
               "<b>Tip:</b> start on a type's defaults (pages 1 and 2 at their start sound right), then turn its own four. Page 4's TOPO, JUNC and PICK change the instrument itself; JUNCTION loads with QUAL on ECO (v0.53), the lighter network; turn it to NORM for the full one on a track that needs it."))
    s.append(p("<span class=\"credit\">Concept: De-Pattern, synthesis from the fundamentals of electrical networks (our own code).</span>"))
    s.append(table(DM, JUNCTION))
    s.append("<h3>HAT's pages 2 and 3 (v0.48)</h3>")
    s.append(p("On HAT, pages 2 and 3 shape its metal (the six oscillators and the noise) as well as its network. Each one at its default leaves the hat as it was; turned, each changes it a lot."))
    s.append(ul(*(f"<b>{E(k_)}</b> {E(v_)}" for k_, v_ in HAT_PAGES.items())))
    s.append("<h3>The type's own controls</h3><table class=\"ctl\">")
    for t in DM.TYPES:
        cells = "".join(f"<b>{E(o)}</b> {E(JUNCTION_OWN.get(o, ''))}<br>" for o in DM.OWN[t])
        s.append(f"<tr><th><b>{E(t)}</b></th><td>{cells}</td></tr>")
    s.append("</table>")

    if CM:
        s.append("<h2 id=\"contour\">CONTOUR</h2>")
        s.append(p("Wave terrain synthesis: a point orbits over a surface, and the height under it is the sound. Page 1 (ORBIT) shapes the path: its size, centre, rotation, the Y:X ratio and a slow drift. Page 2 (LAND) picks the surface and shapes it, then folds, modulates and crushes the result.",
                   "<b>How to approach it:</b> start on SINE with small SIZX and SIZY: a clean tone. Open the sizes and the orbit crosses more of the hills: brighter. Move CNTX and CNTY to find a spot you like, then change SURF and RATIO. DRFT makes held notes evolve; FM and FDBK make it snarl."))
        s.append(p("<span class=\"credit\">Concept: De-Pattern, after wave terrain synthesis (our own code).</span>"))
        s.append(table(CM, CONTOUR))

    if SPM:
        s.append("<h2 id=\"spall\">SPALL</h2>")
        s.append(p("Sound built from tiny events: clicks, dust, tiny tonal grains and digital chips, each one shaped, placed in time by a stochastic clock, and rung through two resonators. One sharp click, or a whole landscape of microscopic activity, from the same machine. Silence matters as much as sound: GAP and CLMP decide the space between. Page 1 (PARTICLES) makes the events and places them; page 2 (SURFACE) gives them their colour and the surface they land on.",
                   "<b>How to approach it:</b> start from the defaults: soft clicks, ringing. Turn DENS for how busy, GAP for how broken, CLMP for clusters. On page 2, move FRQA and FRQB: the same clicks become wood, glass or metal. RING longer and MIX up for pings; TYPE TONE with SPRD up for metallic grains. MEM up makes a phrase repeat exactly; p-lock FRQA on trigs for rhythms made of pitch.",
                   "<b>Like every RIFT synth:</b> a trig starts it; it keeps sounding while the track's AMP lets it, so shape it with the AMP envelope. The name: a spall is a chip thrown off stone under impact."))
        s.append(p("<span class=\"credit\">Concept: De-Pattern, after lowercase and clicks-and-cuts music (our own code).</span>"))
        s.append(table(SPM, SPALL))

    if STM:
        s.append("<h2 id=\"strata\">STRATA</h2>")
        s.append(p("Sound made of matter: twelve partials of a material that act on each other. Page 1 (MATTER) chooses the material and how its partials behave together; page 2 (SPECTRAL) bends and colours them; page 3 (TIME) decides how they are born, live and die, and the seed that gives each sound its hidden structure.",
                   "<b>How to approach it:</b> start from the defaults: a plain harmonic tone that holds while the key is down (DETH 127 from v0.55; before, it rang out in about two seconds). Turn SCAN through the materials (glass, bar, plate, bell...) and DETH for how long they ring. Then COHE for clang, EROD for crumbling, SETL for a sound that settles or falls apart, SPRD for partials entering one by one. Change SEED for another version of the same patch; p-lock it per step.",
                   "<b>Like every RIFT synth:</b> a trig starts it; it keeps sounding while the track's AMP lets it, so shape it with the AMP envelope. With every mechanism at full it costs about as much as FASCIA."))
        s.append(p("<span class=\"credit\">Concept: De-Pattern; mechanisms after Forge TME's VHIKK (our own code).</span>"))
        s.append(table(STM, STRATA))

    if CNM:
        s.append("<h2 id=\"contact\">CONTACT (an FX machine)</h2>")
        s.append(p("RIFT's FX machine: a track whose voice is another sound, your <b>input</b> or <b>another track</b>, played through the CONTACT track's own filter, amp, pan, sends, LFOs and p-locks. "
                   "It is in MACHINE SEL's <b>FX</b> section. This is its first stage: the source as it is. Its next stage adds what the name says: hits in the source (a contact mic, a drum loop) ring resonant bodies built from FASCIA's resonators.",
                   "<b>To use it:</b> MACHINE SEL: Contact on a free track. Set <b>SRC</b> and <b>GAIN</b>, then give it a note: while the note sounds (a long trig, a held key, KEYBOARD HOLD) the source plays, so the track's AMP envelope is its gate. "
                   "One effect a track: a second note takes over from the first. The source keeps its own dry sound; lower its level for CONTACT alone.",
                   "<b>Controls that read --</b> belong to the next stage and do nothing yet."))
        s.append(table(CNM, CONTACT))

    if CHM:
        s.append("<h2 id=\"chorus\">CHORUS (an FX machine)</h2>")
        s.append(p("The Monomachine's CHORUS as an FX machine: three voices on one sweep, the delay DEL deep by DEP, fed back through a lowpass, "
                   "on your <b>input</b> or <b>another track</b>, then through the CHORUS track's own filter, amp, pan, sends, LFOs and p-locks. It is in MACHINE SEL's <b>FX</b> section.",
                   "<b>To use it:</b> MACHINE SEL: Chorus on a free track. Set <b>SRC</b> (the track to chorus, or the input), then give it a note: while the note sounds (a long trig, a held key, KEYBOARD HOLD) the chorus plays, so the track's AMP envelope is its gate. "
                   "Its first 43 ms after it is picked are dry while its line fills (the Monomachine's own start-up). One chorus a track: a second note takes over. The source keeps its own dry sound, so MIX 127 (all wet) mixes with it as a send would.",
                   "It is mono: the CHORUS track's PAN and the stock's FX sends spread it."))
        s.append(p("<span class=\"credit\">The chorus: kittito's port of the Monomachine's CHORUS (his DN2mod line, used with his permission), bit for bit; RIFT's FX machine around it.</span>"))
        s.append(table(CHM, CHORUS))

    s.append("<h2 id=\"routing\">Track routing</h2>")
    s.append(p("Send a track through an FX machine (CHORUS) so it is heard through the effect and not on its own: SETUP (FUNC + FLTR), TRACK, <b>ROUTE AUDIO TO...</b>.",
               "<b>To route:</b> hold a track's [TRIG] and press the [TRIG] of each track it should feed; press a target again to take that route away. NO closes the screen. A track feeds at most five others (MAX 5), never back into itself (LOOP), and the screen refuses a route it has no lane to draw (FULL).",
               "<b>What you hear:</b> a track routed to an FX machine's track is added to that effect's own source (SRC), before its GAIN, and goes silent on its own, while it still feeds the delay, reverb and chorus sends at its own levels. Give the FX track a note first, as for its own SRC. A route to a track that is not an FX machine is kept but changes nothing: the screen says <b>NO FX</b> for a second when you make one.",
               "<b>Sends and Overbridge:</b> a routed track's delay, reverb and chorus sends stay dry, at its own levels, so with a send up you still hear it there. Its own Overbridge track stays dry and whole. Each hop through an FX track is one block (0.7 ms) later.",
               "<b>Loops:</b> an FX track's SRC never takes a track whose sound comes back to it (a track routed into it, or a CHORUS that takes it as SRC, directly or along a chain): that source is silent, so no route and SRC can feed back. A chain without a loop plays.",
               "The routes are the project's (not per pattern), and they are written to the +Drive about two seconds after a change, without SAVE PROJECT, as the tunings are: reloading the project keeps the new routes."))
    s.append(p("<span class=\"credit\">The ROUTE AUDIO TO screen and its record: kittito's (his MnM FX and Routing fork, AGPL-3.0); RIFT's DSP part around it.</span>"))

    if TM:
        s.append("<h2 id=\"tholet\">THOLET</h2>")
        s.append(p("A piano that leans toward a Rhodes: one of six real grand-piano hammer transients starts each note, two detuned sets of twelve string partials ring under it, a felt layer softens it after Nils Frahm, EP morphs it toward an electric piano, and a grain cloud (page 2) lets the note break up into grains as it fades.",
                   "<b>How to approach it:</b> pick a HAMR and set DEC; FELT for the felt piano, EP for a Rhodes, STRK for warmth. On page 2, raise GRAN and the tail turns into a cloud: GDEN, GSIZ, GSPR shape it, GFM makes it waver. REL is the damper when a note ends (use the trig's length, or HOLD)."))
        s.append(p("<span class=\"credit\">Concept: Error Kit. Hammer samples: Kawai grand (VCSL, CC0).</span>"))
        s.append(table(TM, THOLET))

    if PM:
        s.append("<h2 id=\"plateau\">PLATEAU (an FX machine)</h2>")
        s.append(p("RIFT's first <b>FX machine</b>: a plate reverb after Jon Dattorro's design (the one Valley's Plateau is built on), on a track of its own. "
                   "It doesn't make a sound of its own: it reverberates the tracks on its <b>BUS</b>. Its output is the track's voice, mono, "
                   "so the track's own filter, amp, LFOs, sends, LEVEL, mutes and p-locks all work on the reverb. The tracks you feed it keep their own dry sound: "
                   "turn a source's level down if you want it 100% wet.",
                   "<b>To use it:</b> MACHINE SEL: Plateau on a free track. Give it a long note: a trig with INF length (or hold it with KEYBOARD HOLD); "
                   "the reverb runs while that note sounds, so the track's AMP envelope is the reverb's gate. "
                   "To keep its voice, reserve one for the track in the stock voice allocation menu.",
                   "<b>The BUS page:</b> on the PLATEAU track, <b>[FUNC] + [UNISON]</b> (the key marked UNISON, which on its own opens VOICE SETUP; older notes call it [VOICE]) opens it: sixteen cells, one per track. "
                   "[TRIG n] puts track n in or out; its LED is lit while it is in. YES or NO goes back. "
                   "A new PLATEAU track starts with every track in except FLEX tracks and FX tracks (drawn struck through); its own track can never be in. "
                   "The bus is saved with the sound, so it can differ per kit.",
                   "<b>One reverb:</b> the reverb's memory is one, so one PLATEAU track plays at a time: the newest one to start takes it over, and an older one goes quiet. "
                   "When a new PLATEAU starts it clears its memory first (about 15 ms of silence).",
                   "<b>TUNED</b> turns the plate into a resonator at the note's pitch: play it melodically, or hold a note and HOLD the result."))
        s.append("<table>" + "".join(
            f"<tr><th><b>{E(c)}</b><br><span class=\"dim\">{E(PM.LONG_NAMES[c])}</span></th><td>{E(PLATEAU[c])}</td></tr>"
            for c in PM.CONTROLS) + "</table>")

    if HAS_GLASS:
        s.append("<h2 id=\"glass\">RUBBER (a filter type)</h2>")
        s.append(p("A filter type after the Roland SH-101's, on <b>every</b> machine's FLTR page (MACHINE SEL's FLTR list: <b>Rubber</b>, after Equalizer). "
                   "A four-pole low-pass ladder (24 dB a octave) with the 101 chip's soft saturation at its input and in its resonance: "
                   "snappy, squelchy, rubbery mono basslines. Resonance keeps the low end round, and at the top the filter self-oscillates. "
                   "The cutoff glides smoothly however fast the envelope moves it. (v0.24: RUBBER replaced GLASS.)",
                   "<b>Its pages are Multi-Mode's</b>, with these meanings:"))
        s.append(ul("<b>FREQ</b>: the cutoff.",
                    "<b>RES</b>: the resonance, up to self-oscillation at the top (turn KEY.T up and it plays in tune).",
                    "<b>DRIV</b> (in TYPE's place): how hard the signal drives the chip, from clean to thick and rubbery.",
                    "<b>ENV</b>: the envelope's depth on the cutoff, up or down (middle: none), up to six octaves.",
                    "<b>ATK</b> and <b>DEC</b>: RUBBER's own envelope, attack then decay from each trig. SUS and REL are blank on page 1.",
                    "<b>ABND</b> and <b>DBND</b> (page 2, as knobs): the shape of the attack and of the decay: fully left exponential (slow, then fast), the middle straight, fully right logarithmic (fast, then slow). Short DEC with DBND to the left is the 101's snap.",
                    "<b>KEY.T</b>: how far the cutoff follows the note."))
        s.append(p("<b>CPU:</b> RUBBER costs less DSP time a track than GLASS did, and its time counts toward the DSP's budget.",
                   "<b>Note:</b> a sound saved with RUBBER and loaded on stock firmware or the DN2 mk2 mod loads as Multi-Mode. A sound saved with GLASS on v0.18 to v0.23 opens with RUBBER."))

    if HAS_A2F:
        s.append("<h2 id=\"a2f\">ANALOG 2's filters (five filter types)</h2>")
        s.append(p("Five filter types on <b>every</b> machine's FLTR page (MACHINE SEL's FLTR list, after Equalizer): "
                   "<b>A2 SVF</b>, <b>A2 Ladder</b>, <b>A2 OTA</b>, <b>A2 Diode</b> and <b>A2 MS-20</b>. Each is two filters of that model in series, "
                   "with its own attack-decay envelope and key tracking on both cutoffs. The models are ANALOG 2's, from w0ts's dn2-wishes "
                   "(after the Optimist firmware), brought into RIFT with thanks.",
                   "<b>Its pages are Multi-Mode's</b>, with four renamed:"))
        s.append(ul("<b>FREQ</b> and <b>RES</b>: filter 1's cutoff and resonance.",
                    "<b>MODE</b> (TYPE's place): filter 1's mode, in five bands from left to right: LP12, LP24, BP, HP, NOTCH.",
                    "<b>FRQ2</b> and <b>RES2</b> (SUS's and REL's places): filter 2's cutoff and resonance.",
                    "<b>MOD2</b> (page 2, Env. Delay's place): filter 2's mode, the same five bands.",
                    "<b>ENV</b>: the envelope's depth on both cutoffs, up or down (middle: none), up to six octaves.",
                    "<b>ATK</b> and <b>DEC</b>: the envelope, from each trig: a linear rise (0.1 ms to 0.4 s), then an exponential fall (2 ms to 10 s).",
                    "<b>KEY.T</b> (page 2): how far both cutoffs follow the note (from middle C).",
                    "<b>BASE</b> and <b>WDTH</b> work as on every filter, after these."))
        s.append(p("<b>CPU:</b> each track on one costs DSP time (the Diode the most); its time counts toward the DSP's budget, and when the DSP "
                   "is short of time that track is silent for that block rather than the DSP running late.",
                   "<b>Note:</b> a sound saved with one of these loads as Multi-Mode on stock firmware or the DN2 mk2 mod. A sound saved with "
                   "RUBBER (v0.24 to v0.27) opens on A2 SVF; one saved with SHFT or GRAN (removed in v0.27 and v0.28, Multi-Mode since) opens on A2 Ladder or A2 OTA.",
                   "<b>Changing onto one:</b> the first time a sound's filter is set to one of these, FRQ2 opens fully and RES2 goes to zero, so filter 2 lets the sound through."))

    if HAS_SMEAR:
        s.append("<h2 id=\"smear\">SMEAR</h2>")
        s.append(p("A granular looper after the Qu-Bit Nebulae, in WERP's place among the sample machines (MACHINE SEL: Smear). It plays a sample or a FLEX buffer through readers of one loop: <b>VOC</b>, a keyframe time stretch (v0.26), <b>PLAY</b>, a continuous read whose pitch and speed are apart (two crossfading read heads, v0.24), and <b>GRN</b>, a cloud of grains; BLND moves between them. A note restarts the read at STRT and plays at its pitch (TUNE too), so SMEAR plays chromatically.",
                   "<b>One voice a track (v0.29):</b> a new note fades the sounding one out and takes over, as a mono synth. <b>How to approach it:</b> load a sample and play it at BLND 0 (VOC) or 64 (PLAY). Turn BLND up to 127 for grains: DENS, OVLP, SPRY and PRND make it a cloud. Short SIZE loops a small piece; STRT scans. <b>FRZ</b> (page 2) holds the moment as a grain cloud while you play notes over it. LFO SPD, STRT or BLND for motion.",
                   "<b>VOC, the keyframe stretch (v0.26).</b> BLND's VOC end is back, rebuilt on heavylight's keyframe time stretching (Capicola and dt2-keyframer, heavylight-industries; the DAFx26 paper <i>Keyframe Time Stretching via Extrema Sampling</i>), written again for SMEAR with credit and permission. The sample's peaks and troughs are its keyframes. One head moves at SPD (the read point), the other reads at the pitch (TUNE and the note); when they drift apart, the playing head jumps onto the read point's last peak or trough of the same kind with a short crossfade (at most 20 ms, heavylight's). So SPD stretches time without changing pitch, TUNE changes pitch without changing time, and SPD 64 or FRZ holds a moment as a looping grain. It costs a few thousand DSP cycles a voice (the old phase vocoder needed 200,000 and more, and was switched off in v0.18).",
                   "<b>Page 2</b> (v0.22: laid out as ONESHOT's page 2) shows the sample across the screen, with the loop (STRT, SIZE) marked, the read point moving through it and a grain cloud round it (more grains with DENS, wider with SPRY, longer with OVLP). Above the sample, four small pictures for knobs A-D: <b>OVLP</b> two grains that overlap more as it rises; <b>SPRY</b> grains scattered round the read point; <b>PRND</b> grains at random pitches; <b>WIN</b> the window's own shape. Under the sample, knobs E, F and G are <b>STRT</b>, <b>SIZE</b> and <b>DENS</b> again (the same controls as page 1, so you can shape the loop while you watch it; v0.58), and knob H is <b>FRZ</b>, a bar over its label while frozen. Values show as you turn, as on every page."))
        s.append(p("<span class=\"credit\">Concept: De-Pattern, after the Qu-Bit Nebulae v2 (its granular-looper instrument, MIT).</span>"))
        s.append("<h3>SRC page 1</h3><table class=\"ctl\">" + "".join(
            f"<tr><th><b>{E(a)}</b><br><span class=\"dim\">{E(b)}</span></th><td>{E(c)}</td></tr>" for a, b, c in SMEAR[:8]) + "</table>")
        s.append("<h3>SRC page 2</h3><table class=\"ctl\">" + "".join(
            f"<tr><th><b>{E(a)}</b><br><span class=\"dim\">{E(b)}</span></th><td>{E(c)}</td></tr>" for a, b, c in SMEAR[8:]) + "</table>")

    if have("dnfw.mverb.live"):
        s.append("<h2 id=\"mverb\">Master reverb</h2>")
        s.append(p("Since v0.21 the master reverb (the FX block's REVERB page) is a plate: Dattorro's figure-eight tank, the sound of PLATEAU, in stereo. The page and its controls are the stock ones, so sends, routing, LFO destinations and your projects work as before; what they do is:"))
        s.append(ul("<b>PRE</b> (pre-delay): from none to 0.3 s before the plate.",
                    "<b>DEC</b> (decay time): from a short room to a long plate.",
                    "<b>FREQ</b> and <b>GAIN</b> (the feedback shelving): a high shelf inside the tank. FREQ sets its corner (500 Hz to 19 kHz), GAIN how much of the brightness above it survives each pass round the tank: low GAIN, a dark tail that loses its highs fast; full GAIN, a bright one.",
                    "<b>HPF</b>, <b>LPF</b>, <b>MIX VOL</b> and routing are stock's, unchanged, as are the tracks' reverb sends.",
                    "After power-on the plate needs a moment (about 12 ms) to clear its memory; it is silent meanwhile."))
    s.append("<h2 id=\"samples\">Sample machines</h2>")
    s.append(p(("ONESHOT, SMEAR (in WERP's place), STRETCH, REPITCH, GRID, SLICE and FLEX" if HAS_SMEAR else "ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE and FLEX") + ", from the Digitakt II, play samples from the project's sample list and the +Drive library (16,384 samples, in folders)."))
    s.append(ul("<b>SAMP</b> picks a sample; turning past 127 reaches the eight FLEX buffers <b>B1..B8</b> (\"FLEX BUF n\" when one holds a take; page 2 draws its waveform as it records, v0.30): any sample machine can play a FLEX take.",
                "<b>EDIT SLICE POINTS</b> (SLICE, GRID): edits are heard 0.2 s after the knobs rest; the slice that plays is selected; ZOOM shows 128 frames of the sample itself; [FUNC] + START / END snaps to the nearest zero crossing.",
                "<b>CREATE SLICE GRID:</b> [FUNC] + E jumps SLICES 2 / 4 / 8 / 16 / 32 / 64.",
                "<b>GRID's ALLOCATE SLICE:</b> a lock per trig; [NO] keeps RANDOM's locks.",
                "<b>One voice a track</b> (SLICE, GRID; v0.30): a new slice note fades out the one before it, as on the Digitakt; notes struck together all sound.",
                "<b>The +Drive library:</b> nested folders, a file browser with marks, SELECT UNUSED, the stock NAME screen for file names."))

    s.append("<h2 id=\"flex\">FLEX</h2>")
    s.append(p("FLEX is a live-buffer machine like the Octatrack's Flex: it records into one of eight buffers (B1..B8) and plays them back with ONESHOT's controls (BUF in SAMP's place). Every sample machine can also play a buffer."))
    s.append(p("<b>Opening FLEX REC:</b> " + "<b>[FUNC] + [UNISON]</b> (the key marked UNISON, which on its own opens VOICE SETUP; older notes call it [VOICE])" + " on a FLEX track opens its recorder pages (REC TRIGS, REC SETUP, REC BUS; LEFT / RIGHT between them). The same keys again, or [NO], close it. RIFT takes that combination over from stock's unison toggle: the key alone still opens VOICE SETUP, where unison is set."))
    s.append(ul("<b>Sources</b> (REC SETUP's SRC): <b>TRK1..16</b> (one track's own sound, before its level and sends: a bounce), <b>IN</b> (the external inputs), <b>MAIN</b> (the whole mix as heard, effects included; a FLEX track sounding is recorded too, the Octatrack way: mute it, or record with TRK, for a clean bounce).",
                *(["<b>BUS</b> (v0.17): the sum of the tracks you choose, each as TRK would record it. Pick them on <b>REC BUS</b>, FLEX REC's third page (RIGHT from REC SETUP): sixteen cells, [TRIG n] puts track n in or out, its LED lit while it is in. It starts with every track but the FLEX tracks (and FX tracks); one track always stays in. MUTE SRC mutes every track on the bus. A loud bus can clip: turn GAIN down."] if HAS_PLATEAU else []),
                "<b>Three ways to record:</b> recorder trigs on their step for R.LEN steps (a one-shot trig records once, then is spent; [YES] [YES] re-arms); <b>Q.REC</b>, trigless: [YES] while playing waits for the next boundary (OFF, 1, 2, 4, 8, 16, 32, 64 steps, or the pattern length); and the recorder's own ARM / R.STRT.",
                "<b>R.LEN</b> counts steps at the pattern's scale; [FUNC] + turn goes through the bars, 16, 32, 48 .. 128, then MAX.",
                "<b>MUTE SRC</b>: the source track is silenced in the mix while the FLEX track plays it back (held 0.2 s after the note).",
                "<b>The source track's LEVEL</b> (v0.27): a take of a track follows that track's LEVEL as it sounded, so a take of a track turned down (or p-locked quieter on the step before) is recorded quieter.",
                "<b>Level</b> (v0.21, the DN2 mk2 mod's v0.71 levels): at GAIN 0 a take plays 12 dB louder than its source, whether of a track, a bus, MAIN or IN (0.62-t22; before, at its source's level). The 12 dB are added on playback, never in the recording, so they clip nothing into a take. GAIN adds to that, in the recording: for a take at its source's level, set GAIN to -12. Recording a track that plays a take adds the 12 dB again each time: set GAIN to -12 there (-16 through MAIN).",
                "<b>Saving</b> ([FUNC] + [YES]): the TRIM screen opens: E sets the start, H the end, F zooms, G moves along, [FUNC] + [YES] plays it, [YES] keeps it. Then the name, then ASSIGN. The take goes into the next empty sample slot and onto the +Drive, not normalised; the buffer keeps its full take. (From 0.62-t23 the saved sample plays as loud as the take did, on every sample machine but SMEAR. TRIM's preview, a copy put in the library and takes saved before play as recorded: 12 dB quieter for a track or a bus, 16 dB for MAIN or IN.)",
                "Switching a track to FLEX sets its trig length to INF, so you hear the whole take. A BUF lock on a trig plays that buffer."))

    s.append("<h2 id=\"recorder\">Recorder</h2>")
    s.append(ul("The recorder (the DN2 mk2 mod's) records IN, MAIN or a track into the sample list and the +Drive, with threshold arming, R.STRT on the transport and trimming. (From v0.62 the metronome is in no recording and never starts a THRES recording; you hear it as before.) Open it with " + "<b>[FUNC] + [UNISON]</b> (the key marked UNISON, which on its own opens VOICE SETUP; older notes call it [VOICE])" + " on any track's page; the same keys again, or [NO], close it.",
                "<b>MON</b> (v0.14): knob C on the RECORDER turns monitoring on: with SRC IN, the input is heard through the main out while the recorder is armed or recording, at the level it records. \"MON\" shows in the corner while it is on. It starts OFF and is not saved."))

    s.append("<h2 id=\"tuning\">Microtuning</h2>")
    s.append(ul("One tuning per project, and each of the 16 tracks tuned or not (v0.14).",
                "11 factory tunings: 12-TET, Just Major, Just Minor, Pythagorean, Meantone 1/4, Werckmeister III, Kirnberger III, Vallotti, Arabic Rast, Poole Rod12, Poole12 Min; and USER 1..8.",
                "<b>KB SETUP</b>'s H slot is <b>TUNE</b>: turn it to set the track's tuning; push it to open <b>TUNING</b> (A TUNE, B ROOT, C TRK on/off, D ALL tracks).",
                "[YES] on a USER tuning opens <b>EDIT</b>: A NOTE, B CENT, C .1CT (tenths of a cent), D FROM (a tuning to copy; [FUNC] + [YES] copies it in).",
                "Everything a tuned track plays is retuned: keyboard, trigs, chords, arp and slides, on every RIFT machine. MIDI tracks and MIDI out stay 12-TET; SLICE and GRID are never retuned. Saved with the project."))

    perf = ["<b>Direct Jump:</b> hold [PTN] + [YES] turns it on (DIRECT JUMP ON), [PTN] + [NO] off. A pattern cued with [PTN] + [TRIG] then starts at once, from where the playing pattern was. Kept through power-off.",
            "<b>Parameter slides</b> (Overtone / A4 mk2 style): on the TRIG page's second page, <b>SLD</b> (E) and <b>SLEN</b> (F). A trig with SLD on glides every continuous p-lock from the track's value to the lock over SLEN steps. Works on every RIFT machine control.",
            "<b>SLEN NXT</b> (v0.20, from the DN2 mk2 mod, the Analog Four's rule): SLEN's first choice and what a slide trig with no SLEN lock does: the slide lasts until the track's next trig (a note or a lock trig), round the track's length; with no other trig, the whole length. The fixed lengths (1/8 .. 64 steps) are as before."]
    if True:                                   # v0.22: always (v0.15..v0.21 showed it only with THOLET: lost from the manual since)
        perf.append("<b>KEYBOARD HOLD</b> (v0.15): hold [PTN] and press [KEYBOARD]: KB HOLD ON (again: OFF). It is the stock sustain pedal on all 16 tracks: notes already held stay on when let go, new notes held join them, MIDI notes in and the arpeggiator's keys are held too. HOLD OFF releases them all. The sequencer's notes are not held.")
    perf.append("<b>The DSP's timing</b> (v0.42, a bench reading): on RIFT SETTINGS, hold [FUNC]. The first line shows the selected track's heaviest voice (TRK) and the guard's LIMIT, in thousands of cycles a block; the second, where RIFT's part starts in the frame (ENTRY) and the least time left at the end of any frame (WORST). While [FUNC] is held, TRK keeps its peak (a strike) and WORST its lowest; WORST - means no reading yet, and a WORST below 0 is how far a frame ran over. If you hear crackle or a voice dropping, play the passage while holding [FUNC] and send a photo of that line, with what was playing. The stock machines are not on this line: they run before RIFT's part of the frame starts (ENTRY), so their time is already spent by then, and TRK counts only RIFT's own machines.")
    perf.append("<b>RIFT SETTINGS: the GUARD</b> (v0.30): open the sample browser ([FUNC] + [YES] on SAMP), select <b>+DRIVE</b>, press [RIGHT], select <b>SETTINGS</b> and press [YES]. "
                "[LEFT] / [RIGHT] (or [YES], or a knob) set the GUARD; [NO] goes back. Kept on the +Drive through power-off. "
                "The GUARD leaves a voice out of an audio block when the DSP has no time left for it, so a heavy patch never makes the whole unit fall behind (silence until a restart, or a crash). "
                "<b>LOOSE</b> (the default from v0.31) waits until the block is nearly full: more voices on a heavy patch, a crackle sometimes. <b>SAFE</b> (the only behaviour before v0.30, and the default in v0.30) leaves a voice out when its expected cost would not fit. "
                "<b>OFF</b> never leaves a sounding voice out: the most voices, and a full patch crackles. It only holds a newly struck FASCIA or STRATA note back a block when the block has too little time left for its first block (from v0.41), so a strike never runs the frame over. Even OFF keeps the stock's own share of the frame, so the unit never falls behind. "
                "If notes still drop on a patch you love, try OFF.")
    perf.append("<b>RIFT SETTINGS: PARK VOICES</b> (v0.62): the page's third row. ON (the default): an FM TONE track that has gone silent, with no note held, "
                "rests until its next note, and the time it used goes to RIFT's voices. The next note starts as it would have, to about 130 dB under its own level, "
                "with PHASE RESET on or off. OFF: silent tracks keep running, as stock does. Only FM TONE rests. The setting is kept on the +Drive.")
    perf.append("<b>RIFT SETTINGS: MSTR DRIVE</b> (v0.53; MASTER CLIP in v0.51..v0.52): the page's second row ([UP] / [DOWN] picks the row; [LEFT] / [RIGHT] or [YES] set it). "
                "<b>STOCK</b> (the default): the master overdrive knob is the stock overdrive, and the master clips hard at full scale, exactly as Elektron made it. "
                "<b>TAPE</b> (v0.56; LONGHAND in v0.53..v0.55): the same knob drives airwindows' Tape into airwindows' ClipSoftly on the whole master instead (Chris Johnson, MIT licence), one knob for both: Tape's Slam from 0 to +6 dB and the clip's input from 0 to +3 dB. At 0 it is Tape's colour alone: a little low-end bump and softer highs. Turned up, the hits round off and glue, then squash: about 7 dB louder at the top, its samples never past full scale (between samples the peaks can reach about +3.5 dB at the top, as any clipper without oversampling). The stock overdrive is held at 0 while TAPE is on, so the two never stack. TAPE costs some DSP time on every block, about one drum voice, so a heavy pattern may leave a voice out a little sooner with it on. "
                "The recorder's MAIN records it as you hear it. A sample previewed from +DRIVE is added after it. Kept on the +Drive; a saved LONGHAND (or v0.51's MASTER CLIP ON) opens as TAPE. "
                "<b>Per project (v0.54):</b> once you choose STOCK or TAPE in a project, that project keeps its choice (SAVE AS copies it); a project that never chose follows your last choice on the unit.")
    s.append("<h2 id=\"perf\">Performance</h2>" + ul(*perf))

    s.append("<h2 id=\"versions\">Versions</h2><p class=\"dim\">Each build contains everything before it; flash only the newest.</p>")
    for vid, title, items in VERSIONS:
        if (vid == "0.16" and not HAS_SMEAR) or (vid == "0.17" and not HAS_PLATEAU) \
                or (vid == "0.18" and not HAS_GLASS) or (vid == "0.19" and not CM):
            continue
        s.append(f"<div class=\"box\" id=\"v{vid}\"><b>v{vid} · {E(title)}</b>" + ul(*items) + "</div>")
    return PAGE_HEAD + "\n".join(s) + "\n</main></body></html>\n"


VERSIONS = [
    ("0.61", "SEED", ["A JUNCTION drum that stayed silent on a busy unit starts again within a few hits: each hit the CPU guard refuses now lowers what it expects that drum to cost.",
                      "A heavy FASCIA patch struck on every step keeps playing. Before, one strike cut short could leave the patch refused for good.",
                      "A sample voice cut twice in one note gets another chance a moment later, instead of staying out until its next note.",
                      "FASCIA's bowed and blown sounds are lighter on the DSP, the sound unchanged.",
                      ]),
    ("0.60", "FIRM", ["FASCIA notes start again after a heavy patch on the same track was cut short: a new note is judged by what its own strike costs.",
                      "A patch that can never fit stays quiet instead of ticking. A different patch on that track (its exciters, bodies, click and cross-mod choices) gets its chance.",
                      ]),
    ("0.59", "STEAL", ["Export samples from +DRIVE: on the patcher page, connect the unit, open the +DRIVE library, tick samples or whole folders and press Export selected. They are saved as WAV files in their own folders (a zip in Firefox and Safari).",
                       "A new note gets its place when the DSP is full: an older note you have already released fades out for it. A note you still hold is only paused until there is room. On GUARD OFF a note that does not fit is handled as before.",
                       "A held FASCIA note comes back after a busy moment, instead of staying silent until you play it again.",
                       "Four SILT tracks struck together: the last one no longer drops its notes for good, and a SILT voice no longer buzzes when the DSP is full.",
                       "A sample loaded to a track from +DRIVE is assigned once the DSP has it, so the first notes after a load are not silent.",
                       ]),
    ("0.58", "CLEAR", ["CONTOUR with FDBK above 2 starts its note right away (it could be almost a second late, or silent around FDBK 5 to 6).",
                       "FASCIA keeps its repeated and heavy notes on GUARD SAFE, and checks the DSP's time as it goes, so a heavy voice fades out cleanly instead of running late.",
                       "No more bursts of level on water patches, and no wrong BEND on bowed ones, after a voice was cut short.",
                       "SMEAR page 2: its bottom row mirrors page 1's STRT, SIZE and DENS on knobs E to G, with FRZ on H.",
                       "RIFT SETTINGS with [FUNC] held: the bottom line reads D (voices the deadline ended), W (voices the safety check cleared) and T (the stock firmware's own time, held / now).",
                       ]),
    ("0.57", "STEADY", ["Much less ducking under drums: a voice that is already playing keeps playing while the DSP has time for it.",
                        "A ringing tail is not ended by a short dip in level: it takes a full second of silence (less only when the DSP is out of time).",
                        "The sample machines and the plate reverb have the same protection against a runaway sound as the synth machines.",
                        "RIFT SETTINGS with [FUNC] held shows more of the DSP's timing. A photo of it helps when something fades or cuts out.",
                        ]),
    ("0.56", "TAPE", ["MSTR DRIVE TAPE takes LONGHAND's place: the master overdrive knob drives airwindows' Tape into ClipSoftly. A project saved with LONGHAND opens on TAPE, which sounds different; choose STOCK for Elektron's overdrive.",
                      "Fixed: a thin, raspy buzz with MSTR DRIVE on LONGHAND (v0.53 and v0.54).",
                      "No more buzz when the DSP is overloaded: a sound steps out once for about 20 ms and comes back, with a fade each way (from v0.55, which was not released on its own).",
                      "STRATA starts at DETH 127 from MACHINE SEL, so a held note keeps sounding. Turn DETH down for a ringing sound.",
                      ]),
    ("0.54", "STRIKE", ["JUNCTION's CYMBAL, CLAP, SNARE and HAT hits get in on a busy pattern: the CPU guard plans by what each track's last hit of that drum really cost.",
                        "MSTR DRIVE is kept with each project. A project that never chose follows your last choice on the unit.",
                        "A RIFT SETTINGS change made in the first moments after power-on keeps exactly that setting; the others come from what you saved.",
                        ]),
    ("0.53", "SMOOTH", ["JUNCTION's HAT costs the DSP far less: its network runs at half the rate, smoothed back up, under its METAL layer, so the sound is the same (measured within a tenth of a dB in every band). CYMBAL is lighter through QUAL ECO.",
                        "JUNCTION loads with QUAL on ECO for every type (fewer junctions in the network, lighter on the DSP). Turn QUAL to NORM for the full network. Sounds you saved keep their QUAL.",
                        "Together: a JUNCTION HAT at its defaults costs about 43% less than in v0.52, a CYMBAL about 25% less, and every other type a little less.",
                        "No more clicks when the DSP runs short of time. When a voice had to sit out a moment (0.7 ms) under heavy load, it dropped to silence and came back at full level, a click. Now it fades out and back in over that moment: a tiny dip, no click. Every RIFT machine, and the stock tracks beside them, are covered.",
                        "A JUNCTION drum that the DSP's deadline has to stop now fades out over about 3 ms instead of being cut in a fraction of a millisecond.",
                        "MSTR DRIVE (RIFT SETTINGS, second row, MASTER CLIP's place): STOCK or LONGHAND. On LONGHAND the master overdrive knob drives a warm sine saturation after airwindows' Longhand in place of the stock overdrive: at 0 v0.51's soft clip, turned up warmer and thicker to clearly driven at the top, never past full scale. STOCK is Elektron's overdrive exactly. A saved MASTER CLIP ON opens as LONGHAND. From v0.54 each project keeps its own MSTR DRIVE once it is chosen there; a project that never chose one follows the unit's last choice.",
                        "Tracks with a RIFT machine that are not playing cost the DSP less: an idle JUNCTION, STRATA, SPALL or CONTOUR track no longer reads its knobs every moment. More room for the tracks that do play. The sound is exactly the same.",
                        "v0.52's warning is lifted: a sample whose copy was deleted from +DRIVE (or a take moved out of +DRIVE > RECORDED) no longer gives its room when the pool is full, so it cannot be lost. Only a sample the library holds at that moment gives its room.",
                        "Under heavy load, a SILT or LIGATURE note struck right after the same track's note-off no longer starts already released: the note wins.",
                        "A voice the DSP's deadline stops no longer counts twice in the load the CPU guard reads, so the voices after it are not left out for nothing.",
                        "A RIFT SETTINGS change made in the first moments after power-on no longer resets the other settings to their defaults.",
                        ]),
    ("0.52", "SLICES", ["Slices in order on the keys: on a SLICE or GRID track with SLCE at NOTE, fold the keyboard in C chromatic (KB SETUP: FOLDED, scale CHROMATIC, root C) and TRIG 1 to 16 play slices 1 to 16. Each octave up ([KEYBOARD] + [UP]) plays the next 16: slices 17 to 32, then 33 to 48. A key past the sample's last slice plays nothing; below the middle octave the keys play slices 1 to 16. A trig recorded this way plays the same slice after you unfold the keyboard. In any other keyboard state the keys play as before (stock's notes: C1 is slice 1, wrapping after the last). The keyboard setting is stock's own: the pattern's, or the track's where the track keeps its own.",
                       "POOL IS FULL in a new project is fixed. Until now every saved project's samples kept their place in the sample memory for good, so after enough projects a new, empty project said POOL IS FULL at the first LOAD TO PROJECT. Now, when there is no free room left, a new sample may take the room of another project's sample that is in the +Drive library. That sample is not lost: when you load its project again, it comes back from the library into the same slot (the +DRIVE title says SAMPLES COMING BACK meanwhile), and it is silent until then, never another sound. Only a sample whose copy the library holds at that moment gives its room; one that is not in the library (from before v0.39, or deleted from +DRIVE since) keeps its place, and so does a recording, unless its copy is in +DRIVE > RECORDED (then it comes back from there). If nothing can give room, POOL IS FULL still appears.",
                       "A FASCIA note the DSP's deadline faded once now really plays on from the next block. v0.51 said it would, but the note stayed silent until it was struck again, so one late moment (a busy pattern, a page change) could silence a held FASCIA pad (Discord Q-R-12).",
                       "The RECORDER's NO ROOM says TAKES BACK while a loaded project's takes are still returning from RECORDED.",
                       "JUNCTION's TOM: LAYER now does something: it widens the drum's swing, so the tom gets fuller, rings longer and brightens as you turn it up (at 127 about two and a half times as loud). At 0 the tom is exactly as before. A TOM saved with LAYER up (it did nothing before) now sounds louder: set LAYER to 0 for the old sound.",
                       "HAT and page 4: HAT's sound is its METAL layer; page 4 (TOPO, INJ, JUNC, PICK, RAIL, QUAL, BEHV) shapes the drum network underneath it, which HAT mixes in quietly. Turn PROBE (page 2) up to hear page 4: at 127, INJ, BEHV, TOPO and QUAL change the hit clearly. JUNC and RAIL do nothing on HAT; PITCH works as on every type.",
                       ]),
    ("0.51", "CLIP", ["MASTER CLIP (RIFT SETTINGS, second row: UP/DOWN picks the row, LEFT/RIGHT or YES changes it): a soft clipper on the master, after the master overdrive. Under -6 dBFS nothing changes; above it the sound rounds off along a quarter sine and never passes full scale, so pushing the overdrive saturates instead of clipping hard. Recording MAIN records it too. OFF, the default, is the stock master exactly.",
                      "The SLICE editor's ZOOM is sixteen times finer (sixteen detents an octave, from kittito's work) and zooms about the point you moved last, START or END, keeping it where it is on the screen.",
                      "A JUNCTION drum struck again with the same knobs, note and velocity costs the DSP up to a third less on that hit (its strike's maths reused), with the same sound.",
                      "When the DSP is out of time, a JUNCTION, FASCIA or SILT note struck too late to finish now plays one block (0.7 ms) late instead of being dropped (so the CPU mark may light a little more often than in v0.50 at the same load: those notes were dropped unmarked before); and a FASCIA or SILT note the deadline faded comes back on the next block instead of staying silent until it is struck again (if the overload lasts four blocks in a row, the note ends as in v0.50).",
                      "RIFT SETTINGS with [FUNC] held now also shows DEADLINE n: how many times since power-on the deadline has had to act (a JUNCTION voice ended, or a FASCIA or SILT block faded).",
                      "After a project load, +DRIVE's title says TAKES COMING BACK while its takes return from RECORDED.",
                      ]),
    ("0.50", "DEADLINE", ["No more CPU burst from RIFT's machines: JUNCTION, SILT and FASCIA watch the DSP's clock while they play. A voice that would run the DSP past the time the stock mix and effects need fades out in under a millisecond and stops, instead of overrunning. Nothing changes until the DSP is really out of time.",
                          "A JUNCTION drum struck again while it rings no longer clicks: the old tail fades out under the new hit. A single hit sounds as before.",
                          "FASCIA is a little lighter on the DSP, with the same sound.",
                          "The recorder's space (about five minutes of takes) is now the open project's alone, as on the Digitakt II: a new project always starts with all of it free. Until now every saved project's takes kept their share, so after many projects with recordings even an empty project said NO ROOM. When you load a project, its takes come back from +DRIVE > RECORDED into its sample memory, in the same slots; nothing is deleted. A take that never reached RECORDED (made before v0.46, or with RECORDED full) stays in its slot and plays as long as no other project has recorded over it; if one has, that slot is silent (NOT LOADED), never another project's sound.",
                          "The recorder says NO FREE SLOT only when every slot really is full, and when there is no room it says what holds it (FLEX BUFS: the FLEX buffers' takes).",
                          ]),
    ("0.49", "LEAN", ["JUNCTION costs the DSP about a fifth less on every hit and a quarter less while it rings, and sounds exactly as before: two or three JUNCTION tracks hitting together now fit where they were left out (the crackle and the stolen hits). The guard now expects each drum at what it really costs.",
                      "A JUNCTION CLAP or TOM struck in a busy pattern no longer plays one block and stops: the block after a hit is no longer expected to cost more than the hit itself. (A CLAP that misses with nothing else playing has another cause, not found yet.)",
                      "The sample machines read their interpolation table from the DSP's fast memory: about a sixth less time a voice, the same sound.",
                      "JUNCTION: SLEW and POL now do something you can hear on KICK, SNARE, CLAP and TOM, and LAYER on KICK, SNARE and CLAP (LAYER more flux and breakdown, SLEW a glide down as the charge falls, POL a push-pull on the odd nodes). TOM's LAYER still does nothing: TOM's circuit has no breakdown for it to raise. A saved drum with these moved sounds different now; at 0 nothing changes.",
                      ]),
    ("0.48", "METAL", ["JUNCTION's HAT: pages 2 and 3 now reshape its metal, each control a big change: AVAL crushes it, CAP and IND move and sharpen its band, BIAS thickens it, RES rings, CHAOS ring-modulates, LEAK chokes, PROBE brings the network up; QNTY thins or stretches the oscillators, POL adds a stick's tick, PULS rolls or echoes, SLEW darkens, MORPH sweeps the pitch, LAYER adds a clang under it, MEM makes each hit different, DIFF drives it. At their defaults the hat is as it was; a saved HAT with these controls moved sounds different now.",
                      "CHORUS: SRC can take another CHORUS track again, so choruses chain (T2 choruses T1, T3 choruses T2). Only a true loop is refused: a track whose sound already comes back from this one (through SRC or ROUTE AUDIO TO) is silent as its source (two CHORUS tracks set to each other: both silent, as in v0.47).",
                      "When the DSP runs out of time with many JUNCTION or SILT tracks at once, the hits that start first play whole and the rest fade out in under a millisecond, instead of being let in and out block by block (a crushed, crunchy sound). Hits struck together keep the order they started in (the lower track first). A held SILT note or a ringing cymbal stops only when it is left out three times within about 43 ms, not for a moment's overload. Nothing on the screen shows it (the CPU sign was removed in v0.41)."]),
    ("0.47", "PLUNK", ["JUNCTION: CYMBAL's RING adds a thumb piano's plunk from 97 up, pitched by TUNE and the note, DEC its length. At 96 and below CYMBAL sounds as before; a pattern saved with RING over 96 gains the plunk (turn RING to 96 for the old sound).",
                      "Sample recording: a take you keep goes to the +Drive's RECORDED folder as before, and then leaves the recording area: unless you answer NO at ASSIGN, it moves into the project's own sample memory; answered NO, it leaves the project and stays on the +Drive only (the box says ON +DRIVE), as on the Digitakt II. The recording area no longer fills up with kept takes (a take left at TRIM or NAME, or one the +Drive could not take, stays there as before).",
                      "CHORUS: its SRC never takes a track that is itself an FX machine, so two CHORUS tracks set to each other no longer feed back (they could get very loud). A pattern that chained one CHORUS into another through SRC is silent on the second now: chain effects with ROUTE AUDIO TO instead.",
                      "A plain JUNCTION SNARE and CLAP are budgeted as before v0.46; only one with the new layer counts its cost.",
                      "The RECORDER's S FREE and CUT never promise more than the 66 seconds a take can last."]),
    ("0.46", "HANDS", ["JUNCTION: SNARE's WIRE adds noise from 97 up (crushed toward 127); CLAP's REBD adds hand claps from 65 up, CLMP their spacing. At 96 and 64 and below both sound as before; a pattern saved with WIRE over 96 or REBD over 64 gains the new layer (turn them to 96 or 64 for the old sound).",
                      "JUNCTION has its own section in MACHINE SEL, between the synths and the FX machines, and starts at one voice whenever you pick it.",
                      "JUNCTION's scattering icons (WOSH, CHAOS, MORPH and the others) now come apart and gather again gradually as you turn.",
                      "The RECORDER shows CUT and the take's real length when R.LEN asks for more than the room left (it used to cut the take short without a word).",
                      "Removed: ANALOG 2's five filter types (a sound saved on one opens on Multi-Mode, its filter envelope's SUS at 127 and REL at 0 as v0.45 left them; Ladder and OTA come back on Lowpass 4's own page) and CONTACT (a saved CONTACT track still plays its source)."]),
    ("0.45", "FILTERS", ["Five filter types on every machine's FLTR page: ANALOG 2's SVF, Ladder, OTA, Diode and MS-20 (w0ts's dn2-wishes, after Optimist), two filters in series with their own envelope and key tracking."]),
    ("0.44", "ROUTING", ["Track routing (kittito's): SETUP, ROUTE AUDIO TO... sends a track through CONTACT or CHORUS, heard through the effect and not on its own, its sends kept. Hold a track's [TRIG], press its targets' [TRIG]s; up to five a track; the routes saved with the project.",
                         "JUNCTION's HAT gains metal: six square oscillators and white noise beside its network. METL sets the oscillators, WOSH the noise, DISS (CHIK's place) their ratios from harmonic through the 808's metal to wide and detuned; OPEN and DEC the length.",
                         "The sample machines wait for their tables at power-on (sent once the +Drive is up), as ORGAN and the others already do: a note in the first moments after start-up may be silent."]),
    ("0.43", "JUNCTION", ["JUNCTION, a new drum machine in DIGIDRUM's place: six drums (KICK, SNARE, HAT, CLAP, CYMBAL, TOM), each a small electrical network struck by a pulse of charge, on four pages (the drum, the type's own circuit, the charge, the network), each control with its own animated icon. TYPE is p-lockable as before. An old DIGIDRUM track opens on the nearest JUNCTION type, not as it sounded.",
                         "SPALL: resonators A and B less sharp (their Q held under 700): high pings ring shorter (at the top about a tenth of a second at most) and dense particles no longer pile up into a crunch. Below about 500 Hz, as before."]),
    ("0.42", "READOUT", ["The DSP's timing on screen: hold [FUNC] on RIFT SETTINGS (Performance: The DSP's timing).",
                         "A chord that runs out of time no longer loses its last notes: a note held back is kept up to six blocks (4 ms) instead of one, so a big chord comes in a note or two a block.",
                         "A SILT note the Digitone gives a voice another machine used plays at once: it waited 16 ms for SILT's lines to clear every time; now only a slot's first SILT note after power-on does.",
                         "MOVE FOLDER (and a new folder) the +Drive refuses leaves the browser as it was: it showed the folder moved until power-on.",
                         "From DN2 mk2 v0.79: lighter idle frames; nothing of RIFT's drawn over Elektron's dialogs and pop-ups; the SMP tag gone from the top line; the browser's MOVE and MOVE FOLDER; a press on the drive pages read before the clock moves on.",
                         "SILT and CHORUS wait for their tables at power-on, as ORGAN, LIGATURE and STRATA do: their tables now arrive over the link.",
                         "CONTACT, one voice a track: the newest note owns the track again. STRATA's notes end only once every partial has passed its attack."]),
    ("0.41", "STRATA", ["STRATA, a new synth machine (after SPALL in MACHINE SEL): twelve partials that act on each other, on three pages (MATTER, SPECTRAL, TIME). It starts at one voice when picked, like FASCIA: it costs about as much as FASCIA.",
                        "FASCIA no longer turns crushed and gritty at three voices. The time guard counted a newly struck FASCIA note at 60,000 cycles (45,000 on LOOSE) when it costs about 95,000, so a third voice was let in that did not fit and the whole block ran late. A new note is now counted at its measured cost, and LOOSE only eases notes already sounding; CONTOUR, SPALL and STRATA had the same smaller under-count. On OFF a struck FASCIA or STRATA note still needs room for its first block (OFF could run the frame over before). CONTACT and CHORUS are now walked first, so under load they are never the voices left out (a click on the effect before).",
                        "The guard's other first-note costs measured again: ORGAN, SILT, CONTOUR, SPALL and the light DIGIDRUM drums 30k cycles, not 36k; DIGIDRUM's SD VINTAGE, CP and CY 38k, not 62k; LIGATURE 44k.",
                        "The track strip (pattern, SYN or FX and the track number, the LEV bar) on every page of RIFT's machines, as stock draws it. The CPU marker is gone.",
                        "ORGAN's BRTH moves smoothly and never gates to silence, and ORGAN's output is softly bounded. ORGAN, CONTOUR, SPALL and STRATA voices stop costing anything about 43 ms after a released note falls silent; a held note is never stopped. LIGATURE waits for its tables at power-on."]),
    ("0.40", "LIGHT", ["A speed release: several machines cost the DSP much less a block, so more voices fit before the time guard has to leave any out. DIGIDRUM about a fifth less, FASCIA and ORGAN about an eighth less, SILT, CONTOUR and SPALL a little less, LIGATURE less while it plays one of your own wirings.",
                       "The sound is unchanged, bit for bit: every machine was checked sample for sample against its reference before and after."]),
    ("0.39", "HOLD", ["FASCIA no longer cuts a note off when its two bodies run away. Mostly with BEND turned all the way up (sooner with FDBK and COUP high too), the bodies fed each other until a safety check switched the voice off mid-note with a click. That growth is now held back instead: the note keeps sounding, and fades out over about a third of a second when you release it. Any patch whose loop stays under that limit sounds exactly as before; one that holds itself just under it (XMOD at TRADE, say) still rings until the track's next note.",
                      "A project list the +Drive refuses at power-on or after a load is kept owed and tried again (PROJECT LIST NOT SAVED), not dropped, and a power-on with a list owed does not switch projects' samples until it is written.",
                      "The start-up animation is gone for now, to make room (a new one is coming): the unit starts with Elektron's own start-up, as a stock one does. That is not a failed flash: RIFT's version is at the top of the +DRIVE browser.",
                      "Lighter DSP work for CONTOUR, LIGATURE and SILT: what they repeated every sample is done once. The same sound, bit for bit."]),
    ("0.38", "TELL", ["The sample browser says what happened to a project's sample list, for two seconds when it happens and each time the browser opens: PROJECT LIST NOT SAVED while the +Drive will not take it; NOT SWITCHED: RELOAD when a LOAD could not switch the samples over (the samples you had are still playing and nothing was written over: load the project again); LIST UNREAD: RESTART when a list could not be read at power-on (turn the unit off and on).",
                      "A LOAD no longer goes ahead while the project you are leaving cannot save its list: its changes would be in no list. It is tried again until the +Drive takes it, then load again.",
                      "A project list the +Drive keeps refusing is tried after two seconds, then four, eight and so on up to a minute, until it is written.",
                      "Moving a track between FASCIA, STRATA, LIGATURE and DIGIDRUM keeps the VOICES you set; picking one of them from another machine still starts it at one voice, and CONTACT and CHORUS always start at one.",
                      "TRK + CLEAR on a FLEX track puts it back on BUF 01 with its FLEX REC settings at their defaults; on ONESHOT, STRETCH, REPITCH and FLEX it also puts LEN back at 120.00 if it was above."]),
    ("0.37", "SAY", ["The browser's title tells you why SELECT UNUSED ticked nothing: NOTHING UNUSED, or CAN'T TELL WHAT'S USED.",
                     "PROJECT LIST NOT SAVED shows in the browser's title while the +Drive refuses the project's list; it is tried again every two seconds and the word goes when it is written.",
                     "LOADING's percent counts a sample's second read and no longer jumps back.",
                     "When the +Drive refuses the newer of a project list's two copies, the list is kept as it was, not swapped for the older copy.",
                     "SELECT UNUSED keeps your own ticks when it finds nothing to tick."]),
    ("0.36", "ROOM", ["A sample whose audio does not read back right is <b>read a second time</b> in the same load before it is marked NOT LOADED: one bad read no longer costs the sample until the next load.",
                      "Right after power-on a named sample says LOADING, not NOT LOADED, until the first load has begun.",
                      "A project list the +Drive will not take is tried again every two seconds instead of on every pass.",
                      "More room in the firmware: each machine's names and labels are kept once instead of four times.",
                      "A project whose list the +Drive refuses to read at LOAD keeps the pool it had, and its list is not written over; the next LOAD reads it again. (A refusal at power-on keeps one pool for that session, as a refused +Drive does.)",
                      "Known: SELECT UNUSED does not look inside Sound Pool sounds: a sample used only by a pool sound can be ticked as unused. Check before you unload."]),
    ("0.35", "KEEP", ["<b>A sample whose frames do not read back right is kept</b>: it says NOT LOADED on its page and is read again at the next load, instead of being taken out of the project for good (one bad read could have lost a recording kept only in the pool).",
                      "A named sample whose frames are not in says <b>NOT LOADED</b>, not EMPTY (the word for a slot with nothing in it).",
                      "A load the sample link gave up on is tried again ten seconds later (up to three times), so LIGATURE's wiring, RIFT SETTINGS and the samples still to come are not stopped for good.",
                      "The +Drive browser says <b>+DRIVE NOT READABLE</b> or <b>+DRIVE NOT READ YET</b> instead of +DRIVE EMPTY when it could not read the library.",
                      "A sample whose audio changed behind the project's back stays silent after a power cycle too (the power-on load checks it, as a project load does): never another sample's sound under its name.",
                      "CONTOUR's rescue is stricter: it waits until a voice has truly stopped, so slow low notes with RATIO down are left as they were."]),
    ("0.34", "STEADY", ["<b>CONTOUR's FDBK knob</b>: 0 to 6 are exactly as before (the steps that lock into tones); 7 to 127 now spread the useful range (before: 7 to 64) over the rest of the knob. A sound saved with FDBK above 6 plays with somewhat less feedback.",
                        "<b>SMEAR</b> keeps a note the DSP has no time for on its first block too: it starts one block later instead of being lost.",
                        "<b>ASSIGN</b> after a recording asks before it replaces a track's machine: REPLACE TRK n MACHINE?, YES or the same [TRIG] again to replace it with ONESHOT, NO to skip.",
                        "<b>[+] and [-] together</b> open the menu once both have been held a moment (120 ms), or at once when one is held and the other pressed: a quick roll between them while playing never opens it.",
                        "A recording of one track (the RECORDER's TRK source) follows that track's LEVEL again when the kit has no FLEX track (since 0.31 it could take a stale LEVEL).",
                        "Less work for the processor every frame when no parameter slide is running.",
                        "<b>CONTOUR no longer goes silent at or below B3</b> with FDBK up at a surface's defaults: a voice that stops moving picks the feedback up again, as above B3. A sound that never stopped plays exactly as before."]),
    ("0.33", "CHORUS", ["<b>CONTOUR's feedback above B3 never goes silent</b>: at C4 and up FDBK is taken from the surface's output less its own slow average, one step a sample: it keeps moving at every FDBK, stays in key, and costs about a third of the DSP time it did with FDBK up. At or below B3 nothing changed: your patches there sound exactly as before. (An EDGE patch at its defaults can still stall with feedback below B3; RATIO off 1 or DRFT up keeps it moving.)",
                        "<b>CHORUS</b>, a second FX machine (MACHINE SEL's FX section): the Monomachine's chorus, ported by kittito, on your input or any track: SRC, GAIN, DEL, DEP, SPD, MIX, FB, LEV, and on page 2 LP (the feedback's lowpass) and TRIG (restart the sweep on each note).",
                        "More room in the DSP: LIGATURE's six modes share one routine, and SILT's players are copied by a loop (the same sound, bit for bit).",
                        "CONTACT and CHORUS start on one voice when you pick them (VOICE SETUP's VOICES 1): one effect a track, so a new note takes the track's voice over cleanly.",
                        'A chorus that ever goes non-finite (a NaN reaching its feedback) starts afresh by itself instead of staying silent.',
                        '<b>[+] and [-] together</b> (hold one transpose key, press the other) open the +Drive menu with SETTINGS selected: YES is RIFT SETTINGS. (The first key still moves the octave a step, as stock does.)',
                        '<b>The browser\'s DELETE says what it will delete</b>: when ticked samples decide it (ticks are kept while you move between folders), the question reads "DELETE 2 / SELECTED?", with the count even for one, not a bare "DELETE?".',
                        "One effect a block on an FX track: if two of a CHORUS or CONTACT track's voices meet on a new note, only one plays that block (no doubled chorus or source, no click).",
                        'A CHORUS track that plays again after a pause starts with an empty delay line: no ghost of what it held before.',
                        "Under a real DSP overload the voice last in line waits and, after about 43 ms of waiting in a row, is stopped cleanly; the others play whole (v0.34's turn-taking, which was never released, is off).",
                        'A little more DSP room: the mono chorus skips the stereo width work it never used.',
                        '<b>A note the DSP has no time for on its first block starts one block later</b> (0.67 ms), the same sound, instead of being lost (once: a note left out again is lost).',
                        "<b>FLEX recorder trigs at the pattern's scale</b>: R.LEN counts the pattern's own steps at 2x, 1/2x and the rest, as the manual recorder does.",
                        'R.LEN 1 records up to 468 BPM at 1x (234 at 2x; it was refused above 150 BPM); a take too short to keep says REC REFUSED: TOO SHORT, not NO ROOM.',
                        "<b>The RECORDER's SAVED is the +Drive's answer</b>: SAVING until the take is written, then SAVED, +DRV FULL or NOT SAVED; IN POOL when the take was never sent to the +Drive (the RECORDER closed before its name).",
                        "CHORUS with TRIG ON: a retrigger always restarts the sweep, whichever of the track's voices plays it.",
                        "More DSP room: LIGATURE's per-block rows are written by loops (the same sound, bit for bit)."]),
    ("0.32", "HOLD", ["<b>Notes are no longer cut out</b> when the DSP is busy: a voice the guard leaves out for a moment keeps its note and comes back as soon as there is time (it is stopped only after about 43 ms left out in one note). Before, two blocks left out (about 1.3 ms) ended the note: a FASCIA hit could cut a SILT line out for good, and CONTOUR with FDBK past 2 could cut out every RIFT voice.",
                      "The <b>CPU</b> mark lights only when a voice that had sound to make was left out; idle and finished tracks no longer light it.",
                      "A voice left out again and again is no longer let back in on a guess of its cost that is too low (the frame could run long)."]),
    ("0.31", "CONTACT", ["<b>CONTACT</b>, RIFT's FX machine (MACHINE SEL's FX section), its first stage: SRC (IN, IN L, IN R, T1..T16), GAIN (OFF, -36.8 .. +12 dB) and LEV; the source plays through the CONTACT track's own filter, amp, sends and LFOs while it has a note. One effect a track.",
                         "More room in the firmware: RIFT no longer carries the DN2 mk2 mod's PERC and Monomachine tables (about 11 KB).",
                         "The GUARD starts on <b>LOOSE</b>: SAFE left out far too many notes on ordinary patches. A GUARD you choose in RIFT SETTINGS from this version on is kept; v0.30's saved setting is not (it was written as SAFE whenever DIRECT JUMP changed), so set it again if you want SAFE or OFF.",
                         "<b>FASCIA, LIGATURE and DIGIDRUM start on one voice</b> when you pick them in MACHINE SEL (VOICE SETUP's VOICES 1): fewer voices for the DSP. Raise VOICES in VOICE SETUP for chords; a loaded kit keeps what it saved.",
                         "The DAMP icon moves the right way: turned up, its ring gets shorter (it used DECAY's icon, which grows)."]),
    ("0.30", "LEAN", ["<b>RIFT SETTINGS</b>, a menu of RIFT's own: on the sample browser's +DRIVE, [RIGHT] then SETTINGS. Its first setting is the <b>GUARD</b>: SAFE (as before), LOOSE or OFF, kept on the +Drive. LOOSE and OFF let heavy patches play more voices before the guard leaves one out; see Performance.",
                       "DIGIDRUM (and every RIFT machine on a track that held another one before) no longer drops its first notes after it is loaded: the guard expected what the track's previous machine last cost. Now a cost counts only for the machine that measured it.",
                      "The firmware's own machinery does less while you play: the code RIFT adds to every audio frame runs only for the features in use (no FLEX track, no MUTE SRC work; no sample track, no sample modulation pass), and the UI's checks are cheaper. A burst of keys (live recording with many keys at once) is now handled before RIFT's own checks and redraws, as on stock .",
                      "FLEX takes land on their step: a recorder trig's take was heard a sixth of a step late (41 ms at 60 BPM, 18 at 120). It now starts a tick after the step changes, as the sequencer's notes do (from DN2 mk2 v0.76).",
                      "A FLEX buffer on a sample machine (SAMP B1..B8) shows its waveform on page 2, drawn as the take records, instead of its name.",
                      "TEMPO + YES on a SLICE or GRID track is stock's again: it no longer opens the slice menus (as TRIG + YES already didn't).",
                      "SLICE and GRID play one voice a track, as on the Digitakt: a new slice note fades the one before it out in about a millisecond and takes over. Before, the previous slice kept ringing under each new one, which made sequenced slices sound late or wrong. Notes struck together (a keyboard chord of slices) still sound together.",
                      "SMEAR's SPD runs -4.00 to +4.00 evenly (it started at -4.06) and lands on every half: 0.5, 1, 1.5, 2 and on, both ways (2.03 is 2)."]),
    ("0.29", "MONO", ["SMEAR plays one voice a track: a new note fades the one before it out (in under a millisecond) and takes its place. Held or overlapping notes no longer pile up into the drop-outs and crackle of v0.25 to v0.28.",
                      "SMEAR's STRT and SIZE run 0.00 to 120.00, as ONESHOT's. SIZE went on to 127 before, and 121 to 127 read past the end of its table: odd loop lengths . A project saved with SIZE above 120 plays the whole loop.",
                      "DIGIDRUM: the DSP's time guard expects what each drum type really costs (BD, SD BASIC and PC about half of before). A kick beside SPALL and other busy tracks is left out far less .",
                      "The master reverb: its short lines in fast memory, the same sound bit for bit, a little less DSP time."]),
    ("0.28", "STABLE", ["RUBBER is pulled. It made voices go quiet after a few notes, crackled on FM Tone and could drop out even in an empty project. A sound saved with it loads as Multi-Mode.",
                        "The sample machines (ONESHOT, GRID, SLICE and the rest) and SMEAR drop out far less: the DSP's time guard asked every sample voice for twice what it costs, on every block. It now asks a voice for what it cost last block, and for more only on the block that starts its note (as v0.27 did for RIFT's machines).",
                        "SMEAR no longer cuts out after 30 to 50 seconds: the guard could stop its sample glue and leave it stopped. CONTOUR with FDBK raised during a note no longer goes silent.",
                        "DIGIDRUM: the bottom row's long names follow the drum type in the header and the LFO lists (Sweep, Square Mod, ...), not \"Type Control 1..4\".",
                        "The LINE pages: a choice's word now scrolls in smoothly (it moved only when the page happened to redraw), and every redraw of the page is cheaper.",
                        "The master reverb: the same plate, rewritten to use much less of the DSP's time; its tail a little shorter (at DEC 127 about a quarter: 42 s to 32 s; at 96 about a tenth).",
                        "The manual and quick guide: FLEX REC and the recorder open with [FUNC] + [UNISON], the key that opens VOICE SETUP."]),
    ("0.27", "FLOW", ["Smoother under load: the DSP's time guard no longer asks every track for a large reserve on every block. The CPU marker stood most of the time on SPALL and ORGAN with nothing wrong, and tracks could be left out with a quarter of the frame free. A voice is now expected to cost what it cost last block; the reserve is asked only on the block that starts a note.",
                      "CONTOUR: several voices with FDBK up play together. The guard reserved the cost of the highest notes (four steps a sample) for every CONTOUR voice with feedback, on every block, so a second voice seldom fitted. It now reserves by the note, and only on the block the note starts.",
                      "From DN2 mk2: live recording no longer lags (v0.74); a FLEX take follows its source track's LEVEL (v0.75); the arpeggiator on MIDI tracks (Angel Linares's, upstream); ARP OFS IN SCALE (SETTINGS > PERSONALIZE) and in-key transpose, [KEYBOARD] + [FUNC] + [+]/[-] (w-winter's, upstream).",
                      "The DSP program is 2 KB smaller: the seven RIFT machines share one copy of the guard's code."]),
    ("0.26", "VOC", ["RUBBER: a track could go silent for good when RUBBER was put on it (its state was never cleared at power-on, so leftover memory could fill it with NaN). Fixed: it starts clean, and a block the safety check zeroes resets it.",
                     "CONTOUR: FDBK's original range is back (v0.20's curve taken out): the feedback exactly as it first was.",
                     "SMEAR's VOC is back: BLND 0 plays a keyframe time stretch after heavylight's Capicola / dt2-keyframer (credit and thanks to heavylight): pitch and time apart, peaks spliced onto peaks, 20 ms fades, a few thousand DSP cycles a voice. PLAY is now at BLND's middle."]),
    ("0.25", "SPALL", ["SPALL, a new synth machine: sound from tiny events (clicks, dust, tonal grains, chips) on a stochastic clock, rung through two resonators; two pages, 16 controls, its own icons and logo.",
                       "MACHINE SEL: the MIDI machine shows a 5-pin DIN socket and MIDI under it.",
                       "Includes v0.24."]),
    ("0.24", "APART", ["RUBBER, a new filter type after the Roland SH-101, in GLASS's place on every machine's FLTR page: a four-pole ladder with the chip's soft saturation, snappy and rubbery, self-oscillating at the top. DRIV in TYPE's place; ABND and DBND as knobs on page 2; SUS and REL blank on page 1 (the curves no longer move the envelope's picture); no LPG.",
                       "SMEAR: pitch and speed apart, as on the Nebulae. TUNE and the note set PLAY's pitch only, through two crossfading read heads; SPD sets the speed only (v0.22 and v0.23 played PLAY as tape). With no transposition at speed 1, PLAY reads exactly as before.",
                       "The knob icons on RIFT's pages: a clean one-pixel ring and pointer (the scaled-up ring looked shaded).",
                       "Includes v0.23."]),
    ("0.23", "STEADY", ["FASCIA's crackle (v0.21, even with one note), its likely cause: the DSP's time guard expected a FASCIA voice to cost one and a half times its last block and, with the master plate's few thousand cycles in the stock's share, left a lone voice out on some blocks. It now expects one and a quarter times (FASCIA, ORGAN, SILT, LIGATURE, DIGIDRUM and CONTOUR); the reserve at the frame's end is unchanged.",
                        "CPU on RIFT's machine pages: shown while the DSP has just left a voice out for time.",
                        "CONTOUR's MACHINE SEL logo: a ridge over a grid, its orbit, a crosshair and the moon.",
                        "Includes v0.22."]),
    ("0.22", "FROST", ["GLASS: the crushed, crackly overload sound fixed. GLASS does the same arithmetic at well under two thirds of the DSP time (same sound, bit for bit), and its time now counts toward the DSP's budget, so a busy DSP drops the oldest tails instead of running over.",
                       "SMEAR: TUNE and the note now move PLAY (as tape: higher is faster). Before, at BLND 0 they did nothing.",
                       "SMEAR: FRZ (Freeze), page 2's knob E: holds the read point and turns PLAY's share into grains, so the frozen moment keeps sounding.",
                       "SMEAR: page 2 laid out as ONESHOT's: a big sample view, and small pictures of what OVLP, SPRY, PRND and WIN do.",
                       "CONTOUR has its own MACHINE SEL logo: a terrain's contour lines.",
                       "The manual brought up to date: KEYBOARD HOLD back in Performance, FLEX levels as they are since v0.21, SMEAR's VOC status said plainly, a removed machine no longer listed.",
                       "Includes v0.21."]),
    ("0.21", "PLATE", ["The master reverb is now a plate (PLATEAU's tank, in stereo): the stock REVERB page and its controls, a new sound behind them.",
                      "A new start-up logo: the smoke gathers into RIFT in block letters, which then drip and decompose.",
                      "PLATEAU withdrawn for rework (it glitched with input gain and did not flow with the trigs): out of MACHINE SEL, and a saved PLATEAU track opens as FM Tone.",
                      "FLEX record levels from the DN2 mk2 mod's v0.71: a take of a track, of MAIN or of IN plays at its source's level at GAIN 0.",
                      "Includes v0.20."]),
    ("0.20", "NXT", ["Slides: SLEN NXT (from the DN2 mk2 mod v0.66): a slide lasts until the track's next trig. It is the default for a slide trig with no SLEN lock (before: 1 step).",
                     "CONTOUR: FDBK rescaled (the old range past about 36 was unusable): the whole knob now spans the usable range, with the subtle low end spread over its first third.",
                     "CONTOUR: FDBK and FM stay in key on high notes. Up to B3 every note sounds exactly as before; above it, a voice with feedback keeps B3's behaviour transposed (the feedback follows the pitch, and the orbit takes 2 or 4 steps a sample). A high CONTOUR note with FDBK up costs the DSP more, up to about four times.",
                     "Includes v0.19."]),
    ("0.19", "CONTOUR", ["CONTOUR, a new wave terrain synth machine: an orbit over one of eight surfaces, two pages, 16 controls.",
                         "RIFT's machine pages drawn at the stock size: the icons are larger and the page fills the screen.",
                         "SMEAR: page 2 shows the sample, the loop, the read point and a grain cloud that grows out of it with DENS, SPRY and OVLP.",
                         "Includes v0.18."]),
    ("0.18", "GLASS", ["The silent unit fixed: SMEAR's VOC off (it overran the DSP's frame), the time guard expects a voice's peak cost, and an output guard on every RIFT machine (nothing non-finite or runaway reaches the effects or the master). PLATEAU no longer dropped beside other tracks.",
                       "MACHINE SEL: PLATEAU in its own section (FX), SMEAR first of the sample machines, their own logos.",
                       "GLASS, a new filter type after the Serge VCFQ, on every machine's FLTR page: rings like glass at high RES, never clips, keeps the low end; its own envelope with ATTACK and DECAY BEND, and an LPG.",
                       "Includes v0.17."]),
    ("0.17", "PLATEAU", ["PLATEAU, RIFT's first FX machine: a plate reverb on its own track, fed by a BUS of the tracks you choose ([FUNC] + [VOICE] on its track).",
                         "FLEX: SRC BUS records the sum of chosen tracks; REC BUS, a third page of FLEX REC (RIGHT from REC SETUP), picks them with the [TRIG] keys. MUTE SRC mutes every track on the bus.",
                         "DIGIDRUM's MACHINE SEL logo is the owner's drum hit.",
                         "Includes v0.16."]),
    ("0.16", "SMEAR", ["SMEAR, a granular, phase-vocoded, stretchy looper after the Qu-Bit Nebulae, in WERP's place.",
                       "LIGATURE: eight new blocks from WEFT: TICK (a clock on the tempo, with CHANCE), ENV, VCA, CDIV (clock divider), DUST, CHAOS, CRUSH, LISSA (a Lissajous LFO).",
                       "ORGAN's and SMEAR's tables come from the ColdFire at power-on (the DSP's upload had no room): both are silent for the first moment after power-on.",
                       "Includes v0.15."]),
    ("0.15", "HOLD", ["KEYBOARD HOLD from the DN2 mk2 mod: [PTN] + [KEYBOARD].",
                        "Includes v0.14."]),
    ("0.14", "MONTUNE", ["FLEX takes of MAIN and IN play 12 dB louder (recorded as they come in, never clipped; thanks Error Kit). Takes of a single track are unchanged.",
                         "MON on the RECORDER (knob C), from the DN2 mk2 mod.",
                         "MICROTUNING, from the DN2 mk2 mod: 11 factory tunings, USER 1..8, per track, saved with the project.",
                         "Known: a saved MAIN/IN FLEX buffer plays 12 dB quieter than the buffer did; ERASE MOD DATA doesn't clear the tunings yet."]),
    ("0.13", "PARITY", ["From the DN2 mk2 mod: EDIT SLICE POINTS plays edits without YES, selects the slice that plays, zooms to 128 frames, and FUNC + E / FUNC + H snap START / END to zero crossings.",
                        "CREATE SLICE GRID: FUNC + E jumps SLICES 2 / 4 / 8 / 16 / 32 / 64.",
                        "GRID's ALLOCATE SLICE: NO keeps RANDOM's locks.",
                        "FLEX: a take of a track plays about as loud as the track, GAIN 0 (24 dB more than before); saving a FLEX buffer no longer normalises it."]),
    ("0.12", "PATCHING", ["LIGATURE: patch it yourself. Page 1 shows the wiring as tiles and cables; YES opens EDIT.",
                          "Each project keeps 128 wirings; PATCH (1..128) picks one, p-lockable. They start as the old patches, so earlier LIGATURE tracks sound the same.",
                          "Pages 2-4: each knob named for its block's setting (1RISE, 3CUT ...)."]),
    ("0.11", "VOICEKEEP", ["Held notes keep the CPU: on a busy track a melody's or a re-struck note's tail is dropped before a held chord's notes."]),
    ("0.10", "DIGIDRUM", ["DIGIDRUM: six Syntakt-style digital drum voices, the TYPE p-lockable per trig.",
                          "A v0.8 RESONATOR track never re-saved in v0.9 opens as DIGIDRUM, with odd settings."]),
    ("0.9", "LINE", ["LINE, the new screen for every RIFT machine.", "Values show the Syntakt way.", "LIGATURE is in MACHINE SEL.",
                     "RESONATOR is removed; a saved RESONATOR track opens as FM Tone."]),
    ("0.8", "RESONATOR", ["RESONATOR (removed again in v0.9)."]),
    ("0.7", "FLEXPOOL", ["FLEX buffers B1-B8 in every sample machine's SAMP; MUTE SRC only while the FLEX track plays; the stock NAME screen for file names; turned knobs show their value."]),
    ("0.6", "SILT", ["SILT, RIFT's third machine."]),
    ("0.5", "BREATH", ["ORGAN pages 3 (ATTACK) and 4 (BREATH)."]),
    ("0.4", "ORGAN", ["ORGAN, RIFT's second machine."]),
    ("0.3", "FLEX", ["FLEX from the DN2 mk2 mod."]),
    ("0.1", "FASCIA", ["FASCIA; the Machinedrum and Monomachine engines removed (their tracks open as FM Tone)."]),
]

PAGE_HEAD = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RIFT manual</title><link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Space+Grotesk:wght@400;600;700&display=swap" rel="stylesheet"><style>
:root{--bg:#0a0b0c;--panel:#0f1012;--line:#33363b;--text:#ecebe7;--dim:#9a9da3;--acc:#5fe3b0;color-scheme:dark}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 'Space Grotesk',ui-sans-serif,system-ui,-apple-system,'Segoe UI',sans-serif}
main{max-width:900px;margin:0 auto;padding:28px 20px 80px}
h1{font-size:28px;margin:0 0 4px;letter-spacing:.04em}h2{font-size:20px;margin:40px 0 8px;padding-top:12px;border-top:1px solid var(--line);letter-spacing:.03em}
h3{font-size:15px;margin:22px 0 6px;color:var(--acc);letter-spacing:.06em}
.dim{color:var(--dim)}a{color:var(--acc)}code,.mono{font-family:'JetBrains Mono',ui-monospace,Consolas,monospace;font-size:13px}
nav{display:flex;flex-wrap:wrap;gap:6px 14px;margin:14px 0 0;font-size:14px;position:sticky;top:0;background:var(--bg);padding:8px 0;z-index:2;border-bottom:1px solid var(--line)}
table{border-collapse:collapse;width:100%;margin:6px 0 4px;font-size:14px}
td,th{border:1px solid var(--line);padding:6px 9px;text-align:left;vertical-align:top}
.ctl th{width:19%;font-weight:400}.ctl b,.blk b{font-family:'JetBrains Mono',ui-monospace,Consolas,monospace;font-size:13px;letter-spacing:.04em}
.ctl td .dim{font-size:13px;margin-top:3px}
.blk th{color:var(--dim);font-weight:600}.blk td:first-child{width:12%}.blk td:nth-child(3),.blk td:nth-child(4){width:24%;font-size:13px}
.credit{font-size:13px;color:var(--dim)}.box{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 16px;margin:12px 0}
ul{padding-left:20px}li{margin:4px 0}
:target{scroll-margin-top:56px}
.pdfbtn{position:fixed;top:10px;right:14px;z-index:20;font:600 13px/1 'Space Grotesk',ui-sans-serif,system-ui,sans-serif;letter-spacing:.04em;color:#fff;background:#8a2a3c;border:1px solid #b04a5c;border-radius:8px;padding:9px 13px;text-decoration:none}.pdfbtn:hover{background:#a0344a}@media print{.pdfbtn{display:none}}
</style></head><body><a class="pdfbtn" href="rift-manual.pdf" download title="The manual as one PDF">Download PDF</a><main>
"""


def main(argv=None) -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--out", default=str(ROOT / "site" / "rift-manual.html"))
    o = a.parse_args(argv)
    pathlib.Path(o.out).write_text(build(), encoding="utf-8")
    print(f"wrote {o.out}{' (with THOLET)' if HAS_THOLET else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
