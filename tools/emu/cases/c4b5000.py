"""0x4B5000 CGameEffectAIChange::ApplyEffect(this, CGameSprite*).

Flags name the field of the object types to change (0 enemy-ally .. 6 alignment).
The start type is rebuilt from the LIVE one (0x4B5091 pushes the live type a
second time) and stored even by a timed effect.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B5000, 'CGameEffectAIChange')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 1, 2, 3, 4, 5, 6, 7), amounts=(5, 0x1FE), secondary=(1,), state=('clear',))
