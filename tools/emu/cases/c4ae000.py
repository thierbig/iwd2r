"""0x4AE000 CGameEffectHaste::ApplyEffect(this, CGameSprite*).

Nothing when hasted already.  Otherwise: with a first application the text and,
when slowed, the removal of Slow; the state, icon 38, one more attack up to 5,
4 armor class, twice the default move scale and a dropped path.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4AE000, 'CGameEffectHaste')
build = t.builder(CASE)

SETS = {
    f'{n}-atk{a}-scale{v}': {**s, 'spr': {**s['spr'], ('derived', 0, 4): g, ('derived', 0x1A, 2): a},
                             'ret': {'GetMoveScale': v}}
    for a in (1, 4, 5, 6) for v in (0, 9) for g in (0, 0x10000, 0x8000)
    for n, s in t.grid(flags=(g,), amounts=(5,), durations=(1,), state=('clear',)).items()
}
