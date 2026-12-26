"""0x56A910 IcewindCGameEffectEnergyDrain::ApplyEffect(this, CGameSprite*).

Nothing while the creature is being unmarshalled.  Text, state 57, icon 123, the
amount off attack and saves, five hit points a level; at 0 a Death effect.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56A910, 'IcewindCGameEffectEnergyDrain')
build = t.builder(CASE)

SETS = {
    f'{n}-hp{h}-max{x}-load{u}': {**s, 'spr': {**s['spr'], ('base', 0x1C, 2): h, ('derived', 4, 2): x},
                                  'sraw': {0x72B6: (4, u)}}
    for h, x in ((40, 50), (10, 50), (40, 10), (11, 11), (0, 50)) for u in (0, 1)
    for n, s in t.grid(flags=(0,), amounts=(2, 1, -1), durations=(1,)).items()
}
