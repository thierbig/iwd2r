"""0x4B4B40 CGameEffectInfravisionOff::ApplyEffect(this, CGameSprite*).

The state goes from both stats, the effect from both lists.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B4B40, 'CGameEffectInfravisionOff')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))
