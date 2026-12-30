"""0x5698E0 IcewindCGameEffectFreeAction::ApplyEffect(this, CGameSprite*).

Text 14794, spell state, icon 19, a colour and six natural immunities, once.

Deciding set: icon-present plants icon 19 in m_portraitIcons (fx.plant_list at
0x7130) and flips the exe's Find stub (0x7fb41a) to found -- ours decides by
the planted node through its real un-inlined CGameSprite::AddPortraitIcon; both
sides must skip the AddTail call and still fire the portrait pair
(GetCharacterPortraitNum + UpdatePortrait) and the colour/immunities.

Surroundings and callee records: effect_table.py.
"""
import effect_fixture as fx
import effect_table as t

CASE = t.case(0x5698E0, 'IcewindCGameEffectFreeAction')


def tune(m, inp, addrs):
    if inp.get('icon_present'):
        fx.plant_list(m, 'pSprite', fx.SPRITE_ICONS, [(m._bump(0xC), 19)])


build = t.builder(CASE, tune)

SETS = t.grid(amounts=(5,), eff=dict(m_done=0))
SETS['icon-present'] = dict(eff=dict(m_dwFlags=0, m_done=0),
                            ret={'IconFind': 1}, icon_present=True)
