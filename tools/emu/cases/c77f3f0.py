"""0x77F3F0 CResCell::CResCell() -- ctor, zero the BAM parse workspace.

exe (listing /tmp/task208/77f3f0.txt): calls CRes::CRes (0x77e250),
zeroes dwords [esi+0x50]/[0x54]/[0x58]/[0x5C]/[0x60]/[0x64]
(m_pBamHeader, m_pBamHeaderCopy, m_pFrames, m_pSequences, m_pFrameList,
m_pPalette), word [esi+0x68] (m_nFrameListSize), dwords
[esi+0x6a]/[esi+0x7a] (m_doubleSizeFrameEntry lo / m_bParsing), then
[esi]=CResCell vptr literal 0x85db00, [esi+0x18]=1 (field_18),
[esi+0x7e]=1 (m_bCacheHeader), returns esi.  Ours (src/CResCell.cpp
ctor) performs the identical member set -- m_bParsed=FALSE, the six
pointers NULL, m_nFrameListSize=0, m_pPalette=NULL, m_bParsing=FALSE,
field_18=1, m_bCacheHeader=TRUE -- and deliberately does NOT touch
m_doubleSizeFrameEntry's full extent (0x6E..0x79), exactly like the
exe's dword store at 0x6a (offsets static_assert'ed in src/CResCell.h).
vptr_norm is on (image-literal vptr stores differ by image -- Task 178
ctor precedent, verdict lands EQUAL(state)).

Fixture: this = CResCell block pre-filled with 0xCC so every store is
observable, including the untouched m_doubleSizeFrameEntry bytes, which
survive identically on both sides; CRes::CRes stubbed BOTH sides (no
writes).

Not compared: the vptr stores (vptr_norm).  Sets: ctor-plain.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCell::CResCell',
    'short': 'ResCell::ctor',
    'exe': 0x77F3F0,
    'ours': ('map', '??0CResCell@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResCell',
    'this_size': 0x82,
    'members': ('m_bParsed', 'm_pBamHeader', 'm_pBamHeaderCopy',
                'm_pFrames', 'm_pSequences', 'm_pFrameList',
                'm_nFrameListSize', 'm_pPalette', 'm_bParsing',
                'field_18', 'm_bCacheHeader'),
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
