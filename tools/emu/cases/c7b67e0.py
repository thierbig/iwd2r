"""0x7B67E0 CVidBlitter::DxBlt

IDirectDrawSurface::Blt (vtable +0x14) with the arguments in the interface's
order (0x7b67e8-0x7b6800); returns its result.
"""

import struct

from vid_small import com_stub, object_case, p32, small

CASE = small('CVidBlitter::DxBlt', 0x7B67E0,
             '?DxBlt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z',
             'CVidBlitter', 0x100, 'u32')


def fixture(m, side, inp, addrs, this, alloc):
    surface, vtable, rect = alloc(8), alloc(0x400), alloc(16)
    m.uc.mem_write(rect, struct.pack('<4i', 37, -5, 101, 77))
    m.set_arg('surface', 0, p32(surface))
    m.set_arg('dest', 0, p32(rect))
    com_stub(m, side, surface, vtable, (5, 4), 'IDirectDrawSurface::Blt', 5, inp['ret'])


build = object_case(0x100, args=('surface', 'dest', 'src', 'srcrect', 'flags', 'fx'), fixture=fixture)

SETS = {
    'ok': dict(src=0x111, srcrect=0x222, flags=0x1000, fx=0x333, ret=0),
    'lost': dict(src=0x444, srcrect=0, flags=0x10, fx=0, ret=0x887601C2),
}
