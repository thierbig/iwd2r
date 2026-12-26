"""0x4AFBF0 CGameEffectPoison::OnRemove(this, CGameSprite*).

Flags 8 leaves a constitution effect behind: amount plus special, by message.
Its resref is not compared: the original leaves it unset.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4AFBF0, 'CGameEffectPoison', name='OnRemove', sig='UAEXPAVCGameSprite@@@Z', returns='void')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 8, 9), amounts=(5, -20), durations=(1,), secondary=(1,), state=('clear',))
