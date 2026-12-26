"""0x6a3c70 CGameAnimationTypeFlying::GetListType(this) -- constant return.

Evidence docs/evidence/6A3C70.md: exe `movb $0x2, %al; ret` (3 B).  The flight list-type constant is 2; Ours returns CGAMEOBJECT_LIST_FLIGHT.  Ours (src/CGameAnimationType*.cpp, `// 0x6a3c70`) returns the
same constant: BYTE 2 (CGAMEOBJECT_LIST_FLIGHT).  No memory reads/writes and no calls; the one
set pins the constant return through the declared EAX width.
returns 'u8'.
"""

CASE = {
    'name': 'CGameAnimationTypeFlying::GetListType',
    'short': 'CGameAnimationTypeFlying::GetListType',
    'exe': 0x6a3c70,
    'ours': ('map', '?GetListType@CGameAnimationTypeFlying@@UAEEXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-const': dict(),
}
