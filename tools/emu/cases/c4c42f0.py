"""0x4C42F0 CGameEffect::SetSpellState(this, CGameSprite*).

Sets one spell state.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C42F0, 'CGameEffect', name='SetSpellState',
              sig='QAEXPAVCGameSprite@@I@Z', returns='void', args=1)
build = t.builder(CASE)

SETS = {f'state{i}': {'eff': {}, 'spr': {}, 'args': [('state', i)]} for i in (0, 31, 32, 100, 179, 255)}
