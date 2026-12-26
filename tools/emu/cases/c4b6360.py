"""0x4B6360 CGameEffectSetAIScript::OnRemove(this, CGameSprite*).

An empty script takes the level in the flags.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B6360, 'CGameEffectSetAIScript',
              name='OnRemove', sig='UAEXPAVCGameSprite@@@Z', returns='void')
build = t.builder(CASE)

SETS = t.grid(flags=(0, 5), amounts=(5,), durations=(1,), secondary=(1,), state=('clear',))
