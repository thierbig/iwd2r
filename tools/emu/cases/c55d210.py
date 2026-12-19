"""0x55d210 CGameAnimationType::GetCurrentFrame(this) -- constant return.

Evidence docs/evidence/55D210.md: exe `orw $0xffff, %ax; ret` (5 B; the OR leaves the upper EAX bits as residue, so u16 masks AX to 0xFFFF).  The base virtual returns -1 for classes without a current frame.  Ours (src/CGameAnimationType*.cpp, `// 0x55d210`) returns the
same constant: SHORT -1.  No memory reads/writes and no calls; the one
set pins the constant return through the declared EAX width.
returns 'u16'.
"""

CASE = {
    'name': 'CGameAnimationType::GetCurrentFrame',
    'short': 'CGameAnimationType::GetCurrentFrame',
    'exe': 0x55d210,
    'ours': ('map', '?GetCurrentFrame@CGameAnimationType@@UAEFXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-const': dict(),
}
