"""0x5CADF0: marks every living member of the party (byte +0x9d15 = 1).

From the listing 0x5cadf0..0x5cae85.  Dead (0x800) in the base state (+0x5bc)
or in the derived one (+0x920) leaves the mark alone.
"""
import accessor
import engine_rows
from engine_rows import take

CASE = engine_rows.case(
    'CInfGame::sub_5CADF0', 0x5CADF0, '?sub_5CADF0@CInfGame@@QAEXXZ', chitin=True,
    objects={'this': 'CInfGame', 'a': 'CGameSprite', 'b': 'CGameSprite'},
    fields={**engine_rows.PARTY,
            **{'%s-%s' % (o, n): (o, at, path, w) for o in 'ab' for n, at, path, w in (
                ('base', 0x5BC, ('m_baseStats', 'm_generalState'), 4),
                ('derived', 0x920, ('m_derivedStats', 'm_generalState'), 4),
                ('mark', 0x9D15, ('field_9D15',), 1))}},
    callees=['GetShare', 'ReleaseShare'])
build = accessor.builder(CASE)


def ask(who, *got, a=(0, 0), b=(0, 0), **kw):
    return {**take(who, *got, **kw), 'a-base': a[0], 'a-derived': a[1], 'b-base': b[0], 'b-derived': b[1],
            'a-mark': 0, 'b-mark': 7}


SETS = {
    'alive': ask([1, 2], '&a', '&b'), 'other-states': ask([1, 2], '&a', '&b', a=(~0x800, ~0x800)),
    'dead-base': ask([1, 2], '&a', '&b', a=(0x800, 0)), 'dead-derived': ask([1, 2], '&a', '&b', b=(0, 0x801)),
    'dead-both': ask([1], '&a', a=(0x800, 0x800)), 'nobody': ask([]),
    'held': ask([1, 2], 0, 0, '&a', '&b', answers=[5, 4, 0, 0]), 'gone': ask([1, 2], 0, '&b', answers=[1, 0]),
}
