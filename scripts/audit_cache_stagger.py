"""The Stability Auditor (report 88, F159): in the model only, what moving SILT's nut line and its filaments a cache line or two
along would do to a block's DDR misses (16 KB, 2 ways, 64-byte lines, cold at our entry). Nothing is built: the block's logged
addresses (AUD_CS_DUMP, `data/r88_harness.diff`) are moved and played again.

    audit_cache_stagger.py TRACE.json [...]        # block 50, track 4
"""
import json, sys
sys.path.insert(0,'/home/claude/dn2-rift/scripts')
import audit_cache_geom as G
def run(f, b, t=4, nk_pad=16, fil_pad=32):
    x=json.load(open(f))['blocks'][b]
    lnb=0x82400000+0xC000*t
    def remap(a):
        o=a-lnb
        if 0<=o<0xC000:
            w=o//4
            if w>=4096: return a+4*fil_pad
            if w>=2048: return a+4*nk_pad
        return a
    sl=G.slots(x,1.28)[t]
    out={}
    for label,ad in (('as it is',x['addr']),(f'nk +{nk_pad} words, filaments +{fil_pad}',[[i,remap(a)] for i,a in x['addr']])):
        miss=G.play(ad,128,2,6)
        out[label]=sum(m for (i,a),m in zip(ad,miss) if sl[0]<i<=sl[1] and a>=0x80000000)
    return out
for f,b in ((a, 50) for a in sys.argv[1:]):
    print(f,b,run(f,b))
