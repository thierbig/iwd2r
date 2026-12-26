"""0x5ADF60 CInfGame::GetServerStore: the open store with a name.

From the listing 0x5adf60..0x5ae013.  Asserts when this is not the machine that
runs the session (+0x1032 and +0x1033 of g_pChitin).  The first of the twelve
stores (+0x4b48) of that name (both dwords); one that nobody holds (+0x4b78 is
0) asserts.  None without a match.
"""
import accessor
import engine_rows
from engine_rows import STORES, store as ask

CASE = engine_rows.case(
    'CInfGame::GetServerStore', 0x5ADF60, '?GetServerStore@CInfGame@@QAEPAVCStore@@ABVCResRef@@@Z', ret='addr',
    chitin=True, objects={'this': 'CInfGame', 'a': 'CStore', 'b': 'CStore', 'want': None}, size={'want': 8},
    fields=STORES, args=[('name', 'val')], callees=['UtilAssert'])
build = accessor.builder(CASE)


SETS = {
    'first': ask('30AMMO', store0='&a', store1='&b'), 'last': ask('30SALIAH', store0='&a', store11='&b'),
    'first-half-only': ask('30SAXXXX', store0='&a', store1='&b'), 'second-half-only': ask('31SALIAH', store1='&b'),
    'absent': ask('30AMMO', store3='&b'), 'none': ask('30AMMO'), 'twice': ask('30AMMO', b='30AMMO', store2='&b', store3='&a'),
    'not-held': ask('30AMMO', held=0, store0='&a'), 'no-session': ask('30AMMO', 0, store0='&a'),
    'guest': ask('30AMMO', host=0, store0='&a'), 'small-letters': ask('30ammo', store0='&a'),
}
