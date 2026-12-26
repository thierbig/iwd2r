"""0x4A4EF0 CGameEffect::AddColorEffect(this, CGameSprite*).

A pulse of one colour over the whole creature, and its entry in the derived stats.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4A4EF0, 'CGameEffect', name='AddColorEffect',
              sig='QAEXPAVCGameSprite@@EEEE@Z', returns='void', args=4)
build = t.builder(CASE)

SETS = {
    f'{r}-{g}-{b}-{p}': {'eff': {}, 'spr': {}, 'args': [('r', r), ('g', g), ('b', b), ('period', p)]}
    for r, g, b, p in ((192, 128, 0, 30), (255, 1, 2, 255), (0, 0, 0, 0))
}
