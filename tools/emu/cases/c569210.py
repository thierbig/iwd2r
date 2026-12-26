"""0x569210 IcewindCGameEffectHolyPower::ApplyEffect(this, CGameSprite*).

Text 1315; once: spell state, icon 86, colour, +4 damage.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x569210, 'IcewindCGameEffectHolyPower')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), eff=dict(m_done=0))
