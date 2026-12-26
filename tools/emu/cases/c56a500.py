"""0x56A500 IcewindCGameEffectExecutionersEyes::ApplyEffect(this, CGameSprite*).

Once: spell state, icon 120, colour range 8, +4 attack and critical range.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56A500, 'IcewindCGameEffectExecutionersEyes')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
