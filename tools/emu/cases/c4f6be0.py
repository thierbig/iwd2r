"""0x4F6BE0 CMessageFloatText::ctor(caller, target, strRef, bSpell).

Row-14 shape with FOUR args in the less common order: caller and
target come FIRST (exe stores param_1 -> +8 = m_sourceId, param_2 ->
+4 = m_targetId), then param_3 -> +0xC (m_strRef, dword STRREF) and
param_4 -> +0x10 as a ONE-BYTE store (m_bSpell, BOOLEAN)
(docs/evidence/4F6BE0.md, vtable 0x848724, Callees None).  Ours
(src/CMessage.cpp:23988) identical: declaration
(caller, target, strRef, bSpell), members m_strRef@0xC / m_bSpell@0x10
-> this_size 0x14, identity map (m_targetId 0x4 / m_sourceId 0x8).
Bytes +0x11..+0x13 stay zero in both images.  Args are plain 'val'
cells in declaration order; no stubs -- the whole 0x14-byte this block
is compared bytewise in final_state.  vptr_norm on, returns 'ptr'.
Expected 'EQUAL(state,layout)'.

Sets: typical STRREF, all-zero, extremes (0xFFFFFFFF STRREF / 0xFF
byte).
"""

import struct

CASE = {
    'name': 'CMessageFloatText::CMessageFloatText',
    'short': 'CMsgFloatText::ctor',
    'exe': 0x4F6BE0,
    'ours': 'CMessageFloatText::CMessageFloatText',
    'convention': 'thiscall',
    'this_class': 'CMessageFloatText',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sourceId', 'm_strRef', 'm_bSpell'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    args = {}
    for name in ('caller', 'target', 'strRef', 'bSpell'):
        args[name] = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [(n, args[n], 4, 'val')
                 for n in ('caller', 'target', 'strRef', 'bSpell')])
    for name in ('caller', 'target', 'strRef', 'bSpell'):
        m.set_arg(name, 0, struct.pack('<I', inp[name] & 0xFFFFFFFF))
    return m


SETS = {
    'set1-typical': dict(caller=0x111, target=0x222, strRef=0x00030004,
                         bSpell=1),
    'set2-zero': dict(caller=0, target=0, strRef=0, bSpell=0),
    'set3-extremes': dict(caller=-2147483648, target=2147483647,
                          strRef=0xFFFFFFFF, bSpell=0xFF),
}
