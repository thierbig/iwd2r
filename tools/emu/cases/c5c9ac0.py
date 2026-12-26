"""0x5C9AC0 CInfGame::GetAveragePartyLevel: total levels over party size.

From the listing 0x5c9ac0..0x5c9b5d.  Each id but -1 adds its sprite's
GetLevel (0x7238a0).  The divisor is the whole party size, also for places
without a character; below 1 (or an empty party) the answer is 1.
"""
import accessor
import engine_rows
from engine_rows import take

CASE = engine_rows.case(
    'CInfGame::GetAveragePartyLevel', 0x5C9AC0, '?GetAveragePartyLevel@CInfGame@@QAEHXZ', ret='u32',
    objects={'this': 'CInfGame', 'a': 'CGameSprite', 'b': 'CGameSprite', 'c': 'CGameSprite'},
    fields=engine_rows.PARTY,
    callees=['GetShare', 'ReleaseShare', ('GetLevel', 'level', 'thiscall', [])],
    extra={'level': 0x7238A0, 'level_ours': ('map', '?GetLevel@CGameSprite@@QAEHXZ')})
build = accessor.builder(CASE)


def ask(who, *levels, **kw):
    return take(who, '&a', '&b', '&c', ret={'GetLevel': list(levels)}, **kw)


SETS = {
    'even': ask([1, 2, 3], 4, 5, 6), 'rounds-down': ask([1, 2, 3], 4, 5, 8), 'alone': ask([1], 7),
    'nobody': ask([]), 'below-one': ask([1, 2, 3], 1, 0, 1), 'all-zero': ask([1, 2], 0, 0),
    'negative': ask([1, 2], -8, -4), 'a-gap': ask([1, -1, 3], 9, 9), 'only-gaps': ask([-1, -1]),
}
