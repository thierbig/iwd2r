"""0x4AF500 CGameEffectPanic::ApplyEffect(this, CGameSprite*).

Text 14007, icon 36, panic; flags 1 also stuns; a permanent one is in the header and ends.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4AF500, 'CGameEffectPanic')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
