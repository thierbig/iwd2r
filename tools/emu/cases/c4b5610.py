"""0x4B5610 CGameEffectFeebleMindedness::ApplyEffect(this, CGameSprite*).

Text 14407, feebleminded, icon 54, intelligence 3.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B5610, 'CGameEffectFeebleMindedness')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
