"""0x567500 IcewindCGameEffectProtectionFromEvil::ApplyEffect(this, CGameSprite*).

Text 14769; once: spell state, icon 9, immunity to charm, +2 armor class and saves.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x567500, 'IcewindCGameEffectProtectionFromEvil')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), eff=dict(m_done=0))
