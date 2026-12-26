"""0x4B6130 CGameEffectDeafness::ApplyEffect(this, CGameSprite*).

Spell state, text 14073, icon 83.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B6130, 'CGameEffectDeafness')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
