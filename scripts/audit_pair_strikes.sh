#!/bin/bash
# pair.sh GMODE SCENE...: two tracks of one machine struck together on block 30 after a roomy start, ENTRY swept (report 102)
cd ${DN2:-/home/claude/dn2}/rift
export DT2_SECTIONS=../sec111 PYTHONPATH=src AUD_MEM=34,160 AUD_STRIKE0=30
g=$1; shift
for sc in "$@"; do
  ../pypy-venv/bin/python -u scripts/audit_post.py --repo . --image ../Digitone_II_OS1.11.syx --scene $sc --cstrike 30 --every 1000 --nb 36 --gmode $g --words 1 \
    --e0 60000 --rise 28 --entries ${ENTS:-200000,210000,220000,230000,240000,250000,260000,270000,280000,290000} --json ${AUD_OUT:-/home/claude/r102}/pair_${sc}_g${g}${TAG}.json > ${AUD_OUT:-/home/claude/r102}/pair_${sc}_g${g}${TAG}.log 2>&1
done
echo done > ${AUD_OUT:-/home/claude/r102}/pair_g${g}_$1${TAG}.done
