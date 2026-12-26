"""0x4BBB90 CGameEffectTranslucent::ApplyEffect(this, CGameSprite*).

Flags 0 sets the translucency, 1 fades in, 2 fades out at the speed in the amount.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BBB90, 'CGameEffectTranslucent')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 1, 2, 3), amounts=(5, 300, -1))
