"""0x7BD140 CVidMode::FillRect3d(vertices): four coloured corners, blended."""
import struct

import gfx_model as gm

CASE = gm.case(0x7BD140, '?FillRect3d@CVidMode@@SAXPBUVERTEX_DESC@@@Z', 'CVidMode::FillRect3d', 'void', gl=True, convention='cdecl')
SETS = {'four': dict(n=4)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, gl=True)
    n = inp['n']
    data = b''.join(struct.pack('<6f', 10.5 + 7 * i, 3 * i - 4, i / 8, 1 - i / 8, .25 + i / 16, 1 / (i + 1)) for i in range(n))
    return g.start([g.blob(data)], conv='cdecl')
