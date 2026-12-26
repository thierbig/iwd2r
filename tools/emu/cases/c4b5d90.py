"""0x4B5D90 CGameEffectDisease::sub_4B5D90(this, CGameSprite*).

Slowed (for real), and one point of damage each round from the start of the
disease until its end.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B5D90, 'CGameEffectDisease', name='sub_4B5D90', sig='QAEXPAVCGameSprite@@@Z', returns='void')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(0, 1, 0x1000), state=('clear',))
