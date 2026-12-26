"""0x55EB80 IcewindCGameEffectRighteousWrathOfFaithful::OnRemove(this, CGameSprite*).

Fatigue 8 and the sound EFF_E01.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x55EB80, 'IcewindCGameEffectRighteousWrathOfFaithful',
              name='OnRemove', sig='UAEXPAVCGameSprite@@@Z', returns='void')
build = t.builder(CASE)

SETS = t.grid(amounts=(5,), durations=(1,), secondary=(0,))
