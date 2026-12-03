"""0x4A51D0 CGameEffect::OnRemove(this, CGameSprite* pSprite) -- the base
effect removal hook.

Evidence docs/evidence/4A51D0.md: empty body, `ret 4` -- the base class
does nothing on removal; only derived effects (e.g. TurnUndead 0x566070)
clear state.  Ours (src/CGameEffect.cpp, base OnRemove) is the matching
empty body.  pSprite is passed as a 'ref' block (its address is the
pushed dword) but neither side dereferences it -- a caller-context
sprite pointer under a real apply.  returns 'void'; one set.
"""

CASE = {
    'name': 'CGameEffect::OnRemove',
    'short': 'CGameEffect::OnRemove',
    'exe': 0x4A51D0,
    'ours': '?OnRemove@CGameEffect@@UAEXPAVCGameSprite@@@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x120)
    sprite = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x120,
                [('pSprite', sprite, 0x10, 'ref')])
    return m


SETS = {
    'set1-empty': dict(),
}
