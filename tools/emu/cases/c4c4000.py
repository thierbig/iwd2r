"""0x4C4000 CGameEffect::Immobilize(this, CGameSprite*).

The move scale becomes 0; the first application drops the path by message.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C4000, 'CGameEffect', name='Immobilize', sig='QAEXPAVCGameSprite@@@Z', returns='void')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0, 1))
