"""0x4BD540 CGameEffectPlayMovie::ApplyEffect(this, CGameSprite*).

The movie starts when its file is found.

Surroundings and callee records: effect_table.py.
"""
import effect_table as t

CASE = t.case(0x4BD540, 'CGameEffectPlayMovie')
build = t.builder(CASE)

SETS = {f'{r.decode()}-found{f}': {'eff': dict(m_done=7), 'spr': {}, 'res': r, 'ret': {'ResolveMovieFileName': f}} for r in (b'INTRO', b'') for f in (0, 1, 2)}
