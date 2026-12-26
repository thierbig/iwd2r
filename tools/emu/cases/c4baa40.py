"""0x4BAA40 CGameEffectNon_CumulativeAid::ApplyEffect(this, CGameSprite*).

Text 14122; once: icon 57, colour, +1 damage, attack and saves, +8 hit points.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BAA40, 'CGameEffectNon_CumulativeAid')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
