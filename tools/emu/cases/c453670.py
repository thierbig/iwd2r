"""0x453670 CMessageToggleInterface::CMessageToggleInterface(bHide, caller,
target).

Pure field-store ctor, no calls (exe 0x453670, evidence 453670.md):
    [eax+8]    = caller (m_sourceId, inlined CMessage base ctor)
    [eax+4]    = target (m_targetId)
    [eax]      = vtable 0x848918 (vptr_norm: per-image value)
    [eax+0xC]b = bHide   (m_bHide)
Ours is CMessage(caller, target) plus the m_bHide store
(src/CMessage.cpp:28640).  Clone of the c453490 CMessageSaveGame-ctor shape.
"""

import struct

CASE = {
    'name': 'CMessageToggleInterface::CMessageToggleInterface',
    'short': 'CMessageToggleInterface-ctor',
    'exe': 0x453670,
    'ours': 'CMessageToggleInterface::CMessageToggleInterface',
    'convention': 'thiscall',
    'this_class': 'CMessageToggleInterface',
    'this_size': 0x10,
    'members': ('m_bHide',),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}

ARG_NAMES = ('bHide', 'caller', 'target')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    args = {k: blk_alloc(4) for k in ARG_NAMES}
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [(k, args[k], 4, 'val') for k in ARG_NAMES])
    for k in ARG_NAMES:
        m.set_arg(k, 0, struct.pack('<I', inp[k] & 0xFFFFFFFF))
    return m


SETS = {
    # hide + show, the two real arms
    'set1-normal': dict(bHide=1, caller=1001, target=1002),
    'set2-show': dict(bHide=0, caller=0, target=0),
    # byte edges: non-boolean value, negative stack word
    'set3-byte-edges': dict(bHide=2, caller=-1, target=-1),
    # extremes
    'set4-extremes': dict(bHide=0xFF, caller=0x7FFFFFFF, target=0x80000000),
}
