"""0x56ABB0 IcewindCGameEffectBlink::ApplyEffect(this, CGameSprite*).

Spell state and the invisibility visual; icon 130 or, with flags 1, 145.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x56ABB0, 'IcewindCGameEffectBlink')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 1, 2), amounts=(5,))
