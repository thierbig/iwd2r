"""0x77EB90 CResBitmap::CResBitmap() -- ctor, zero the parse/workspace
fields on top of CRes.

exe (listing /tmp/task208/77eb90.txt): calls CRes::CRes (0x77e250),
then zeroes SEVEN dwords: [esi+0x50] nColors, [esi+0x54] nXWords,
[esi+0x58] bParsed, [esi+0x5C] pBitmapData, [esi+0x60]
pBitmapFileHeader, [esi+0x64] pBitmapInfoHeader, [esi+0x68] pColorTable,
stores the CResBitmap vptr literal, returns esi.  Ours
(src/CResBitmap.cpp ctor) zeroes the same seven members via its member-
init list (offsets static_assert'ed in src/CResBitmap.h) and returns
this.  vptr_norm is on: the exe's image-literal vptr store and ours'
differ by image, so both are normalized (Task 178 ctor precedent --
verdict lands EQUAL(state), accepted demotion).

Fixture: this = CResBitmap block pre-filled with 0xCC so every zeroing
store is observable; CRes::CRes stubbed BOTH sides (no writes); no
other stubs -- the row makes exactly one call.

Not compared: the vptr stores (vptr_norm, image literals differ).
Sets: ctor-plain.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResBitmap::CResBitmap',
    'short': 'ResBitmap::ctor',
    'exe': 0x77EB90,
    'ours': ('map', '??0CResBitmap@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResBitmap',
    'this_size': 0x6C,
    'members': ('nColors', 'nXWords', 'bParsed', 'pBitmapData',
                'pBitmapFileHeader', 'pBitmapInfoHeader', 'pColorTable'),
    'field_mapped': False,
    'extra': {
        'rc_orig': 0x77E250,            # frozen: CRes::CRes
        'rc_ours': ('map', '??0CRes@@QAE@XZ'),
    },
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    m.uc.mem_write(this, b'\xCC' * size)

    m.add_stub({'name': 'CRes::CRes', 'kind': 'code',
                'addr': addrs['rc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    'ctor-plain': {},
}
