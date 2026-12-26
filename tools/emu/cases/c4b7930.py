"""0x4B7930 CGameEffectDurationCasting::ApplyEffect(this, CGameSprite*).

Flags 0 the arcane, 1 the divine spell duration.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B7930, 'CGameEffectDurationCasting')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 1, 2), amounts=(5, 150, 300, -1), durations=(1,), secondary=(1,), state=('clear',))
