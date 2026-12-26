"""0x49FC40 CGameAnimationTypeMonsterMulti::GetPathSmooth(this).

Evidence docs/evidence/49FC40.md: the folded six-byte body is
`movl $0x1, %eax; ret` -- the ICF-folded TRUE constant shared across dozens of
classes (Ghidra's name for the byte is CBaldurChitin::GetIDSChoosePixelFormat;
IcewindCGameEffectSummon::UsesDice already cites it as slot +0x1C).  Our row
is MonsterMulti::GetPathSmooth: our port (src/CGameAnimationTypeMonsterMulti.cpp
`// 0x49FC40`) is `return TRUE;`, the same constant 1.  One emu case covers
the byte (the folded sibling bodies are literally the same bytes); the Notes
of the evidence file record the new caller.  returns 'u32' pins the full
mov eax,1; no reads, writes or calls; one set.
"""

CASE = {
    'name': 'CGameAnimationTypeMonsterMulti::GetPathSmooth',
    'short': 'MonsterMulti::GetPathSmooth',
    'exe': 0x49FC40,
    'ours': ('map', '?GetPathSmooth@CGameAnimationTypeMonsterMulti@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-true': dict(),
}
