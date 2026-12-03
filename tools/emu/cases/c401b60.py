"""0x401B60 CResItem::GetEquipedEffect(this, INT nEffect) -- effect lookup.

Evidence + exe disasm: NULL unless m_bParsed ([ecx+0x5c]) ; rejects
nEffect < 0 (`test eax,eax; jl`) and nEffect >= count (word at
[m_pHeader + 0x70], signed `cmp/jge`); hit returns
`m_pEffects + nEffect*0x30` (`lea edx,[eax+eax*2]; shl edx,4;
add eax,[ecx+0x54]`, the 48-byte ITEM_EFFECT stride).  Ours
(src/CResItem.cpp) is the same logic on the +0x14-drifted CRes layout
(m_pEffects 0x54->0x68, m_pHeader 0x58->0x6C, m_bParsed 0x5C->0x70),
seeded per side through ctx['off'][side]; field_mapped stays off (the
function writes nothing).  returns 'ptr': the hit normalizes to the
same heap block offset on both sides, the misses to 0.  Sets cover the
unparsed early-out, both boundary rejections, and one valid hit.
"""

import struct

CASE = {
    'name': 'CResItem::GetEquipedEffect',
    'short': 'CResItem::GetEquipedEffect',
    'exe': 0x401B60,
    'ours': 'CResItem::GetEquipedEffect',
    'convention': 'thiscall',
    'this_class': 'CResItem',
    'this_size': 0x78,          # covers our +0x14-drifted fields up to 0x70
    'members': ('m_bParsed', 'm_pHeader', 'm_pEffects'),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    a0 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nEffect', a0, 4, 'val')])
    off = ctx['off'][side]
    hdr = m.preseed_heap(0x74, b'\0' * 0x70 + struct.pack('<H', inp['count']), 0)
    fx = m.preseed_heap(0x60, b'\0' * 0x60, 0)
    m.set_this(off['m_bParsed'], bytes([inp['parsed']]))
    m.set_this(off['m_pHeader'], struct.pack('<I', hdr))
    m.set_this(off['m_pEffects'], struct.pack('<I', fx))
    m.set_arg('nEffect', 0, struct.pack('<i', inp['nEffect']))
    return m


SETS = {
    'set1-unparsed': dict(parsed=0, count=2, nEffect=0),
    'set2-negative': dict(parsed=1, count=2, nEffect=-1),
    'set3-at-count': dict(parsed=1, count=2, nEffect=2),
    'set4-valid':    dict(parsed=1, count=2, nEffect=1),
}
