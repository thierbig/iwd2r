"""0x4B2810 CGameEffectUnstun::ApplyEffect(this, CGameSprite*).

The state (or value) goes from both stats; the effect and icon 44 go from both lists.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B2810, 'CGameEffectUnstun')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))
