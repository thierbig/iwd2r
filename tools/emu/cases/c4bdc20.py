"""0x4BDC20 CGameEffectRemoveIntoxication::ApplyEffect(this, CGameSprite*).

The state (or value) goes from both stats; the effect and icon 5 go from both lists.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BDC20, 'CGameEffectRemoveIntoxication')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))
