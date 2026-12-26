"""0x4C3F30 CGameEffect::sub_4C3F30(this, CGameSprite*).

Raises the generic armor class bonus to the value.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C3F30, 'CGameEffect', name='sub_4C3F30',
              sig='QAEXPAVCGameSprite@@H@Z', returns='void', args=1)
build = t.builder(CASE)

SETS = {f'now{v}-to{a}': {'eff': {}, 'spr': {('derived', 8, 4): v}, 'args': [('value', a)]} for v in (0, 3, -2) for a in (0, 2, 5, -5)}
