"""0x77EF70 CResBitmap::GetImageDimensions(CSize& size, BOOL bDoubleSize).

exe (objdump 77ef70-efc0): thiscall ret 0x8, void.  0x77ef70-75 bParsed
[this+0x58] gate: clear -> 0x77efaf writes 0/0 into [size] and ret
0x77efc0.  Parsed: 0x77ef77-81 size.cx = biWidth (IH+4), 0x77ef83-89
size.cy = biHeight (IH+8).  Double arm 0x77ef8c-96: bDoubleSize set AND
biBitCount (IH+0xE) != 4 -> 0x77ef9e-a9 shl both by 1 (4bpp bitmaps are
stored at FULL resolution -- no doubling, same guard as GetPixelValue
0x77f0be).  No calls, no stubs; the only memory effects are the two
out-block dwords.

Fixture: parsed FI+IH blob (IH at buf+0xE), CSize out block seeded
0xAAAAAAAA/0xBBBBBBBB so both dwords prove overwritten; this blk seeds
bParsed / pBitmapInfoHeader via ctx['off'] per side.  this_size 0x6C.
"""

import struct

CASE = {
    'name': 'CResBitmap::GetImageDimensions',
    'short': 'ResBitmap::GetImageDimensions',
    'exe': 0x77EF70,
    'ours': ('map', '?GetImageDimensions@CResBitmap@@QAEXAAVCSize@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x6C,
    'members': ('bParsed', 'pBitmapInfoHeader'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}

WIDTH = 9


def blob(depth, height=4):
    fh = struct.pack('<HIHHI', 0x4D42, 0x1000, 0, 0, 0x36)
    ih = struct.pack('<IiiHHIIiiII', 40, WIDTH, height, 1, depth, 0,
                     0, 0, 0, 2, 0)
    return fh + ih + b'\x00' * 0x10


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    buf = blk_alloc(0x60)
    csize = blk_alloc(8)            # CSize& -- 'ref' out block

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('size', csize, 8, 'ref'),
                 ('dbl', blk_alloc(4), 4, 'val')])
    m.set_arg('dbl', 0, struct.pack('<I', inp.get('dbl', 0)))

    m.uc.mem_write(buf, blob(inp['depth'], inp.get('height', 4)))
    # garbage seed: both dwords must be overwritten by either path
    m.uc.mem_write(csize, struct.pack('<iI', -0x55555556, 0xBBBBBBBB))

    m.uc.mem_write(this + off['bParsed'],
                   struct.pack('<I', inp.get('parsed', 1)))
    m.uc.mem_write(this + off['pBitmapInfoHeader'],
                   struct.pack('<I', buf + 0xE))
    return m


SETS = {
    # 8bpp dbl=0: direct biWidth/biHeight (9, 4).
    's1-8bpp-dbl0': dict(depth=8),
    # 8bpp dbl=1: both doubled via shl (18, 8).
    's2-8bpp-dbl1': dict(depth=8, dbl=1),
    # 4bpp dbl=1: bitcount==4 guard 0x77ef97-9c skips doubling (9, 4).
    's3-4bpp-dbl1-nodouble': dict(depth=4, dbl=1),
    # unparsed: 0,0 path 0x77efaf-bd even with dbl set.
    's4-unparsed': dict(depth=8, parsed=0, dbl=1),
    # negative biHeight (top-down DIB) doubles sign-preserving (-8).
    's5-negative-height-dbl1': dict(depth=8, height=-4, dbl=1),
    # 24bpp dbl=1: doubling applies (only 4bpp is excluded).
    's6-24bpp-dbl1': dict(depth=24, dbl=1),
}
