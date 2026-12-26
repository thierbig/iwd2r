"""0x5C93E0: how many of the party have the dword at CGameSprite +0x70f2 at 1.

From the listing 0x5c93e0..0x5c9486.  Exactly 1 counts.  A sprite that is held
(4, 5) is asked for again, a missing one is passed over without a release.
"""
import accessor
import engine_rows
from engine_rows import take

CASE = engine_rows.case(
    'CInfGame::sub_5C93E0', 0x5C93E0, '?sub_5C93E0@CInfGame@@QAEHXZ', ret='u32', chitin=True,
    objects={'this': 'CInfGame', 'a': 'CGameSprite', 'b': 'CGameSprite'},
    fields={**engine_rows.PARTY, 'a-flag': ('a', 0x70F2, ('field_70F2',), 4),
            'b-flag': ('b', 0x70F2, ('field_70F2',), 4)},
    callees=['GetShare', 'ReleaseShare'])
build = accessor.builder(CASE)


def ask(who, *got, a=1, b=1, **kw):
    return {**take(who, *got, **kw), 'a-flag': a, 'b-flag': b}


SETS = {
    'both': ask([1, 2], '&a', '&b'), 'one': ask([1, 2], '&a', '&b', b=0), 'two-is-not-one': ask([1, 2], '&a', '&b', a=2),
    'high-bits': ask([1], '&a', a=0x101), 'nobody': ask([]), 'six': ask([1, 2, 3, 4, 5, 6], *['&a', '&b'] * 3, b=0),
    'held': ask([1, 2], 0, 0, '&a', '&b', answers=[4, 5, 0, 0]),
    'gone': ask([1, 2], 0, '&b', answers=[1, 0]), 'all-gone': ask([1, 2], 0, 0, answers=2),
}
