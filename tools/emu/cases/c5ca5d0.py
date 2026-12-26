"""0x5CA5D0 CInfGame::GetSpellcasterIndex: class number to column of LISTSPLL.

From the listing 0x5ca5d0..0x5ca706 and its jump table at 0x5ca708: bard 2,
cleric 3, druid 4, paladin 7, ranger 8, sorcerer 10 and wizard 11 are 0..6.
Anything else asserts.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::GetSpellcasterIndex', 0x5CA5D0, '?GetSpellcasterIndex@CInfGame@@QAEIABE@Z', ret='u32',
    args=[('class', 'dword')], callees=['UtilAssert'], lib=('cstring',),
    extra={'empty_orig': 0x8C1758})
build = accessor.builder(CASE)
SETS = {'class%d' % i: {'class': 0xAB00 | i} for i in (*range(14), 255)}
