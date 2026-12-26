"""0x5CA9E0 CInfGame::GetClassMask: class number to class bit.

From the listing 0x5ca9e0..0x5caa96 and its jump table at 0x5caa98: classes
1..11 are the bits 0x1..0x400.  Anything else asserts.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::GetClassMask', 0x5CA9E0, '?GetClassMask@CInfGame@@QAEIABE@Z', ret='u32',
    args=[('class', 'dword')], callees=['UtilAssert'])
build = accessor.builder(CASE)
SETS = {'class%d' % i: {'class': 0xAB00 | i} for i in (*range(14), 255)}
