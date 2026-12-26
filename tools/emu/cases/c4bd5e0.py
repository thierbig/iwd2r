"""0x4BD5E0 CGameEffectSanctuary::ApplyEffect(this, CGameSprite*).

Visual effect 0 (bit 0 of sprite+0xA2C, 0x4BD5E5), spell state 20, icon 91.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BD5E0, 'CGameEffectSanctuary')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
