"""0x565A30 IcewindCGameEffectRemoveSevenEyes::ApplyEffect(this, CGameSprite*).

Removes the seven Eye abilities by name and ends.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x565A30, 'IcewindCGameEffectRemoveSevenEyes')
build = t.builder(CASE)

SETS = t.grid(flags=(0,), amounts=(5,), durations=(1,), secondary=(0,), state=('clear',))
