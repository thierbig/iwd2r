"""0x77F0B0 CResBitmap::GetPixelValue(int x, int y, BOOL bDoubleSize).

exe (annotate /tmp/t144/77F0B0.txt, listing-verified): thiscall ret 0xC,
BYTE in al. 0x77f0b7 test dbl / 0x77f0be bitcount==4 guard the halving:
0x77f0c5-cf sar x,1 / sar y,1 -- a double-size bitmap is stored at half
resolution so SCREEN coordinates halve into it (arithmetic shift, floor
for negatives; fixed in ours at 3f7fcd73c which previously multiplied).
Bounds at 0x77f0de-102 against biWidth/biHeight (IH+4/IH+8): any
out-of-bounds coordinate -> al = 0 (0x77f183).  Depth switch
0x77f106-112: 4 -> 0x77f135, 8 -> 0x77f114, anything else -> 0.  Both
pixel arms check bParsed [this+0x58] first (0x77f114 / 0x77f135) and
index pBitmapData [this+0x5C] at 4*nXWords [this+0x54] * (biHeight -
y - 1) + x/2 (4bpp: even x byte >> 4 0x77f141-61, odd x byte & 0xF
0x77f164-80) or + x (8bpp 0x77f11b-132, al only, caller ands 0xff).

Zero stubs: neither body calls anything.  The bitmap fixture is a
FI+IH blob (as in c77f1c0) with pBitmapInfoHeader at blob+0xE, a
pColorTable block and a pBitmapData block whose byte at linear index i
is seeded 0x10 + i so every set's exact byte is identifiable.  Member
offsets come from ctx['off'] per side; this_size 0x6C.
"""

import struct

CASE = {
    'name': 'CResBitmap::GetPixelValue',
    'short': 'ResBitmap::GetPixelValue',
    'exe': 0x77F0B0,
    'ours': ('map', '?GetPixelValue@CResBitmap@@QAEEHHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x6C,
    'members': ('nColors', 'nXWords', 'bParsed', 'pBitmapData',
                'pBitmapFileHeader', 'pBitmapInfoHeader', 'pColorTable'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}

MEMBERS = CASE['members']
WIDTH = 9
HEIGHT = 4


def blob():
    """FI(14) + IH(40): width 9 height 4, depth per set (patched)."""
    fh = struct.pack('<HIHHI', 0x4D42, 0x1000, 0, 0, 0x36)
    ih = struct.pack('<IiiHHIIiiII', 40, WIDTH, HEIGHT, 1, 8, 0,
                     0, 0, 0, 2, 0)
    return bytearray(fh + ih + b'\x00' * 0x10)


def seed_data(nbytes):
    return bytes((0x10 + i) & 0xFF for i in range(nbytes))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    data = blob()
    data[0x1C] = inp['depth']            # biBitCount
    buf = blk_alloc(len(data))
    color_tab = blk_alloc(256 * 4)
    nwords = (WIDTH + (8 if inp['depth'] == 4 else 4) - 1) \
        // (8 if inp['depth'] == 4 else 4)
    pix = blk_alloc(nwords * 4 * HEIGHT)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('x', blk_alloc(4), 4, 'val'),
                 ('y', blk_alloc(4), 4, 'val'),
                 ('dbl', blk_alloc(4), 4, 'val')])
    m.set_arg('x', 0, struct.pack('<i', inp['x']))
    m.set_arg('y', 0, struct.pack('<i', inp['y']))
    m.set_arg('dbl', 0, struct.pack('<I', inp.get('dbl', 0)))

    m.uc.mem_write(buf, bytes(data))
    m.uc.mem_write(color_tab, struct.pack('<IIII', 0xC0C0C00,
                                          0xC1C1C01, 0xC2C2C02, 0xC3C3C03))
    m.uc.mem_write(pix, seed_data(nwords * 4 * HEIGHT))

    vals = {
        'nColors': 2,
        'nXWords': nwords,
        'bParsed': inp.get('parsed', 1),
        'pBitmapData': pix,
        'pBitmapFileHeader': buf,
        'pBitmapInfoHeader': buf + 0xE,
        'pColorTable': color_tab,
    }
    for name, val in vals.items():
        m.uc.mem_write(this + off[name], struct.pack('<I', val))
    return m


SETS = {
    # 8bpp dbl=0: direct byte reads, first / last / middle pixels.
    'set1-8bpp-first': dict(depth=8, x=0, y=0),
    'set2-8bpp-last': dict(depth=8, x=WIDTH - 1, y=HEIGHT - 1),
    'set3-8bpp-mid': dict(depth=8, x=4, y=2),
    # dbl=1 8bpp: screen coords halve (x=2*px lands on px; floor pin:
    # x=3 -> 1, and the negative floor pin x=-3 -> -2 -> out of bounds).
    'set4-8bpp-dbl-even': dict(depth=8, x=8, y=6, dbl=1),
    'set5-8bpp-dbl-floor': dict(depth=8, x=3, y=7, dbl=1),
    'set6-8bpp-dbl-negative': dict(depth=8, x=-3, y=0, dbl=1),
    # dbl=1 4bpp: NO halving (bitcount-4 guard 0x77f0be) -- the given
    # coords index directly; even x >> 4, odd x & 0xF.
    'set7-4bpp-even': dict(depth=4, x=2, y=1, dbl=1),
    'set8-4bpp-odd': dict(depth=4, x=5, y=3, dbl=1),
    'set9-4bpp-dbl0': dict(depth=4, x=0, y=0),
    # unparsed: both arms bail to 0.
    'set10-4bpp-unparsed': dict(depth=4, x=2, y=1, parsed=0),
    'set11-8bpp-unparsed': dict(depth=8, x=4, y=2, parsed=0),
    # out of bounds edges: x == width, y == height, both negative.
    'set12-x-at-width': dict(depth=8, x=WIDTH, y=0),
    'set13-y-at-height': dict(depth=8, x=0, y=HEIGHT),
    'set14-x-negative': dict(depth=8, x=-1, y=0),
    'set15-y-negative': dict(depth=8, x=0, y=-1),
    # unsupported depth: 24bpp -> 0 both with and without doubling
    # (0x77f112 jne fail; dbl=1 halves first, still unsupported depth).
    'set16-depth24': dict(depth=24, x=1, y=1),
    'set17-depth24-dbl': dict(depth=24, x=3, y=3, dbl=1),
}
