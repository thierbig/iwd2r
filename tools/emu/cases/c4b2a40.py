"""0x4B2A40 CGameEffectVocalize::ApplyEffect(this, CGameSprite*).

Text 14776, spell state 140 (0x4B2AB8), icon 139.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B2A40, 'CGameEffectVocalize')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
