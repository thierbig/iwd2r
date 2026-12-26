"""0x4C3E20 CGameEffectHeroicInspiration::ApplyEffect(this, CGameSprite*).

At half the hit points or less: icon 138 and +1 to attack, damage and saves; above, sound EFF_E05 and the end.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C3E20, 'CGameEffectHeroicInspiration')
build = t.builder(CASE)

SETS = {
    f'{n}-hp{h}-max{x}': {**s, 'spr': {**s['spr'], ('base', 0x1C, 2): h, ('base', 0x1E, 2): x}}
    for h, x in ((10, 20), (11, 20), (10, 21), (11, 21), (-1, 0), (1, 1), (0x7FFF, 0xFFFE))
    for n, s in t.grid(flags=(0,), amounts=(5,), durations=(1,), state=('clear',)).items()
}
