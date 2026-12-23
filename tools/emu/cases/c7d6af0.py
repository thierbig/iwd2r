"""0x7D6AF0 CVidPoly::DrawHLine32(pSurface, xMin, xMax, dwColor, rS, ptRef).

The plain 32bpp horizontal fill the span-function member pointer lands on:
width = xMax - xMin + 1, and while positive the exe rep-stosd's it dwords
at pSurface + 4*xMin (exe 0x7D6AF0: mov ecx,[esp+0xC] xMax, mov
eax,[esp+8] xMin, sub; jl 0x7D6B13 on the pre-increment difference,
lea edi,[edx+eax*4], rep stosd with eax = dwColor from [esp+0x14]
post-push).  ours src/CVidPoly.cpp:1055 writes the same dwords in the
same ascending order with an explicit loop.  rSurface and ptRef are
read by NEITHER side (drawn in DrawHLine16/24's simpler world); `this`
is unused too -- the member-pointer call hands it over in ECX and the
exe ignores it, so the case seeds `this` with junk the comparison
would catch if either side started reading it.

ret 0x18 at 0x7D6B14: thiscall, six stack args, callee pops 24.

Both CRect/CPoint refs are real small blocks (passed through unused);
the surface is a seeded 64-dword buffer so every set proves both the
written span and the untouched tail.
"""

import struct

CASE = {
    'name': 'CVidPoly::DrawHLine32',
    'short': 'DrawHLine32: rep-stosd span vs our loop',
    'exe': 0x7D6AF0,
    'ours': 'CVidPoly::DrawHLine32',
    'convention': 'thiscall',
    'this_class': 'CVidPoly',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {},
}

SURF_DWORDS = 64


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    surf = blk_alloc(4 * SURF_DWORDS)
    rblk = blk_alloc(0x10)
    pblk = blk_alloc(8)
    vals = []
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x18,
                [('pSurface', surf, 4, 'ref'), ('xMin', blk_alloc(4), 4, 'val'),
                 ('xMax', blk_alloc(4), 4, 'val'), ('dwColor', blk_alloc(4), 4, 'val'),
                 ('rSurface', rblk, 4, 'ref'), ('ptRef', pblk, 4, 'ref')])
    m.set_arg('xMin', 0, struct.pack('<i', inp['xmin']))
    m.set_arg('xMax', 0, struct.pack('<i', inp['xmax']))
    m.set_arg('dwColor', 0, struct.pack('<I', inp['color']))
    for i in range(SURF_DWORDS):
        m.uc.mem_write(surf + 4 * i, struct.pack('<I', 0xAB000000 | i))
    m.uc.mem_write(rblk, struct.pack('<iiii', 0, 0, inp['xmax'], inp['xmin']))
    m.uc.mem_write(pblk, struct.pack('<ii', 7, 9))
    return m


SETS = {
    # four dwords in the middle; neighbours stay at the seed pattern
    'fill-mid': dict(xmin=3, xmax=6, color=0x11223344),
    # one pixel
    'fill-single': dict(xmin=0, xmax=0, color=0x55667788),
    # whole buffer, 0 colour over nonzero seeds
    'fill-all-zero-color': dict(xmin=0, xmax=63, color=0x00000000),
    # width exactly 0 (xMax one behind xMin): no stores on either side
    'width-zero': dict(xmin=5, xmax=4, color=0x99999999),
    # clearly negative width: the jl arm, also no stores
    'width-negative': dict(xmin=5, xmax=-2, color=0x99999999),
    # xMin 0 edge with a full-height colour
    'fill-edge-zero': dict(xmin=0, xmax=31, color=0xDEADBEEF),
    # last dword of the buffer as xMax (no overhang past the seed)
    'fill-tail': dict(xmin=60, xmax=63, color=0x0F0F0F0F),
}
