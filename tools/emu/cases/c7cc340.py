"""0x7CC340 CParticle::Render3d(rClip, rLocked, nFlag, nBlobSize): a drop as one
line (both ends moved into the locked rectangle), a trail of dots, or a trail
of 1 to 3 pixel blobs.  Ours puts a point on the pixel's centre (+0.5) where the
exe adds 0.2 (NOTE in CParticle.cpp), so points are compared by their pixel."""
import math
import struct

import gfx_model as gm

STUBS = {'Line': (0x7BC250, '?DrawLine3d@CVidMode@@QAEHHHHHABVCRect@@I@Z', 'thiscall', 6)}
CASE = gm.case(0x7CC340, '?Render3d@CParticle@@QAEXABVCRect@@0GG@Z', 'CParticle::Render3d', 'void', STUBS, gl=True)
_B = dict(pos=(30 << 10, 40 << 10, 5000), vel=(700, 400, -900), time=9, tail=4, flag=0, blob=5, rgb=0x4080C0,
          clip=(10, 12, 60, 60), locked=(10, 12, 60, 60))
SETS = {f'{n}-flag{f}-blob{b}': dict(flag=f, blob=b, **v) for f, b in ((0, 5), (1, 5), (2, 1), (2, 2), (2, 3), (2, 4), (2, 5), (2, 6), (3, 1))
        for n, v in (('plain', {}), ('moved', dict(locked=(-7, 4, 60, 60))), ('young', dict(time=2)), ('no-tail', dict(tail=0)),
                     ('dead', dict(tail=-1)), ('outside', dict(clip=(100, 100, 120, 120))),
                     ('negative', dict(pos=(-3001, -4003, 77), clip=(-60, -60, 60, 60))))}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, stubs=STUBS, gl=True)
    p = g.blob(struct.pack('<hhhIhIB x6iI', inp['time'], inp['tail'], 0, inp['rgb'], 2, 99, 0, *inp['pos'], *inp['vel'], 0x400))
    s32 = lambda v: v - (v >> 31 << 32)
    g.on('Line', lambda this, x1, y1, x2, y2, r, c: (1, [this == gm.MODE, [s32(v) for v in (x1, y1, x2, y2)], g.rd_rect(r), c]))
    m = g.start([g.rect(inp['clip']), g.rect(inp['locked']), inp['flag'], inp['blob']], this=p)
    f = lambda v: struct.unpack('<f', struct.pack('<I', v))[0]
    g.write(g.a('gl_glVertex3f'), 'I', g._model('glVertex3f', 'stdcall', 3, lambda *v: (0, [math.floor(f(a)) for a in v])))
    return m
