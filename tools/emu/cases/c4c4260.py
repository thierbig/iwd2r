"""0x4C4260 CGameEffect::RemoveAllOfType(this, CGameSprite*).

The effect goes from the equipped and from the timed list, each from its current position on.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C4260, 'CGameEffect', name='RemoveAllOfType',
              sig='QAEXPAVCGameSprite@@GH@Z', returns='void', args=2)
build = t.builder(CASE)

SETS = {f'id{i}-amount{a}': {'eff': {}, 'spr': {}, 'args': [('id', i), ('amount', a)]} for i in (25, 142, 0x10019) for a in (-1, 0, 6)}
