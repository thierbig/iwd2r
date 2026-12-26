"""0x4C4080 CGameEffect::AddSlowEffect(this, CGameSprite*).

Slowed: Haste is removed from both lists, then state, -2 to armor class, attack,
reflex save and the damage bonus, one attack less above 2, half the default move
scale, icon 41.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C4080, 'CGameEffect', name='AddSlowEffect', sig='QAEXPAVCGameSprite@@@Z', returns='void')
build = t.builder(CASE)

SETS = {
    f'{n}-atk{a}-scale{v}': {**s, 'spr': {**s['spr'], ('derived', 0, 4): g, ('derived', 0x1A, 2): a},
                             'ret': {'GetMoveScale': v}}
    for a in (2, 3, 5, -1) for v in (0, 9) for g in (0, 0x8000)
    for n, s in t.grid(flags=(g,), amounts=(5,), durations=(1,), state=('clear',)).items()
}
