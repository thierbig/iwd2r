"""0x565C20 IcewindCGameEffectRemoveAllOfType::ApplyEffect(this, CGameSprite*).

The effect number in the flags goes from both lists; for poison icon 6 too.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x565C20, 'IcewindCGameEffectRemoveAllOfType')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 24, 25, 26, 0x10019), amounts=(5,), durations=(1,), secondary=(0,), state=('clear',))
