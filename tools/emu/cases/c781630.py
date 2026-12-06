"""0x781630 CUtil::RotateFieldRight(nValue, nBits, nLowBits) [static, cdecl].

Pure bit-field rotate (ChUtil.cpp:1161, src/CUtil.cpp:327).  Exe arms
(0x781630 listing):

- nValue == 0 / nBits == 0 (bl) / nLowBits == 0 (dl) / nLowBits >= nBits
  (unsigned byte cmp, jae 0x781710) -> return nValue untouched.
- nBits > 32 (cmp bl,0x20; jbe 0x7816cd) -> UTIL_ASSERT, which the exe
  INLINES at 0x781673 (0x5c/ChUtil.cpp sprintf build, CChitin::
  SuspendThreads 0x78EC20, virtual fatal display, jmp 0x7e9bb9) while
  ours calls the map-named __declspec(noreturn) CUtil::UtilAssert --
  the row's parity waiver sanctions this expansion difference; the case
  hooks the exe at the expansion entry 0x781673 and ours at the
  UtilAssert call target, both as the same-name noreturn stub with
  arg_masks [0,0,0,0] (line/file/expr RVAs drift), so a set is EQUAL on
  "both sides terminate at the assert machinery".
- Field work 0x7816cd: rotated = (nValue >> (nBits-nLowBits)) &
  ((1<<nLowBits)-1); shifted = nValue << nLowBits; mask the shifted part
  to field width ONLY when nBits < 4 (cmp bl,4; jae 0x781704 skips the
  mask); return rotated | shifted.

Both params nBits/nLowBits are BYTE read as the caller-pushed dword's
low byte (mov ebx,[esp+0x414] / test bl,bl); ours reads them the same
way by declaration, so a set feeds full dwords and one set pushes
high-garbage dwords (0x118/0x101 -> act as 24/1).  nLowBits 31 and
nBits 32 exercise the 1<<31 boundary on both compilers.

Real caller: CGameSound ctor 0x4C8BF5 with (m_timeOfDayActive, 18, 1) --
the rot-18 set mirrors that shape.  Pure function: no writes, no this;
the value block anchors the machine.
"""

import struct

CASE = {
    'name': 'CUtil::RotateFieldRight',
    'short': 'RotateFieldRight',
    'exe': 0x781630,
    'ours': 'CUtil::RotateFieldRight',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {'assert_orig': 0x781673,
              'assert_ours': ('map', 'CUtil::UtilAssert')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    v = blk_alloc(4)
    b1 = blk_alloc(4)
    b2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', v, 4,
                [('nValue', v, 4, 'val'),
                 ('nBits', b1, 4, 'val'),
                 ('nLowBits', b2, 4, 'val')])
    m.set_arg('nValue', 0, struct.pack('<I', inp['val']))
    m.set_arg('nBits', 0, struct.pack('<I', inp['bits']))
    m.set_arg('nLowBits', 0, struct.pack('<I', inp['low']))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})   # line/file/expr RVAs drift
    return m


SETS = {
    # guard arms: value zero
    'val-zero': dict(val=0, bits=18, low=1),
    # guard arms: nBits zero
    'bits-zero': dict(val=0x1234, bits=0, low=1),
    # guard arms: nLowBits zero
    'low-zero': dict(val=0x1234, bits=18, low=0),
    # guard arms: nLowBits == nBits (jae)
    'low-eq-bits': dict(val=0x1234, bits=18, low=18),
    # guard arms: nLowBits > nBits (jae, no mask arm reached)
    'low-gt-bits': dict(val=0x1234, bits=4, low=9),
    # assert arm: nBits 33 -> both sides terminate at the assert
    'assert-33': dict(val=0xFFFFFFFF, bits=33, low=1),
    # assert arm: nBits 255 (byte path) -> same termination
    'assert-255': dict(val=1, bits=255, low=1),
    # real-caller shape: (x, 18, 1), no mask (nBits >= 4)
    'rot-18-low1': dict(val=0x2AA00, bits=18, low=1),
    # nBits 32 with the high bit set feeding the rotate
    'rot-32-high': dict(val=0x80000001, bits=32, low=1),
    # nLowBits 31: the 1<<31 boundary on the low-field mask
    'rot-32-low31': dict(val=0x80000001, bits=32, low=31),
    # classic 8-bit field, 3-bit rotate
    'rot-8-low3': dict(val=0xA5, bits=8, low=3),
    # nBits == 4: jae skips the mask (boundary)
    'rot-4-nomask': dict(val=0xF, bits=4, low=1),
    # nBits == 3 < 4: shifted part masked to 3 bits
    'rot-3-masked': dict(val=0xF, bits=3, low=1),
    # nBits == 3, nLowBits == 2: mask with the wider low field
    'rot-3-low2': dict(val=0xF, bits=3, low=2),
    # full-width value through a 32/8 rotate
    'rot-32-low8-ff': dict(val=0xFFFFFFFF, bits=32, low=8),
    # byte truncation: dwords 0x118/0x101 act as nBits 24 / nLowBits 1
    'byte-trunc': dict(val=0x12345678, bits=0x118, low=0x101),
}
