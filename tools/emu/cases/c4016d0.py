"""0x4016D0 CResItem::GetEquipedEffectNo(this) -- equipped-effects count.

Evidence + exe disasm: `mov eax,[ecx+0x5c]; test eax,eax; jne parsed;
or eax,-1; ret` -- -1 unless m_bParsed, then `mov eax,[ecx+0x58];
movzx eax,word ptr [eax+0x70]` (ITEM_HEADER::equipedEffectCount).
Ours (src/CResItem.cpp) is the identical shape, but the CRes family
drifts +0x14 in our build (m_bParsed 0x5C->0x70, m_pHeader 0x58->0x6C),
so both sides are seeded through ctx['off'][side] (field_mapped stays
off: the function writes nothing).  The header lives in its own heap
block (preseed_heap); both images read the count at word +0x70 of that
block -- verified in both disasms.  Sets: unparsed (-1), a real count,
and 0xFFFF to pin the movzx u16 width of the return.
"""

import struct

CASE = {
    'name': 'CResItem::GetEquipedEffectNo',
    'short': 'CResItem::GetEquipedEffectNo',
    'exe': 0x4016D0,
    'ours': 'CResItem::GetEquipedEffectNo',
    'convention': 'thiscall',
    'this_class': 'CResItem',
    'this_size': 0x78,          # covers our +0x14-drifted m_bParsed at 0x70
    'members': ('m_bParsed', 'm_pHeader'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    off = ctx['off'][side]
    hdr = m.preseed_heap(0x74, b'\0' * 0x70 + struct.pack('<H', inp['count']), 0)
    m.set_this(off['m_bParsed'], bytes([inp['parsed']]))
    m.set_this(off['m_pHeader'], struct.pack('<I', hdr))
    return m


SETS = {
    'set1-unparsed': dict(parsed=0, count=5),
    'set2-count':    dict(parsed=1, count=5),
    'set3-count-max': dict(parsed=1, count=0xFFFF),
}
