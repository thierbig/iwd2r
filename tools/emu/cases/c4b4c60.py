"""0x4B4C60 CGameEffectNonDetection::ApplyEffect(this, CGameSprite*).

The state; a permanent one is in the header and ends.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B4C60, 'CGameEffectNonDetection')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
