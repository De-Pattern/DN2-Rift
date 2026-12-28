"""2026-12-28 (DN2 mk2's 08865ef2): what a gate step reads is in its record under PyPy as under CPython.

PyPy passes flags 1 (O_WRONLY) with every open(), mode "r" included; the tracer read that as a write and the record left the
file out, so a DSP part's pass was reused after the DSP code it ran had changed. The control is the old rule put back."""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import gate_cache as GC                                         # noqa: E402

PYPY = ROOT.parent / "pypy-venv/bin/python"                     # (ship_gate's --pypy)
TRACER = ROOT / "scripts/gate_trace/sitecustomize.py"
NEW = "if mode is not None:"
STEP = '''import os, sys
d = sys.argv[1]
open(os.path.join(d, "read.json")).read()
open(os.path.join(d, "bytes.bin"), "rb").read()
fd = os.open(os.path.join(d, "low.bin"), os.O_RDONLY); os.read(fd, 1); os.close(fd)
open(os.path.join(d, "written.txt"), "w").write("x")
fd = os.open(os.path.join(d, "lowout.bin"), os.O_WRONLY | os.O_CREAT); os.write(fd, b"x"); os.close(fd)
'''


def _run(tmp: pathlib.Path, python, tracer: pathlib.Path) -> dict:
    d, tr, work, logs = (tmp / n for n in ("data", "trace", "work", "logs"))
    for x in (d, tr, work, logs):
        x.mkdir(parents=True)
    for n in ("read.json", "bytes.bin", "low.bin"):
        (d / n).write_text(n)
    (tmp / "step.py").write_text(STEP)
    env = dict(os.environ, DNFW_GATE_TRACE=str(tr), PYTHONPATH=str(tracer.parent))
    subprocess.run([str(python), str(tmp / "step.py"), str(d)], check=True, env=env)
    return {pathlib.Path(k).name for k in GC.inputs(tr, work, logs)}


def _pythons():
    return [pytest.param(sys.executable, id="cpython"),
            pytest.param(PYPY, id="pypy", marks=pytest.mark.skipif(not PYPY.is_file(), reason="no PyPy here"))]


@pytest.mark.parametrize("python", _pythons())
def test_a_file_read_is_an_input_and_one_written_is_not(tmp_path, monkeypatch, python):
    monkeypatch.setattr(GC, "SKIP", ("/proc/", "/dev/", "/sys/"))     # (the test's own files are under /tmp)
    got = _run(tmp_path, python, TRACER)
    assert {"read.json", "bytes.bin", "low.bin"} <= got
    assert not {"written.txt", "lowout.bin"} & got


@pytest.mark.skipif(not PYPY.is_file(), reason="no PyPy here")
def test_control_the_old_rule_loses_the_reads_under_pypy(tmp_path, monkeypatch):
    monkeypatch.setattr(GC, "SKIP", ("/proc/", "/dev/", "/sys/"))
    s = TRACER.read_text()
    assert s.count(NEW) == 1
    old = tmp_path / "old"
    old.mkdir()
    (old / "sitecustomize.py").write_text(s.replace(NEW, "if mode is not None and not (flags or 0) & 3:"))
    got = _run(tmp_path / "r", PYPY, old / "sitecustomize.py")
    assert not {"read.json", "bytes.bin"} & got


def test_a_source_noted_as_written_too_stays_an_input(tmp_path):
    src = ROOT / "scripts/gate_cache.py"
    (tmp_path / "trace-1.jsonl").write_text(f'["r", "{src}"]\n["w", "{src}"]\n')
    ins = GC.inputs(tmp_path, tmp_path / "work", tmp_path / "logs")
    assert str(src) in ins
    assert GC.missing(ins, ("scripts/gate_cache.py", "src/dnfw/waverider/sharc_code.json")) == ["src/dnfw/waverider/sharc_code.json"]
