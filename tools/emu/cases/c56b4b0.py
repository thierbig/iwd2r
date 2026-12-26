"""0x56B4B0 IcewindCGameEffectAlicornLanceGlow::ApplyEffect(this, CGameSprite*).

Text 21646; once: spell state, -2 armor class, a colour glow (which runs for real).

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56B4B0, 'IcewindCGameEffectAlicornLanceGlow')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
