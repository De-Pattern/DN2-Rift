"""What metro.asm sees at its entry: I5, the words round it, R8, R12 (one block, the click's event set)."""
import struct, sys, pathlib, tempfile
sys.path[:0] = ["scripts", "src"]
import sharc_waverider_m5 as R
from dnfw.waverider import dsp
m1, m2, m4, fx = R.m1, R.m2, R.m4, R.fx
image, digikit = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
dk = m1.Digikit(digikit); fx.bind(str(digikit / "tools")); m4.IMAGE = image
stock = m1.dn2_section7(image); sound, machines = m4.init_sound(image)
with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
    snap, mach = R.snapshot_path(dk, stock, pathlib.Path(tmp))
    init = R.init_on(snap, mach, R.Image(dk, dsp.section7(stock)), warm=True)
f = R.base_frame(sound, machines, t0=4, trigger=False); f.put(0xA54, 1); f.put(0xA56, 0x6400)
fb = f.to_bytes()
def at(r):
    i5 = m2.word_reg(r, "I5")
    print("I5", hex(i5), {hex(k): hex(m2.word(r.state, i5 + k) or 0) for k in (-44, -40, -36, -4, 0, 4)},
          "R8", hex(m2.word_reg(r, "R8")), "R12", hex(m2.word_reg(r, "R12")), "frame 0xa7c", fb[0xA7C:0xA80].hex(), flush=True)
def poke(r):
    i5 = m2.word_reg(r, "I5"); print("at 0x1c3084: I5", hex(i5))
    m2.poke(r.state, i5 - 40, struct.unpack_from("<I", fb, 0xA54)[0])
R.run_blocks(init, lambda b: fb, 1, extra_hooks={0x1C3084: poke, dsp.METRO_SW: at})
