"""0x565590 IcewindCGameEffectRemoveConfusion::ApplyEffect(this, CGameSprite*).

The state goes from both stats; the effect and icon 3 go from both lists.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x565590, 'IcewindCGameEffectRemoveConfusion')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))
