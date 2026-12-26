"""0x4F6D80 CMessage103::CMessage103(a1, idPlayer, nPortrait, caller, target).

Field-store ctor (docs/evidence/4F6D80.md; static_asserts in
src/CMessage.h pin the exe stores): field_C (+0xC, byte) = a1,
m_idPlayer (+0xE, DWORD, unaligned) = idPlayer (store 0x4F6DA5),
m_nCharacterPortraitSlotNumber (+0x12, INT) = nPortrait (store
0x4F6DA8), on top of the inlined CMessage base ctor; ret 0x14.  Ours
(src/CMessage.cpp:28142) matches positionally.

class is pack(2) -- sizeof 0x16.  BOOLEAN high-word garbage set proves
only a1's low byte lands in field_C.  Verdict rides on final state
(EQUAL(state); MSVC stores the vptr earlier in the write order).
"""

import struct

CASE = {
    'name': 'CMessage103::CMessage103',
    'short': 'CMessage103-ctor',
    'exe': 0x4F6D80,
    'ours': 'CMessage103::CMessage103',
    'convention': 'thiscall',
    'this_class': 'CMessage103',
    'this_size': 0x16,
    'members': ('field_C', 'm_idPlayer', 'm_nCharacterPortraitSlotNumber'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x16)
    a1 = blk_alloc(4)
    aid = blk_alloc(4)
    ap = blk_alloc(4)
    ac = blk_alloc(4)
    at = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x16,
                [('a1', a1, 4, 'val'), ('idPlayer', aid, 4, 'val'),
                 ('nPortrait', ap, 4, 'val'), ('caller', ac, 4, 'val'),
                 ('target', at, 4, 'val')])
    m.set_arg('a1', 0, struct.pack('<I', inp['a1']))
    m.set_arg('idPlayer', 0, struct.pack('<I', inp['idPlayer']))
    m.set_arg('nPortrait', 0, struct.pack('<i', inp['nPortrait']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    'set1-distinct': dict(a1=1, idPlayer=1001, nPortrait=2, caller=2001, target=2002),
    'set2-zero': dict(a1=0, idPlayer=0, nPortrait=0, caller=0, target=0),
    'set3-negative': dict(a1=1, idPlayer=0xFFFFFFFF, nPortrait=-1, caller=-1, target=-2),
    'set4-extremes': dict(a1=1, idPlayer=0x7FFFFFFF, nPortrait=0x7FFFFFFE,
                          caller=0x7FFFFFFF, target=-0x80000000),
    # BOOLEAN high-word garbage: only the low byte may land in field_C
    'set5-width-garbage': dict(a1=0x100, idPlayer=5, nPortrait=3, caller=6, target=7),
}
