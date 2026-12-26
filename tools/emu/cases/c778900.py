"""0x778900 CGameAnimationType::SetColorRange(this) -- empty virtual stub.

Evidence docs/evidence/778900.md: exe `ret 8` (3 B; two BYTE arguments) -- a bare return with no
memory traffic and no calls: the base virtual does nothing.  Ghidra labels the folded byte CBaldurEngine::UpdateContainerStatus (the same `ret 8` bytes); the row is the base CGameAnimationType::SetColorRange stub and our side uses that symbol.  Ours (src/CGameAnimationType.cpp, `// 0x778900`) is the matching
empty body with the same stack pop.  Both sides: no writes, no calls, no EAX
contract -- returns 'void'; one set, nothing seeded.
"""

CASE = {
    'name': 'CGameAnimationType::SetColorRange',
    'short': 'CGameAnimationType::SetColorRange',
    'exe': 0x778900,
    'ours': ('map', '?SetColorRange@CGameAnimationType@@UAEXEE@Z'),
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
