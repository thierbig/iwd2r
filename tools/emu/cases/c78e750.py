"""0x78e750 CGameAnimationType::SetColorEffectAll(this) -- empty virtual stub.

Evidence docs/evidence/78E750.md: exe `ret 0xc` (3 B; three arguments: BYTE effectType, COLORREF tintColor, BYTE periodLength) -- a bare return with no
memory traffic and no calls: the base virtual does nothing.  Ghidra labels the folded byte CChitin::OnMultiplayerSessionOpen (`ret 0xc`); the row is the base CGameAnimationType::SetColorEffectAll stub and our side uses that symbol.  (Our source marks the base CalculateFxRect `// 0x78E750` too -- both are bare empty bodies folded at this byte.)  Ours (src/CGameAnimationType.cpp, `// 0x78e750`) is the matching
empty body with the same stack pop.  Both sides: no writes, no calls, no EAX
contract -- returns 'void'; one set, nothing seeded.
"""

CASE = {
    'name': 'CGameAnimationType::SetColorEffectAll',
    'short': 'CGameAnimationType::SetColorEffectAll',
    'exe': 0x78e750,
    'ours': ('map', '?SetColorEffectAll@CGameAnimationType@@UAEXEIE@Z'),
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
