"""0x453530 CMessageSetSequence::CMessageSetSequence(sequence, caller, target).

Pure field-store ctor, no calls (exe 0x453530, evidence 453530.md):
    [eax+8]    = caller   (m_sourceId, inlined CMessage base ctor)
    [eax+4]    = target   (m_targetId)
    [eax]      = vtable 0x8488C4 (vptr_norm: per-image value)
    [eax+0xC]b = sequence (m_sequence)
Ours is CMessage(caller, target) plus the m_sequence store
(src/CMessage.cpp:18781).  Clone of the c453490 CMessageSaveGame-ctor shape.
"""

import struct

CASE = {
    'name': 'CMessageSetSequence::CMessageSetSequence',
    'short': 'CMessageSetSequence-ctor',
    'exe': 0x453530,
    'ours': 'CMessageSetSequence::CMessageSetSequence',
    'convention': 'thiscall',
    'this_class': 'CMessageSetSequence',
    'this_size': 0x10,
    'members': ('m_sequence',),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}

ARG_NAMES = ('sequence', 'caller', 'target')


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
    # ordinary animation sequence id
    'set1-normal': dict(sequence=3, caller=1001, target=1002),
    # all zero
    'set2-zero': dict(sequence=0, caller=0, target=0),
    # byte edges: 255, and a stack word the exe reads only the low byte of
    'set3-byte-edges': dict(sequence=0xFF, caller=-1, target=-1),
    # extremes
    'set4-extremes': dict(sequence=0x80, caller=0x7FFFFFFF, target=0x80000000),
}
