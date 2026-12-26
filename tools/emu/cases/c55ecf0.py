"""0x55ECF0 IcewindCGameEffectPrayer::OnRemove(this, CGameSprite*).

The sound EFF_E03.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x55ECF0, 'IcewindCGameEffectPrayer',
              name='OnRemove', sig='UAEXPAVCGameSprite@@@Z', returns='void')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))
