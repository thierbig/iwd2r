"""0x77F1C0 CResBitmap::Parse(void* pData).

exe (annotate /tmp/t144/77f1c0.txt, listing-verified): thiscall, one stack
arg.  Clears [this+0x58] (bParsed), [this+0x60] (pBitmapFileHeader),
[this+0x64] (pBitmapInfoHeader) 0x77F1CA-D0; NULL arg -> ret 0 (0x77F1D9).
pData -> [this+0x60] 0x77F1DC; signature word [pData] != 0x4D42 -> clear
+0x60, ret 0 (0x77F1DF-ED).  pBitmapInfoHeader = pData+0xE -> [this+0x64]
(0x77F1F0-F3); biCompression dword [pData+0x1E] != 0 -> ret 0 with BOTH
header pointers still set (0x77F1F6-FF).  biBitCount word [pData+0x1C]
switch (0x77F208-19):
  24: nColors(+0x50) = -1, pColorTable(+0x68) = 0, pBitmapData(+0x5C) =
      pData + bfOffBits dword [pData+0xA], nXWords(+0x54) = ceil via
      cdq-and-3 sign-corrected div 4 of 3*biWidth plus the
      and-0x80000003 mod-4 bump (0x77F228-73)
  8:  nColors = biClrUsed [pData+0x2E], pColorTable = pData+0x36,
      pBitmapData same, nXWords = ceil div 4 of biWidth + mod-4 bump
      (0x77F276-B9)
  4:  same but div 8 / mod-8 bump (0x77F2BC-F4)
  default: clear +0x60/+0x64, ret 0 (0x77F21B-25)
  success: bParsed +0x58 = 1, ret 1 (0x77F2F5-FF).
The negative-biWidth shape matters: the bump is sign-corrected
(dec/or 0xFFFFFFFC/inc), so biWidth = -5 gives nXWords = floor + 1
like ours' trunc-then-increment C code -- set8 pins it.

No calls at all in the exe body; ours likewise -- the case runs both
sides real with zero stubs.  The data blob is planted in a block; the
argument cell is a one-dword 'val' block so set1 can push a literal
NULL pointer (mode 'ref' could only push a real block address).

All seven member offsets are read LIVE per side (ctx['off'], header
exe offsets / build-PDB ours offsets); every set seeds non-zero
sentinels at each so a set's writes stay visible in the write sequence
and a skip arm provably leaves what it should untouched.
"""

import struct

CASE = {
    'name': 'CResBitmap::Parse',
    'short': 'ResBitmap::Parse',
    'exe': 0x77F1C0,
    'ours': ('map', '?Parse@CResBitmap@@QAEHPAX@Z'),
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


def blob(inp):
    """BITMAPFILEHEADER(14) + BITMAPINFOHEADER(40) [+ slack]."""
    fh = struct.pack('<HIHHI', inp.get('sig', 0x4D42),
                     inp.get('bf_size', 0x1000), 0, 0, inp['offbits'])
    ih = struct.pack('<IiiHHIIiiII', 40, inp['width'], inp.get('height', 16),
                     1, inp['depth'], inp.get('compression', 0), 0, 0, 0,
                     inp.get('clrused', 2), 0)
    return fh + ih + b'\xAB' * 0x10


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    buf = blk_alloc(0x60)
    cell = blk_alloc(4)             # 'val' arg cell -- set_arg stores the
                                    # pointer INTO the cell after Machine
                                    # pushes it (c4022e0 pattern)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('dataptr', cell, 4, 'val')])

    # non-zero sentinels at every member so clears are visible writes
    for name in MEMBERS:
        m.uc.mem_write(this + off[name], struct.pack('<I', 0xBEEF0000))

    m.uc.mem_write(buf, blob(inp))
    m.set_arg('dataptr', 0, struct.pack('<I', 0 if inp.get('null') else buf))
    return m


SETS = {
    'set1-null': dict(null=1, depth=8, width=8, offbits=0x136),
    'set2-bad-signature': dict(depth=8, width=8, offbits=0x136,
                               sig=0x4D43),
    'set3-bad-compression': dict(depth=8, width=8, offbits=0x136,
                                 compression=1),
    'set4-depth4': dict(depth=4, width=9, offbits=0x36,
                        clrused=16, height=4),
    'set5-depth8': dict(depth=8, width=9, offbits=0x136,
                        clrused=256, height=4),
    'set6-depth24': dict(depth=24, width=5, offbits=0x36, height=3),
    'set7-depth16-default': dict(depth=16, width=8, offbits=0x36),
    'set8-depth8-negwidth': dict(depth=8, width=-5, offbits=0x136,
                                 clrused=2, height=-4),
    'set9-depth4-negwidth-mod8-0': dict(depth=4, width=-8, offbits=0x36,
                                        clrused=16, height=-4),
}
