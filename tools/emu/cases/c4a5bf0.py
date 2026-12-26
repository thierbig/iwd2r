"""0x4A5BF0 CGameEffectBarbarianRage::ApplyEffect(this, CGameSprite*).

Arcane and divine spells and ten buttons are disabled.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A5BF0, 'CGameEffectBarbarianRage')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))
