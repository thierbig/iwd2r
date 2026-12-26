"""0x568C10 IcewindCGameEffectEnfeeblement::ApplyEffect(this, CGameSprite*).

Text 7924 and the roll 1d6 + half the level (5 above 11); once: spell state, icon 90, -15 strength, not under 1.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x568C10, 'IcewindCGameEffectEnfeeblement')
STR = 0x54              # m_nSTR in the derived stats
build = t.builder(CASE)

SETS = {
    f'{n}-lev{v}-str{q}': {**s, 'eff': {**s['eff'], 'm_casterLevel': v, 'm_done': 0}, 'spr': {**s['spr'], ('derived', STR, 2): q}}
    for v in (0, 1, 10, 11, 12, 30, 200) for q in (15, 16, 17, 40)
    for n, s in t.grid(flags=(0,), amounts=(5,), durations=(1,), state=('clear',)).items()
}
