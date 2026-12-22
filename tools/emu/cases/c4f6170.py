"""0x4F6170 CMessage51::CMessage51(caller, target) [thiscall].

Bare 2-slot ctor, NO SEH frame: `mov edx,[esp+8] / mov ecx,[esp+4]` --
caller -> +0x8, target -> +0x4 (0x4f617c/0x4f617f) -- derived vptr
0x84d2b8 (0x4f6181), `mov [eax+0x14],0` (m_pSearchRequest = NULL,
0x4f6186), `mov cl,[0x84ebe6] / mov [eax+0x18],cl` (m_frontList from
the exe's static byte = 0x00 in the image; ours writes the constant
CGameObject::LIST_FRONT = 0), ret 8.  No stubs: ours calls the real
??0CMessage@@QAE@HH@Z base ctor (compiler traffic, vptr_norm).

DELIBERATE DEVIATION (kept, not compared): the exe leaves m_ptTarget
(+0xC/+0x10) uninitialized; ours' CPoint default ctor zeroes it (NOTE
comment at src/CMessage.cpp:18942 -- every reader writes the point
first).  The case pre-seeds +0xC/+0x10 to 0 on BOTH sides so the final
states converge; ours' two extra stores then show up only in the write
sequence, which EQUAL(state) absorbs.  Nothing else is shimmed: +0x18
compares the exe's live .data byte against ours' constant (both 0).

Sets: plain / zero / extreme caller+target edge values (the only
inputs; ret 8 means both slots are always consumed).
"""

import struct

CASE = {
    'name': 'CMessage51::CMessage51',
    'short': 'CMessage51 ctor: caller/target + NULL request + frontList',
    'exe': 0x4F6170,
    'ours': 'CMessage51::CMessage51',
    'convention': 'thiscall',
    'this_class': 'CMessage51',
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cblk = blk_alloc(4)
    tblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('caller', cblk, 4, 'val'), ('target', tblk, 4, 'val')])
    m.uc.mem_write(cblk, struct.pack('<I', inp['caller'] & 0xFFFFFFFF))
    m.uc.mem_write(tblk, struct.pack('<I', inp['target'] & 0xFFFFFFFF))
    # deviation shim: seed the exe-uninitialized m_ptTarget to 0 on both
    # sides (see module docstring); everything else starts zeroed by the
    # block allocator.
    m.uc.mem_write(this + 0xC, struct.pack('<II', 0, 0))
    return m


SETS = {
    'set1-plain':   dict(caller=0x13579BDF, target=0x2468ACE0),
    'set2-zero':    dict(caller=0, target=0),
    'set3-extreme': dict(caller=0xFFFFFFFF, target=0x80000000),
}
