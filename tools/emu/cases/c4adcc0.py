"""0x4ADCC0 CGameEffectDefrost::ApplyEffect(this, CGameSprite*).

A frozen creature thaws with one hit point and its own type.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4ADCC0, 'CGameEffectDefrost')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
