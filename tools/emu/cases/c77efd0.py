"""0x77EFD0 CResBitmap::GetPixelColor(int x, int y, RGBQUAD& color,
BOOL bDoubleSize).

exe (annotate /tmp/t144/77EFD0.txt, listing-verified): thiscall ret 0x10.
bParsed gate [this+0x58] 0x77efd3-dd; depth switch 0x77efe0-ffb: 4/8 ->
0x77f076 tail-calls GetPixelValue 0x77F0B0 with (x, y, dbl) as-is (no
pre-transform) and stores the full color-table dword
pColorTable [this+0x68] [value & 0xff] into color, eax = 1; 24 ->
0x77effd-73: dbl -> sar x,1 / sar y,1 (0x77f007-11, fixed in ours at
3f7fcd73c which previously doubled), bounds guard 0x77f01d-2d
(x >= biWidth || x < 0 || y > biHeight || y < 0 -> CUtil::UtilAssert
0x780C00, noreturn, with the 0x696 / ChDataTypes.cpp / expr literals),
then one dword read pBitmapData [this+0x5C] + 3*x + 4*nXWords
[this+0x54] * (biHeight - y - 1) stored to color and eax = 1
(0x77f048-73; ours fell through to FALSE -- fixed in the same commit);
any other depth -> eax = 0 with color untouched.

One stub per side: CUtil::UtilAssert (cdecl nargs 4 pop 0, noreturn,
arg_masks [0, 0, 0, None] per c7bf7d0 -- line/expr/file are source
metadata literals, arg 3 compares full width).  Bitmap fixture as in
c77f0b0: FI+IH blob, pBitmapData bytes seeded 0x10+i, pColorTable
dwords 0xC0C0C00+i; the out color block is 'ref' seeded 0xDEADBEEF so
bail-out arms provably leave it untouched.  Member offsets live from
ctx['off'] per side; this_size 0x6C.
"""

import struct

CASE = {
    'name': 'CResBitmap::GetPixelColor',
    'short': 'ResBitmap::GetPixelColor',
    'exe': 0x77EFD0,
    'ours': ('map', '?GetPixelColor@CResBitmap@@QAEHHHAAURGBQUAD@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x6C,
    'members': ('nColors', 'nXWords', 'bParsed', 'pBitmapData',
                'pBitmapFileHeader', 'pBitmapInfoHeader', 'pColorTable'),
    'field_mapped': False,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u8',
}

MEMBERS = CASE['members']
WIDTH = 9
HEIGHT = 4


def xwords(depth):
    """nXWords per depth: 4bpp ceil(w/8), 8bpp ceil(w/4), 24bpp ceil(3w/4)."""
    if depth == 4:
        return (WIDTH + 7) // 8
    if depth == 8:
        return (WIDTH + 3) // 4
    return (3 * WIDTH + 3) // 4


def blob(inp):
    fh = struct.pack('<HIHHI', 0x4D42, 0x1000, 0, 0, 0x36)
    ih = struct.pack('<IiiHHIIiiII', 40, WIDTH, HEIGHT, 1,
                     inp['depth'], 0, 0, 0, 0, 2, 0)
    return fh + ih + b'\x00' * 0x10


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    nwords = xwords(inp['depth'])
    buf = blk_alloc(0x60)
    color_tab = blk_alloc(256 * 4)
    pix = blk_alloc(nwords * 4 * HEIGHT)
    out = blk_alloc(4)              # RGBQUAD& -- 'ref' block

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('x', blk_alloc(4), 4, 'val'),
                 ('y', blk_alloc(4), 4, 'val'),
                 ('color', out, 4, 'ref'),
                 ('dbl', blk_alloc(4), 4, 'val')])
    m.set_arg('x', 0, struct.pack('<i', inp['x']))
    m.set_arg('y', 0, struct.pack('<i', inp['y']))
    m.set_arg('dbl', 0, struct.pack('<I', inp.get('dbl', 0)))

    m.uc.mem_write(buf, blob(inp))
    m.uc.mem_write(color_tab, struct.pack(
        '<8I', *[(0xC0C0C00 + i) for i in range(8)]))
    m.uc.mem_write(pix, bytes((0x10 + i) & 0xFF
                              for i in range(nwords * 4 * HEIGHT)))
    m.uc.mem_write(out, struct.pack('<I', 0xDEADBEEF))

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

    if inp.get('asserting'):
        mask = [0, 0, 0, None]
        if side == 'orig':
            m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                        'addr': addrs['assert_orig'], 'conv': 'cdecl',
                        'nargs': 4, 'pop': 0, 'noreturn': True,
                        'arg_masks': mask})
        else:
            m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                        'addr': addrs['assert_ours'], 'conv': 'cdecl',
                        'nargs': 4, 'pop': 0, 'noreturn': True,
                        'arg_masks': mask})
    return m


SETS = {
    # 4/8bpp: color = pColorTable[GetPixelValue(x, y, dbl)], ret 1.
    'set1-8bpp': dict(depth=8, x=4, y=2),
    'set2-4bpp-even': dict(depth=4, x=2, y=1),
    'set3-4bpp-odd': dict(depth=4, x=5, y=3),
    # 4/8bpp pass coords through untouched even when dbl (the halving
    # lives in GetPixelValue) -- x=8 dbl=1 indexes the same pixel.
    'set4-8bpp-dbl-passthrough': dict(depth=8, x=8, y=6, dbl=1),
    # 24bpp dbl=0: dword read at 3x + 4*nXWords*(height-y-1), ret 1.
    'set5-24bpp': dict(depth=24, x=2, y=1),
    # 24bpp dbl=1: screen coords halve (17 -> 8, in bounds; the pre-fix
    # doubling would have asserted).
    'set6-24bpp-dbl-halve': dict(depth=24, x=17, y=7, dbl=1),
    # 24bpp out of bounds -> UtilAssert noreturn on both sides
    # (x == width; and y == height which hits the y > biHeight term).
    'set7-24bpp-assert-x': dict(depth=24, x=WIDTH, y=0, asserting=1),
    'set8-24bpp-assert-y': dict(depth=24, x=0, y=HEIGHT, asserting=1),
    # y negative -> assert; dbl halving first: x=19 -> 9 -> assert.
    'set9-24bpp-assert-yneg': dict(depth=24, x=0, y=-1, asserting=1),
    'set10-24bpp-assert-after-halve': dict(depth=24, x=19, y=0, dbl=1,
                                           asserting=1),
    # unsupported depth: ret 0, color untouched; unparsed: ret 0.
    'set11-depth16-default': dict(depth=16, x=1, y=1),
    'set12-8bpp-unparsed': dict(depth=8, x=4, y=2, parsed=0),
}
