"""0x4BDE20 CGameEffectDamageVisualEffect::ApplyEffect(this, CGameSprite*).

Flags 1..10 start one of the hit sprites; the effect is kept.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BDE20, 'CGameEffectDamageVisualEffect')
build = t.builder(CASE)

SETS = t.grid(flags=tuple(range(12)), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',))
