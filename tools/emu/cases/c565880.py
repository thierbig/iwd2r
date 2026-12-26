"""0x565880 IcewindCGameEffectEyeOfSpirit::ApplyEffect(this, CGameSprite*).

The first application gives the Eye ability; the spell state each time.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x565880, 'IcewindCGameEffectEyeOfSpirit')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
