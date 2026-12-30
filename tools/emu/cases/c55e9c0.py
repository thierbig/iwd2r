"""0x55E9C0 IcewindCGameEffectRighteousWrathOfFaithful::ApplyEffect(this, CGameSprite*).

Flags 0 (ally): +1 attack and saves, +8 maximum hit points, no damage bonus.
Flags 1 (ally of the same alignment): +2 to damage, attack and saves, +8
maximum hit points, one more attack below 5.  Current hit points +8 on the
first pass.

Both blocks (effect, sprite) have the exe's layout in ours, so every byte the
handler stores is compared (effect_fixture.py).

Deciding sets: icon-present flips the exe's Find stub (0x7fb41a) to 1 while
ours decides by a planted CPortraitIconList node (fx.plant_list at 0x7130
holding 67) -- both sides must skip AddTail and still fire the inlined
UpdateCharacterStatus portrait call (0x55eb02-0x55eb1e, ours un-inlined helper
0x4C42A0).  attack-neg plants 0xFF85 in m_nNumberOfAttacks (derived 0x1A) to
prove the signed WORD compare (exe 0x55eaa1 cmp ax,5 / 0x55eaa5 jge; ours
SHORT < 5): -123 < 5, both sides increment.
"""
import effect_fixture as fx

CASE = fx.case(0x55E9C0, 'IcewindCGameEffectRighteousWrathOfFaithful', ('assert', 'icon', 'color'))


def build(side, inp, pe, addrs, ctx):
    m = fx.build(CASE, side, inp, pe, addrs)
    if inp.get('icon_present'):
        fx.plant_list(m, 'pSprite', fx.SPRITE_ICONS, [(m._bump(0xC), 67)])
        if side == 'orig':
            m.stubs[addrs['Find_orig']]['default'] = {'ret': 1}
    return m


SETS = {
    'set1-good': dict(eff=dict(m_dwFlags=0)),
    'set2-bad': dict(eff=dict(m_dwFlags=1)),
    'set3-other': dict(eff=dict(m_dwFlags=2)),
    'set4-good-first': dict(eff=dict(m_dwFlags=0, m_secondaryType=1)),
    'set5-bad-first': dict(eff=dict(m_dwFlags=1, m_secondaryType=1)),
    'set6-already': dict(eff=dict(m_dwFlags=0), clear_bits=False),
    'set7-attacks': dict(eff=dict(m_dwFlags=1), spr={('derived', 0x1A, 2): 5}),
    'set8-few-attacks': dict(eff=dict(m_dwFlags=1), spr={('derived', 0x1A, 2): 4}),
    'icon-present': dict(eff=dict(m_dwFlags=0), icon_present=True),
    'attack-neg': dict(eff=dict(m_dwFlags=1), spr={('derived', 0x1A, 2): 0xFF85}),
}
