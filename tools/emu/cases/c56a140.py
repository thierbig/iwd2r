"""0x56A140 IcewindCGameEffectProtectionFromElements::ApplyEffect(this, CGameSprite*).

Text 8842; once: spell state, icon 93, three colours, +15 fire, cold, electricity and acid.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56A140, 'IcewindCGameEffectProtectionFromElements')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
