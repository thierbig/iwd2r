"""0x4BDA60 CGameEffectDispelSanctuary::ApplyEffect(this, CGameSprite*).

The effect goes from both lists.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BDA60, 'CGameEffectDispelSanctuary')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))
