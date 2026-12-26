"""0x4B4B00 CGameEffectInfravision::ApplyEffect(this, CGameSprite*).

The state; a permanent one is in the header and ends.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B4B00, 'CGameEffectInfravision')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
