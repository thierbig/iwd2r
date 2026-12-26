"""0x569320 IcewindCGameEffectOtilukesResilientSphere::ApplyEffect(this, CGameSprite*).

Text 4732, icon 100, held and helpless, visual effect, spell state.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x569320, 'IcewindCGameEffectOtilukesResilientSphere')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
