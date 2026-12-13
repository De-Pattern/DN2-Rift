"""v0.59: tools/dn2samples.py lib-get (the +Drive's export) against a fake link that answers as lib.c does:
every sample written as a WAV in its folder's path, its frames byte for byte, int16 and float formats"""
import struct, sys, wave, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
import dn2samples as D  # noqa: E402


class FakeLink:
    proto = 12

    def __init__(self, entries, folders, parents):
        self.e, self.f, self.p = entries, folders, parents

    def call(self, cmd, payload=b"", timeout=2.0):
        if cmd == D.L_FOLDERS:
            f0 = payload[0]
            return b"".join(self.f.get(f0 + j, "").encode().ljust(24, b"\0") for j in range(4))
        if cmd == D.L_TREE:
            f0 = payload[0]
            return bytes([6]) + bytes(self.p.get(f, 0xFF) for f in range(f0, f0 + 64))
        if cmd == D.L_INFO:
            return struct.pack("<5I", 2, 64, len(self.e), 0, 0)
        if cmd == D.L_LIST:
            k0 = struct.unpack("<H", payload)[0]
            out = struct.pack("<I", len(self.e))
            for k in range(k0, k0 + 4):
                if k in self.e:
                    fr, fo, nm = self.e[k]["frames"], self.e[k]["folder"], self.e[k]["name"]
                    out += struct.pack("<HIB", k, fr, fo) + nm.encode().ljust(24, b"\0")
                else:
                    out += struct.pack("<HIB", k, 0, 0xFF) + bytes(24)
            return out
        if cmd == D.L_ENTRY:
            k = struct.unpack("<H", payload)[0]
            x = self.e[k]
            e = bytearray(64)
            struct.pack_into("<IIf", e, 0, 100, x["frames"], x["rate"] / D.DSP_RATE)
            e[12], e[13] = x["fmt"], x["folder"]
            struct.pack_into("<I", e, 16, D.lib_adler(x["data"]))
            e[24:24 + len(x["name"])] = x["name"].encode()
            return bytes(e)
        if cmd == D.L_READ:
            k, o = struct.unpack("<HI", payload)
            return self.e[k]["data"][o:o + 128]
        raise AssertionError(cmd)


def test_export_writes_each_sample_in_its_folder(tmp_path):
    a = bytes(range(256)) * 5                                  # 640 int16 frames
    b = struct.pack("<4f", 0.5, -0.25, 0.0, 1.0)               # 4 float frames
    link = FakeLink({3: dict(frames=len(a) // 2, folder=2, name="KICK 1", rate=48000, fmt=1, data=a),
                     7: dict(frames=4, folder=0, name="REC001", rate=24000, fmt=0, data=b)},
                    {0: "RECORDED", 2: "KICKS", 1: "PACK"}, {2: 1})
    D.lib_get(link, [], str(tmp_path))
    f1 = tmp_path / "PACK" / "KICKS" / "KICK 1.wav"
    with wave.open(str(f1)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 48000)
        assert w.readframes(10_000) == a
    raw = (tmp_path / "RECORDED" / "REC001.wav").read_bytes()
    assert raw[20:22] == b"\x03\x00" and raw.endswith(b) and struct.unpack_from("<I", raw, 24)[0] == 24000


def test_export_picks_a_folder_or_an_entry(tmp_path):
    a = bytes(64)
    link = FakeLink({1: dict(frames=32, folder=0, name="A", rate=48000, fmt=1, data=a),
                     2: dict(frames=32, folder=1, name="B", rate=48000, fmt=1, data=a)},
                    {0: "ONE", 1: "TWO"}, {})
    D.lib_get(link, ["two"], str(tmp_path / "x"))
    assert [p.name for p in (tmp_path / "x").rglob("*.wav")] == ["B.wav"]
    D.lib_get(link, ["1"], str(tmp_path / "y"))
    assert [p.name for p in (tmp_path / "y").rglob("*.wav")] == ["A.wav"]
