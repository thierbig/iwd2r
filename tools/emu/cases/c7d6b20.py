"""0x7D6B20 CVidPoly::DrawHLineMirrored32 -- differential emu case.

Leaf thiscall, 6 stack args (pSurface, xMin, xMax, dwColor, CRect&,
CPoint&), ret 0x18, returns void; the receiver is never read (exe never
touches ECX).  Exe body (annotate 0x7d6b20-0x7d6b59): width =
xMax - xMin + 1, bail when xMax - xMin < 0 (both the jl at 0x7d6b2f and
the redundant jle at 0x7d6b4b encode it); start pointer
pSurface + 4*(rSurface.right - rSurface.left - xMin) (lea at 0x7d6b47
after esi = [rs+8]-[rs] - xMin), then width stores going DOWN 4 bytes
per store.  Ours src/CVidPoly.cpp:1069 is the same arithmetic with the
single `width > 0` guard.

No stubs: no callee.  pSurface is a seeded 0x400 buffer whose unique
per-dword pattern pins the exact write window (exe writes indices
[rW-xMax-1 .. rW-xMin-1] of it); rSurface is planted (0,0,64,64) and
ptRef is planted junk to prove unread.  The empty/<=-width arm and the
negative-xMin run (writes start above the rect) are driven.
"""

import struct

CASE = {
    'name': 'CVidPoly::DrawHLineMirrored32',
    'short': 'VidPoly::DrawHLineMirrored32',
    'exe': 0x7D6B20,
    'ours': 'CVidPoly::DrawHLineMirrored32',
    'convention': 'thiscall',
    'this_class': 'CVidPoly',
    'this_size': 0x18,      # exe sizeof; ctx['our_end'] enlarges if needed
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {},
}

RSURF = (0, 0, 64, 64)     # left, top, right, bottom -> Width() = 64


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    sblk = blk_alloc(0x400)
    rblk = blk_alloc(0x10)
    pblk = blk_alloc(0x8)
    xblk = blk_alloc(4)
    mblk = blk_alloc(4)
    cblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSurface', sblk, 4, 'ref'), ('xMin', xblk, 4, 'val'),
                 ('xMax', mblk, 4, 'val'), ('dwColor', cblk, 4, 'val'),
                 ('rSurface', rblk, 4, 'ref'), ('ptRef', pblk, 4, 'ref')])
    m.set_arg('xMin', 0, struct.pack('<i', inp['xmin']))
    m.set_arg('xMax', 0, struct.pack('<i', inp['xmax']))
    m.set_arg('dwColor', 0, struct.pack('<I', inp['color']))
    words = [((i * 0x04040404 + inp['seed']) & 0xFFFFFFFF) for i in range(256)]
    m.uc.mem_write(sblk, b''.join(struct.pack('<I', w) for w in words))
    m.uc.mem_write(rblk, struct.pack('<4i', *RSURF))
    m.uc.mem_write(pblk, struct.pack('<II', 0x7C7C7C7C, 0x3D3D3D3D))
    return m


SETS = {
    # base run: writes dwords [43..53] (64-20-1 .. 64-10-1), descending
    'base-10-20':      dict(xmin=10, xmax=20, color=0x11223344, seed=0x5A),
    # single pixel: one dword at index 64-31-1 = 32
    'single-31-31':    dict(xmin=31, xmax=31, color=0xAABBCCDD, seed=0x11),
    # empty run: xMax < xMin -> no store at all (both guards)
    'empty-20-10':     dict(xmin=20, xmax=10, color=0xDEADBEEF, seed=0x2C),
    # width-1-at-0 boundary: xMax = xMin - 1 exactly
    'edge-1-0':        dict(xmin=1, xmax=0, color=0x00C0FFEE, seed=0x63),
    # xMin = 0: start lands at index rW-1 = 63 (full-width run)
    'full-0-63':       dict(xmin=0, xmax=63, color=0x55667788, seed=0x7E),
    # negative xMin: start above the rect top (writes [55..67])
    'neg-min-4-8':     dict(xmin=-4, xmax=8, color=0x99AABBCC, seed=0xA5),
    # whole line one colour: 64 identical stores
    'flat-0-63-c':     dict(xmin=0, xmax=63, color=0xFFFFFFFF, seed=0x5A),
}
