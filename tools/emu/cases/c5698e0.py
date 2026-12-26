"""0x5698E0 IcewindCGameEffectFreeAction::ApplyEffect(this, CGameSprite*).

Text 14794, spell state, icon 19, a colour and six natural immunities, once.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x5698E0, 'IcewindCGameEffectFreeAction')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), eff=dict(m_done=0))
