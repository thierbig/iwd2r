"""0x6a76b0 CGameAnimationTypeAmbient::GetListType(this) -- field getter.

Evidence docs/evidence/6A76B0.md: exe `movb 0x5f6(%ecx), %al; ret` (7 B).  Loads BYTE m_listType at exe +0x5F6; unlike the base/Flying constant GetListType, Ambient returns its member.
Ours (src/CGameAnimationType*.cpp, `// 0x6a76b0`) returns the same
member: BYTE m_listType at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u8' masks the stale upper EAX bytes (the exe loads only AL); no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeAmbient::GetListType',
    'short': 'CGameAnimationTypeAmbient::GetListType',
    'exe': 0x6a76b0,
    'ours': ('map', '?GetListType@CGameAnimationTypeAmbient@@UAEEXZ'),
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
    'max-ff': dict(v=255),
}
