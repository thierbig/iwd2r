"""0x453490 CMessageSaveGame::CMessageSaveGame(strRef, caller, target).

Pure field-store ctor, no calls (exe 0x453490..0x4534AD):
    [eax+8]  = arg2   (m_sourceId = caller, inlined CMessage base ctor)
    [eax+4]  = arg3   (m_targetId = target)
    [eax]    = 0x84888C (vtable)
    [eax+0xC] = arg1  (m_strRef, src/CMessage.h:1836)
    ret 0xC
Ours is CMessage(caller, target) plus the m_strRef store; MSVC stores the
vptr first, so write ORDER diverges on the vtable store and the verdict
rides on final state.  vptr_norm: the vtable value is per-image.

Clone of the c4f6b80 CMessage95-ctor shape.
"""

import struct

CASE = {
    'name': 'CMessageSaveGame::CMessageSaveGame',
    'short': 'CMessageSaveGame-ctor',
    'exe': 0x453490,
    'ours': 'CMessageSaveGame::CMessageSaveGame',
    'convention': 'thiscall',
    'this_class': 'CMessageSaveGame',
    'this_size': 0x10,
    'members': ('m_strRef',),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    a3 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('strRef', a1, 4, 'val'), ('caller', a2, 4, 'val'),
                 ('target', a3, 4, 'val')])
    m.set_arg('strRef', 0, struct.pack('<I', inp['strRef']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    # ordinary in-game strref + ids
    'set1-normal': dict(strRef=0x12345678, caller=1001, target=1002),
    # all zero
    'set2-zero': dict(strRef=0, caller=0, target=0),
    # negative ids, strref high-bit
    'set3-negative': dict(strRef=0xABCD0000, caller=-1, target=-1),
    # extremes
    'set4-extremes': dict(strRef=0xFFFFFFFF, caller=0x7FFFFFFF,
                          target=-0x7FFFFFF8),
}
