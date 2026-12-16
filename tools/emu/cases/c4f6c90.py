"""0x4F6C90 CMessageChapterDone::CMessageChapterDone(caller, target).

Pure field-store ctor, no calls (exe 0x4F6C90..0x4F6CA6, docs/evidence/
4F6C90.md): [eax+8] = arg1 (m_sourceId = caller), [eax+4] = arg2
(m_targetId = target), [eax] = 0x84D3B4 (vtable), ret 8.  The class adds
no members beyond the CMessage base (0xC bytes) -- the case pins the two
id stores via the this-region diff, no member handles needed.
vptr_norm: the vtable value is per-image.  Clone of the c4f6b80 shape
minus the derived-member stores.
"""

import struct

CASE = {
    'name': 'CMessageChapterDone::CMessageChapterDone',
    'short': 'CMessageChapterDone-ctor',
    'exe': 0x4F6C90,
    'ours': 'CMessageChapterDone::CMessageChapterDone',
    'convention': 'thiscall',
    'this_class': 'CMessageChapterDone',
    'this_size': 0xC,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xC)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC,
                [('caller', a1, 4, 'val'), ('target', a2, 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    return m


SETS = {
    # ordinary in-game ids
    'set1-normal': dict(caller=1001, target=1002),
    # all zero
    'set2-zero': dict(caller=0, target=0),
    # -1 broadcast-style ids
    'set3-negative': dict(caller=-1, target=-1),
    # extremes
    'set4-extremes': dict(caller=0x7FFFFFFF, target=-0x80000000),
}
