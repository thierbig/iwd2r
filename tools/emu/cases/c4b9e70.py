"""0x4B9E70 CGameEffectFamiliarBlock::ApplyEffect(this, CGameSprite*).

The game remembers whether the creature is animated (it asks twice); ends when
it is not.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4B9E70, 'CGameEffectFamiliarBlock')
build = t.builder(CASE)

SETS = {f'animate{r}': {'eff': dict(m_done=7), 'spr': {}, 'ret': {'Animate': r}} for r in ((0, 0), (1, 1), (1, 0), (0, 1), (5, 5))}
