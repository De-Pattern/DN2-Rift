# The send effects rest while they are silent (0.62-t15; from DN2 mk2 v1.17)

## Why

Stock runs its chorus, delay and reverb on every frame, whether or not anything is sent to them. On the runner's memory clock
(instructions + 0.9 x (4 x L2 + 10 x DDR accesses); a frame is 666,667 cycles) that is about 170,000 cycles, a quarter of every
frame, taken from the voices of a kit that uses none of them:

| effect | the engine's call | what it calls | cycles a frame |
|---|---|---|---|
| chorus | sw 0x1c1be1 | 0xb84d5c | 57,500 |
| delay | sw 0x1c1c58 | 0xb8482c | 31,600 |
| reverb (its core is mverb.asm) | sw 0x1c1d11 | 0xb836bc | 78,800 |

## How

`csrc/waverider/sharc/fxrest.asm` (written by `scripts/gen_fxrest_asm.py`; places and constants in `dnfw.waverider.fxrest`) stands at
the three calls. An effect rests once its input and its output have both been under 2^-25 (-117 dBFS at the outputs) for longer than
its longest line: 2,048 blocks (1.4 s) for the chorus and the reverb, 16,640 (11 s) for the delay. So nothing it could
still play is left in it. At rest its output is zeros.

- An input at the floor or over wakes it in the same block, before it is called: no send is late or cut.
- A changed setting, or tempo, makes a resting effect run three quarters of that time again, so stock's own smoothing (the delay time
  glides for a second or two) ends in silence, as before.
- An effect in use costs a few hundred cycles more than before; one at rest about a thousand in all.

## The guard

A wake must not be a surprise to the time our voices were given (`dnfw.perc.guard`). TAIL, the stock's tail after our voices, is now
kept without the send effects, whose own costs are measured one by one (EMUCLK round each call, the highest held, eased by 1/4096 a
block it runs). Each frame's limit then counts every effect that is not at rest, and every resting one that a send could wake: a
track's or an external input's send to it that is not 0, or one from an effect that may itself run. Stock works those sends out
earlier in the very same block, so an effect left out of the count cannot wake in it.

## What differs from stock

- The chorus's and the reverb's slow movements stand still while they rest, so they go on from another point after it.
- A kit that sends to all three effects gains nothing.

## Gates

The SHARC runner's step `fxrest`, `gate_hwrules` over fxrest.asm and its three sites, `test_waverider_dsp` (the sites' stock bytes, the places). The switch: `dsp.FXREST`.
The FUNC line's tail figure is now the one the limit is made from: the stock's tail and the effects that may run.

## The tempo (2026-12-29)

The delay's own time follows the frame's tempo (the float at 0x2414DC), and none of its seven settings moves with it. Until 0.62-t19 the code watched 0x26C3B8 for it, the
first entry of a table nothing writes, so a delay at rest never heard of a new tempo, and its next echo began at the old time and slid. It is watched now, and a move of 0.05 to
0.1 % or more counts as a moved setting: the wander of a followed clock does not. All three effects take the same rule (640 bytes of code, the most their room allows).
