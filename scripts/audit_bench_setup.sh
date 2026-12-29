#!/usr/bin/env bash
# The auditor's SHARC bench, rebuilt in a fresh container (about 10 minutes). Not a gate bench:
# no ColdFire emulator, no m68k toolchain, nothing here can build or clear firmware.
#
#   bash scripts/audit_bench_setup.sh STOCK_DIR [COMMIT]
#
# STOCK_DIR holds the owner's five stock files (read from his project with the Projects tool; they stay
# outside every repository): Digitone_II_OS1.11.syx, Digitakt_II_OS1.17.syx, Elektron_SPS1-1UW_OS1.63.syx,
# Elektron_SFX6-60_OS1.32B.syx, md_uw_os1.63.bin (the project's elektron_sps1-1uw_os1.63.bin).
# COMMIT is the tree for the scratch worktree $DN2/rift (default origin/perf/engines).
# Needs: this repository and DN2-Rift-bench cloned side by side, uv, cargo.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
BENCH=${BENCH:-$HERE/../dn2-rift-bench}
DN2=${DN2:-/home/claude/dn2}
STOCK=$(cd "${1:?usage: audit_bench_setup.sh STOCK_DIR [COMMIT]}" && pwd)
COMMIT=${2:-origin/perf/engines}
UV=${UV:-$HOME/.local/bin/uv}
DK_COLDFIRE=21b38b952b854ebe740ef2388276c135eda71eac
DK_SHARC=6f812e994ccc5ea939e86f0e5098d9dfab3b7eaf
SEL=2b26d3b75c53063575bc5c820fa0d38879335187
say() { printf '\n== %s\n' "$*"; }
mkdir -p "$DN2"; cd "$DN2"

say "stock files against the bench's manifest"
for pair in "Digitone_II_OS1.11.syx 2af43e65" "Digitakt_II_OS1.17.syx 26c22f66" \
            "Elektron_SPS1-1UW_OS1.63.syx a58cd61f" "Elektron_SFX6-60_OS1.32B.syx fe13c09f" "md_uw_os1.63.bin 68542e30"; do
  set -- $pair
  [[ $(sha256sum "$STOCK/$1" | cut -c1-8) == "$2" ]] || { echo "$1: wrong sha256"; exit 1; }
done
install -m 600 "$STOCK/Digitone_II_OS1.11.syx" Digitone_II_OS1.11.syx
mkdir -p stock md163 mnm132 dt2s117/research/tools
install -m 600 "$STOCK"/Digitakt_II_OS1.17.syx "$STOCK"/Elektron_SFX6-60_OS1.32B.syx "$STOCK"/Elektron_SPS1-1UW_OS1.63.syx stock/
install -m 600 "$STOCK/Elektron_SPS1-1UW_OS1.63.syx" md163/md_uw_os1.63.syx
install -m 600 "$STOCK/md_uw_os1.63.bin" md163/md_uw_os1.63.bin
install -m 600 "$STOCK/Elektron_SFX6-60_OS1.32B.syx" mnm132/mnm_os1.32b.syx

say "goldens and the DT2 reader (from the bench)"
mkdir -p md163/research/emu56k/golden mnm132/research/golden fascia-golden
cp "$BENCH"/goldens/md/*.json md163/research/emu56k/golden/
cp "$BENCH"/goldens/mnm-out/*.json mnm132/research/golden/
cp "$BENCH"/goldens/fascia/*.npy "$BENCH"/goldens/fascia/index.json fascia-golden/
cp "$BENCH"/tools/goldens/models_reader.py dt2s117/research/tools/

say "the scratch worktree $DN2/rift at $COMMIT"
[[ -d rift ]] || git -C "$HERE" worktree add -q --detach "$DN2/rift" "$COMMIT"
git -C rift checkout -q --detach "$COMMIT"
mkdir -p rift/out/waverider
cp "$BENCH"/snapshots/sharc/m2_init_* rift/out/waverider/

say "digikit and its SHARC worktree (the bench's bundle)"
if [[ ! -d digikit ]]; then
  git init -q digikit
  git -C digikit fetch -q "$BENCH/emulator/bundles/digikit-pins.bundle" '+refs/*:refs/remotes/bundle/*'
  git -C digikit checkout -q --detach "$DK_COLDFIRE"
  git -C digikit worktree add -q --detach ../digikit-wt-sharcemu "$DK_SHARC"
fi

say "sec111 and dt2s117 (the tree's own tools)"
PY=${GATEPY:-python3}
[[ -d sec111 ]] || (cd rift && PYTHONPATH=src $PY scripts/export_sections_for_digikit.py ../Digitone_II_OS1.11.syx -o ../sec111)
if [[ ! -f dt2s117/section_7_BLOB.bin ]]; then
  tmp=$(mktemp -d)
  (cd rift && PYTHONPATH=src $PY -c 'import sys; from dnfw.cli.main import main; sys.argv[0]="dnfw"; sys.exit(main())' \
     extract ../stock/Digitakt_II_OS1.17.syx -o "$tmp")
  cp "$tmp/section_7_blob.aplib.bin" dt2s117/section_7_BLOB.bin; rm -rf "$tmp"
fi

say "PyPy venv (the bench's pypy-freeze.txt) and the archived Unicorn"
"$UV" python install -q pypy3.11.15
[[ -x pypy-venv/bin/python ]] || "$UV" venv -q --python pypy3.11.15 pypy-venv
"$UV" pip install -q --python pypy-venv/bin/python -r "$BENCH/emulator/pypy-freeze.txt"
cp "$BENCH/emulator/libunicorn.so.2" pypy-venv/lib/pypy3.11/site-packages/unicorn/lib/libunicorn.so.2

say "selache at its pin (the bench's bundle; cargo)"
if [[ ! -x /root/selache-target/release/selas ]]; then
  [[ -d selache ]] || { git init -q selache; git -C selache fetch -q "$BENCH/emulator/bundles/selache-pin.bundle" '+refs/*:refs/remotes/bundle/*'; git -C selache checkout -q --detach "$SEL"; }
  (cd selache && CARGO_TARGET_DIR=/root/selache-target cargo build -q --release)
fi
ls -la /root/selache-target/release/selas
say "the start-up snapshot of this tree (4 to 18 minutes when it is not cached; every runner step stops in two seconds without it)"
(cd rift && DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/sharc_waverider_voice.py \
   --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu --blocks 2 2>&1 | tail -3)
ls rift/out/waverider/m2_init_*.snap
say "ready: cd $DN2/rift; DT2_SECTIONS=../sec111 PYTHONPATH=src ../pypy-venv/bin/python -u scripts/..."
