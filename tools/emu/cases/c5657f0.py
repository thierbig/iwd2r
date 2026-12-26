"""0x5657F0 IcewindCGameEffectEyeOfVenom::ApplyEffect(this, CGameSprite*).

The first application gives the Eye ability; the spell state each time.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x5657F0, 'IcewindCGameEffectEyeOfVenom')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
