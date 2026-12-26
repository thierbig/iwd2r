"""0x5693B0 IcewindCGameEffectBarkskin::ApplyEffect(this, CGameSprite*).

Text 14785; once: spell state, icon 20, +3 armor class (+4 from level 6, +5 from
level 12), colour range 2.  m_done is 0 on entry.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x5693B0, 'IcewindCGameEffectBarkskin')
build = t.builder(CASE)

SETS = {
    f'{n}-lev{v}': {**s, 'eff': {**s['eff'], 'm_casterLevel': v, 'm_done': 0}}
    for v in (0, 1, 5, 6, 11, 12, 30) for n, s in t.grid(amounts=(5,), durations=(1,)).items()
}
