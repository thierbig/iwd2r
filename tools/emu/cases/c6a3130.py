"""0x6a3130 CGameAnimationType::DetectedByInfravision(this) -- constant return.

Evidence docs/evidence/6A3130.md: exe `movb $0x1, %al; ret` (3 B).  Ghidra names the folded byte CGameAnimationType::CanLieDown (our source carries both CanLieDown and DetectedByInfravision at `// 0x6A3130`; both return TRUE and are ICF-folded); the row is DetectedByInfravision and our side uses that symbol.  Both folded bodies return TRUE.  Ours (src/CGameAnimationType*.cpp, `// 0x6a3130`) returns the
same constant: BOOLEAN TRUE (1).  No memory reads/writes and no calls; the one
set pins the constant return through the declared EAX width.
returns 'u8'.
"""

CASE = {
    'name': 'CGameAnimationType::DetectedByInfravision',
    'short': 'CGameAnimationType::DetectedByInfravision',
    'exe': 0x6a3130,
    'ours': ('map', '?DetectedByInfravision@CGameAnimationType@@UAEEXZ'),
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
