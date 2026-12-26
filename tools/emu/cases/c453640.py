"""0x453640 CMessage92::CMessage92(caller, target, a3).

Pure field-store ctor, no calls (exe 0x453640, evidence 453640.md):
    [eax+8]   = param_1 (caller -> m_sourceId, inlined CMessage base ctor)
    [eax+4]   = param_2 (target -> m_targetId)
    [eax]     = vtable 0x8488FC (vptr_norm: per-image value)
    [eax+0xC] = param_3 (field_C)
Ours is CMessage(caller, target) plus the field_C store
(src/CMessage.cpp:24121).  Clone of the c453490 CMessageSaveGame-ctor shape.
"""

import struct

CASE = {
    'name': 'CMessage92::CMessage92',
    'short': 'CMessage92-ctor',
    'exe': 0x453640,
    'ours': 'CMessage92::CMessage92',
    'convention': 'thiscall',
    'this_class': 'CMessage92',
    'this_size': 0x10,
    'members': ('field_C',),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}

ARG_NAMES = ('caller', 'target', 'a3')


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
    # ordinary in-game ids
    'set1-normal': dict(caller=1001, target=1002, a3=7),
    # all zero
    'set2-zero': dict(caller=0, target=0, a3=0),
    # negative ids / payload
    'set3-negative': dict(caller=-1, target=-1, a3=-1),
    # extremes
    'set4-extremes': dict(caller=0x7FFFFFFF, target=0x80000000,
                          a3=0xDEADBEEF),
}
