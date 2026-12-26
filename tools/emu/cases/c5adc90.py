"""0x5ADC90 CInfGame::DemandServerStore: opens a store on the host.

From the listing 0x5adc90..0x5ade81.  Asserts off the host.  A store of that
name that is open is written to the temporary folder first (+0x4208) when the
2nd argument is set, and held once more.  Otherwise the first free slot of the
twelve gets a new CStore, held once; one that comes back without a name is
deleted again.  No free slot: assertion.
"""
import accessor
import engine_rows
from engine_rows import STORES, store

CASE = engine_rows.case(
    'CInfGame::DemandServerStore', 0x5ADC90, '?DemandServerStore@CInfGame@@QAEXABVCResRef@@H@Z', chitin=True,
    objects={'this': 'CInfGame', 'a': 'CStore', 'b': 'CStore', 'want': None}, size={'want': 8},
    fields={**STORES, 'folder': ('this', 0x4208, ('m_sTempDir',), 0)}, args=[('name', 'val'), ('write', 'val')],
    callees=['UtilAssert', ('Marshal', 'marshal', 'thiscall', ['addr']), ('new', 'new', 'cdecl', ['gone']),
             ('CStore', 'ctor', 'thiscall', ['addr']), ('~CStore', 'dtor', 'thiscall', []),
             ('delete', 'del', 'cdecl', ['addr'])],
    extra={'marshal': 0x54B9A0, 'marshal_ours': ('map', '?Marshal@CStore@@QAEXABVCString@@@Z'),
           'new': 0x7FC95B, 'new_ours': ('map', '??2@YAPAXI@Z'),
           'ctor': 0x54B150, 'ctor_ours': ('map', '??0CStore@@QAE@ABVCResRef@@@Z'),
           'dtor': 0x54B1E0, 'dtor_ours': ('map', '??1CStore@@QAE@XZ'),
           'del': 0x7FC984, 'del_ours': ('map', '??3@YAXPAXI@Z')})
build = accessor.builder(CASE)


def ask(asked, write=0, made='30NEW', **kw):
    return {**store(asked, **{'b': made, **kw}), 'write': write, 'ret': {'new': '&b', 'CStore': '&b'}}


FULL = {'store%d' % i: '&a' for i in range(12)}
SETS = {
    'new': ask('30NEW'), 'new-behind': ask('30NEW', store0='&a', store1='&a', store3='&a'),
    'last-slot': ask('30NEW', **{**FULL, 'store11': 0}), 'no-such-store': ask('30NEW', made='', store0='&a'),
    'full': ask('30NEW', **FULL), 'open': ask('30AMMO', store4='&a', held=2), 'open-write': ask('30AMMO', 1, store0='&a'),
    'open-twice': ask('30AMMO', 1, store1='&a', store2='&a'), 'held-wraps': ask('30AMMO', store0='&a', held=255),
    'write-new': ask('30NEW', 1), 'no-session': ask('30NEW', session=0), 'guest': ask('30NEW', host=0),
}
