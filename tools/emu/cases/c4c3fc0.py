"""0x4C3FC0 CGameEffect::AdjustDEX(this, CGameSprite*).

The best-bonus rule for dexterity: only a larger bonus or a larger penalty counts.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C3FC0, 'CGameEffect', name='AdjustDEX',
              sig='QAEXPAVCGameSprite@@H@Z', returns='void', args=1)
build = t.builder(CASE)

SETS = {
    f'best{v}-to{a}': {'eff': {}, 'spr': {('derived', 0x12C, 4): v}, 'args': [('value', a)]}
    for v in (0, 3, -2, 70000) for a in (0, 2, 5, -1, -5, 70001)
}
