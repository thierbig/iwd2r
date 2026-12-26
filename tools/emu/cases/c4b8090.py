"""0x4B8090 CGameEffectHoldCreature::ApplyEffect(this, CGameSprite*).

Text 14102, icon 13, held and helpless.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B8090, 'CGameEffectHoldCreature')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
