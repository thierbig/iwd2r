"""0x799e60 CGameAnimationType::SetColorRangeAll(this) -- empty virtual stub.

Evidence docs/evidence/799E60.md: exe `ret 4` (3 B; one BYTE argument) -- a bare return with no
memory traffic and no calls: the base virtual does nothing.  Ghidra labels the folded byte CBaldurEngine::OnPortraitLDblClick (`ret 4`); the row is the base CGameAnimationType::SetColorRangeAll stub and our side uses that symbol.  (Our source also marks the base ChangeDirection/ClearColorEffects `// 0x799E60` -- all bare empty `ret 4` bodies.)  Ours (src/CGameAnimationType.cpp, `// 0x799e60`) is the matching
empty body with the same stack pop.  Both sides: no writes, no calls, no EAX
contract -- returns 'void'; one set, nothing seeded.
"""

CASE = {
    'name': 'CGameAnimationType::SetColorRangeAll',
    'short': 'CGameAnimationType::SetColorRangeAll',
    'exe': 0x799e60,
    'ours': ('map', '?SetColorRangeAll@CGameAnimationType@@UAEXE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    return Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])


SETS = {
    'set1-empty': dict(),
}
