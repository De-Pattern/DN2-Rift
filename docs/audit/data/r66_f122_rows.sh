#!/usr/bin/env bash
# report 66: F122's scene (report 65, section 2) on GUARD OFF, and on SPALL and CONTOUR (GUARD SAFE), tip 578baca5
cd /home/claude/dn2/rift
run() { # name scene gmode entry
  AUD_G14=0 AUD_INIT=1 AUD_HEAVY_AT=7 AUD_LIGHT_AT=10 DT2_SECTIONS=../sec111 PYTHONPATH=src timeout 900 ../pypy-venv/bin/python -u /home/claude/dn2-rift/scripts/audit_post.py --repo . --image ../Digitone_II_OS1.11.syx --digikit ../digikit-wt-sharcemu \
    --scene $2 --k 1.28 --gmode $3 --nb 160 --every 400 --e0 1 --rise 5 --entries $4 --words 1 --json ../aud/r66_f122_$1.json > ../aud/r66_f122_$1.log 2>&1
  grep "post $2" ../aud/r66_f122_$1.log | cut -c1-200
}
run t1_off t1 2 257082
run t1_safe t1 0 257082
run p1_safe p1 0 257082
run c1_safe c1 0 257082
