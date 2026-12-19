"""0x6a76a0 CGameAnimationTypeAmbient::DetectedByInfravision(this) -- field getter.

Evidence docs/evidence/6A76A0.md: exe `cmpb $0x2, 0x5f6(%ecx); setne %al; ret` (11 B).  Not a plain load: compares m_listType against CGAMEOBJECT_LIST_FLIGHT (2) and returns the setne byte.  Ours is `return m_listType != CGAMEOBJECT_LIST_FLIGHT;` (src, `// 0x6a76a0`).  Sets vary m_listType across 0/1/2/3/0xFF so both arms of the !=2 compare are driven.
Ours (src/CGameAnimationType*.cpp, `// 0x6a76a0`) returns the same
member: BYTE m_listType at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u8' masks the stale upper EAX bytes (the exe loads only AL); no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeAmbient::DetectedByInfravision',
    'short': 'CGameAnimationTypeAmbient::DetectedByInfravision',
    'exe': 0x6a76a0,
    'ours': ('map', '?DetectedByInfravision@CGameAnimationTypeAmbient@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbient',
    'this_size': 0x620,
    'members': ('m_listType',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(off['m_listType'], struct.pack('<B', inp['v']))
    return m


SETS = {
    'list-0': dict(v=0),
    'list-1': dict(v=1),
    'flight-2': dict(v=2),
    'list-3': dict(v=3),
    'max-ff': dict(v=255),
}
