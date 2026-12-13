"""Our +Drive sectors are never the C chunk's .data (2026-12-12, dnfw.waverider.pages DMA_SEC; dn2-wishes' test,
RIFT's places).

Stock 1.12's block read fills a 16-aligned whole-sector destination by eSDHC DMA, and the RAM guard refuses a DMA write
into a chunk the build places. The gate step `dmasecs` (scripts/emu_dma_secs.py) runs every such path we have; this
test holds the sources to the rule, so a new buffer cannot slip in on a path no step takes: every array of 512 B or
more in .data, in the C chunk's sources, that a +Drive read is handed, sits in the `#else` of an `#ifdef WR_SEC_<NAME>`
(its fixed place outside the chunk; lzma7cache.c's header, placed in v0.69.2, keeps its `#ifdef BANK_RAM`); and the
names the sources use are exactly pages.DMA_SECS.
"""

from __future__ import annotations

import pathlib
import re

from dnfw.waverider import pages

ROOT = pathlib.Path(__file__).resolve().parent.parent
CSRC = ROOT / "csrc"
SIZES = {"u8": 1, "uint8_t": 1, "mt_u8": 1, "char": 1, "u16": 2, "uint16_t": 2, "u32": 4, "uint32_t": 4, "mt_u32": 4}
DECL = re.compile(r"^\s*(?:static\s+)?(u8|u16|u32|uint8_t|uint16_t|uint32_t|mt_u8|mt_u32|char)\s+(\w+)\[(\d+)u?\]"
                  r"[^;]*?(?:section\(\"\.data\"\)|\bD_?\b)", re.M)
READ = re.compile(r"(?:READ|_RD|\brd\w*|image_read|lib_rd|pl_rd)\s*\(")


def image_sources() -> list[pathlib.Path]:
    """the C chunk's sources: csrc/waverider/page.c, cpage.LINK_SOURCES' C, and what they include"""
    text = (ROOT / "src/dnfw/waverider/cpage.py").read_text()
    out = [CSRC / "waverider" / "page.c"]
    for m in re.finditer(r'SOURCE\.(parents\[1\]|parent)\s*/\s*"([^"]+)"(?:\s*/\s*"([^"]+)")?', text):
        base = CSRC if m.group(1) == "parents[1]" else CSRC / "waverider"
        p = base / m.group(2) / m.group(3) if m.group(3) else base / m.group(2)
        if p.suffix == ".c":
            out.append(p)
    seen, todo = [], list(out)
    while todo:
        f = todo.pop().resolve()
        if f in seen or not f.is_file():
            continue
        seen.append(f)
        todo += [f.parent / i for i in re.findall(r'#include\s+"([^"]+)"', f.read_text(errors="replace"))]
    return seen


def drive_buffers() -> list[tuple[pathlib.Path, int, str]]:
    """(file, line index, name) of every .data array of 512 B or more that a +Drive read is handed"""
    out = []
    for f in image_sources():
        text = f.read_text(errors="replace")
        lines = text.splitlines()
        for m in DECL.finditer(text):
            if int(m.group(3)) * SIZES[m.group(1)] < 512:
                continue
            name = m.group(2)
            if any(re.search(rf"\b{name}\b", ln) and READ.search(ln) and not ln.lstrip().startswith("#define")
                   for ln in lines):
                out.append((f, text.count("\n", 0, m.start()), name))
    return out


def test_the_scan_finds_the_buffers():
    """(the scan's own control: it finds RIFT's ten; Wishes' link.c pk_sec and perf.c are not in RIFT)"""
    names = {(f.name, n) for f, _, n in drive_buffers()}
    assert {("guestrx.c", "sec"), ("slotchk112.c", "head"), ("slotchk112.c", "stamp"), ("erase.c", "er_buf"),
            ("eraseall.c", "fw_sec"), ("link.c", "hdr"), ("lib.c", "hi_sec"), ("lib.c", "x_sec"),
            ("jump.c", "sector"), ("tune.c", "rec")} <= names


def _placed(lines: list[str], i: int, name: str) -> bool:
    """line I (NAME's .data copy) is the #else of an #ifdef WR_SEC_<X> whose first line places NAME at WR_SEC_<X>; the
    Multitone kit's files (2026-12-13) may put one #elif defined(MT_SEC_BSS) branch (a BSS copy, for a member without
    fixed places; RIFT always sets WR_SEC_<X>) between them"""
    if i < 3 or lines[i - 1].strip() != "#else":
        return False
    k = i - 2
    while k >= 0 and not lines[k].startswith("#ifdef "):
        if lines[k].startswith("#") and lines[k].strip() != "#elif defined(MT_SEC_BSS)":
            return False
        k -= 1
    return (k >= 0 and lines[k].startswith("#ifdef WR_SEC_") and k + 1 < i
            and re.search(rf"\b{name}\s*=\s*\(\w+\s*\*\)WR_SEC_", lines[k + 1]) is not None)


def test_every_drive_buffer_has_its_place_outside_the_chunk():
    bad = []
    for f, i, name in drive_buffers():
        lines = f.read_text(errors="replace").splitlines()
        placed = _placed(lines, i, name)
        older = (i >= 3 and lines[i - 1].strip() == "#else" and lines[i - 3].strip() == "#ifdef BANK_RAM"
                 and re.match(rf"#define {name} \(\(\w+ \*\)\(BANK_RAM \+ ", lines[i - 2]))   # lzma7cache.c (v0.69.2)
        if not (placed or older):
            bad.append(f"{f.relative_to(ROOT)}:{i + 1} {name}")
    assert not bad, f"in the C chunk's .data and handed to a +Drive read (stock's DMA): {bad}"


def test_the_names_are_pages_dma_secs():
    used = set()
    for f in image_sources():
        used |= set(re.findall(r"#ifdef WR_SEC_(\w+)", f.read_text(errors="replace")))
    assert used == set(pages.DMA_SECS)


def test_the_places():
    """RIFT: one run of whole sectors at the top of the renderer's span (boot112.c's, mtguest.c's, then DMA_SECS)"""
    secs = sorted([pages.MT112_SEC, pages.MTG_SEC, *pages.DMA_SEC.values()])
    assert all(b - a == 0x200 for a, b in zip(secs, secs[1:])) and secs[0] % 16 == 0
    assert secs[0] == pages.MT_DMA_SECS and secs[-1] + 0x200 == pages.C_LOAD + pages.C_SPAN
