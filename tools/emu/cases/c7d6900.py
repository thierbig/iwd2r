"""0x7D6900 CVidPalette::RealizeRange3d(pDest, dwFlags, pAffect, nTransVal).

Thin 3d wrapper over RealizeRange plus the SHADOW-entry alpha patch:
nNewTransVal = (dwFlags & 2) ? nTransVal << 24 : 0xFF000000 (exe test
dl,2 at 0x7d6911, shl eax,0x18 at 0x7d6920 / mov eax,0xFF000000 at
0x7d691d), then RealizeRange(pDest, 32, dwFlags, pAffectArgs,
nNewTransVal) (exe call 0x7bf870 at 0x7d6943), then the tail patch
pDest[SHADOW_ENTRY] = (pDest[1] & 0xFFFFFF) | ((nTransVal * 128) /
255) << 24: exe scales with the image statics byte[0x85e6f2] (verified
= 128, imul edx,edi at 0x7d6950) and byte[0x85e854] (verified = 1, the
shadow entry index at 0x7d6965), divides by 255 via the magic
0x80808081/shr 7 pair; ours CVidPalette.cpp:1524-1547 uses the same
literals.  nTransVal is the RAW arg (arg 4), not nNewTransVal, and the
32-bit wrap of nTransVal*128 is on both sides (covered by the
0x12345678 set).

RealizeRange is stubbed on BOTH sides (exe 0x7BF870 / ours map
?RealizeRange@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z)
with all five stack dwords compared -- that pins nNewTransVal per arm
and bpp=0x20.  pDest is a real seeded 0x400 buffer (the tail patches
entry 1 in place); pAffectArgs is a seeded block whose address is only
passed through to the stub.
"""

import struct

CASE = {
    'name': 'CVidPalette::RealizeRange3d',
    'short': 'RealizeRange3d: nTransVal flag arm + shadow alpha patch',
    'exe': 0x7D6900,
    'ours': ('map', '?RealizeRange3d@CVidPalette@@QAEXPAIIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidPalette',
    'this_size': 0x24,           # not dereferenced
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'rr_orig': 0x7BF870,     # exe RealizeRange
        'rr_ours': ('map', '?RealizeRange@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    dest = blk_alloc(0x400)
    aff = blk_alloc(0x10)
    dblk = blk_alloc(4)
    fblk = blk_alloc(4)
    ablk = blk_alloc(4)
    tblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('pDest', dblk, 4, 'ref'), ('dwFlags', fblk, 4, 'val'),
                 ('pAffect', ablk, 4, 'ref'), ('nTransVal', tblk, 4, 'val')])
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    m.set_arg('nTransVal', 0, struct.pack('<I', inp['trans']))
    words = [((i * 0x04040404 + inp['palseed']) & 0x00FFFFFF)
             | ((inp['palseed'] << 24) & 0xFF000000)
             for i in range(256)]
    m.uc.mem_write(dest, b''.join(struct.pack('<I', w) for w in words))
    m.uc.mem_write(aff, struct.pack(
        '<IIII', inp['palseed'], 0xAABBCCDD, 0x11223344, 0x55667788))
    d = {'name': 'CVidPalette::RealizeRange',
         'addr': addrs['rr_' + ('orig' if side == 'orig' else 'ours')],
         'conv': 'thiscall', 'nargs': 5, 'pop': 20,
         'default': {'ret': 0}}
    m.add_stub(d)
    return m


SETS = {
    # dwFlags bit 2 clear -> nNewTransVal = 0xFF000000
    'flag2-clear': dict(flags=0x00000005, trans=200, palseed=0x5A),
    # dwFlags bit 2 set -> nNewTransVal = nTransVal << 24
    'flag2-set': dict(flags=0x00000002, trans=128, palseed=0x11),
    # nTransVal 0: shadow alpha patch lands 0
    'trans-zero': dict(flags=0x00000002, trans=0, palseed=0x2C),
    # nTransVal 255: (255*128)/255 = 128 -> 0x80 alpha
    'trans-max': dict(flags=0x00000003, trans=255, palseed=0x63),
    # high nTransVal: 32-bit wrap of *128 through the /255 magic
    'trans-wrap': dict(flags=0x00000006, trans=0x12345678, palseed=0x7E),
    # unrelated flag bits ride along (bit 2 clear, bit 0x40000 noise)
    'flags-noise': dict(flags=0x00040101, trans=64, palseed=0xA5),
}
