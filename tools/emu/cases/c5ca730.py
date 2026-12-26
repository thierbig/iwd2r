"""0x5CA730 CInfGame::GetSpellcasterClass: column of LISTSPLL to class number.

From the listing 0x5ca730..0x5ca848 and its jump table at 0x5ca84c: 0..6 are
bard 2, cleric 3, druid 4, paladin 7, ranger 8, sorcerer 10, wizard 11.  Anything
else asserts.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::GetSpellcasterClass', 0x5CA730, '?GetSpellcasterClass@CInfGame@@QAEEABI@Z', ret='u8',
    args=[('index', 'dword')], callees=['UtilAssert'], lib=('cstring',),
    extra={'empty_orig': 0x8C1758})
build = accessor.builder(CASE)
SETS = {'index%d' % i: {'index': i} for i in (*range(9), 256, -1)}
