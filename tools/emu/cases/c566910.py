"""0x566910 IcewindCGameEffectSetSpellState::ApplyEffect(this, CGameSprite*).

The spell state in the flags.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x566910, 'IcewindCGameEffectSetSpellState')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 31, 32, 100, 255), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',))
