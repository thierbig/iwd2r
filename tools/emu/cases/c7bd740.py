"""0x7BD740 CVidMode::RenderFan(vertices, count): a blended triangle fan."""
import struct

import gfx_model as gm

CASE = gm.case(0x7BD740, '?RenderFan@CVidMode@@SAXPBUVERTEX_DESC@@H@Z', 'CVidMode::RenderFan', 'void', gl=True, convention='cdecl')
SETS = {f'n{n}': dict(n=n) for n in (0, 1, 3, 8)}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, is3d=1, gl=True)
    n = inp['n']
    data = b''.join(struct.pack('<6f', 10.5 + 7 * i, 3 * i - 4, i / 8, 1 - i / 8, .25 + i / 16, 1 / (i + 1)) for i in range(n))
    return g.start([g.blob(data), n], conv='cdecl')
