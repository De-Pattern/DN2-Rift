#!/usr/bin/env bash
# report 66: the gate's steps that listen after stock's chain, run with DN2 mk2's G14 on (AUD_G14=1) in the scratch tree at 578baca5
cd /home/claude/dn2/rift
G=${1:-1}; shift
for s in "$@"; do
  t0=$SECONDS; env AUD_G14=$G DT2_SECTIONS=../sec111 PYTHONPATH=src timeout 1500 ../pypy-venv/bin/python -u scripts/sharc_waverider_m5.py --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu --steps $s --no-selmap --tag aud_${s}_g$G > ../aud/r66_step_${s}_g$G.log 2>&1; echo "$s g$G $((SECONDS-t0)) s" >> ../aud/r66_g14_times.txt
done
