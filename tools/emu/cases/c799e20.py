"""0x799e20 CGameAnimationType::GetAnimationPalette(this) -- constant return.

Evidence docs/evidence/799E20.md: exe `xorl %eax, %eax; ret 4` (5 B).  Ghidra names the folded body CChitin::Is3DSound (same `xor eax,eax; ret 4` bytes); the row is the base CGameAnimationType::GetAnimationPalette stub and our side uses that symbol.  returns 'ptr' compares the NULL pointer.  The argument (BYTE range) is a 4-byte slot popped by ret 4; nothing is read.  Ours (src/CGameAnimationType*.cpp, `// 0x799e20`) returns the
same constant: NULL (0).  No memory reads/writes and no calls; the one
set pins the constant return through the declared EAX width.
returns 'ptr'.
"""

CASE = {
    'name': 'CGameAnimationType::GetAnimationPalette',
    'short': 'CGameAnimationType::GetAnimationPalette',
    'exe': 0x799e20,
    'ours': ('map', '?GetAnimationPalette@CGameAnimationType@@UAEPAVCVidPalette@@E@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-const': dict(),
}
