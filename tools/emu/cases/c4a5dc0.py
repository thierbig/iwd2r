"""0x4A5DC0 CGameEffectBlur::ApplyEffect(this, CGameSprite*).

Once: blurred, visual effect, icon 109.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A5DC0, 'CGameEffectBlur')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,))
