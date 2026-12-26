"""0x4BAB70 CGameEffectNon_CumulativeBless::ApplyEffect(this, CGameSprite*).

Text 14123 and the removal of Bane on the first application; once: icon 17, colour, +1 attack, +1 morale.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BAB70, 'CGameEffectNon_CumulativeBless')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
