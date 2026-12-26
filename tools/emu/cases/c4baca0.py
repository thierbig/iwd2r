"""0x4BACA0 CGameEffectNon_CumulativeChant::ApplyEffect(this, CGameSprite*).

Flags 0 good chant (icon 18, +1), 1 bad chant (icon 35, -1): damage, attack and the saves.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BACA0, 'CGameEffectNon_CumulativeChant')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 1, 2), amounts=(5,), durations=(1,), secondary=(1,))
