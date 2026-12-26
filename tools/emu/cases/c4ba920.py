"""0x4BA920 CGameEffectConfusion::ApplyEffect(this, CGameSprite*).

Text 14782, icon 3, confused; a permanent one is in the header, stops the actions and ends.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BA920, 'CGameEffectConfusion')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
