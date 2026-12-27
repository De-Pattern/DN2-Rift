"""A listing of the stock DSP image between two code addresses (for reading only: never write its text into the repository).
    pypy scripts/stock_list.py LO HI [LO HI ...]"""
import pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sharc_waverider_m5 as R
from sharc_waverider_m5 import dsp, fx, m1, m4
H = pathlib.Path.home() / "dn2"; IMG, DK = H / "Digitone_II_OS1.11.syx", H / "digikit-wt-sharcemu"
dk = m1.Digikit(DK); fx.bind(str(DK / "tools")); m4.IMAGE = IMG; stock = m1.dn2_section7(IMG)
img = R.Image(dk, stock)
for lo, hi in zip(*[iter(int(x, 0) for x in sys.argv[1:])] * 2):
    print(f"== {lo:#x}..{hi:#x}"); pc, at, raw = lo, [], b""
    while pc <= hi:
        i = dk.st.decode_at(img.memory, None, pc); n = i.length_bytes or 2; at.append((pc, i.type_name, n)); pc += n // 2
        w = (i.raw or 0).to_bytes(n, "big"); raw += b"".join(w[k:k + 2][::-1] for k in range(0, n, 2))
    with tempfile.TemporaryDirectory() as t: sel = R.selmap_text(raw, pathlib.Path(t))
    off = 0
    for pc, ty, n in at: print(f"{pc:#x} {ty:9s} {sel.get(off, (0, '?'))[1]}"); off += n
