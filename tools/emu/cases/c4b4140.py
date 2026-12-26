"""0x4B4140 CGameEffectCastingFailure::ApplyEffect(this, CGameSprite*).

Flags 0 arcane, 1 divine, 2 both.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B4140, 'CGameEffectCastingFailure')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 1, 2, 3), amounts=(5, -20, 70000), durations=(1,), secondary=(1,), state=('clear',))
