"""0x55d170 CGameAnimationType::Render(this) -- empty virtual stub.

Evidence docs/evidence/55D170.md: exe `ret 0x34` (3 B; 13 stack arguments) -- a bare return with no
memory traffic and no calls: the base virtual does nothing.  The base Render is the only Render that is a bare ret (the three REPLAY rows are derived Render bodies); the 13-argument frame is popped untouched.  Ours (src/CGameAnimationType.cpp, `// 0x55d170`) is the matching
empty body with the same stack pop.  Both sides: no writes, no calls, no EAX
contract -- returns 'void'; one set, nothing seeded.
"""

CASE = {
    'name': 'CGameAnimationType::Render',
    'short': 'CGameAnimationType::Render',
    'exe': 0x55d170,
    'ours': ('map', '?Render@CGameAnimationType@@UAEXPAVCInfinity@@PAVCVidMode@@HABVCRect@@ABVCPoint@@3II2HHHE@Z'),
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
