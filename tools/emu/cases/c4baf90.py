"""0x4BAF90 IcewindCGameEffectEnfeeblement::OnRemove(this, CGameSprite*).

The sound EFF_E04.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BAF90, 'IcewindCGameEffectEnfeeblement',
              name='OnRemove', sig='UAEXPAVCGameSprite@@@Z', returns='void')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))
