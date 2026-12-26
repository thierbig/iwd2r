"""0x4C3F60 CGameEffect::AdjustResistMagic(this, CGameSprite*).

Adds to the magic resistance, held to 0..50.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4C3F60, 'CGameEffect', name='AdjustResistMagic',
              sig='QAEXPAVCGameSprite@@F@Z', returns='void', args=1)
RES = 0x2A              # m_nResistMagic in the derived stats
build = t.builder(CASE)

SETS = {
    f'now{v}-add{a}': {'eff': {}, 'spr': {('derived', RES, 2): v}, 'args': [('value', a)]}
    for v in (0, 20, 50, 90) for a in (0, 5, 40, -5, -60, 0x7FFF)
}
