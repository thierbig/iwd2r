"""0x5ADE90 CInfGame::ReleaseServerStore: one user of a server store less.

From the listing 0x5ade90..0x5adf5e.  Finds the first of the twelve server
stores with the asked name, takes one from its count, and at zero writes the
store to the temp folder, destroys it and clears its place.  It stops at that
first match.  Not a hosted session: an assertion.
"""
import struct

import accessor
import engine_rows

R = struct.unpack
CASE = engine_rows.case(
    'CInfGame::ReleaseServerStore', 0x5ADE90, '?ReleaseServerStore@CInfGame@@QAEXABVCResRef@@@Z',
    chitin=True, lib=('cstring',),
    objects={'this': 'CInfGame', 'a': 'CStore', 'b': 'CStore', 'asked': None},
    size={'a': 0x200, 'b': 0x200, 'asked': 8},
    fields={**{'store%d' % i: ('this', 0x4B48 + 4 * i, ('m_aServerStore', 4 * i), 4) for i in range(12)},
            **{'users%d' % i: ('this', 0x4B78 + i, ('m_nServerStoreDemands', i), 1) for i in range(12)},
            'temp-dir': ('this', 0x4208, ('m_sTempDir',), 4),
            'a-name': ('a', 0, ('m_resRef',), 8), 'b-name': ('b', 0, ('m_resRef',), 8),
            'open': ('chitin', 0x1032, ('cNetwork', 'm_bConnectionEstablished'), 1),
            'hosting': ('chitin', 0x1033, ('cNetwork', 'm_bIsHost'), 1)},
    args=[('store', 'val')],
    callees=['UtilAssert',
             ('Marshal', 'marshal', 'thiscall', ['string']),
             ('~CStore', 'dtor', 'thiscall', []),
             ('delete', 'del', 'cdecl', ['addr'])],
    extra={'marshal': 0x54B9A0, 'marshal_ours': ('map', '?Marshal@CStore@@QAEXABVCString@@@Z'),
           'dtor': 0x54B1E0, 'dtor_ours': ('map', '??1CStore@@QAE@XZ'),
           'del': 0x7FC984, 'del_ours': ('map', '??3@YAXPAXI@Z')})
build = accessor.builder(CASE)


def ref(text):
    return int.from_bytes(text.encode().ljust(8, b'\0'), 'little')


def ask(stores, users, name='SHOP1', **kw):
    out = {'store%d' % i: 0 for i in range(12)}
    out.update({'users%d' % i: 0 for i in range(12)})
    out.update({'store%d' % i: s for i, s in stores.items()})
    out.update({'users%d' % i: n for i, n in users.items()})
    return {**out, **{'temp-dir': b'temp\\', 'a-name': ref('SHOP1'), 'b-name': ref('SHOP2'), 'open': 1,
                        'hosting': 1, 'store': '&asked', 'asked': name.encode().ljust(8, b'\0')},
            **kw}


SETS = {
    'one-of-two-users': ask({0: '&a'}, {0: 2}),
    'last-user': ask({0: '&a'}, {0: 1}),
    'last-place': ask({11: '&a'}, {11: 1}),
    'second-store': ask({3: '&a', 5: '&b'}, {3: 1, 5: 1}, 'SHOP2'),
    'unknown': ask({3: '&a', 5: '&b'}, {3: 1, 5: 1}, 'SHOP3'),
    'none': ask({}, {}),
    'no-users-left-wraps': ask({0: '&a'}, {0: 0}),
    # the same store in two places: only the first is let go
    'twice': ask({2: '&a', 7: '&b'}, {2: 1, 7: 1}, **{'b-name': ref('SHOP1')}),
    'twice-more-users': ask({2: '&a', 7: '&b'}, {2: 3, 7: 1}, **{'b-name': ref('SHOP1')}),
    'not-hosting': ask({0: '&a'}, {0: 2}, hosting=0),
    'no-session': ask({0: '&a'}, {0: 2}, open=0),
}
