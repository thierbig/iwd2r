"""0x56A090 IcewindCGameEffectStormShell::ApplyEffect(this, CGameSprite*).

Text 8830; once: spell state, icon 105, visual effect, +15 fire, cold and electricity.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56A090, 'IcewindCGameEffectStormShell')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
